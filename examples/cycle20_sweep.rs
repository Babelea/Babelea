//! Cycle 20 sweep harness: candidate-flood selection variants,
//! pack-level, on a HotpotQA corpus (small or large). Ingests once,
//! computes base candidates once per question, then packs many
//! variants (bridge transforms recomputed from the base seeds with
//! a precomputed entity index; pack-config variants directly).
//! Output JSONL: one row per question x variant x budget, same
//! fields as hotpot_export. Scored by bench/external/cycle20_score.py.
//!
//! Usage: cycle20_sweep <corpus.tsv> <questions.tsv> <out.jsonl>

use babelea::atomize::SentenceAtomizer;
use babelea::fact::FactId;
use babelea::index::Index;
use babelea::ingest::ingest_with_title;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query, query_anchors, BRIDGE_DISCOUNT};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashMap;
use std::time::Instant;

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

#[derive(Clone, Copy)]
struct BridgeParams {
    top_m: usize,          // bridge only from top-m seeds (usize::MAX = all)
    gamma: f64,            // specificity exponent
    thresh: f64,           // specificity threshold: (spec-t)/(1-t) clipped
    disc_scale: f64,       // multiplier on BRIDGE_DISCOUNT
    cap: usize,            // total bridge cap (MAX = none)
    per_entity: usize,     // cap per bridge entity (MAX = none)
    per_title: usize,      // cap per source title (MAX = none)
    min_spec: f64,         // drop bridge entities below this specificity
    per_entity_word_rank: bool, // rank per-entity cap by query word score
}

impl Default for BridgeParams {
    fn default() -> Self {
        Self {
            top_m: usize::MAX,
            gamma: 1.0,
            thresh: 0.0,
            disc_scale: 1.0,
            cap: usize::MAX,
            per_entity: usize::MAX,
            per_title: usize::MAX,
            min_spec: 0.0,
            per_entity_word_rank: false,
        }
    }
}

struct BridgeIndex {
    degree: HashMap<String, usize>,
    by_surface: HashMap<String, Vec<FactId>>,
    n_active: usize,
}

impl BridgeIndex {
    fn build(store: &Store) -> Self {
        let mut degree: HashMap<String, usize> = HashMap::new();
        let mut by_surface: HashMap<String, Vec<FactId>> = HashMap::new();
        let mut n_active = 0usize;
        for f in store.active_facts() {
            n_active += 1;
            let mut seen = std::collections::HashSet::new();
            for e in &f.entities {
                if seen.insert(e.surface.as_str()) {
                    *degree.entry(e.surface.clone()).or_insert(0) += 1;
                    by_surface.entry(e.surface.clone()).or_default().push(f.id);
                }
            }
        }
        Self { degree, by_surface, n_active }
    }

