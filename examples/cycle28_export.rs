//! Cycle 28 regime-component pricing export (SPEC §12.28):
//! adopted stack (named-symbol pin, code config, budgets
//! 500/1000) with every regime variant priced from one ingest
//! via `candidates_for_query_params` / `RegimeParams`.
//! Variants: base (adopted bundle), noanchor / noword /
//! nogamma (leave-one-out), typedall (regime off), anchoronly
//! / wordonly / gammaonly (leave-one-in, trigger forced).
//! Subset 2 only. Validated pack-identical against the
//! env-gated processes on the pilot instance and against
//! cycle-27 base/typed/word packs (cycle28.py score).
//!
//! Usage: `cycle28_export <facts.tsv> <query.tsv> <pin.tsv>
//! <prefix> <packs_out.jsonl>`

use babelea::code::{code_pack_config, pin_candidates};
use babelea::fact::FactId;
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::pack::pack;
use babelea::retrieve::{candidates_for_query_params, RegimeParams};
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
            "usage: cycle28_export <facts.tsv> <query.tsv> <pin.tsv> <prefix> <packs.jsonl>"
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
        let adopted = RegimeParams::adopted();
        let variants: Vec<(&str, RegimeParams)> = vec![
            ("base", adopted),
            ("noanchor", RegimeParams { prose_anchor_weight: 3.0, ..adopted }),
            ("noword", RegimeParams { word_hybrid_weight: 0.0, ..adopted }),
            ("nogamma", RegimeParams { bridge_gamma: Some(1.0), ..adopted }),
            ("typedall", RegimeParams { trigger_median_len: 0, ..adopted }),
            ("anchoronly", RegimeParams {
                trigger_median_len: 1,
                word_hybrid_weight: 0.0,
                bridge_gamma: Some(1.0),
                ..adopted
            }),
            ("wordonly", RegimeParams {
                trigger_median_len: 1,
                prose_anchor_weight: 3.0,
                bridge_gamma: Some(1.0),
                ..adopted
            }),
            ("gammaonly", RegimeParams {
                trigger_median_len: 1,
                prose_anchor_weight: 3.0,
                word_hybrid_weight: 0.0,
                ..adopted
            }),
        ];
        for (variant, params) in &variants {
            let (cand, seed_count) =
                candidates_for_query_params(&store, &index, &tok, issue, &[], 64, params);
            let mut seed_lens: Vec<usize> = cand
                .iter()
                .take(seed_count)
                .filter_map(|(i, _)| store.get(*i))
                .map(|f| f.token_len())
                .collect();
            seed_lens.sort_unstable();
            let seed_len_median = seed_lens.get(seed_lens.len() / 2).copied().unwrap_or(0);
            for budget in [500usize, 1000] {
                let cfg = code_pack_config(budget);
                let pin_ids = pins.get(&budget).cloned().unwrap_or_default();
                let pinned = pin_candidates(&cand, &pin_ids);
                let packed = pack(&store, &index, &tok, &qt, &pinned, &cfg);
                let tokens = serialize_with_titles(&store, &packed, tok.delimiter(), &tok);
                let text = tok.decode(&tokens).replace("<|endoftext|>", "\n");
                out.push_str(&format!(
                    "{{\"id\":\"{}\",\"condition\":\"{}{}-code-pin-{}\",\"pack_facts\":{},\"pack_tokens\":{},\"cand\":{},\"seeds\":{},\"bridge1\":{},\"seed_len_median\":{},\"store_len\":{},\"pack_text\":\"{}\"}}\n",
                    json_escape(id),
                    prefix,
                    budget,
                    variant,
                    packed.facts.len(),
                    packed.total_tokens,
                    cand.len(),
                    seed_count,
                    cand.len() - seed_count,
                    seed_len_median,
                    store.len(),
                    json_escape(&text)
                ));
            }
        }
    }
    std::fs::write(&args[4], out).unwrap();
    eprintln!("done elapsed={:.1}s", t0.elapsed().as_secs_f64());
}
