//! Cycle 33 diagnostic: per-query seed-length median and pack
//! composition on the full-mix store (prod + ES + DOM + Rust),
//! to price the production precision tax mechanism (§12.33).
//! Bench only; no library behavior.
//!
//! Usage: cycle33_diag <production_statements.txt>
//!   <name=facts.tsv=queries.tsv> [...]

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

const PROD_QUERIES: [&str; 16] = [
    "Where was Albert Einstein born?",
    "When was Albert Einstein born?",
    "Where did Albert Einstein die?",
    "What is Albert Einstein's occupation?",
    "What is the capital of France?",
    "What is the official language of France?",
    "What is the capital of Germany?",
    "Where was Karl Marx born?",
    "When was Karl Marx born?",
    "What is the capital of Japan?",
    "What is the official language of Japan?",
    "Where was Isaac Newton born?",
    "What is Isaac Newton's occupation?",
    "What is the capital of Italy?",
    "What is the capital of Odisha?",
    "What is the capital of the country where Albert Einstein was born?",
];

fn load_patch(spec: &str) -> (String, Vec<RawFact>, Vec<(String, String)>) {
    let parts: Vec<&str> = spec.splitn(3, '=').collect();
    let facts_text = std::fs::read_to_string(parts[1]).unwrap();
    let mut raws = Vec::new();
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
    let queries = std::fs::read_to_string(parts[2])
        .unwrap()
        .lines()
        .filter(|l| !l.trim().is_empty())
        .map(|l| {
            let f: Vec<&str> = l.split('\t').collect();
            (f[0].to_string(), f[1].to_string())
        })
        .collect();
    (parts[0].to_string(), raws, queries)
}

fn diag(tok: &O200kTokenizer, store: &Store, index: &Index, label: &str, query: &str) {
    let cfg = PackConfig {
        budget_tokens: 500,
        ..PackConfig::default()
    };
    let qt = tok.encode_text(query);
    let (scored, seed_count) = candidates_for_query(store, index, tok, query, &[], 64);
    let mut lens: Vec<usize> = scored
        .iter()
        .take(64)
        .filter_map(|(id, _)| store.get(*id))
        .map(|f| f.token_len())
        .collect();
    lens.sort_unstable();
    let median = if lens.is_empty() { 0 } else { lens[lens.len() / 2] };
    let long_frac = if lens.is_empty() {
        0.0
    } else {
        lens.iter().filter(|&&l| l >= 22).count() as f64 / lens.len() as f64
    };
    let packed = pack(store, index, tok, &qt, &scored, &cfg);
    let mut by_pack: std::collections::HashMap<String, usize> = std::collections::HashMap::new();
    for id in &packed.facts {
        if let Some(f) = store.get(*id) {
            *by_pack.entry(f.source.pack.clone()).or_insert(0) += 1;
        }
    }
    let mut packs: Vec<_> = by_pack.into_iter().collect();
    packs.sort();
    println!(
        "{label} median_seed_len={median} long_frac={long_frac:.2} seeds={seed_count} cand={} pack={} packs={packs:?} q={query}",
        scored.len(),
        packed.facts.len()
    );
    if label == "PROD" {
        for id in &packed.facts {
            if let Some(f) = store.get(*id) {
                if f.source.pack != "wikidata-batch-003" {
                    println!("  FOREIGN [{}] {}", f.source.pack, tok.decode(&f.block.tokens));
                }
            }
        }
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let base = today();
    let mut store = Store::new();
    let mut index = Index::new();
    let prod_text = std::fs::read_to_string(&args[0]).unwrap();
    for line in prod_text.lines().filter(|l| !l.trim().is_empty()) {
        ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line, "wikidata-batch-003", base);
    }
    let mut all_queries: Vec<(String, String, String)> = Vec::new();
    for spec in &args[1..] {
        let (name, raws, queries) = load_patch(spec);
        ingest_raw_facts(&mut store, &mut index, &tok, &raws, &name, base);
        for (cat, q) in queries {
            all_queries.push((name.clone(), cat, q));
        }
    }
    println!("store facts={}", store.len());
    for q in PROD_QUERIES {
        diag(&tok, &store, &index, "PROD", q);
    }
    for (name, cat, q) in &all_queries {
        if cat != "unrelated" {
            diag(&tok, &store, &index, &format!("{name}/{cat}"), q);
        }
    }
}
