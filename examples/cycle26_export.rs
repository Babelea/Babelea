//! Cycle 26 SWE-bench localization export (SPEC §12.26): like
//! `cycle25_export` (code config + named-symbol pin), plus
//! candidate-rescoring variants measured on the same corpus:
//! length-normalised candidate scores (`-len05`, `-len1`),
//! module-doc score multipliers (`-mdx3`, `-mdx05`), and a
//! title-path-component match multiplier (`-titlex2`). Rescoring
//! is applied to the candidate list (seeds + bridge) before pin
//! injection; the seed set itself is unchanged, so these measure
//! pack-level reordering only. Corpus variants (extra fact
//! families) are supplied as different facts.tsv inputs by
//! `bench/swe_bench/cycle26.py`.
//!
//! Usage: `cargo run --release --example cycle26_export --
//! <facts.tsv> <query.tsv> <pin.tsv> <prefix> <packs_out.jsonl>`

use babelea::code::{code_pack_config, pin_candidates};
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::pack::pack;
use babelea::retrieve::candidates_for_query;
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 5 {
        eprintln!(
            "usage: cycle26_export <facts.tsv> <query.tsv> <pin.tsv> <prefix> <packs.jsonl>"
        );
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let t0 = Instant::now();

    let facts_text = std::fs::read_to_string(&args[0]).unwrap();
    let mut raws: Vec<RawFact> = Vec::new();
    let mut kinds: Vec<String> = Vec::new();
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
        kinds.push(f[0].to_string());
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
    let mut id_by_statement: HashMap<&str, babelea::fact::FactId> = HashMap::new();
    let mut kind_by_id: HashMap<babelea::fact::FactId, &str> = HashMap::new();
    let mut title_by_id: HashMap<babelea::fact::FactId, &str> = HashMap::new();
    for ((raw, id), kind) in raws.iter().zip(ids.iter()).zip(kinds.iter()) {
        id_by_statement.entry(raw.statement.as_str()).or_insert(*id);
        kind_by_id.insert(*id, kind.as_str());
        if let Some(t) = &raw.title {
            title_by_id.insert(*id, t.as_str());
        }
    }
    eprintln!(
        "facts={} store={} active={} ingest={:.2}s",
        raws.len(),
        store.len(),
        store.active_facts().count(),
        t0.elapsed().as_secs_f64()
    );

    let mut pins: HashMap<usize, Vec<babelea::fact::FactId>> = HashMap::new();
    for line in std::fs::read_to_string(&args[2]).unwrap().lines() {
        if let Some((budget, statement)) = line.split_once('\t') {
            let budget: usize = budget.parse().unwrap();
            // Cleaned corpora may have rewritten a pinned purpose
            // statement; a missing pin statement is skipped, and
            // the bench reports pin counts so the loss is visible.
            if let Some(id) = id_by_statement.get(statement) {
                pins.entry(budget).or_default().push(*id);
            } else {
                eprintln!("pin statement not in corpus (skipped): {statement}");
            }
        }
    }

    let prefix = &args[3];
    let query_text = std::fs::read_to_string(&args[1]).unwrap();
    let mut out = String::new();
    for line in query_text.lines() {
        let (id, issue) = line.split_once('\t').unwrap();
        let qt = tok.encode_text(issue);
        let (scored, _) = candidates_for_query(&store, &index, &tok, issue, &[], 64);
        let query_words: HashSet<String> = issue
            .to_lowercase()
            .split(|c: char| !c.is_ascii_alphanumeric() && c != '_')
            .filter(|w| w.len() >= 3)
            .map(|w| w.to_string())
            .collect();
        // Rescoring variants over the candidate list.
        let rescore = |name: &str| -> Vec<(babelea::fact::FactId, f64)> {
            scored
                .iter()
                .map(|(fid, s)| {
                    let mult = match name {
                        "len05" => {
                            let len = store.get(*fid).map(|f| f.token_len()).unwrap_or(1);
                            1.0 / (len as f64).sqrt()
                        }
                        "len1" => {
                            let len = store.get(*fid).map(|f| f.token_len()).unwrap_or(1);
                            1.0 / len as f64
                        }
                        "mdx3" => {
                            if kind_by_id.get(fid) == Some(&"module-doc") {
                                3.0
                            } else {
                                1.0
                            }
                        }
                        "mdx05" => {
                            if kind_by_id.get(fid) == Some(&"module-doc") {
                                0.5
                            } else {
                                1.0
                            }
                        }
                        "titlex2" => {
                            let hit = title_by_id.get(fid).is_some_and(|t| {
                                t.to_lowercase()
                                    .split(|c: char| !c.is_ascii_alphanumeric() && c != '_')
                                    .any(|w| w.len() >= 3 && query_words.contains(w))
                            });
                            if hit {
                                2.0
                            } else {
                                1.0
                            }
                        }
                        _ => 1.0,
                    };
                    (*fid, s * mult)
                })
                .collect()
        };
        // C26_SLIM=1: budgets 500/1000, pin conditions only.
        // C26_RESCORE=0: skip rescoring variants (variant corpora
        // measure the corpus change; rescoring is measured once
        // on the baseline corpus). Pack generation, not ingest,
        // dominates export time at repo scale.
        let slim = std::env::var("C26_SLIM").is_ok_and(|v| v == "1");
        let rescore_on = !std::env::var("C26_RESCORE").is_ok_and(|v| v == "0");
        let budgets: &[usize] = if slim { &[500, 1000] } else { &[250, 500, 1000, 2000] };
        for &budget in budgets {
            let cfg = code_pack_config(budget);
            let mut variants: Vec<(String, Vec<(babelea::fact::FactId, f64)>)> = Vec::new();
            if !slim {
                variants.push((format!("{prefix}{budget}-code"), scored.clone()));
            }
            if budget == 500 || budget == 1000 {
                let pin_ids = pins.get(&budget).cloned().unwrap_or_default();
                variants.push((
                    format!("{prefix}{budget}-code-pin"),
                    pin_candidates(&scored, &pin_ids),
                ));
                for name in ["len05", "len1", "mdx3", "mdx05", "titlex2"] {
                    if !rescore_on {
                        break;
                    }
                    variants.push((
                        format!("{prefix}{budget}-code-pin-{name}"),
                        pin_candidates(&rescore(name), &pin_ids),
                    ));
                }
            }
            for (cond, cand) in variants {
                let packed = pack(&store, &index, &tok, &qt, &cand, &cfg);
                let tokens =
                    serialize_with_titles(&store, &packed, tok.delimiter(), &tok);
                let text = tok.decode(&tokens).replace("<|endoftext|>", "\n");
                out.push_str(&format!(
                    "{{\"id\":\"{}\",\"condition\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"pack_text\":\"{}\"}}\n",
                    json_escape(id),
                    cond,
                    packed.facts.len(),
                    packed.total_tokens,
                    json_escape(&text)
                ));
            }
        }
    }
    std::fs::write(&args[4], out).unwrap();
    eprintln!("done elapsed={:.1}s", t0.elapsed().as_secs_f64());
}
