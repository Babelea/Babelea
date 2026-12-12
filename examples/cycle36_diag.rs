//! Cycle 36 diagnostic: regime-discriminator evidence features.
//! For each query, take the initial typed retrieval (anchor weight
//! 3, top 64 seeds — the set whose length median currently
//! triggers the prose regime) and print evidence-type features:
//! relation-typed fraction, predicate-signature band size, strong
//! typed evidence (relation + entity + shared content), top-k
//! lengths. Modes:
//!   cycle36_diag fullmix <statements.txt> <name=facts=queries>...
//!   cycle36_diag hotpot <corpus.tsv> <questions.tsv>

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, ingest_with_title, RawFact};
use babelea::retrieve::{
    content_query_tokens, folded_word_tokens, gate_evidence, query_anchors,
    retrieve_with_anchors, surface_fold_enabled,
};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashMap;
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

fn median(mut v: Vec<usize>) -> usize {
    if v.is_empty() {
        return 0;
    }
    v.sort_unstable();
    v[v.len() / 2]
}

fn report(tok: &O200kTokenizer, store: &Store, index: &Index, label: &str, query: &str) {
    let mut qt = tok.encode_text(query);
    if surface_fold_enabled() {
        for t in folded_word_tokens(tok, query) {
            if !qt.contains(&t) {
                qt.push(t);
            }
        }
    }
    let anchors = query_anchors(tok, query);
    let seeds = retrieve_with_anchors(index, store, &qt, &anchors, 64);
    let cq = content_query_tokens(tok, &qt);
    let facts: Vec<_> = seeds
        .iter()
        .filter_map(|(id, s)| store.get(*id).map(|f| (f, *s)))
        .collect();
    let med64 = median(facts.iter().map(|(f, _)| f.token_len()).collect());
    let med8 = median(facts.iter().take(8).map(|(f, _)| f.token_len()).collect());
    let med4 = median(facts.iter().take(4).map(|(f, _)| f.token_len()).collect());
    let rel64 = facts.iter().filter(|(f, _)| f.relation.is_some()).count();
    let rel8 = facts
        .iter()
        .take(8)
        .filter(|(f, _)| f.relation.is_some())
        .count();
    let pid64 = facts
        .iter()
        .filter(|(f, _)| !f.predicate_ids.is_empty())
        .count();
    // Predicate-signature band: largest same-signature group in top64.
    let mut sig: HashMap<&str, usize> = HashMap::new();
    for (f, _) in &facts {
        if let Some(p) = &f.predicate {
            *sig.entry(p.as_str()).or_insert(0) += 1;
        }
    }
    let band = sig.values().copied().max().unwrap_or(0);
    // Strong typed evidence in top16: relation-typed fact sharing an
    // entity and >=2 content tokens with the query.
    let mut strong_rel = 0usize;
    let mut strong_any = 0usize;
    let mut rel_entity = 0usize;
    for (f, _) in facts.iter().take(16) {
        let ev = gate_evidence(index, f, &cq, &qt, tok);
        if ev.entity_shared && ev.shared_content >= 2 {
            strong_any += 1;
            if f.relation.is_some() {
                strong_rel += 1;
            }
        }
        if f.relation.is_some() && ev.entity_shared {
            rel_entity += 1;
        }
    }
    // Short-fact evidence: top-8 facts shorter than trigger.
    let short8 = facts.iter().take(8).filter(|(f, _)| f.token_len() < 22).count();
    let top_score = facts.first().map(|(_, s)| *s).unwrap_or(0.0);
    let s8 = facts.get(7).map(|(_, s)| *s).unwrap_or(0.0);
    println!(
        "{label}\tmed64={med64} med8={med8} med4={med4} rel64={rel64} rel8={rel8} pid64={pid64} band={band} strong_rel16={strong_rel} strong_any16={strong_any} rel_ent16={rel_entity} short8={short8} anchors={} top={top_score:.1} s8ratio={:.2}\t{query}",
        anchors.len(),
        if top_score > 0.0 { s8 / top_score } else { 0.0 }
    );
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let base = today();
    match args[0].as_str() {
        "fullmix" => {
            let mut store = Store::new();
            let mut index = Index::new();
            let prod = std::fs::read_to_string(&args[1]).unwrap();
            for line in prod.lines().filter(|l| !l.trim().is_empty()) {
                ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line, "wikidata-batch-003", base);
            }
            let mut patch_queries: Vec<(String, String)> = Vec::new();
            for spec in &args[2..] {
                let parts: Vec<&str> = spec.splitn(3, '=').collect();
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
                ingest_raw_facts(&mut store, &mut index, &tok, &raws, parts[0], base);
                for line in std::fs::read_to_string(parts[2]).unwrap().lines() {
                    let f: Vec<&str> = line.split('\t').collect();
                    if f.len() >= 2 {
                        patch_queries.push((format!("{}/{}", parts[0], f[0]), f[1].to_string()));
                    }
                }
            }
            eprintln!("store facts={}", store.len());
            for q in PROD_QUERIES {
                report(&tok, &store, &index, "PROD", q);
            }
            for (label, q) in &patch_queries {
                report(&tok, &store, &index, label, q);
            }
        }
        "hotpot" => {
            let mut store = Store::new();
            let mut index = Index::new();
            for line in std::fs::read_to_string(&args[1]).unwrap().lines() {
                let Some((title, text)) = line.split_once('\t') else { continue };
                ingest_with_title(&mut store, &mut index, &SentenceAtomizer, &tok, text, title, title, base);
            }
            eprintln!("store facts={}", store.len());
            for line in std::fs::read_to_string(&args[2]).unwrap().lines() {
                let f: Vec<&str> = line.split('\t').collect();
                if f.len() >= 4 {
                    report(&tok, &store, &index, &format!("HOTPOT/{}", f[1]), f[3]);
                }
            }
        }
        "swe" => {
            // args[1..]: instance dirs with facts.tsv + query.tsv
            for dir in &args[1..] {
                let mut store = Store::new();
                let mut index = Index::new();
                let mut raws = Vec::new();
                for line in std::fs::read_to_string(format!("{dir}/facts.tsv")).unwrap().lines() {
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
                ingest_raw_facts(&mut store, &mut index, &tok, &raws, "swe", base);
                let q = std::fs::read_to_string(format!("{dir}/query.tsv")).unwrap();
                let query = q.splitn(2, '\t').nth(1).unwrap_or("").trim();
                eprintln!("{dir} facts={}", store.len());
                report(&tok, &store, &index, "SWE", query);
            }
        }
        other => panic!("unknown mode {other}"),
    }
}
