//! Cycle 23 SWE-bench localization export (SPEC §12.23): ingest AST
//! relation facts for one repository snapshot (`tools/py_atomize.py`
//! facts.tsv) and export Babelea packs for one issue query.
//! Conditions: default pack config, `code::code_pack_config`
//! (adopted §12.21), saturation-off floors-on; budgets
//! 250/500/1000/2000. The corpus is the repository at base_commit
//! with tests excluded; no gold/test patch material is read here —
//! the query file carries only instance_id and issue text.
//!
//! Usage: `cargo run --release --example swe_bench_export --
//! <facts.tsv> <query.tsv> <packs_out.jsonl>`
//! query.tsv: instance_id \t issue text (tabs/newlines sanitized
//! to spaces by the caller).

use babelea::code::code_pack_config;
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::serialize::serialize_with_titles;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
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

fn seed_k() -> usize {
    // Cycle 24 diagnostic: SEED_K overrides the seed candidate
    // width (default 64, the frozen cycle-23 setting).
    std::env::var("SEED_K")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(64)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 3 {
        eprintln!("usage: swe_bench_export <facts.tsv> <query.tsv> <packs.jsonl>");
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
    ingest_raw_facts(&mut store, &mut index, &tok, &raws, "code", 20_000);
    let ingest_s = t0.elapsed().as_secs_f64();
    let active = store.active_facts().count();
    eprintln!(
        "facts={} store={} active={active} superseded={} ingest={ingest_s:.2}s",
        raws.len(),
        store.len(),
        store.len() - active
    );

    let query_text = std::fs::read_to_string(&args[1]).unwrap();
    let mut out = String::new();
    for line in query_text.lines() {
        let (id, issue) = line.split_once('\t').unwrap();
        let qt = tok.encode_text(issue);
        let tp = Instant::now();
        let (scored, _) = candidates_for_query(&store, &index, &tok, issue, &[], seed_k());
        for budget in [250usize, 500, 1000, 2000] {
            let conditions: Vec<(String, PackConfig)> = vec![
                (
                    format!("babelea{budget}"),
                    PackConfig {
                        budget_tokens: budget,
                        ..PackConfig::default()
                    },
                ),
                (format!("babelea{budget}-code"), code_pack_config(budget)),
                (
                    format!("babelea{budget}-nosat"),
                    PackConfig {
                        budget_tokens: budget,
                        saturation: 1.0,
                        entity_saturation: 1.0,
                        ..PackConfig::default()
                    },
                ),
            ];
            for (cond, cfg) in conditions {
                let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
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
        eprintln!("{id}: pack_all={:.2}s", tp.elapsed().as_secs_f64());
    }
    std::fs::write(&args[2], out).unwrap();
    eprintln!("done elapsed={:.1}s", t0.elapsed().as_secs_f64());
}
