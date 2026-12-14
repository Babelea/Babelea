//! Babelea CLI.
//!
//! Subcommands:
//! - `babelea run <file> <query> [--budget N] [--show-pack]`
//! - `babelea export <input.bfacts|input.txt> <out.bpack> [--pack NAME]`
//! - `babelea inspect <file.bpack>`
//! - `babelea query-pack <file.bpack> <query> [--top-k N] [--budget N] [--facet NAME] [--tombstone FILE] [--show-pack]`
//! - `babelea serve <file.bpack> [--tombstone FILE] [--wal FILE] [--auto-compact N]`
//! - `babelea pipe <file.bpack> [--budget N] [--top-k N] [--bsrc FILE] [--gate]`
//! - `babelea sync <dir> <file.bpack> [--manifest FILE]`

use babelea::atomize::SentenceAtomizer;
use babelea::bpack::{write_bpack, Bpack, BsrcStore, BuildOptions, Tombstone};
use babelea::code::{atomize_source_auto, call_edges_to_raw_facts, extract_call_edges, SyncManifest};
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, RawFact};
use babelea::overlay::OverlayEngine;
use babelea::pack::{assess_hit_confidence, gate_pack_text, pack, PackConfig};
use babelea::serve::{parse_json, serve_stdio};
use babelea::retrieve::candidates_for_query;
use babelea::serialize::serialize;
use babelea::store::Store;
use babelea::tokenizer::{NaiveTokenizer, O200kTokenizer, Tokenizer};
use std::collections::BTreeMap;
use std::path::Path;
use std::time::{Instant, SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

fn unescape_tsv(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    let mut chars = s.chars();
    while let Some(c) = chars.next() {
        if c == '\\' {
            match chars.next() {
                Some('t') => out.push('\t'),
                Some('n') => out.push('\n'),
                Some('r') => out.push('\r'),
                Some('\\') => out.push('\\'),
                Some(other) => {
                    out.push('\\');
                    out.push(other);
                }
                None => out.push('\\'),
            }
        } else {
            out.push(c);
        }
    }
    out
}

fn run<T: Tokenizer>(tok: &T, path: &str, query: &str, budget: usize, show_pack: bool, note: &str) {
    let text = std::fs::read_to_string(path).unwrap_or_else(|e| {
        eprintln!("cannot read {path}: {e}");
        std::process::exit(1);
    });
    let mut store = Store::new();
    let mut index = Index::new();
    let ids = ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        tok,
        &text,
        path,
        today(),
    );

    let query_tokens = tok.encode_text(query);
    let (scored, _seeds) = candidates_for_query(&store, &index, tok, query, &[], 64);
    let cfg = PackConfig {
        budget_tokens: budget,
        ..PackConfig::default()
    };
    let packed = pack(&store, &index, tok, &query_tokens, &scored, &cfg);
    let tokens = serialize(&store, &packed, tok.delimiter());

    println!("tokenizer: {}{}", tok.id(), note);
    println!("facts: {}", ids.len());
    println!("pack facts: {}", packed.facts.len());
    println!("pack tokens: {} (budget {})", tokens.len(), budget);
    if show_pack {
        println!("pack text:");
        println!("{}", tok.decode(&tokens));
    }
}