    /// Best bridge-path score per fact (seeds included, for
    /// bridge-max), under the given transform.
    fn paths(
        &self,
        store: &Store,
        seeds: &[(FactId, f64)],
        p: &BridgeParams,
        word_scores: Option<&HashMap<FactId, f64>>,
    ) -> HashMap<FactId, f64> {
        let log_n = (self.n_active as f64).log2();
        // (entity, fact) -> best path score through that entity
        let mut per_entity_fact: HashMap<(&str, FactId), f64> = HashMap::new();
        for (seed_id, seed_score) in seeds.iter().take(p.top_m) {
            let Some(seed) = store.get(*seed_id) else { continue };
            let mut seen = std::collections::HashSet::new();
            for e in &seed.entities {
                if !seen.insert(e.surface.as_str()) {
                    continue;
                }
                let deg = self.degree.get(e.surface.as_str()).copied().unwrap_or(0);
                if deg == 0 {
                    continue;
                }
                let spec = ((self.n_active as f64 / deg as f64).log2() / log_n).clamp(0.0, 1.0);
                if spec < p.min_spec {
                    continue;
                }
                let spec_t = if p.thresh > 0.0 {
                    ((spec - p.thresh) / (1.0 - p.thresh)).clamp(0.0, 1.0)
                } else {
                    spec
                };
                let bridge_score =
                    seed_score * BRIDGE_DISCOUNT * p.disc_scale * spec_t.powf(p.gamma);
                if bridge_score <= 0.0 {
                    continue;
                }
                if let Some(ids) = self.by_surface.get(e.surface.as_str()) {
                    for id in ids {
                        if id == seed_id {
                            continue;
                        }
                        let entry = per_entity_fact
                            .entry((e.surface.as_str(), *id))
                            .or_insert(0.0);
                        if bridge_score > *entry {
                            *entry = bridge_score;
                        }
                    }
                }
            }
        }
        // Per-entity cap: keep the top facts per bridge entity.
        let mut kept: Vec<((&str, FactId), f64)> = per_entity_fact.into_iter().collect();
        if p.per_entity != usize::MAX {
            let mut by_ent: HashMap<&str, Vec<(FactId, f64)>> = HashMap::new();
            for ((ent, fid), s) in kept {
                by_ent.entry(ent).or_default().push((fid, s));
            }
            kept = Vec::new();
            for (ent, mut v) in by_ent {
                if p.per_entity_word_rank {
                    let ws = word_scores.expect("word scores for word-rank cap");
                    v.sort_by(|a, b| {
                        ws.get(&b.0).copied().unwrap_or(0.0)
                            .partial_cmp(&ws.get(&a.0).copied().unwrap_or(0.0))
                            .unwrap()
                            .then(b.1.partial_cmp(&a.1).unwrap())
                            .then(a.0.cmp(&b.0))
                    });
                } else {
                    v.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap().then(a.0.cmp(&b.0)));
                }
                v.truncate(p.per_entity);
                kept.extend(v.into_iter().map(|(fid, s)| ((ent, fid), s)));
            }
        }
        let mut best: HashMap<FactId, f64> = HashMap::new();
        for ((_, fid), s) in kept {
            let entry = best.entry(fid).or_insert(0.0);
            if s > *entry {
                *entry = s;
            }
        }
        best
    }

    /// Full candidate list: seeds (bridge-max raised) + bridge facts
    /// under the transform and caps.
    fn candidates(
        &self,
        store: &Store,
        seeds: &[(FactId, f64)],
        p: &BridgeParams,
        word_scores: Option<&HashMap<FactId, f64>>,
    ) -> Vec<(FactId, f64)> {
        let paths = self.paths(store, seeds, p, word_scores);
        let seed_ids: std::collections::HashSet<FactId> = seeds.iter().map(|(id, _)| *id).collect();
        let mut out: Vec<(FactId, f64)> = seeds
            .iter()
            .map(|(id, s)| (*id, paths.get(id).map(|p| p.max(*s)).unwrap_or(*s)))
            .collect();
        let mut bridge: Vec<(FactId, f64)> = paths
            .into_iter()
            .filter(|(id, _)| !seed_ids.contains(id))
            .collect();
        bridge.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap().then(a.0.cmp(&b.0)));
        if p.per_title != usize::MAX {
            let mut counts: HashMap<String, usize> = HashMap::new();
            bridge.retain(|(id, _)| {
                let title = store
                    .get(*id)
                    .map(|f| f.source.title.clone().unwrap_or_else(|| f.source.pack.clone()))
                    .unwrap_or_default();
                let n = counts.entry(title).or_insert(0);
                *n += 1;
                *n <= p.per_title
            });
        }
        bridge.truncate(p.cap);
        out.extend(bridge);
        out
    }

    /// Candidate list from a precomputed path map (caps applied).
    fn candidates_from_paths(
        &self,
        store: &Store,
        seeds: &[(FactId, f64)],
        paths: &HashMap<FactId, f64>,
        cap: usize,
    ) -> Vec<(FactId, f64)> {
        let seed_ids: std::collections::HashSet<FactId> = seeds.iter().map(|(id, _)| *id).collect();
        let mut out: Vec<(FactId, f64)> = seeds
            .iter()
            .map(|(id, s)| (*id, paths.get(id).map(|p| p.max(*s)).unwrap_or(*s)))
            .collect();
        let mut bridge: Vec<(FactId, f64)> = paths
            .iter()
            .filter(|(id, _)| !seed_ids.contains(id))
            .map(|(id, s)| (*id, *s))
            .collect();
        bridge.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap().then(a.0.cmp(&b.0)));
        bridge.truncate(cap);
        out.extend(bridge);
        out
    }
}

