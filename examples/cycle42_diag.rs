//! Cycle 41 diagnostic: candidate-score quality under paraphrase
//! distance, priced against sealed fresh symptom sets (old fresh
//! from cycles 31-38 plus the cycle-40 sealed fresh sets).
//! Two candidate-score families, each with its own control:
//!  - word channel forced on typed surfaces: RegimeParams with
//!    trigger=1, prose anchor = typed anchor (3.0), bridge gamma
//!    fixed 1.0, veto off, word hybrid weight swept. `word0` is
//!    the control isolating the word channel from the regime
//!    trigger itself; adoption form would decouple word fusion
//!    from the prose regime in the library.
//!  - fact-kind candidate-score weight: base candidates rescaled
//!    by the facts.tsv kind column (purpose boost, optionally
//!    signature/kind discount). Kind is not in the store, so this
//!    prices the lever in the harness; adoption would carry kind
//!    into the store (library change).
//! Modes:
//!   cycle40_diag coding <statements.txt> <name=facts=inset=oldfresh=newfresh>...
//!   cycle40_diag hotpot <corpus.tsv> <questions.tsv> <out.jsonl>

use babelea::atomize::SentenceAtomizer;
use babelea::fact::{Day, FactId};
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, ingest_with_title, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query_params, RegimeParams};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashMap;
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0) / 86_400) as Day
}

/// One priced variant: regime params plus optional kind rescale
/// (purpose weight, signature/kind weight; other kinds 1.0).
struct Variant {
    name: &'static str,
    params: RegimeParams,
    kind: Option<(f64, f64)>,
    /// Rescale applied to bridge-tail candidate scores only
    /// (cycle 42 bridge-discount pricing: factor = new/0.65).
    bridge_factor: f64,
}

fn forced_word(w: f64) -> RegimeParams {
    RegimeParams {
        trigger_median_len: 1,
        typed_anchor_weight: 3.0,
        prose_anchor_weight: 3.0,
        word_hybrid_weight: w,
        code_word_hybrid_weight: w,
        bridge_gamma: Some(1.0),
        typed_evidence_veto: false, bridge_discount: 0.65, bridge_subject_alpha: 0.0,
    }
}

fn variants() -> Vec<Variant> {
    // Cycle 42: bridge-discount pricing. base = adopted
    // (BRIDGE_DISCOUNT 0.65); bd085/bd100 rescale bridge-tail
    // scores by 0.85/0.65 and 1.0/0.65 in the harness (adoption
    // form would raise the library discount, possibly scoped
    // to code-shaped surfaces). C42_VARIANTS=base,bd085 selects
    // a subset so the sealed-set read prices one chosen variant.
    let adopted = RegimeParams::adopted();
    let all = vec![
        Variant { name: "base", params: adopted, kind: None, bridge_factor: 1.0 },
        Variant { name: "bd075", params: adopted, kind: None, bridge_factor: 0.75 / 0.65 },
        Variant { name: "bd050", params: adopted, kind: None, bridge_factor: 0.50 / 0.65 },
        Variant { name: "bd035", params: adopted, kind: None, bridge_factor: 0.35 / 0.65 },
        Variant { name: "bdoff", params: adopted, kind: None, bridge_factor: 0.0 },
        Variant { name: "bd085", params: adopted, kind: None, bridge_factor: 0.85 / 0.65 },
        Variant { name: "bd100", params: adopted, kind: None, bridge_factor: 1.0 / 0.65 },
        Variant { name: "bd130", params: adopted, kind: None, bridge_factor: 1.3 / 0.65 },
        Variant { name: "g2d100", params: RegimeParams { bridge_gamma: Some(2.0), ..adopted }, kind: None, bridge_factor: 1.0 / 0.65 },
        Variant { name: "g2d130", params: RegimeParams { bridge_gamma: Some(2.0), ..adopted }, kind: None, bridge_factor: 1.3 / 0.65 },
        Variant { name: "g3d130", params: RegimeParams { bridge_gamma: Some(3.0), ..adopted }, kind: None, bridge_factor: 1.3 / 0.65 },
        Variant { name: "g15d085", params: RegimeParams { bridge_gamma: Some(1.5), ..adopted }, kind: None, bridge_factor: 0.85 / 0.65 },
    ];
    let sel = std::env::var("C42_VARIANTS").unwrap_or_default();
    if sel.is_empty() { return all; }
    all.into_iter().filter(|v| sel.split(',').any(|n| n == v.name)).collect()
}