fn export_pack<T: Tokenizer>(tok: &T, input_path: &str, out_path: &str, default_pack: &str, note: &str) {
    let t0 = Instant::now();
    let text = std::fs::read_to_string(input_path).unwrap_or_else(|e| {
        eprintln!("cannot read {input_path}: {e}");
        std::process::exit(1);
    });
    let mut store = Store::new();
    let mut index = Index::new();
    let rec_day = today();

    if input_path.ends_with(".bfacts") || input_path.ends_with(".tsv") {
        // Grouped by pack name so each pack gets its own facet_mask bit.
        let mut by_pack: BTreeMap<String, Vec<RawFact>> = BTreeMap::new();
        for (line_no, line) in text.lines().enumerate() {
            if line.trim().is_empty() || line.starts_with('#') {
                continue;
            }
            let cols: Vec<&str> = line.split('\t').collect();
            if cols.len() < 5 {
                eprintln!("warning: skipping malformed line {} (<5 columns)", line_no + 1);
                continue;
            }
            let pack_name = if cols[0].is_empty() {
                default_pack.to_string()
            } else {
                unescape_tsv(cols[0])
            };
            let title = if cols[1].is_empty() {
                None
            } else {
                Some(unescape_tsv(cols[1]))
            };
            let span_start = cols[2].parse::<usize>().unwrap_or(0);
            let span_end = cols[3].parse::<usize>().unwrap_or(0);
            let statement = unescape_tsv(cols[4]);
            let mut aliases = Vec::new();
            if cols.len() >= 6 && !cols[5].is_empty() {
                for pair in cols[5].split("||") {
                    if let Some((surf, alias)) = pair.split_once("::") {
                        let s = unescape_tsv(surf);
                        let a = unescape_tsv(alias);
                        if !s.is_empty() && !a.is_empty() {
                            aliases.push((s, a));
                        }
                    }
                }
            }
            by_pack.entry(pack_name).or_default().push(RawFact {
                statement,
                source_span: (span_start, span_end),
                aliases,
                title,
            });
        }
        for (pack_name, raws) in by_pack {
            ingest_raw_facts(&mut store, &mut index, tok, &raws, &pack_name, rec_day);
        }
    } else {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            tok,
            &text,
            default_pack,
            rec_day,
        );
    }

    let written = write_bpack(
        Path::new(out_path),
        &store,
        &index,
        tok,
        &BuildOptions::default(),
    )
    .unwrap_or_else(|e| {
        eprintln!("cannot write {out_path}: {e}");
        std::process::exit(1);
    });

    println!("tokenizer: {}{}", tok.id(), note);
    println!("facts compiled: {}", store.len());
    println!("output: {} ({} bytes)", out_path, written);
    println!("elapsed_ms: {:.2}", t0.elapsed().as_secs_f64() * 1000.0);
}

fn inspect_pack(path: &str) {
    let t0 = Instant::now();
    let pack = Bpack::open(Path::new(path)).unwrap_or_else(|e| {
        eprintln!("cannot open {path}: {e}");
        std::process::exit(1);
    });
    let h = pack.header();
    println!("file: {path}");
    println!("open_us: {}", t0.elapsed().as_micros());
    println!("version: {}", h.version);
    println!("tokenizer_hash: 0x{:016x}", h.tokenizer_hash);
    println!("num_facts: {}", h.num_facts);
    println!("num_entities: {}", h.num_entities);
    println!("doc_count: {}", h.doc_count);
    println!("checksum: 0x{:016x}", h.checksum);
    println!("facets ({}):", pack.facet_names().len());
    for (bit, name) in pack.facet_names() {
        println!("  bit {bit:2} (0x{:016x}): {name}", 1u64 << (*bit & 63));
    }
}

fn query_pack<T: Tokenizer>(
    tok: &T,
    pack_path: &str,
    query: &str,
    top_k: usize,
    budget: usize,
    facet: Option<&str>,
    tomb_path: Option<&str>,
    show_pack: bool,
    note: &str,
) {
    let t_open = Instant::now();
    let pack = Bpack::open(Path::new(pack_path)).unwrap_or_else(|e| {
        eprintln!("cannot open {pack_path}: {e}");
        std::process::exit(1);
    });
    let open_us = t_open.elapsed().as_micros();

    if !pack.verify_tokenizer(tok) {
        eprintln!("warning: tokenizer '{}' does not match pack header hash", tok.id());
    }

    let facet_filter = facet.map(|name| {
        pack.facet_mask_for_pack(name).unwrap_or_else(|| {
            eprintln!("unknown facet '{name}'");
            std::process::exit(2);
        })
    });
    let tomb = tomb_path.map(|tp| {
        Tombstone::load_from_path(Path::new(tp)).unwrap_or_else(|e| {
            eprintln!("cannot load tombstone {tp}: {e}");
            std::process::exit(1);
        })
    });

    let t_q = Instant::now();
    let q_tokens = tok.encode_text(query);
    let (hits, stats) = pack.search_block_max_wand(&q_tokens, facet_filter, tomb.as_ref(), top_k);
    let (selected, packed_tokens) = pack.pack_tokens_within_budget(&hits, tok.delimiter(), budget);
    let query_us = t_q.elapsed().as_micros();

    println!("tokenizer: {}{}", tok.id(), note);
    println!("mmap_open_us: {open_us}");
    println!("query_us: {query_us}");
    println!(
        "wand_stats: docs_scored={} blocks_skipped={} blocks_decoded={}",
        stats.docs_scored, stats.blocks_skipped, stats.blocks_decoded
    );
    println!("hits: {}, packed: {}", hits.len(), selected.len());
    println!("pack_tokens: {} (budget {})", packed_tokens.len(), budget);
    if show_pack {
        println!("pack text:");
        println!("{}", tok.decode(&packed_tokens));
    }
}


