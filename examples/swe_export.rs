//! Cycle 21 SWE localization export (SPEC §12.21): atomize this
//! repository's Rust source into AST relation facts
//! (`babelea::code`), ingest them, and export Babelea packs per
//! localization task / condition / budget as JSONL, plus the raw
//! code units the BM25 baseline ranks (`bench/swe/score.py`).
//!
//! Corpus: `src/*.rs` + `tests/*.rs`, excluding `src/code.rs`
//! itself (written this cycle; its doc comments describe the
//! bench, so including it would leak query vocabulary) and
//! excluding `examples/` (bench harnesses, not library code).
//! No SWE-bench material of any kind is read.
//!
//! Conditions (each a separate store where the fact set differs):
//! - `babelea`: full AST facts, default pack config.
//! - `babelea-nobridge`: anchor seeds only, same pack.
//! - `babelea-notitle`: file-path title prefix not serialized.
//! - `babelea-nodoc`: no purpose/module-doc facts.
//! - `babelea-nocalls`: no calls/called-by/test-covers facts.
//! - `babelea-depends`: call edges rendered `depends on`, so
//!   write-time derivation materializes transitive closure.
//! Budgets 250/500/1000 for every condition.
//!
//! Usage: `cargo run --release --example swe_export --
//! <repo_root> <tasks.tsv> <packs_out.jsonl> <units_out.jsonl>`
//! tasks.tsv: `id \t category \t gold_file \t gold_symbol \t issue`.