/// HotpotQA variants: prose regime already triggers there, so
/// sweep the word weight inside the adopted regime; kind has no
/// column on prose facts (weight 1.0, identical to base).
fn hotpot_variants() -> Vec<Variant> {
    let adopted = RegimeParams::adopted();
    let all = vec![
        Variant { name: "base", params: adopted, kind: None, bridge_factor: 1.0 },
        Variant { name: "bd075", params: adopted, kind: None, bridge_factor: 0.75 / 0.65 },
        Variant { name: "bd050", params: adopted, kind: None, bridge_factor: 0.50 / 0.65 },
        Variant { name: "bd035", params: adopted, kind: None, bridge_factor: 0.35 / 0.65 },
        Variant { name: "bdoff", params: adopted, kind: None, bridge_factor: 0.0 },
        Variant { name: "bd085", params: adopted, kind: None, bridge_factor: 0.85 / 0.65 },
        Variant { name: "bd100", params: adopted, kind: None, bridge_factor: 1.0 / 0.65 },
        Variant { name: "bd130", params: adopted, kind: None, bridge_factor: 1.3 / 0.65 },
        Variant { name: "g2d100", params: RegimeParams { bridge_gamma: Some(2.0), ..adopted }, kind: None, bridge_factor: 1.0 / 0.65 },
        Variant { name: "g2d130", params: RegimeParams { bridge_gamma: Some(2.0), ..adopted }, kind: None, bridge_factor: 1.3 / 0.65 },
        Variant { name: "g3d130", params: RegimeParams { bridge_gamma: Some(3.0), ..adopted }, kind: None, bridge_factor: 1.3 / 0.65 },
        Variant { name: "g15d085", params: RegimeParams { bridge_gamma: Some(1.5), ..adopted }, kind: None, bridge_factor: 0.85 / 0.65 },
    ];
    let sel = std::env::var("C42_VARIANTS").unwrap_or_default();
    if sel.is_empty() { return all; }
    all.into_iter().filter(|v| sel.split(',').any(|n| n == v.name)).collect()
}

const PROD: [(&str, &[&str], &str); 16] = [
    ("Where was Albert Einstein born?", &["Einstein was born in", "Ulm"], "Einstein"),
    ("When was Albert Einstein born?", &["Einstein was born on", "1879"], "Einstein"),
    ("Where did Albert Einstein die?", &["Einstein died in"], "Einstein"),
    ("What is Albert Einstein's occupation?", &["Einstein's occupation is"], "Einstein"),
    ("What is the capital of France?", &["capital of France is", "Paris"], "France"),
    ("What is the official language of France?", &["official language of France is", "French"], "France"),
    ("What is the capital of Germany?", &["capital of Germany is", "Berlin"], "Germany"),
    ("Where was Karl Marx born?", &["Karl Marx was born in", "Trier"], "Karl Marx"),
    ("When was Karl Marx born?", &["Karl Marx was born on", "1818"], "Karl Marx"),
    ("What is the capital of Japan?", &["capital of Japan is", "Tokyo"], "Japan"),
    ("What is the official language of Japan?", &["official language of Japan is", "Japanese"], "Japan"),
    ("Where was Isaac Newton born?", &["Newton was born in"], "Newton"),
    ("What is Isaac Newton's occupation?", &["Newton's occupation is"], "Newton"),
    ("What is the capital of Italy?", &["capital of Italy is", "Rome"], "Italy"),
    ("What is the capital of Odisha?", &["capital of Odisha is", "Bhubaneswar"], "Odisha"),
    ("What is the capital of the country where Albert Einstein was born?", &["capital of Germany is", "Berlin"], "Einstein"),
];