fn serve_pack<T: Tokenizer>(
    tok: &T,
    pack_path: &str,
    tomb_path: Option<&str>,
    wal_path: Option<&str>,
    auto_compact: Option<usize>,
) {
    let mut engine = OverlayEngine::open_with_wal(
        Path::new(pack_path),
        tomb_path.map(Path::new),
        wal_path.map(Path::new),
        tok,
    )
    .unwrap_or_else(|e| {
        eprintln!("cannot open {pack_path}: {e}");
        std::process::exit(1);
    });
    if let Some(threshold) = auto_compact {
        engine.set_auto_compact(threshold, Path::new(pack_path).to_path_buf());
    }
    let stdin = std::io::stdin();
    let stdout = std::io::stdout();
    if let Err(e) = serve_stdio(&mut engine, tok, stdin.lock(), stdout.lock()) {
        eprintln!("serve error: {e}");
        std::process::exit(1);
    }
}


fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

/// U7: High-throughput single-process JSONL batch stream (`babelea pipe`).
fn pipe_pack<T: Tokenizer>(
    tok: &T,
    pack_path: &str,
    default_budget: usize,
    default_top_k: usize,
    bsrc_path: Option<&str>,
    gate_insufficient: bool,
) {
    use std::io::{BufRead, Write};
    let pack = Bpack::open(Path::new(pack_path)).unwrap_or_else(|e| {
        eprintln!("cannot open {pack_path}: {e}");
        std::process::exit(1);
    });
    let bsrc = bsrc_path.map(|p| {
        BsrcStore::open(Path::new(p)).unwrap_or_else(|e| {
            eprintln!("cannot open .bsrc {p}: {e}");
            std::process::exit(1);
        })
    });

    let stdin = std::io::stdin();
    let stdout = std::io::stdout();
    let mut out = std::io::BufWriter::new(stdout.lock());

    for (line_idx, line_res) in stdin.lock().lines().enumerate() {
        let Ok(line) = line_res else { break };
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let (id_str, query, budget, top_k, facet_name) = if trimmed.starts_with('{') {
            match parse_json(trimmed) {
                Ok(v) => {
                    let id = v
                        .get("id")
                        .and_then(|x| x.as_str().map(str::to_string).or_else(|| x.as_u64().map(|n| n.to_string())))
                        .unwrap_or_else(|| line_idx.to_string());
                    let q = v.get("query").and_then(|x| x.as_str()).unwrap_or("").to_string();
                    let b = v.get("budget").and_then(|x| x.as_usize()).unwrap_or(default_budget);
                    let k = v.get("top_k").and_then(|x| x.as_usize()).unwrap_or(default_top_k);
                    let f = v.get("facet").and_then(|x| x.as_str()).map(str::to_string);
                    (id, q, b, k, f)
                }
                Err(_) => (line_idx.to_string(), trimmed.to_string(), default_budget, default_top_k, None),
            }
        } else {
            (line_idx.to_string(), trimmed.to_string(), default_budget, default_top_k, None)
        };

        let t0 = Instant::now();
        let facet_mask = facet_name.as_deref().and_then(|f| pack.facet_mask_for_pack(f));
        let q_tokens = tok.encode_text(&query);
        let (hits, _stats) = pack.search_block_max_wand(&q_tokens, facet_mask, None, top_k);

        let packed_tokens = if bsrc.is_some() {
            pack.pack_with_verbatim_promotion(tok, &hits, budget, bsrc.as_ref(), 1)
        } else {
            pack.pack_tokens_within_budget(&hits, tok.delimiter(), budget).1
        };

        let scored_items: Vec<(f64, Vec<u32>)> = hits
            .iter()
            .take(8)
            .map(|h| (h.score, pack.fact_tokens(h.dense_id)))
            .collect();
        let conf = assess_hit_confidence(tok, &query, &scored_items);
        let raw_text = tok.decode(&packed_tokens);
        let final_text = if gate_insufficient {
            gate_pack_text(&conf, &raw_text)
        } else {
            raw_text
        };
        let latency_us = t0.elapsed().as_micros();

        let _ = writeln!(
            out,
            "{{\"id\":{},\"pack\":{},\"tokens\":{},\"hits\":{},\"confidence\":{},\"coverage\":{:.3},\"latency_us\":{}}}",
            json_escape(&id_str),
            json_escape(&final_text),
            packed_tokens.len(),
            hits.len(),
            json_escape(conf.level.as_str()),
            conf.query_coverage,
            latency_us
        );
        let _ = out.flush();
    }
}

