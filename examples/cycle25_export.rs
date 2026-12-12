//! Cycle 25 SWE-bench localization export (SPEC §12.25): like
//! `swe_bench_export`, but code config only, plus named-symbol
//! pin conditions. Pin facts (selected by
//! `bench/swe_bench/cycle25.py`: defined-in/signature/purpose
//! facts of symbols whose bare name, >= 5 chars and corpus-unique,
//! appears as an identifier in the issue; purpose first, token
//! cap budget/4) are injected into the candidate list with
//! dominating scores, so the greedy pack takes them first and
//! fills the remaining budget by score — the pin as a pack
//! surface, not the §12.24 prepend-and-truncate simulation.
//! Run once per corpus variant (base facts / facts+mentions);
//! condition names carry the caller's prefix.
//!
//! Usage: `cargo run --release --example cycle25_export --
//! <facts.tsv> <query.tsv> <pin.tsv> <prefix> <packs_out.jsonl>`
//! pin.tsv: budget \t statement (one pinned fact per line).

use babelea::code::{code_pack_config, pin_candidates};
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::pack::pack;
use babelea::retrieve::candidates_for_query;
use babelea::serialize::serialize_with_titles;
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 5 {
        eprintln!(
            "usage: cycle25_export <facts.tsv> <query.tsv> <pin.tsv> <prefix> <packs.jsonl>"
        );
        std::process::exit(2);
    }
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
    let mut id_by_statement: HashMap<&str, babelea::fact::FactId> = HashMap::new();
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

    // Pin statements per budget, in selection order.
    let mut pins: HashMap<usize, Vec<babelea::fact::FactId>> = HashMap::new();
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
        let (scored, _) = candidates_for_query(&store, &index, &tok, issue, &[], 64);
        for budget in [250usize, 500, 1000, 2000] {
            let cfg = code_pack_config(budget);
            let mut variants: Vec<(String, Vec<(babelea::fact::FactId, f64)>)> =
                vec![(format!("{prefix}{budget}-code"), scored.clone())];
            if budget == 500 || budget == 1000 {
                let pin_ids = pins.get(&budget).cloned().unwrap_or_default();
                variants.push((
                    format!("{prefix}{budget}-code-pin"),
                    pin_candidates(&scored, &pin_ids),
                ));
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