fn load_queries(path: &str) -> Vec<(String, String, String)> {
    std::fs::read_to_string(path).unwrap().lines().filter(|l| !l.trim().is_empty()).map(|l| {
        let f: Vec<&str> = l.split('\t').collect();
        (f[0].into(), f[1].into(), f.get(2).unwrap_or(&"").to_string())
    }).collect()
}

fn is_gold(text: &str, gold: &str) -> bool {
    !gold.is_empty() && (text.starts_with(&format!("{gold} ")) || text.starts_with(&format!("{gold}::")))
}

type Scored = Vec<(FactId, f64)>;

fn candidates(tok: &O200kTokenizer, store: &Store, index: &Index, q: &str,
              v: &Variant, kind_of: &HashMap<String, String>) -> Scored {
    let (mut scored, seed_count) = candidates_for_query_params(store, index, tok, q, &[], 64, &v.params);
    if v.bridge_factor != 1.0 {
        for (i, (_, sc)) in scored.iter_mut().enumerate() {
            if i >= seed_count { *sc *= v.bridge_factor; }
        }
        scored.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal).then(a.0.cmp(&b.0)));
    }
    if let Some((pw, sw)) = v.kind {
        for (id, s) in scored.iter_mut() {
            if let Some(f) = store.get(*id) {
                let text = tok.decode(&f.block.tokens);
                *s *= match kind_of.get(&text).map(|k| k.as_str()) {
                    Some("purpose") => pw,
                    Some("signature") | Some("kind") => sw,
                    _ => 1.0,
                };
            }
        }
        scored.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal).then(a.0.cmp(&b.0)));
    }
    scored
}

fn run(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig,
       label: &str, queries: &[(String, String, String)], own: &str,
       kind_of: &HashMap<String, String>) {
    let vars = variants();
    let pre: Vec<_> = queries.iter().map(|(cat, q, gold)| {
        let qt = tok.encode_text(q);
        let per_var: Vec<Scored> = vars.iter()
            .map(|v| candidates(tok, store, index, q, v, kind_of)).collect();
        (cat.clone(), gold.clone(), qt, per_var)
    }).collect();
    for (vi, v) in vars.iter().enumerate() {
        let (mut reach, mut n, mut prec_sum, mut prec_n, mut tok_sum, mut foreign, mut packed_tot, mut leaked, mut unrel) =
            (0, 0, 0.0f64, 0, 0usize, 0usize, 0usize, 0usize, 0usize);
        let mut cat_reach: HashMap<&str, (usize, usize)> = Default::default();
        for (cat, gold, qt, per_var) in &pre {
            let packed = pack(store, index, tok, qt, &per_var[vi], cfg);
            let (mut g, mut rel, mut fo) = (0, 0, 0);
            for id in &packed.facts {
                if let Some(f) = store.get(*id) {
                    let text = tok.decode(&f.block.tokens);
                    if is_gold(&text, gold) { g += 1; rel += 1; }
                    if f.source.pack != own { fo += 1; }
                }
            }
            foreign += fo; packed_tot += packed.facts.len();
            if cat == "unrelated" {
                unrel += 1;
                if !packed.facts.is_empty() { leaked += 1; }
            } else {
                n += 1; tok_sum += packed.total_tokens;
                let e = cat_reach.entry(cat.as_str()).or_default();
                e.1 += 1;
                if g > 0 { reach += 1; e.0 += 1; }
                if !packed.facts.is_empty() { prec_sum += rel as f64 / packed.facts.len() as f64; prec_n += 1; }
            }
        }
        let cats: Vec<String> = ["named", "symptom", "constraint"].iter()
            .filter_map(|c| cat_reach.get(c).map(|(r, t)| format!("{c} {r}/{t}"))).collect();
        println!("{label} [{}]: reach {reach}/{n} ({}) prec {:.3} meantok {:.0} foreign {foreign}/{packed_tot} leaked {leaked}/{unrel}",
                 v.name, cats.join(" "),
                 if prec_n > 0 { prec_sum / prec_n as f64 } else { 0.0 },
                 if n > 0 { tok_sum as f64 / n as f64 } else { 0.0 });
    }
}

