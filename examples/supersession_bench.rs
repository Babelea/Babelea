//! Supersession-scan measurement and equivalence harness.
//!
//! Modes:
//!
//! - `fingerprint <statements.txt> <pack_id> <dump_out> [runs]`:
//!   ingest the file `runs` times into a fresh store (timing each
//!   run), then write a canonical dump of every stored fact — id,
//!   subject, predicate, kind, validity, and both supersession
//!   links — sorted by id. Two runs of this mode over the same
//!   input must produce byte-identical dumps; that is the
//!   equivalence check for supersession-semantics changes.
//!
//! - `scale [max_n]`: synthetic scale curve. Ingest dated facts
//!   with distinct subjects in chunks, reporting the marginal
//!   ingest rate as the store grows. Under the old O(store) scan
//!   the marginal rate falls linearly; with bucketed candidates
//!   it stays flat.
//!
//! Usage: `cargo run --release --example supersession_bench -- <mode> ...`

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::store::Store;
use babelea::tokenizer::{NaiveTokenizer, O200kTokenizer, Tokenizer};
use std::io::Write;
use std::time::Instant;

const BASE: Day = 20_000; // fixed record day: deterministic dates

fn fingerprint<T: Tokenizer>(tok: &T, path: &str, pack_id: &str, dump_out: &str, runs: usize) {
    let text = std::fs::read_to_string(path).unwrap_or_else(|e| {
        eprintln!("cannot read {path}: {e}");
        std::process::exit(1);
    });
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();

    let mut rates = Vec::new();
    let mut last_store = None;
    for _ in 0..runs {
        let mut store = Store::new();
        let mut index = Index::new();
        let t0 = Instant::now();
        for line in &lines {
            ingest(
                &mut store,
                &mut index,
                &SentenceAtomizer,
                tok,
                line,
                pack_id,
                BASE,
            );
        }
        let secs = t0.elapsed().as_secs_f64();
        rates.push(lines.len() as f64 / secs);
        last_store = Some(store);
    }
    rates.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let median = rates[rates.len() / 2];
    println!(
        "METRIC statements={} runs={} median_statements_per_second={:.1} min={:.1} max={:.1}",
        lines.len(),
        runs,
        median,
        rates[0],
        rates[rates.len() - 1]
    );

    let store = last_store.unwrap();
    let ids = store.pack_fact_ids(pack_id);
    let mut out = std::fs::File::create(dump_out).unwrap();
    let mut active = 0usize;
    let mut superseded = 0usize;
    for id in &ids {
        let f = store.get(*id).unwrap();
        if f.superseded_by.is_none() {
            active += 1;
        } else {
            superseded += 1;
        }
        writeln!(
            out,
            "{}|{:?}|{:?}|{:?}|{:?}|{:?}|{}|{:?}|{:?}",
            f.id,
            f.subject,
            f.predicate,
            f.kind,
            f.valid_from,
            f.valid_to,
            f.validity_explicit,
            f.supersedes,
            f.superseded_by
        )
        .unwrap();
    }
    println!(
        "METRIC distinct_facts={} active={} superseded={}",
        ids.len(),
        active,
        superseded
    );
}

fn scale(max_n: usize) {
    let tok = NaiveTokenizer;
    let mut store = Store::new();
    let mut index = Index::new();
    let chunk = 10_000usize;
    let mut done = 0usize;
    while done < max_n {
        let t0 = Instant::now();
        for i in done..(done + chunk).min(max_n) {
            // Distinct subject per fact: no supersession ever
            // fires, so any slowdown is pure scan cost. Every
            // third fact gets a same-subject update at the end
            // (handled below via re-ingest of a newer value).
            let stmt = format!(
                "Person{i} works in City{i} since 2001-01-01."
            );
            ingest(
                &mut store,
                &mut index,
                &SentenceAtomizer,
                &tok,
                &stmt,
                "scale",
                BASE,
            );
        }
        let secs = t0.elapsed().as_secs_f64();
        done = (done + chunk).min(max_n);
        println!(
            "METRIC store_facts={} chunk_statements_per_second={:.1}",
            store.len(),
            chunk as f64 / secs
        );
    }
    // Same-subject updates against the full store: each one must
    // find and supersede exactly its predecessor.
    let updates = 2_000usize;
    let t0 = Instant::now();
    for i in 0..updates {
        let stmt = format!("Person{i} works in City{i} since 2002-06-01.");
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            &stmt,
            "scale",
            BASE,
        );
    }
    let secs = t0.elapsed().as_secs_f64();
    println!(
        "METRIC updates={} update_statements_per_second={:.1} active={}",
        updates,
        updates as f64 / secs,
        store.active_facts().count()
    );
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(|s| s.as_str()) {
        Some("fingerprint") => {
            let path = &args[1];
            let pack_id = args.get(2).map(|s| s.as_str()).unwrap_or("wikidata-batch-003");
            let dump_out = &args[3];
            let runs: usize = args.get(4).and_then(|s| s.parse().ok()).unwrap_or(3);
            match O200kTokenizer::try_new() {
                Some(tok) => fingerprint(&tok, path, pack_id, dump_out, runs),
                None => {
                    eprintln!("warning: o200k_base failed to load; falling back to NaiveTokenizer");
                    fingerprint(&NaiveTokenizer, path, pack_id, dump_out, runs)
                }
            }
        }
        Some("scale") => {
            let max_n: usize = args.get(1).and_then(|s| s.parse().ok()).unwrap_or(80_000);
            scale(max_n);
        }
        _ => {
            eprintln!("usage: supersession_bench <fingerprint <statements> <pack> <dump_out> [runs] | scale [max_n]>");
            std::process::exit(2);
        }
    }
}
