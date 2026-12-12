//! Cycle 27 SWE-bench localization export (SPEC §12.27): seed
//! surfacing and second bridge round, measured pack-level on top
//! of the adopted stack (mentions corpus + named-symbol pin, code
//! config). One ingest per instance, all variants from it.
//!
//! Variants (budgets 500/1000, pin injected in every condition):
//! - `base`: `candidates_for_query` exactly (adopted stack).
//! - `seedlen025` / `seedlen05`: seed *selection* re-ranked over a
//!   256 pool by `score / len^0.25` / `score / sqrt(len)`, top 64
//!   kept with their original scores (selection only; pack and
//!   bridge pricing unchanged), then one bridge round as usual.
//! - `seedmean05`: selection re-ranked by
//!   `score / sqrt(shared distinct query tokens)` — mean-surprisal
//!   pricing, so a fact sharing two rare tokens can out-seed a long
//!   fact sharing many common ones.
//! - `bridge2`: a second bridge round — round-1 bridge facts (all
//!   of them) act as seeds for another entity hop at the same
//!   `BRIDGE_DISCOUNT * specificity` price; only facts not already
//!   candidates are added. Round-1 scores are not raised.
//! - `bridge2t64`: same, but only the top-64 round-1 bridge facts
//!   seed round 2 (flood control).
//! - `word` (C27_MODE=word, separate process): word-channel seed
//!   fusion forced on via the library env gates exactly as cycle
//!   26 (`BABELEA_PROSE_ANCHOR_LEN=1`, anchor weight 3, bridge
//!   gamma 1, hybrid weight 0.75); budget-gating is priced by
//!   combining base@500 with word@1000 at scoring time. (An
//!   in-process replica was removed: it used the default anchor
//!   weight for the BPE pool, not cycle 26's 3.0.)
//!
//! The manual typed pipeline (folded query tokens, anchors,
//! retrieve, indexed bridge, bridge-max) is checked against
//! `candidates_for_query` per instance and the mismatch count is
//! reported on stderr; variants are built on the manual pipeline,
//! so a mismatch would mean the base/variant comparison is not
//! clean (expected 0 on code corpora: typed regime).
//!
//! Usage: `cycle27_export <facts.tsv> <query.tsv> <pin.tsv>
//! <prefix> <packs_out.jsonl>`

use babelea::code::{code_pack_config, pin_candidates};
use babelea::fact::FactId;
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::pack::pack;
use babelea::retrieve::{
    candidates_for_query, folded_word_tokens, query_anchors, retrieve_with_anchors,
    surface_fold_enabled, BRIDGE_DISCOUNT,
};
use babelea::serialize::serialize_with_titles;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::{HashMap, HashSet};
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

/// Indexed bridge paths, replicating `retrieve`'s private
/// gamma=1 form: best `seed_score * BRIDGE_DISCOUNT * specificity`
/// per fact one entity hop from the seeds, seeds included.
fn bridge_paths(
    store: &Store,
    index: &Index,
    seeds: &[(FactId, f64)],
) -> HashMap<FactId, f64> {
    // Exact entity-max form of the per-seed scan: for a fact f and
    // entity e of f, the best bridge score via e uses the highest
    // seed score among seeds containing e (excluding f itself), so
    // only the top two seed scores per entity matter. Verified
    // byte-identical packs against the per-seed form on the first
    // three subset-1 instances.
    let n_active = store.active_facts().count();
    if n_active <= 1 {
        return HashMap::new();
    }
    let log_n = (n_active as f64).log2();
    // entity -> (top seed id, top score, second score)
    let mut top2: HashMap<&str, (FactId, f64, f64)> = HashMap::new();
    for (seed_id, seed_score) in seeds {
        let Some(seed) = store.get(*seed_id) else {
            continue;
        };
        let mut seen = HashSet::new();
        for e in &seed.entities {
            if !seen.insert(e.surface.as_str()) {
                continue;
            }
            let entry = top2
                .entry(e.surface.as_str())
                .or_insert((*seed_id, f64::NEG_INFINITY, f64::NEG_INFINITY));
            if *seed_score > entry.1 {
                if entry.0 != *seed_id {
                    entry.2 = entry.1;
                }
                entry.0 = *seed_id;
                entry.1 = *seed_score;
            } else if entry.0 != *seed_id && *seed_score > entry.2 {
                entry.2 = *seed_score;
            }
        }
    }
    let mut best: HashMap<FactId, f64> = HashMap::new();
    for (surface, (top_id, top_score, second_score)) in &top2 {
        let Some(list) = index.entity_postings.get(*surface) else {
            continue;
        };
        let ids: Vec<FactId> = list
            .iter()
            .copied()
            .filter(|id| {
                store
                    .get(*id)
                    .map(|f| f.superseded_by.is_none())
                    .unwrap_or(false)
            })
            .collect();
        let deg = ids.len();
        if deg == 0 {
            continue;
        }
        let specificity =
            ((n_active as f64 / deg as f64).log2() / log_n).clamp(0.0, 1.0);
        for id in ids {
            let seed_score = if id == *top_id {
                *second_score
            } else {
                *top_score
            };
            let bridge_score = seed_score * BRIDGE_DISCOUNT * specificity;
            if bridge_score <= 0.0 {
                continue;
            }
            let entry = best.entry(id).or_insert(0.0);
            if bridge_score > *entry {
                *entry = bridge_score;
            }
        }
    }
    best
}