/// Base-variant gold candidate-rank diagnosis for fresh queries:
/// where the best gold fact sits before packing begins.
fn gold_rank_diag(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig,
                  label: &str, queries: &[(String, String, String)]) {
    let adopted = RegimeParams::adopted();
    let (mut in_seeds, mut bridge_only, mut absent, mut in_pack) = (0, 0, 0, 0);
    let mut ranks: Vec<usize> = Vec::new();
    // Bridge-only unpacked diagnosis buckets by gold score ratio
    // to top candidate, against the effective pack floor.
    let (mut b_below035, mut b_035_055, mut b_above_floor_unpacked, mut b_packed) = (0, 0, 0, 0);
    let mut ratios: Vec<f64> = Vec::new();
    for (_cat, q, gold) in queries {
        let (scored, seed_count) =
            candidates_for_query_params(store, index, tok, q, &[], 64, &adopted);
        let qt = tok.encode_text(q);
        let packed = pack(store, index, tok, &qt, &scored, cfg);
        let packed_gold = packed.facts.iter().any(|id| {
            store.get(*id).map(|f| is_gold(&tok.decode(&f.block.tokens), gold)).unwrap_or(false)
        });
        if packed_gold { in_pack += 1; }
        let best = scored.iter().position(|(id, _)| {
            store.get(*id).map(|f| is_gold(&tok.decode(&f.block.tokens), gold)).unwrap_or(false)
        });
        // Effective floor: prose floor 0.35 when median top-64
        // candidate length >= 22, else 0.55 (pack.rs).
        let mut lens: Vec<usize> = scored.iter().take(64)
            .filter_map(|(id, _)| store.get(*id).map(|f| f.token_len())).collect();
        lens.sort_unstable();
        let median_len = if lens.is_empty() { 0 } else { lens[lens.len() / 2] };
        let eff_floor = if median_len >= 22 { 0.35 } else { 0.55 };
        match best {
            Some(r) if r < seed_count => { in_seeds += 1; ranks.push(r + 1); }
            Some(r) => {
                bridge_only += 1; ranks.push(r + 1);
                let top = scored.first().map(|(_, s)| *s).unwrap_or(1.0);
                let ratio = scored[r].1 / top;
                ratios.push(ratio);
                if packed_gold { b_packed += 1; }
                else if ratio < 0.35 { b_below035 += 1; }
                else if ratio < eff_floor { b_035_055 += 1; }
                else { b_above_floor_unpacked += 1; }
                if std::env::var("C42_DETAIL").is_ok() {
                    println!("  bridge-detail {label} gold={gold} rank={} ratio={ratio:.3} eff_floor={eff_floor} median_len={median_len} packed_gold={packed_gold} pack_tok={} pack_n={} cand_n={}",
                             r + 1, packed.total_tokens, packed.facts.len(), scored.len());
                }
            }
            None => absent += 1,
        }
    }
    ranks.sort_unstable();
    let median = if ranks.is_empty() { 0 } else { ranks[ranks.len() / 2] };
    ratios.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let med_ratio = if ratios.is_empty() { 0.0 } else { ratios[ratios.len() / 2] };
    println!("{label} gold-rank/base: n={} in_pack {in_pack} gold_in_seeds {in_seeds} bridge_only {bridge_only} absent {absent} median_best_rank {median} bridge_med_ratio {med_ratio:.3} bridge_packed {b_packed} bridge_below0.35 {b_below035} bridge_0.35_to_floor {b_035_055} bridge_above_floor_unpacked {b_above_floor_unpacked}",
             queries.len());
}