use babelea::code::{atomize_rust, CodeFactOptions};
use babelea::index::Index;
use babelea::ingest::ingest_raw_facts;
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 4 {
        eprintln!("usage: swe_export <repo_root> <tasks.tsv> <packs.jsonl> <units.jsonl>");
        std::process::exit(2);
    }
    let root = &args[0];
    let tok = O200kTokenizer::new();
    let t0 = Instant::now();

    let mut files: Vec<(String, String)> = Vec::new();
    for dir in ["src", "tests"] {
        let mut names: Vec<String> = std::fs::read_dir(format!("{root}/{dir}"))
            .unwrap()
            .filter_map(|e| e.ok())
            .map(|e| e.file_name().to_string_lossy().into_owned())
            .filter(|n| n.ends_with(".rs"))
            .collect();
        names.sort();
        for name in names {
            let rel = format!("{dir}/{name}");
            if rel == "src/code.rs" {
                continue;
            }
            let text = std::fs::read_to_string(format!("{root}/{rel}")).unwrap();
            files.push((rel, text));
        }
    }
    let total_lines: usize = files.iter().map(|(_, t)| t.lines().count()).sum();
    eprintln!("corpus files={} lines={total_lines}", files.len());

    let tasks_text = std::fs::read_to_string(&args[1]).unwrap();
    let mut tasks: Vec<(String, String)> = Vec::new(); // id, issue
    for line in tasks_text.lines().skip(1) {
        let f: Vec<&str> = line.splitn(5, '\t').collect();
        if f.len() == 5 {
            tasks.push((f[0].to_string(), f[4].to_string()));
        }
    }

    // Units from the full atomization (item source spans).
    let full = atomize_rust(&files, CodeFactOptions::default());
    eprintln!(
        "symbols={} units={} facts={} call_sites={} call_edges={} counts={:?}",
        full.symbols.len(),
        full.units.len(),
        full.raws.len(),
        full.call_sites,
        full.call_edges,
        full.counts
    );
    let mut units_out = String::new();
    for u in &full.units {
        units_out.push_str(&format!(
            "{{\"file\":\"{}\",\"symbol\":\"{}\",\"text\":\"{}\"}}\n",
            json_escape(&u.file),
            json_escape(&u.symbol),
            json_escape(&u.text)
        ));
    }
    std::fs::write(&args[3], units_out).unwrap();
    // Fact statements (title-prefixed) for the BM25-over-facts
    // baseline, which isolates fact representation from packing.
    if let Some(path) = args.get(4) {
        let mut facts_out = String::new();
        for r in &full.raws {
            let text = match &r.title {
                Some(t) => format!("{t}: {}", r.statement),
                None => r.statement.clone(),
            };
            facts_out.push_str(&format!("{{\"text\":\"{}\"}}\n", json_escape(&text)));
        }
        std::fs::write(path, facts_out).unwrap();
    }

    let variants: Vec<(&str, CodeFactOptions)> = vec![
        ("babelea", CodeFactOptions::default()),
        (
            "babelea-nodoc",
            CodeFactOptions {
                doc: false,
                ..CodeFactOptions::default()
            },
        ),
        (
            "babelea-nocalls",
            CodeFactOptions {
                calls: false,
                ..CodeFactOptions::default()
            },
        ),
        (
            "babelea-depends",
            CodeFactOptions {
                calls_as_depends: true,
                ..CodeFactOptions::default()
            },
        ),
    ];

    let mut out = String::new();
    for (name, opts) in &variants {
        let facts = atomize_rust(&files, *opts);
        let mut store = Store::new();
        let mut index = Index::new();
        ingest_raw_facts(&mut store, &mut index, &tok, &facts.raws, "code", 20_000);
        let active = store.active_facts().count();
        let derived = store
            .active_facts()
            .filter(|f| !f.derived_from.is_empty())
            .count();
        eprintln!(
            "{name}: raws={} store={} active={active} superseded={} derived_active={derived} elapsed={:.1}s",
            facts.raws.len(),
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
                        format!("babelea{budget}-nobridge"),
                        &seeds_only,
                        PackConfig {
                            budget_tokens: budget,
                            ..PackConfig::default()
                        },
                    ));
                    // Diagnostic pack-config variants (cycle 21):
                    // is the loss to BM25-over-facts the floors,
                    // saturation, or seed count?
                    for (suffix, cfg) in [
                        (
                            "floor35",
                            PackConfig {
                                budget_tokens: budget,
                                min_relative_score: 0.35,
                                min_marginal_gain_ratio: 0.35,
                                ..PackConfig::default()
                            },
                        ),
                        (
                            "floor20",
                            PackConfig {
                                budget_tokens: budget,
                                min_relative_score: 0.20,
                                min_marginal_gain_ratio: 0.20,
                                ..PackConfig::default()
                            },
                        ),
                        (
                            "nofloor",
                            PackConfig {
                                budget_tokens: budget,
                                min_relative_score: 0.0,
                                min_marginal_gain_ratio: 0.0,
                                ..PackConfig::default()
                            },
                        ),
                        (
                            "nosat",
                            PackConfig {
                                budget_tokens: budget,
                                saturation: 1.0,
                                entity_saturation: 1.0,
                                ..PackConfig::default()
                            },
                        ),
                        (
                            "nofloor-nosat",
                            PackConfig {
                                budget_tokens: budget,
                                min_relative_score: 0.0,
                                min_marginal_gain_ratio: 0.0,
                                saturation: 1.0,
                                entity_saturation: 1.0,
                                ..PackConfig::default()
                            },
                        ),
                    ] {
                        conditions.push((format!("babelea{budget}-{suffix}"), &scored, cfg));
                    }
                    conditions.push((
                        format!("babelea{budget}-notitle"),
                        &scored,
                        PackConfig {
                            budget_tokens: budget,
                            serialize_fact_titles: false,
                            ..PackConfig::default()
                        },
                    ));
                    // Bridge x saturation interaction: bridge
                    // looked harmful under default saturation;
                    // does it help once saturation is off?
                    for (suffix, cfg) in [
                        (
                            "nosat-nobridge",
                            PackConfig {
                                budget_tokens: budget,
                                saturation: 1.0,
                                entity_saturation: 1.0,
                                ..PackConfig::default()
                            },
                        ),
                        (
                            "nofloor-nosat-nobridge",
                            PackConfig {
                                budget_tokens: budget,
                                min_relative_score: 0.0,
                                min_marginal_gain_ratio: 0.0,
                                saturation: 1.0,
                                entity_saturation: 1.0,
                                ..PackConfig::default()
                            },
                        ),
                    ] {
                        conditions.push((format!("babelea{budget}-{suffix}"), &seeds_only, cfg));
                    }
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
