//! Cycle 40 shape diagnostic: fraction of base seed facts whose
//! text contains "::" (code-shaped subject convention), per query
//! set. Prices a possible code-regime discriminator for the word
//! hybrid weight: coding surfaces vs production vs HotpotQA.
//! Usage: cycle40_shape <label> <mode> ...
//!   patch <facts.tsv> <queries.tsv>...
//!   prod <statements.txt>
//!   hotpot <corpus.tsv> <questions.tsv>

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, ingest_with_title, RawFact};
use babelea::retrieve::{candidates_for_query_params, RegimeParams};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0) / 86_400) as Day
}

fn report(tok: &O200kTokenizer, store: &Store, index: &Index, label: &str, queries: &[String]) {
    let adopted = RegimeParams::adopted();
    let mut fracs: Vec<f64> = Vec::new();
    for q in queries {
        let (scored, seed_count) =
            candidates_for_query_params(store, index, tok, q, &[], 64, &adopted);
        let seeds = &scored[..seed_count.min(scored.len())];
        if seeds.is_empty() { continue; }
        let code = seeds.iter().filter(|(id, _)| {
            store.get(*id)
                .map(|f| f.subject.as_deref().is_some_and(|s| s.contains("::"))
                    || f.entities.iter().any(|e| e.surface.contains("::")))
                .unwrap_or(false)
        }).count();
        fracs.push(code as f64 / seeds.len() as f64);
    }
    fracs.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let n = fracs.len();
    let ge_half = fracs.iter().filter(|f| **f >= 0.5).count();
    println!("{label}: queries={n} seed_code_frac median={:.3} min={:.3} max={:.3} frac>=0.5 {ge_half}/{n}",
             if n > 0 { fracs[n / 2] } else { 0.0 },
             fracs.first().copied().unwrap_or(0.0),
             fracs.last().copied().unwrap_or(0.0));
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let day = today();
    let (label, mode) = (&args[0], args[1].as_str());
    let mut store = Store::new();
    let mut index = Index::new();
    match mode {
        "patch" => {
            let raws: Vec<RawFact> = std::fs::read_to_string(&args[2]).unwrap()
                .lines().filter_map(|line| {
                    let f: Vec<&str> = line.splitn(4, '\t').collect();
                    if f.len() < 3 { return None; }
                    let aliases = if f.len() == 4 {
                        f[3].split(';').filter(|a| !a.is_empty())
                            .filter_map(|a| a.split_once('='))
                            .map(|(s, a)| (s.to_string(), a.to_string())).collect()
                    } else { Vec::new() };
                    Some(RawFact { statement: f[2].into(), source_span: (0, 0),
                                   aliases, title: Some(f[1].into()) })
                }).collect();
            ingest_raw_facts(&mut store, &mut index, &tok, &raws, label, day);
            for qpath in &args[3..] {
                let queries: Vec<String> = std::fs::read_to_string(qpath).unwrap()
                    .lines().filter(|l| !l.trim().is_empty())
                    .map(|l| l.split('\t').nth(1).unwrap_or("").to_string()).collect();
                report(&tok, &store, &index, &format!("{label} {qpath}"), &queries);
            }
        }
        // Cycle 63: production statements + one coding patch in
        // one store, pricing the mixed-store seed shape (the
        // §12.62 unmeasured population: code queries whose first
        // seeds are not code-shaped keep the old ranking).
        // Usage: cycle40_shape <label> prodpatch <statements.txt>
        //   <facts.tsv> <queries.tsv>...
        "prodpatch" => {
            for line in std::fs::read_to_string(&args[2]).unwrap()
                .lines().filter(|l| !l.trim().is_empty()) {
                ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line,
                       "wikidata-batch-003", day);
            }
            let raws: Vec<RawFact> = std::fs::read_to_string(&args[3]).unwrap()
                .lines().filter_map(|line| {
                    let f: Vec<&str> = line.splitn(4, '\t').collect();
                    if f.len() < 3 { return None; }
                    let aliases = if f.len() == 4 {
                        f[3].split(';').filter(|a| !a.is_empty())
                            .filter_map(|a| a.split_once('='))
                            .map(|(s, a)| (s.to_string(), a.to_string())).collect()
                    } else { Vec::new() };
                    Some(RawFact { statement: f[2].into(), source_span: (0, 0),
                                   aliases, title: Some(f[1].into()) })
                }).collect();
            ingest_raw_facts(&mut store, &mut index, &tok, &raws, label, day);
            for qpath in &args[4..] {
                let queries: Vec<String> = std::fs::read_to_string(qpath).unwrap()
                    .lines().filter(|l| !l.trim().is_empty())
                    .map(|l| l.split('\t').nth(1).unwrap_or("").to_string()).collect();
                report(&tok, &store, &index, &format!("{label} {qpath}"), &queries);
            }
        }
        "prod" => {
            for line in std::fs::read_to_string(&args[2]).unwrap()
                .lines().filter(|l| !l.trim().is_empty()) {
                ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line,
                       "wikidata-batch-003", day);
            }
            let queries: Vec<String> = [
                "Where was Albert Einstein born?", "What is the capital of France?",
                "How do I bake a chocolate cake?", "Who wrote the novel Pride and Prejudice?",
            ].iter().map(|s| s.to_string()).collect();
            report(&tok, &store, &index, label, &queries);
        }
        "hotpot" => {
            for line in std::fs::read_to_string(&args[2]).unwrap().lines() {
                let Some((title, text)) = line.split_once('\t') else { continue };
                ingest_with_title(&mut store, &mut index, &SentenceAtomizer, &tok,
                                  text, title, title, day);
            }
            let queries: Vec<String> = std::fs::read_to_string(&args[3]).unwrap()
                .lines().filter_map(|l| l.split('\t').nth(3).map(|s| s.to_string()))
                .collect();
            report(&tok, &store, &index, label, &queries);
        }
        other => panic!("unknown mode {other}"),
    }
}