fn run_prod(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig,
            label: &str, kind_of: &HashMap<String, String>) {
    let vars = variants();
    let pre: Vec<_> = PROD.iter().map(|(q, gold, subj)| {
        let qt = tok.encode_text(q);
        let per_var: Vec<Scored> = vars.iter()
            .map(|v| candidates(tok, store, index, q, v, kind_of)).collect();
        (*gold, *subj, qt, per_var)
    }).collect();
    for (vi, v) in vars.iter().enumerate() {
        let (mut reach, mut prec_sum, mut foreign, mut packed_tot) = (0, 0.0f64, 0, 0);
        for (gold, subject, qt, per_var) in &pre {
            let packed = pack(store, index, tok, qt, &per_var[vi], cfg);
            let (mut g, mut rel) = (0, 0);
            for id in &packed.facts {
                if let Some(f) = store.get(*id) {
                    let text = tok.decode(&f.block.tokens);
                    if gold.iter().all(|s| text.contains(s)) { g += 1; }
                    if text.contains(subject) { rel += 1; }
                    if f.source.pack != "wikidata-batch-003" { foreign += 1; }
                }
            }
            packed_tot += packed.facts.len();
            if g > 0 { reach += 1; }
            if !packed.facts.is_empty() { prec_sum += rel as f64 / packed.facts.len() as f64; }
        }
        println!("{label} [{}]: reach {reach}/16 prec {:.3} foreign {foreign}/{packed_tot}",
                 v.name, prec_sum / 16.0);
    }
}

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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let base_day = today();
    match args[0].as_str() {
        "coding" => {
            let cfg = PackConfig { budget_tokens: 500, reference_day: Some(base_day), ..PackConfig::default() };
            struct Patch {
                name: String,
                raws: Vec<RawFact>,
                kind_of: HashMap<String, String>,
                inset: Vec<(String, String, String)>,
                old_fresh: Vec<(String, String, String)>,
                new_fresh: Vec<(String, String, String)>,
            }
            let patches: Vec<Patch> = args[2..].iter().map(|spec| {
                let p: Vec<&str> = spec.splitn(5, '=').collect();
                let mut kind_of: HashMap<String, String> = HashMap::new();
                let raws = std::fs::read_to_string(p[1]).unwrap().lines().filter_map(|line| {
                    let f: Vec<&str> = line.splitn(4, '\t').collect();
                    if f.len() < 3 { return None; }
                    kind_of.entry(f[2].to_string()).or_insert_with(|| f[0].to_string());
                    let aliases = if f.len() == 4 {
                        f[3].split(';').filter(|a| !a.is_empty()).filter_map(|a| a.split_once('='))
                            .map(|(s, a)| (s.to_string(), a.to_string())).collect()
                    } else { Vec::new() };
                    Some(RawFact { statement: f[2].into(), source_span: (0, 0), aliases, title: Some(f[1].into()) })
                }).collect();
                Patch {
                    name: p[0].into(), raws, kind_of,
                    inset: load_queries(p[2]),
                    old_fresh: load_queries(p[3]),
                    new_fresh: load_queries(p[4]),
                }
            }).collect();
            // Combined kind map for the full mix (statement-keyed).
            let mut all_kind: HashMap<String, String> = HashMap::new();
            for p in &patches {
                for (k, v) in &p.kind_of { all_kind.entry(k.clone()).or_insert_with(|| v.clone()); }
            }
            let skip_alone = std::env::var("C40_SKIP_ALONE").is_ok();
            let skip_fullmix = std::env::var("C40_SKIP_FULLMIX").is_ok();
            let alone_filter = std::env::var("C42_ALONE_FILTER").unwrap_or_default();
            let skip_new = std::env::var("C42_SKIP_NEW").is_ok();
            let skip_old = std::env::var("C42_SKIP_OLD").is_ok();
            for p in &patches {
                if skip_alone { break; }
                if !alone_filter.is_empty() && !alone_filter.split(',').any(|f| p.name.contains(f)) { continue; }
                let mut store = Store::new(); let mut index = Index::new();
                ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base_day);
                println!("== {} alone facts={}", p.name, store.len());
                if !skip_old {
                    gold_rank_diag(&tok, &store, &index, &cfg,
                                   &format!("{} oldfresh/alone", p.name), &p.old_fresh);
                    run(&tok, &store, &index, &cfg, &format!("{} oldfresh/alone", p.name),
                        &p.old_fresh, &p.name, &p.kind_of);
                }
                if !skip_new {
                    gold_rank_diag(&tok, &store, &index, &cfg,
                                   &format!("{} newfresh/alone", p.name), &p.new_fresh);
                    run(&tok, &store, &index, &cfg, &format!("{} newfresh/alone", p.name),
                        &p.new_fresh, &p.name, &p.kind_of);
                }
                run(&tok, &store, &index, &cfg, &format!("{} inset/alone", p.name),
                    &p.inset, &p.name, &p.kind_of);
            }
            if skip_fullmix { return; }
            let prod_text = std::fs::read_to_string(&args[1]).unwrap();
            let mut store = Store::new(); let mut index = Index::new();
            for line in prod_text.lines().filter(|l| !l.trim().is_empty()) {
                ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line, "wikidata-batch-003", base_day);
            }
            println!("== prod-only facts={}", store.len());
            run_prod(&tok, &store, &index, &cfg, "PROD/prod-only", &all_kind);
            for p in &patches { ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base_day); }
            println!("== full-mix facts={}", store.len());
            let patch_filter = std::env::var("C40_PATCH_FILTER").unwrap_or_default();
            for p in &patches {
                if !patch_filter.is_empty() && !p.name.contains(&patch_filter) { continue; }
                if !skip_old {
                    run(&tok, &store, &index, &cfg, &format!("{} oldfresh/fullmix", p.name),
                        &p.old_fresh, &p.name, &all_kind);
                }
                if !skip_new {
                    run(&tok, &store, &index, &cfg, &format!("{} newfresh/fullmix", p.name),
                        &p.new_fresh, &p.name, &all_kind);
                }
                run(&tok, &store, &index, &cfg, &format!("{} inset/fullmix", p.name),
                    &p.inset, &p.name, &all_kind);
            }
            run_prod(&tok, &store, &index, &cfg, "PROD/fullmix", &all_kind);
        }
        "hotpot" => {
            let mut store = Store::new(); let mut index = Index::new();
            for line in std::fs::read_to_string(&args[1]).unwrap().lines() {
                let Some((title, text)) = line.split_once('\t') else { continue };
                ingest_with_title(&mut store, &mut index, &SentenceAtomizer, &tok, text, title, title, base_day);
            }
            eprintln!("hotpot store facts={}", store.len());
            let vars = hotpot_variants();
            let empty_kind: HashMap<String, String> = HashMap::new();
            let mut out = String::new();
            for line in std::fs::read_to_string(&args[2]).unwrap().lines() {
                let f: Vec<&str> = line.split('\t').collect();
                if f.len() < 4 { continue; }
                let (id, cat, q) = (f[0], f[1], f[3]);
                let qt = tok.encode_text(q);
                for v in &vars {
                    let scored = candidates(&tok, &store, &index, q, v, &empty_kind);
                    for budget in [100usize, 250, 500] {
                        let cfg = PackConfig { budget_tokens: budget, ..PackConfig::default() };
                        let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
                        let texts: Vec<String> = packed.facts.iter()
                            .filter_map(|fid| store.get(*fid))
                            .map(|fact| tok.decode(&fact.block.tokens))
                            .collect();
                        let texts_json: Vec<String> = texts.iter()
                            .map(|t| format!("\"{}\"", json_escape(t))).collect();
                        out.push_str(&format!(
                            "{{\"id\":\"{id}\",\"category\":\"{cat}\",\"condition\":\"babelea{budget}-{}\",\"pack_tokens\":{},\"candidates\":{},\"pack_texts\":[{}]}}\n",
                            v.name, packed.total_tokens, scored.len(), texts_json.join(",")));
                    }
                }
            }
            std::fs::write(&args[3], out).unwrap();
        }
        other => panic!("unknown mode {other}"),
    }
}