/// U8: Incremental directory sync with cross-language AST + Call-Graph extraction (`babelea sync`).
fn sync_dir<T: Tokenizer>(
    tok: &T,
    dir_path: &str,
    pack_path: &str,
    manifest_path: &str,
) {
    let t0 = Instant::now();
    let root = Path::new(dir_path);
    let manifest_p = Path::new(manifest_path);
    let old_manifest = SyncManifest::load(manifest_p).unwrap_or_default();
    let (diff, new_manifest) = old_manifest.diff_directory(root).unwrap_or_else(|e| {
        eprintln!("cannot scan {dir_path}: {e}");
        std::process::exit(1);
    });

    let pack_p = Path::new(pack_path);
    let rec_day = today();

    if !pack_p.exists() {
        let mut store = Store::new();
        let mut index = Index::new();
        let known = std::collections::HashSet::new();
        for rel in new_manifest.files.keys() {
            let full = root.join(rel);
            let Ok(content) = std::fs::read_to_string(&full) else { continue };
            let mut raws = atomize_source_auto(rel, &content);
            let edges = extract_call_edges(rel, &content, &known);
            raws.extend(call_edges_to_raw_facts(&edges));
            if raws.is_empty() {
                ingest(&mut store, &mut index, &SentenceAtomizer, tok, &content, rel, rec_day);
            } else {
                ingest_raw_facts(&mut store, &mut index, tok, &raws, rel, rec_day);
            }
        }
        write_bpack(pack_p, &store, &index, tok, &BuildOptions::default()).unwrap_or_else(|e| {
            eprintln!("cannot write {pack_path}: {e}");
            std::process::exit(1);
        });
    } else if !diff.added.is_empty() || !diff.modified.is_empty() || !diff.deleted.is_empty() {
        let mut eng = OverlayEngine::open(pack_p, None).unwrap_or_else(|e| {
            eprintln!("cannot open {pack_path}: {e}");
            std::process::exit(1);
        });
        let known = std::collections::HashSet::new();
        for rel in &diff.deleted {
            let _ = eng.refresh_file_facts(tok, rel, rel, &[]);
        }
        for rel in diff.added.iter().chain(diff.modified.iter()) {
            let full = root.join(rel);
            let Ok(content) = std::fs::read_to_string(&full) else { continue };
            let mut raws = atomize_source_auto(rel, &content);
            let edges = extract_call_edges(rel, &content, &known);
            raws.extend(call_edges_to_raw_facts(&edges));
            let stmts: Vec<String> = if raws.is_empty() {
                vec![content]
            } else {
                raws.into_iter().map(|r| r.statement).collect()
            };
            let _ = eng.refresh_file_facts(tok, rel, rel, &stmts);
        }
        eng.compact_to_path(tok, pack_p).unwrap_or_else(|e| {
            eprintln!("cannot compact {pack_path}: {e}");
            std::process::exit(1);
        });
    }

    new_manifest.save(manifest_p).unwrap_or_else(|e| {
        eprintln!("cannot save manifest {manifest_path}: {e}");
        std::process::exit(1);
    });
    println!(
        "sync complete: added={} modified={} deleted={} total_files={} elapsed_ms={:.2}",
        diff.added.len(),
        diff.modified.len(),
        diff.deleted.len(),
        new_manifest.files.len(),
        t0.elapsed().as_secs_f64() * 1000.0
    );
}

