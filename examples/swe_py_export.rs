//! Cycle 22 Python SWE localization export (SPEC §12.22): ingest
//! AST relation facts produced by `tools/py_atomize.py`
//! (facts.tsv: kind, title file, statement, aliases) and export
//! Babelea packs per localization task / condition / budget as
//! JSONL. The BM25 baselines run in `bench/swe_py/score.py` over
//! the same facts and the raw code units. No SWE-bench material
//! of any kind is read; the corpus is the Python stdlib `email`
//! package (PSF license, structure only).
//!
//! Conditions mirror cycle 21 (`examples/swe_export.rs`):
//! default pack config, `code::code_pack_config`
//! (saturation+floors off, adopted §12.21), saturation-off
//! floors-on, no-bridge variants, no-title, and fact-family
//! ablations (nodoc drops purpose/module-doc, nocalls drops
//! calls/called-by/test-covers). Budgets 250/500/1000.
//!
//! Usage: `cargo run --release --example swe_py_export --
//! <facts.tsv> <tasks.tsv> <packs_out.jsonl>`

use babelea::code::code_pack_config;
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query, query_anchors, retrieve_with_anchors};
use babelea::serialize::{serialize, serialize_with_titles};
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

struct FactRow {
    kind: String,
    raw: RawFact,
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 3 {
        eprintln!("usage: swe_py_export <facts.tsv> <tasks.tsv> <packs.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let t0 = Instant::now();

    let facts_text = std::fs::read_to_string(&args[0]).unwrap();
    let mut rows: Vec<FactRow> = Vec::new();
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
        rows.push(FactRow {
            kind: f[0].to_string(),
            raw: RawFact {
                statement: f[2].to_string(),
                source_span: (0, 0),
                aliases,
                title: Some(f[1].to_string()),
            },
        });
    }
    eprintln!("facts={}", rows.len());

    let tasks_text = std::fs::read_to_string(&args[1]).unwrap();
    let mut tasks: Vec<(String, String)> = Vec::new();
    for line in tasks_text.lines().skip(1) {
        let f: Vec<&str> = line.splitn(5, '\t').collect();
        if f.len() == 5 {
            tasks.push((f[0].to_string(), f[4].to_string()));
        }
    }

    // (variant name, kind filter)
    let variants: Vec<(&str, Box<dyn Fn(&str) -> bool>)> = vec![
        ("babelea", Box::new(|_| true)),
        (
            "babelea-nodoc",
            Box::new(|k| k != "purpose" && k != "module-doc"),
        ),
        (
            "babelea-nocalls",
            Box::new(|k| k != "calls" && k != "called-by" && k != "test-covers"),
        ),
    ];

    let mut out = String::new();
    for (name, keep) in &variants {
        let raws: Vec<RawFact> = rows
            .iter()
            .filter(|r| keep(&r.kind))
            .map(|r| RawFact {
                statement: r.raw.statement.clone(),
                source_span: (0, 0),
                aliases: r.raw.aliases.clone(),
                title: r.raw.title.clone(),
            })
            .collect();
        let mut store = Store::new();
        let mut index = Index::new();
        ingest_raw_facts(&mut store, &mut index, &tok, &raws, "code", 20_000);
        let active = store.active_facts().count();
        let derived = store
            .active_facts()
            .filter(|f| !f.derived_from.is_empty())
            .count();
        eprintln!(
            "{name}: raws={} store={} active={active} superseded={} derived_active={derived} elapsed={:.1}s",
            raws.len(),
            store.len(),
            store.len() - active,
            t0.elapsed().as_secs_f64()
        );
        for (id, issue) in &tasks {
            let qt = tok.encode_text(issue);
            let (scored, _) = candidates_for_query(&store, &index, &tok, issue, &[], 64);
            let anchors = query_anchors(&tok, issue);
            let seeds_only = retrieve_with_anchors(&index, &store, &qt, &anchors, 64);
            for budget in [250usize, 500, 1000] {
                let mut conditions: Vec<(String, &[(babelea::fact::FactId, f64)], PackConfig)> =
                    vec![(
                        format!("{name}{budget}"),
                        &scored,
                        PackConfig {
                            budget_tokens: budget,
                            ..PackConfig::default()
                        },
                    )];
                if *name == "babelea" {
                    conditions.push((
                        format!("babelea{budget}-code"),
                        &scored,
                        code_pack_config(budget),
                    ));
                    conditions.push((
                        format!("babelea{budget}-nosat"),
                        &scored,
                        PackConfig {
                            budget_tokens: budget,
                            saturation: 1.0,
                            entity_saturation: 1.0,
                            ..PackConfig::default()
                        },
                    ));
                    conditions.push((
                        format!("babelea{budget}-nobridge"),
                        &seeds_only,
                        PackConfig {
                            budget_tokens: budget,
                            ..PackConfig::default()
                        },
                    ));
                    conditions.push((
                        format!("babelea{budget}-code-nobridge"),
                        &seeds_only,
                        code_pack_config(budget),
                    ));
                    conditions.push((
                        format!("babelea{budget}-notitle"),
                        &scored,
                        PackConfig {
                            budget_tokens: budget,
                            serialize_fact_titles: false,
                            ..PackConfig::default()
                        },
                    ));
                    // Code config on the ablation stores too, so
                    // nodoc/nocalls are read at the adopted config.
                } else {
                    conditions.push((
                        format!("{name}{budget}-code"),
                        &scored,
                        code_pack_config(budget),
                    ));
                }
                for (cond, cand, cfg) in conditions {
                    let packed = pack(&store, &index, &tok, &qt, cand, &cfg);
                    let tokens = if cfg.serialize_fact_titles {
                        serialize_with_titles(&store, &packed, tok.delimiter(), &tok)
                    } else {
                        serialize(&store, &packed, tok.delimiter())
                    };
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
    }
    std::fs::write(&args[2], out).unwrap();
    eprintln!("done elapsed={:.1}s", t0.elapsed().as_secs_f64());
}