/// Seeds (bridge-max raised) + sorted round-1 bridge list, the
/// `candidates_for_query` typed-regime shape.
fn with_bridge(
    store: &Store,
    index: &Index,
    seeds: &[(FactId, f64)],
) -> (Vec<(FactId, f64)>, Vec<(FactId, f64)>) {
    let paths = bridge_paths(store, index, seeds);
    let seed_ids: HashSet<FactId> = seeds.iter().map(|(id, _)| *id).collect();
    let mut bridge: Vec<(FactId, f64)> = paths
        .iter()
        .filter(|(id, _)| !seed_ids.contains(id))
        .map(|(id, s)| (*id, *s))
        .collect();
    bridge.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then(a.0.cmp(&b.0))
    });
    let raised: Vec<(FactId, f64)> = seeds
        .iter()
        .map(|(id, s)| (*id, paths.get(id).map_or(*s, |p| p.max(*s))))
        .collect();
    let mut cand = raised;
    cand.extend(bridge.iter().copied());
    (cand, bridge)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 5 {
        eprintln!(
            "usage: cycle27_export <facts.tsv> <query.tsv> <pin.tsv> <prefix> <packs.jsonl>"
        );
        std::process::exit(2);
    }
    let word_mode = std::env::var("C27_MODE").is_ok_and(|v| v == "word");
    let tok = O200kTokenizer::new();
    let t0 = Instant::now();

    let facts_text = std::fs::read_to_string(&args[0]).unwrap();
    let mut raws: Vec<RawFact> = Vec::new();
    for line in facts_text.lines() {
        let f: Vec<&str> = line.splitn(4, '\t').collect();
        if f.len() < 3 {
            continue;
        }
        let aliases = if f.len() == 4 {
            f[3].split(';')
                .filter(|a| !a.is_empty())
                .filter_map(|a| a.split_once('='))
                .map(|(s, a)| (s.to_string(), a.to_string()))
                .collect()
        } else {
            Vec::new()
        };
        raws.push(RawFact {
            statement: f[2].to_string(),
            source_span: (0, 0),
            aliases,
            title: Some(f[1].to_string()),
        });
    }
    let mut store = Store::new();
    let mut index = Index::new();
    let ids = ingest_raw_facts(&mut store, &mut index, &tok, &raws, "code", 20_000);
    assert_eq!(ids.len(), raws.len(), "ingest skipped a fact");
    let mut id_by_statement: HashMap<&str, FactId> = HashMap::new();
    for (raw, id) in raws.iter().zip(ids.iter()) {
        id_by_statement.entry(raw.statement.as_str()).or_insert(*id);
    }
    eprintln!(
        "facts={} store={} active={} ingest={:.2}s",
        raws.len(),
        store.len(),
        store.active_facts().count(),
        t0.elapsed().as_secs_f64()
    );

    let mut pins: HashMap<usize, Vec<FactId>> = HashMap::new();
    for line in std::fs::read_to_string(&args[2]).unwrap().lines() {
        if let Some((budget, statement)) = line.split_once('\t') {
            let budget: usize = budget.parse().unwrap();
            let id = id_by_statement
                .get(statement)
                .unwrap_or_else(|| panic!("pin statement not in corpus: {statement}"));
            pins.entry(budget).or_default().push(*id);
        }
    }

    let prefix = &args[3];
    let query_text = std::fs::read_to_string(&args[1]).unwrap();
    let mut out = String::new();
    for line in query_text.lines() {
        let (id, issue) = line.split_once('\t').unwrap();
        let qt = tok.encode_text(issue);
        // (condition suffix, candidates, diag json fields)
        let mut variants: Vec<(String, Vec<(FactId, f64)>, String)> = Vec::new();
        if word_mode {
            let (scored, seed_count) =
                candidates_for_query(&store, &index, &tok, issue, &[], 64);
            variants.push((
                "word".to_string(),
                scored.clone(),
                format!(
                    "\"cand\":{},\"seeds\":{},\"bridge1\":{}",
                    scored.len(),
                    seed_count,
                    scored.len() - seed_count
                ),
            ));
        } else {
            let (base_cand, seed_count) =
                candidates_for_query(&store, &index, &tok, issue, &[], 64);
            // Manual typed pipeline for variant construction.
            let mut query_tokens = tok.encode_text(issue);
            if surface_fold_enabled() {
                for t in folded_word_tokens(&tok, issue) {
                    if !query_tokens.contains(&t) {
                        query_tokens.push(t);
                    }
                }
            }
            let anchors = query_anchors(&tok, issue);
            let pool = retrieve_with_anchors(&index, &store, &query_tokens, &anchors, 256);
            let base_seeds: Vec<(FactId, f64)> = pool.iter().take(64).copied().collect();
            let (manual_cand, bridge1) = with_bridge(&store, &index, &base_seeds);
            let mismatch = manual_cand.len() != base_cand.len()
                || manual_cand
                    .iter()
                    .zip(base_cand.iter())
                    .any(|(a, b)| a.0 != b.0 || (a.1 - b.1).abs() > 1e-9);
            let mut seed_lens: Vec<usize> = base_seeds
                .iter()
                .filter_map(|(i, _)| store.get(*i))
                .map(|f| f.token_len())
                .collect();
            seed_lens.sort_unstable();
            eprintln!(
                "replication_mismatch={} base_cand={} manual_cand={} seeds={} bridge1={} seed_len_median={}",
                mismatch,
                base_cand.len(),
                manual_cand.len(),
                seed_count,
                bridge1.len(),
                seed_lens.get(seed_lens.len() / 2).copied().unwrap_or(0)
            );
            let base_seed_ids: HashSet<FactId> =
                base_seeds.iter().map(|(i, _)| *i).collect();
            variants.push((
                "base".to_string(),
                base_cand.clone(),
                format!(
                    "\"cand\":{},\"seeds\":{},\"bridge1\":{}",
                    base_cand.len(),
                    base_seeds.len(),
                    bridge1.len()
                ),
            ));
            variants.push((
                "typed".to_string(),
                manual_cand.clone(),
                format!(
                    "\"cand\":{},\"seeds\":{},\"bridge1\":{}",
                    manual_cand.len(),
                    base_seeds.len(),
                    bridge1.len()
                ),
            ));
            // Seed-selection re-ranks over the 256 pool.
            let query_set: HashSet<_> = query_tokens.iter().copied().collect();
            let rerank = |name: &str| -> Vec<(FactId, f64)> {
                let mut scored: Vec<(FactId, f64, f64)> = pool
                    .iter()
                    .map(|(fid, s)| {
                        let fact = store.get(*fid);
                        let len = fact.map(|f| f.token_len()).unwrap_or(1) as f64;
                        let key = match name {
                            "seedlen025" => s / len.powf(0.25),
                            "seedlen05" => s / len.sqrt(),
                            "seedmean05" => {
                                let shared = fact
                                    .map(|f| {
                                        let mut seen = HashSet::new();
                                        f.surface_tokens
                                            .iter()
                                            .filter(|t| {
                                                query_set.contains(t) && seen.insert(**t)
                                            })
                                            .count()
                                    })
                                    .unwrap_or(1)
                                    .max(1) as f64;
                                s / shared.sqrt()
                            }
                            _ => *s,
                        };
                        (*fid, *s, key)
                    })
                    .collect();
                scored.sort_by(|a, b| {
                    b.2.partial_cmp(&a.2)
                        .unwrap_or(std::cmp::Ordering::Equal)
                        .then(a.0.cmp(&b.0))
                });
                scored.truncate(64);
                scored.into_iter().map(|(fid, s, _)| (fid, s)).collect()
            };
            for name in ["seedlen025", "seedlen05", "seedmean05"] {
                let seeds = rerank(name);
                let changed = seeds
                    .iter()
                    .filter(|(i, _)| !base_seed_ids.contains(i))
                    .count();
                let (cand, b1) = with_bridge(&store, &index, &seeds);
                variants.push((
                    name.to_string(),
                    cand.clone(),
                    format!(
                        "\"cand\":{},\"seeds\":{},\"bridge1\":{},\"seeds_changed\":{}",
                        cand.len(),
                        seeds.len(),
                        b1.len(),
                        changed
                    ),
                ));
            }
            // Second bridge round from round-1 bridge facts.
            for (name, take) in [("bridge2", usize::MAX), ("bridge2t64", 64usize)] {
                let seeds2: Vec<(FactId, f64)> =
                    bridge1.iter().take(take).copied().collect();
                let paths2 = bridge_paths(&store, &index, &seeds2);
                let existing: HashSet<FactId> =
                    manual_cand.iter().map(|(i, _)| *i).collect();
                let mut new2: Vec<(FactId, f64)> = paths2
                    .iter()
                    .filter(|(i, _)| !existing.contains(i))
                    .map(|(i, s)| (*i, *s))
                    .collect();
                new2.sort_by(|a, b| {
                    b.1.partial_cmp(&a.1)
                        .unwrap_or(std::cmp::Ordering::Equal)
                        .then(a.0.cmp(&b.0))
                });
                let new2_ids: HashSet<FactId> = new2.iter().map(|(i, _)| *i).collect();
                let mut cand = manual_cand.clone();
                cand.extend(new2.iter().copied());
                // Pack-level round-2 occupancy is measured at pack
                // time below via a marker in the diag template.
                variants.push((
                    name.to_string(),
                    cand.clone(),
                    format!(
                        "\"cand\":{},\"seeds\":{},\"bridge1\":{},\"bridge2_new\":{},\"bridge2_ids\":{:?}",
                        cand.len(),
                        base_seeds.len(),
                        bridge1.len(),
                        new2.len(),
                        new2_ids.iter().copied().collect::<Vec<_>>()
                    ),
                ));
            }
            // Second bridge round on the adopted base candidate
            // list (round-1 = base bridge tail).
            for (name, take) in [("bridge2base", usize::MAX), ("bridge2baset64", 64usize)] {
                let round1: Vec<(FactId, f64)> =
                    base_cand.iter().skip(seed_count).copied().collect();
                let seeds2: Vec<(FactId, f64)> =
                    round1.iter().take(take).copied().collect();
                let paths2 = bridge_paths(&store, &index, &seeds2);
                let existing: HashSet<FactId> =
                    base_cand.iter().map(|(i, _)| *i).collect();
                let mut new2: Vec<(FactId, f64)> = paths2
                    .iter()
                    .filter(|(i, _)| !existing.contains(i))
                    .map(|(i, s)| (*i, *s))
                    .collect();
                new2.sort_by(|a, b| {
                    b.1.partial_cmp(&a.1)
                        .unwrap_or(std::cmp::Ordering::Equal)
                        .then(a.0.cmp(&b.0))
                });
                let new2_ids: HashSet<FactId> = new2.iter().map(|(i, _)| *i).collect();
                let mut cand = base_cand.clone();
                cand.extend(new2.iter().copied());
                variants.push((
                    name.to_string(),
                    cand.clone(),
                    format!(
                        "\"cand\":{},\"seeds\":{},\"bridge1\":{},\"bridge2_new\":{},\"bridge2_ids\":{:?}",
                        cand.len(),
                        seed_count,
                        round1.len(),
                        new2.len(),
                        new2_ids.iter().copied().collect::<Vec<_>>()
                    ),
                ));
            }
        }
        eprintln!("variants_built elapsed={:.1}s", t0.elapsed().as_secs_f64());
        for budget in [500usize, 1000] {
            let cfg = code_pack_config(budget);
            let pin_ids = pins.get(&budget).cloned().unwrap_or_default();
            for (name, cand, diag) in &variants {
                let pinned = pin_candidates(cand, &pin_ids);
                let packed = pack(&store, &index, &tok, &qt, &pinned, &cfg);
                let tokens =
                    serialize_with_titles(&store, &packed, tok.delimiter(), &tok);
                let text = tok.decode(&tokens).replace("<|endoftext|>", "\n");
                // Round-2 occupancy: count packed facts whose id is
                // in the bridge2 new set (carried in diag, stripped
                // from output; ids are not stable across runs).
                let (diag_out, round2_in_pack) = if diag.contains("\"bridge2_ids\"") {
                    let ids_part = diag
                        .split("\"bridge2_ids\":")
                        .nth(1)
                        .unwrap()
                        .trim_end_matches('}');
                    let id_set: HashSet<u64> = ids_part
                        .trim_matches(|c| c == '[' || c == ']')
                        .split(',')
                        .filter_map(|s| s.trim().parse::<u64>().ok())
                        .collect();
                    let n = packed
                        .facts
                        .iter()
                        .filter(|f| id_set.contains(f))
                        .count();
                    let stripped = diag
                        .split(",\"bridge2_ids\"")
                        .next()
                        .unwrap()
                        .to_string();
                    (stripped, n)
                } else {
                    (diag.clone(), 0)
                };
                out.push_str(&format!(
                    "{{\"id\":\"{}\",\"condition\":\"{}{}-code-pin-{}\",\"pack_facts\":{},\"pack_tokens\":{},\"round2_in_pack\":{}, {},\"pack_text\":\"{}\"}}\n",
                    json_escape(id),
                    prefix,
                    budget,
                    name,
                    packed.facts.len(),
                    packed.total_tokens,
                    round2_in_pack,
                    diag_out,
                    json_escape(&text)
                ));
            }
        }
    }
    std::fs::write(&args[4], out).unwrap();
    eprintln!("done elapsed={:.1}s", t0.elapsed().as_secs_f64());
}
