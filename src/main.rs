//! Babelea CLI.
//!
//! Usage: `babelea run <file> <query> [--budget N]`
//!
//! Ingests a text file (sentence atomizer), then runs retrieve ->
//! pack -> serialize for the query in one process and prints the fact
//! count, the number of facts in the pack, and the pack's exact token
//! count. The tokenizer is o200k_base; if its ranks fail to load, the
//! CLI falls back to the naive test tokenizer and says so.

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{expand_bridge, retrieve};
use babelea::serialize::serialize;
use babelea::store::Store;
use babelea::tokenizer::{NaiveTokenizer, O200kTokenizer, Tokenizer};
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

fn run<T: Tokenizer>(tok: &T, path: &str, query: &str, budget: usize, note: &str) {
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
    let mut scored = retrieve(&index, &store, &query_tokens, 64);
    let bridge = expand_bridge(&store, &scored);
    if !bridge.is_empty() {
        let floor = scored
            .iter()
            .map(|(_, s)| *s)
            .fold(f64::INFINITY, f64::min);
        let bridge_score = if floor.is_finite() { floor * 0.5 } else { 0.0 };
        for id in bridge {
            scored.push((id, bridge_score));
        }
    }
    let cfg = PackConfig {
        budget_tokens: budget,
        ..PackConfig::default()
    };
    let packed = pack(&store, &scored, &cfg);
    let tokens = serialize(&store, &packed, tok.delimiter());

    println!("tokenizer: {}{}", tok.id(), note);
    println!("facts: {}", ids.len());
    println!("pack facts: {}", packed.facts.len());
    println!("pack tokens: {} (budget {})", tokens.len(), budget);
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.first().map(|s| s.as_str()) != Some("run") || args.len() < 3 {
        eprintln!("usage: babelea run <file> <query> [--budget N]");
        std::process::exit(2);
    }
    let path = args[1].clone();
    let query = args[2].clone();
    let mut budget = 500usize;
    let mut i = 3;
    while i < args.len() {
        if args[i] == "--budget" && i + 1 < args.len() {
            budget = args[i + 1].parse().unwrap_or_else(|_| {
                eprintln!("invalid --budget value: {}", args[i + 1]);
                std::process::exit(2);
            });
            i += 2;
        } else {
            eprintln!("unknown argument: {}", args[i]);
            std::process::exit(2);
        }
    }

    match O200kTokenizer::try_new() {
        Some(tok) => run(&tok, &path, &query, budget, ""),
        None => {
            eprintln!("warning: o200k_base failed to load; falling back to NaiveTokenizer");
            run(&NaiveTokenizer, &path, &query, budget, " (fallback)")
        }
    }
}