fn usage() -> ! {
    eprintln!(
        "usage:\n  \
         babelea run <file> <query> [--budget N] [--show-pack]\n  \
         babelea export <input.bfacts|input.txt> <out.bpack> [--pack NAME]\n  \
         babelea inspect <file.bpack>\n  \
         babelea query-pack <file.bpack> <query> [--top-k N] [--budget N] [--facet NAME] [--tombstone FILE] [--show-pack]\n  \
         babelea serve <file.bpack> [--tombstone FILE] [--wal FILE] [--auto-compact N]\n  \
         babelea pipe <file.bpack> [--budget N] [--top-k N] [--bsrc FILE] [--gate]\n  \
         babelea sync <dir> <file.bpack> [--manifest FILE]"
    );
    std::process::exit(2);
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        usage();
    }
    match args[0].as_str() {
        "inspect" => {
            if args.len() != 2 {
                usage();
            }
            inspect_pack(&args[1]);
        }
        "export" => {
            if args.len() < 3 {
                usage();
            }
            let input_path = args[1].clone();
            let out_path = args[2].clone();
            let mut default_pack = input_path.clone();
            let mut i = 3;
            while i < args.len() {
                if args[i] == "--pack" && i + 1 < args.len() {
                    default_pack = args[i + 1].clone();
                    i += 2;
                } else {
                    usage();
                }
            }
            match O200kTokenizer::try_new() {
                Some(tok) => export_pack(&tok, &input_path, &out_path, &default_pack, ""),
                None => {
                    eprintln!("warning: o200k_base failed to load; falling back to NaiveTokenizer");
                    export_pack(
                        &NaiveTokenizer,
                        &input_path,
                        &out_path,
                        &default_pack,
                        " (fallback)",
                    );
                }
            }
        }
        "query-pack" => {
            if args.len() < 3 {
                usage();
            }
            let pack_path = args[1].clone();
            let query = args[2].clone();
            let mut top_k = 32usize;
            let mut budget = 500usize;
            let mut facet: Option<String> = None;
            let mut tomb: Option<String> = None;
            let mut show_pack = false;
            let mut i = 3;
            while i < args.len() {
                match args[i].as_str() {
                    "--top-k" if i + 1 < args.len() => {
                        top_k = args[i + 1].parse().unwrap_or_else(|_| usage());
                        i += 2;
                    }
                    "--budget" if i + 1 < args.len() => {
                        budget = args[i + 1].parse().unwrap_or_else(|_| usage());
                        i += 2;
                    }
                    "--facet" if i + 1 < args.len() => {
                        facet = Some(args[i + 1].clone());
                        i += 2;
                    }
                    "--tombstone" if i + 1 < args.len() => {
                        tomb = Some(args[i + 1].clone());
                        i += 2;
                    }
                    "--show-pack" => {
                        show_pack = true;
                        i += 1;
                    }
                    _ => usage(),
                }
            }
            match O200kTokenizer::try_new() {
                Some(tok) => query_pack(
                    &tok,
                    &pack_path,
                    &query,
                    top_k,
                    budget,
                    facet.as_deref(),
                    tomb.as_deref(),
                    show_pack,
                    "",
                ),
                None => {
                    eprintln!("warning: o200k_base failed to load; falling back to NaiveTokenizer");
                    query_pack(
                        &NaiveTokenizer,
                        &pack_path,
                        &query,
                        top_k,
                        budget,
                        facet.as_deref(),
                        tomb.as_deref(),
                        show_pack,
                        " (fallback)",
                    );
                }
            }
        }
        "serve" => {
            if args.len() < 2 {
                usage();
            }
            let pack_path = args[1].clone();
            let mut tomb: Option<String> = None;
            let mut wal: Option<String> = None;
            let mut auto_compact: Option<usize> = None;
            let mut i = 2;
            while i < args.len() {
                if args[i] == "--tombstone" && i + 1 < args.len() {
                    tomb = Some(args[i + 1].clone());
                    i += 2;
                } else if args[i] == "--wal" && i + 1 < args.len() {
                    wal = Some(args[i + 1].clone());
                    i += 2;
                } else if args[i] == "--auto-compact" && i + 1 < args.len() {
                    auto_compact = Some(args[i + 1].parse().unwrap_or_else(|_| usage()));
                    i += 2;
                } else {
                    usage();
                }
            }
            match O200kTokenizer::try_new() {
                Some(tok) => serve_pack(&tok, &pack_path, tomb.as_deref(), wal.as_deref(), auto_compact),
                None => {
                    eprintln!("warning: o200k_base failed to load; falling back to NaiveTokenizer");
                    serve_pack(&NaiveTokenizer, &pack_path, tomb.as_deref(), wal.as_deref(), auto_compact);
                }
            }
        }
        "pipe" => {
            if args.len() < 2 {
                usage();
            }
            let pack_path = args[1].clone();
            let mut budget = 500usize;
            let mut top_k = 32usize;
            let mut bsrc: Option<String> = None;
            let mut gate = false;
            let mut i = 2;
            while i < args.len() {
                match args[i].as_str() {
                    "--budget" if i + 1 < args.len() => {
                        budget = args[i + 1].parse().unwrap_or_else(|_| usage());
                        i += 2;
                    }
                    "--top-k" if i + 1 < args.len() => {
                        top_k = args[i + 1].parse().unwrap_or_else(|_| usage());
                        i += 2;
                    }
                    "--bsrc" if i + 1 < args.len() => {
                        bsrc = Some(args[i + 1].clone());
                        i += 2;
                    }
                    "--gate" => {
                        gate = true;
                        i += 1;
                    }
                    _ => usage(),
                }
            }
            match O200kTokenizer::try_new() {
                Some(tok) => pipe_pack(&tok, &pack_path, budget, top_k, bsrc.as_deref(), gate),
                None => pipe_pack(&NaiveTokenizer, &pack_path, budget, top_k, bsrc.as_deref(), gate),
            }
        }
        "sync" => {
            if args.len() < 3 {
                usage();
            }
            let dir_path = args[1].clone();
            let pack_path = args[2].clone();
            let mut manifest = format!("{pack_path}.bsync");
            let mut i = 3;
            while i < args.len() {
                if args[i] == "--manifest" && i + 1 < args.len() {
                    manifest = args[i + 1].clone();
                    i += 2;
                } else {
                    usage();
                }
            }
            match O200kTokenizer::try_new() {
                Some(tok) => sync_dir(&tok, &dir_path, &pack_path, &manifest),
                None => sync_dir(&NaiveTokenizer, &dir_path, &pack_path, &manifest),
            }
        }
        "run" => {
            if args.len() < 3 {
                usage();
            }
            let path = args[1].clone();
            let query = args[2].clone();
            let mut budget = 500usize;
            let mut show_pack = false;
            let mut i = 3;
            while i < args.len() {
                if args[i] == "--budget" && i + 1 < args.len() {
                    budget = args[i + 1].parse().unwrap_or_else(|_| usage());
                    i += 2;
                } else if args[i] == "--show-pack" {
                    show_pack = true;
                    i += 1;
                } else {
                    usage();
                }
            }
            match O200kTokenizer::try_new() {
                Some(tok) => run(&tok, &path, &query, budget, show_pack, ""),
                None => {
                    eprintln!("warning: o200k_base failed to load; falling back to NaiveTokenizer");
                    run(
                        &NaiveTokenizer,
                        &path,
                        &query,
                        budget,
                        show_pack,
                        " (fallback)",
                    );
                }
            }
        }
        _ => usage(),
    }
}