fn main() {
    // Clean factorial (cycle-20 resume fix): the first sweep run
    // recomputed bridge variants from bridge-max-raised seed
    // scores, double-counting the raise, so its gamma/disc/
    // threshold numbers did not reproduce in the library.
    // BRIDGE_MAX=0 makes candidates_for_query return raw seed
    // scores; every variant (base included) is then recomputed
    // from those raw seeds, which is exactly the library rule.
    // Prose saturation and title dedupe are likewise disabled
    // here so variants measure one rule at a time against the
    // cycle-19 base; adopted combos are verified through
    // hotpot_export env ablations on the shipped defaults.
    std::env::set_var("BABELEA_BRIDGE_MAX", "0");
    std::env::set_var("BABELEA_PROSE_SATURATION", "0.7");
    std::env::set_var("BABELEA_TITLE_DEDUPE", "0");
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 3 {
        eprintln!("usage: cycle20_sweep <corpus.tsv> <questions.tsv> <out.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let corpus = std::fs::read_to_string(&args[0]).unwrap();
    let questions = std::fs::read_to_string(&args[1]).unwrap();
    let mut store = Store::new();
    let mut index = Index::new();
    let t0 = Instant::now();
    let mut paragraphs = 0usize;
    for line in corpus.lines() {
        let Some((title, text)) = line.split_once('\t') else { continue };
        ingest_with_title(&mut store, &mut index, &SentenceAtomizer, &tok, text, title, title, 20_000);
        paragraphs += 1;
    }
    eprintln!(
        "ingest paragraphs={paragraphs} facts={} active={} seconds={:.1}",
        store.len(),
        store.active_facts().count(),
        t0.elapsed().as_secs_f64()
    );
    let bidx = BridgeIndex::build(&store);
    eprintln!("bridge index built elapsed={:.1}s", t0.elapsed().as_secs_f64());

    // Variant table: (name, bridge params or None for base candidates,
    // seed truncation, cfg mutation by name applied in cfg_for).
    let bp = |f: &dyn Fn(&mut BridgeParams)| {
        let mut p = BridgeParams::default();
        f(&mut p);
        Some(p)
    };
    let variants: Vec<(&str, Option<BridgeParams>, usize)> = vec![
        ("base", None, usize::MAX),
        ("notitle", None, usize::MAX),
        ("floor30", None, usize::MAX),
        ("floor25", None, usize::MAX),
        ("floor20", None, usize::MAX),
        ("floor15", None, usize::MAX),
        ("alpha0", None, usize::MAX),
        ("alpha50", None, usize::MAX),
        ("sat1", None, usize::MAX),
        ("sat85", None, usize::MAX),
        ("sat55", None, usize::MAX),
        ("entsat85", None, usize::MAX),
        ("entsat70", None, usize::MAX),
        ("entsat55", None, usize::MAX),
        ("entsat70multi", None, usize::MAX),
        ("entsat55multi", None, usize::MAX),
        ("candcap256", None, usize::MAX),
        ("candcap512", None, usize::MAX),
        ("bcap64", bp(&|p| p.cap = 64), usize::MAX),
        ("bcap128", bp(&|p| p.cap = 128), usize::MAX),
        ("bcap256", bp(&|p| p.cap = 256), usize::MAX),
        ("bcap512", bp(&|p| p.cap = 512), usize::MAX),
        ("btop8", bp(&|p| p.top_m = 8), usize::MAX),
        ("btop16", bp(&|p| p.top_m = 16), usize::MAX),
        ("btop32", bp(&|p| p.top_m = 32), usize::MAX),
        ("gamma15", bp(&|p| p.gamma = 1.5), usize::MAX),
        ("gamma20", bp(&|p| p.gamma = 2.0), usize::MAX),
        ("gamma30", bp(&|p| p.gamma = 3.0), usize::MAX),
        ("thresh03", bp(&|p| p.thresh = 0.3), usize::MAX),
        ("thresh05", bp(&|p| p.thresh = 0.5), usize::MAX),
        ("minspec05", bp(&|p| p.min_spec = 0.5), usize::MAX),
        ("minspec06", bp(&|p| p.min_spec = 0.6), usize::MAX),
        ("disc08", bp(&|p| p.disc_scale = 0.8), usize::MAX),
        ("disc12", bp(&|p| p.disc_scale = 1.2), usize::MAX),
        ("bperent4", bp(&|p| p.per_entity = 4), usize::MAX),
        ("bperent8", bp(&|p| p.per_entity = 8), usize::MAX),
        ("bpertitle2", bp(&|p| p.per_title = 2), usize::MAX),
        ("bpertitle4", bp(&|p| p.per_title = 4), usize::MAX),
        ("seedk32", bp(&|_| {}), 32),
        ("seedk16", bp(&|_| {}), 16),
        ("gamma40", bp(&|p| p.gamma = 4.0), usize::MAX),
        ("gamma30disc08", bp(&|p| { p.gamma = 3.0; p.disc_scale = 0.8; }), usize::MAX),
        ("gamma30disc06", bp(&|p| { p.gamma = 3.0; p.disc_scale = 0.6; }), usize::MAX),
        ("disc06", bp(&|p| p.disc_scale = 0.6), usize::MAX),
        ("gamma30notitle", bp(&|p| p.gamma = 3.0), usize::MAX),
        ("gamma30sat1", bp(&|p| p.gamma = 3.0), usize::MAX),
        ("gamma30sat85", bp(&|p| p.gamma = 3.0), usize::MAX),
        ("thresh05notitle", bp(&|p| p.thresh = 0.5), usize::MAX),
        ("disc08notitle", bp(&|p| p.disc_scale = 0.8), usize::MAX),
        ("sat1notitle", None, usize::MAX),
        ("noexempt", None, usize::MAX),
        ("nogate", None, usize::MAX),
        ("gamma20notitle", bp(&|p| p.gamma = 2.0), usize::MAX),
        ("gamma20bperent4", bp(&|p| { p.gamma = 2.0; p.per_entity = 4; }), usize::MAX),
        ("gamma20bperent2", bp(&|p| { p.gamma = 2.0; p.per_entity = 2; }), usize::MAX),
        ("gamma20bperent8", bp(&|p| { p.gamma = 2.0; p.per_entity = 8; }), usize::MAX),
        ("gamma20bperent4notitle", bp(&|p| { p.gamma = 2.0; p.per_entity = 4; }), usize::MAX),
        ("bperent2", bp(&|p| p.per_entity = 2), usize::MAX),
        ("bperent3", bp(&|p| p.per_entity = 3), usize::MAX),
        ("bperent6", bp(&|p| p.per_entity = 6), usize::MAX),
        ("disc08bperent4", bp(&|p| { p.disc_scale = 0.8; p.per_entity = 4; }), usize::MAX),
        ("gamma20sat85", bp(&|p| p.gamma = 2.0), usize::MAX),
        ("gamma20sat1", bp(&|p| p.gamma = 2.0), usize::MAX),
        ("gamma25", bp(&|p| p.gamma = 2.5), usize::MAX),
        ("gamma25notitle", bp(&|p| p.gamma = 2.5), usize::MAX),
        ("bperent4w", bp(&|p| { p.per_entity = 4; p.per_entity_word_rank = true; }), usize::MAX),
        ("gamma20bperent4w", bp(&|p| { p.gamma = 2.0; p.per_entity = 4; p.per_entity_word_rank = true; }), usize::MAX),
        ("gamma20bperent8w", bp(&|p| { p.gamma = 2.0; p.per_entity = 8; p.per_entity_word_rank = true; }), usize::MAX),
        // Resume combos: gamma x saturation x title, the cells
        // the first sweep missed.
        ("sat85notitle", None, usize::MAX),
        ("gamma15sat85", bp(&|p| p.gamma = 1.5), usize::MAX),
        ("gamma15sat85notitle", bp(&|p| p.gamma = 1.5), usize::MAX),
        ("gamma20sat85notitle", bp(&|p| p.gamma = 2.0), usize::MAX),
        ("gamma20sat1notitle", bp(&|p| p.gamma = 2.0), usize::MAX),
        ("bperent4sat85", bp(&|p| p.per_entity = 4), usize::MAX),
        ("gamma20bperent4sat85", bp(&|p| { p.gamma = 2.0; p.per_entity = 4; }), usize::MAX),
        ("disc08sat85", bp(&|p| p.disc_scale = 0.8), usize::MAX),
        ("thresh05sat85", bp(&|p| p.thresh = 0.5), usize::MAX),
        ("gamma15notitle", bp(&|p| p.gamma = 1.5), usize::MAX),
        ("disc08gamma20", bp(&|p| { p.disc_scale = 0.8; p.gamma = 2.0; }), usize::MAX),
        ("disc08gamma20sat85", bp(&|p| { p.disc_scale = 0.8; p.gamma = 2.0; }), usize::MAX),
        ("disc08gamma15sat85", bp(&|p| { p.disc_scale = 0.8; p.gamma = 1.5; }), usize::MAX),
        ("disc09", bp(&|p| p.disc_scale = 0.9), usize::MAX),
        ("disc09sat85", bp(&|p| p.disc_scale = 0.9), usize::MAX),
        // Sanity: recomputed bridge with default params must match base.
        ("recomp", bp(&|_| {}), usize::MAX),
    ];

    let cfg_for = |name: &str, budget: usize, anchors: usize| -> PackConfig {
        let mut cfg = PackConfig { budget_tokens: budget, ..PackConfig::default() };
        match name {
            "notitle" => cfg.serialize_fact_titles = false,
            "floor30" => cfg.prose_floor_ratio = 0.30,
            "floor25" => cfg.prose_floor_ratio = 0.25,
            "floor20" => cfg.prose_floor_ratio = 0.20,
            "floor15" => cfg.prose_floor_ratio = 0.15,
            "alpha0" => cfg.gain_length_exponent = 0.0,
            "alpha50" => cfg.gain_length_exponent = 0.5,
            "sat1" => cfg.saturation = 1.0,
            "sat85" => cfg.saturation = 0.85,
            "sat55" => cfg.saturation = 0.55,
            "entsat85" => cfg.entity_saturation = 0.85,
            "entsat70" => cfg.entity_saturation = 0.70,
            "entsat55" => cfg.entity_saturation = 0.55,
            "entsat70multi" => {
                if anchors >= 2 {
                    cfg.entity_saturation = 0.70
                }
            }
            "entsat55multi" => {
                if anchors >= 2 {
                    cfg.entity_saturation = 0.55
                }
            }
            _ => {}
        }
        if name.contains("notitle") {
            cfg.serialize_fact_titles = false;
        }
        if name.contains("sat1") {
            cfg.saturation = 1.0;
        }
        if name.contains("sat85") && !name.contains("entsat") {
            cfg.saturation = 0.85;
        }
        if name == "noexempt" {
            cfg.predicate_evidence_exempt = false;
        }
        if name == "nogate" {
            cfg.min_top_score = 0.0;
        }
        cfg
    };


    // Questions are independent; process in 4 chunks in parallel,
    // output concatenated in question order (deterministic).
    let variants: Vec<_> = match std::env::var("BABELEA_SWEEP_ONLY") {
        Ok(only) => {
            let keep: Vec<&str> = only.split(',').collect();
            variants.into_iter().filter(|(n, _, _)| keep.contains(n)).collect()
        }
        Err(_) => variants,
    };
    let budgets: Vec<usize> = match std::env::var("BABELEA_SWEEP_BUDGETS") {
        Ok(b) => b.split(',').filter_map(|x| x.parse().ok()).collect(),
        Err(_) => vec![100, 250, 500],
    };
    let qlines: Vec<&str> = questions
        .lines()
        .filter(|l| l.splitn(4, '\t').count() == 4)
        .collect();
    let qi = qlines.len();
    let process = |line: &str| -> (String, usize, usize) {
        let fields: Vec<&str> = line.splitn(4, '\t').collect();
        let (id, qtype, answer, question) = (fields[0], fields[1], fields[2], fields[3]);
        let qt = tok.encode_text(question);
        let (base, seed_count) = candidates_for_query(&store, &index, &tok, question, &[], 64);
        let seeds: Vec<(FactId, f64)> = base[..seed_count].to_vec();
        let anchors = query_anchors(&tok, question).len();
        // Exact cycle-19 candidate set recomputed from raw seeds
        // (see main): bridge-max applied once, gamma 1.
        let base = bidx.candidates(&store, &seeds, &BridgeParams::default(), None);
        let diag_candidates = base.len();
        let top = base.iter().map(|(_, s)| *s).fold(0.0f64, f64::max);
        let diag_floor = base.iter().filter(|(_, s)| *s >= top * 0.35).count();
        let default_paths = bidx.paths(&store, &seeds, &BridgeParams::default(), None);
        // Query word scores for bridge candidates (word-rank cap).
        let word_scores: HashMap<FactId, f64> = {
            let qhashes: std::collections::HashSet<u64> =
                babelea::fact::word_hashes(question).into_iter().collect();
            default_paths
                .keys()
                .filter_map(|id| store.get(*id).map(|f| (*id, f)))
                .map(|(id, f)| {
                    let s: f64 = f
                        .word_hashes
                        .iter()
                        .filter(|h| qhashes.contains(h))
                        .map(|h| index.word_surprisal(*h))
                        .sum();
                    (id, s)
                })
                .collect()
        };
        let mut out = String::new();
        for (name, params, seed_trunc) in &variants {
            let cands: Vec<(FactId, f64)> = match params {
                None => {
                    if *name == "candcap256" || *name == "candcap512" {
                        let cap = if *name == "candcap256" { 256 } else { 512 };
                        let mut v = base.clone();
                        v.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap().then(a.0.cmp(&b.0)));
                        v.truncate(cap);
                        v
                    } else {
                        base.clone()
                    }
                }
                Some(p) => {
                    let s: Vec<(FactId, f64)> =
                        seeds.iter().take(*seed_trunc).copied().collect();
                    if *seed_trunc == usize::MAX && p.cap != usize::MAX
                        && p.top_m == usize::MAX && p.gamma == 1.0 && p.thresh == 0.0
                        && p.disc_scale == 1.0 && p.per_entity == usize::MAX
                        && p.per_title == usize::MAX && p.min_spec == 0.0 {
                        bidx.candidates_from_paths(&store, &s, &default_paths, p.cap)
                    } else if *seed_trunc == usize::MAX && p.disc_scale != 1.0
                        && p.top_m == usize::MAX && p.gamma == 1.0 && p.thresh == 0.0
                        && p.cap == usize::MAX && p.per_entity == usize::MAX
                        && p.per_title == usize::MAX && p.min_spec == 0.0 {
                        let scaled: HashMap<FactId, f64> = default_paths
                            .iter().map(|(id, v)| (*id, v * p.disc_scale)).collect();
                        bidx.candidates_from_paths(&store, &s, &scaled, usize::MAX)
                    } else {
                        bidx.candidates(&store, &s, p, Some(&word_scores))
                    }
                }
            };
            // Below 0.12x top no candidate can clear the lowest swept
            // floor (0.15); keep top 128 regardless (regime median).
            let cands: Vec<(FactId, f64)> = {
                let top = cands.iter().map(|(_, s)| *s).fold(0.0f64, f64::max);
                let mut v: Vec<(FactId, f64)> = cands.iter().copied()
                    .filter(|(_, s)| *s >= top * 0.12).collect();
                // Cap for sweep speed: pack's per-candidate title
                // decode makes thousands of floor survivors the
                // bottleneck at large scale. Base capped vs the
                // recorded uncapped packs verifies harmlessness.
                v.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap().then(a.0.cmp(&b.0)));
                v.truncate(1536);
                v
            };
            for budget in budgets.iter().copied() {
                let cfg = cfg_for(name, budget, anchors);
                let packed = pack(&store, &index, &tok, &qt, &cands, &cfg);
                let pack_texts: Vec<String> = packed
                    .facts
                    .iter()
                    .filter_map(|fid| store.get(*fid))
                    .map(|f| tok.decode(&f.block.tokens))
                    .collect();
                let texts_json = pack_texts
                    .iter()
                    .map(|t| format!("\"{}\"", json_escape(t)))
                    .collect::<Vec<_>>()
                    .join(",");
                out.push_str(&format!(
                    "{{\"id\":\"{}\",\"category\":\"{}\",\"condition\":\"{}{}\",\"gold\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"seeds\":{},\"candidates\":{},\"anchors\":{},\"pack_texts\":[{}]}}\n",
                    json_escape(id),
                    json_escape(qtype),
                    name,
                    budget,
                    json_escape(answer),
                    packed.facts.len(),
                    packed.total_tokens,
                    seed_count,
                    cands.len(),
                    anchors,
                    texts_json,
                ));
            }
        }
        (out, diag_candidates, diag_floor)
    };
    let nthreads = 4usize;
    let chunk = qi.div_ceil(nthreads).max(1);
    let results: Vec<(String, usize, usize)> = std::thread::scope(|scope| {
        let handles: Vec<_> = qlines
            .chunks(chunk)
            .map(|lines| {
                let process = &process;
                scope.spawn(move || {
                    let mut out = String::new();
                    let (mut dc, mut df) = (0usize, 0usize);
                    for line in lines {
                        let (o, c, f) = process(line);
                        out.push_str(&o);
                        dc += c;
                        df += f;
                    }
                    (out, dc, df)
                })
            })
            .collect();
        handles.into_iter().map(|h| h.join().unwrap()).collect()
    });
    let mut out = String::new();
    let (mut diag_candidates, mut diag_floor_survivors) = (0usize, 0usize);
    for (o, c, f) in results {
        out.push_str(&o);
        diag_candidates += c;
        diag_floor_survivors += f;
    }
    std::fs::write(&args[2], out).unwrap();
    eprintln!(
        "wrote {} questions={qi} avg_candidates={:.0} avg_floor_survivors={:.0} elapsed={:.1}s",
        args[2],
        diag_candidates as f64 / qi as f64,
        diag_floor_survivors as f64 / qi as f64,
        t0.elapsed().as_secs_f64()
    );
}
