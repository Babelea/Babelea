//! Cycle 35 diagnostic: candidate/gold-rank inspection for one
//! coding patch (Go named-query pack=0 diagnosis, SPEC §12.35).
//! Bench only; no library behavior.
//! Usage: cycle35_diag <name=facts.tsv=queries.tsv>

use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::retrieve::{candidates_for_query, content_query_tokens, gate_evidence};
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

fn main() {
    let spec = std::env::args().nth(1).expect("name=facts=queries");
    let parts: Vec<&str> = spec.splitn(3, '=').collect();
    let tok = O200kTokenizer::new();
    let mut raws = Vec::new();
    for line in std::fs::read_to_string(parts[1]).unwrap().lines() {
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
    ingest_raw_facts(&mut store, &mut index, &tok, &raws, parts[0], today());
    println!("store facts={}", store.len());
    for line in std::fs::read_to_string(parts[2]).unwrap().lines() {
        let f: Vec<&str> = line.split('\t').collect();
        if f.len() < 3 || f[2].is_empty() {
            continue;
        }
        let (cat, query, gold) = (f[0], f[1], f[2]);
        let qt = tok.encode_text(query);
        let (scored, seeds) = candidates_for_query(&store, &index, &tok, query, &[], 64);
        let cq = content_query_tokens(&tok, &qt);
        let mut gold_rank = None;
        let mut best_gate = 0.0f64;
        for (i, (id, _)) in scored.iter().enumerate() {
            if let Some(fact) = store.get(*id) {
                let text = tok.decode(&fact.block.tokens);
                if text.starts_with(&format!("{gold} ")) && gold_rank.is_none() {
                    gold_rank = Some(i);
                }
                let ev = gate_evidence(&index, fact, &cq, &qt, &tok);
                if ev.shared_content >= 2 || ev.entity_shared {
                    best_gate = best_gate.max(ev.content_score);
                }
            }
        }
        let top: Vec<String> = scored
            .iter()
            .take(3)
            .filter_map(|(id, s)| {
                store
                    .get(*id)
                    .map(|fact| format!("{s:.1}:{}", tok.decode(&fact.block.tokens)))
            })
            .collect();
        println!(
            "[{cat}] cand={} seeds={seeds} gold_rank={gold_rank:?} best_gate={best_gate:.1} q={query}",
            scored.len()
        );
        for t in top {
            println!("    {t}");
        }
    }
}
