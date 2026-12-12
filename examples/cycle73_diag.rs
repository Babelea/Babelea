//! Cycle 73 diagnostic: candidate rank/score vs pack membership for
//! gold-subject facts, one patch alone. Usage:
//! cycle69_diag <name=facts.tsv=queries.tsv> [gold-subject ...]
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0) / 86_400) as Day
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let parts: Vec<&str> = args[0].splitn(3, '=').collect();
    let tok = O200kTokenizer::new();
    let mut raws = Vec::new();
    for line in std::fs::read_to_string(parts[1]).unwrap().lines() {
        let f: Vec<&str> = line.splitn(4, '\t').collect();
        if f.len() < 3 { continue; }
        let aliases = if f.len() == 4 {
            f[3].split(';').filter(|a| !a.is_empty())
                .filter_map(|a| a.split_once('='))
                .map(|(s, a)| (s.to_string(), a.to_string())).collect()
        } else { Vec::new() };
        raws.push(RawFact { statement: f[2].to_string(), source_span: (0, 0), aliases, title: Some(f[1].to_string()) });
    }
    let mut store = Store::new();
    let mut index = Index::new();
    ingest_raw_facts(&mut store, &mut index, &tok, &raws, parts[0], today());
    let cfg = PackConfig { budget_tokens: 500, reference_day: Some(today()), ..PackConfig::default() };
    let only: Vec<&str> = args[1..].iter().map(|s| s.as_str()).collect();
    for line in std::fs::read_to_string(parts[2]).unwrap().lines().filter(|l| !l.trim().is_empty()) {
        let f: Vec<&str> = line.split('\t').collect();
        let (query, gold) = (f[1], f.get(2).copied().unwrap_or(""));
        if !only.is_empty() && !only.contains(&gold) { continue; }
        let qt = tok.encode_text(query);
        let (mut scored, seeds) = candidates_for_query(&store, &index, &tok, query, &[], 64);
        let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
        scored.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
        let top = scored.first().map(|x| x.1).unwrap_or(0.0);
        println!("== gold={gold} seeds={seeds} cand={} top={top:.2} packed={}/{}tok\n   {query}", scored.len(), packed.facts.len(), packed.total_tokens);
        for (rank, (fid, score)) in scored.iter().enumerate() {
            let text = tok.decode(&store.get(*fid).unwrap().block.tokens);
            let subj = text.split(' ').next().unwrap_or("");
            let is_gold = subj == gold || subj.starts_with(&format!("{gold}::"));
            if rank < 16 || is_gold {
                let fact = store.get(*fid).unwrap();
                println!("{rank:3} {} {score:7.2} ({:.3}x) {text}\n     pred={:?} pred_ids={:?} subj={:?} entities={:?}", if packed.facts.contains(fid) { "PACK" } else { "    " }, score / top, fact.predicate, fact.predicate_ids, fact.subject, fact.entities.iter().map(|e| e.surface.as_str()).collect::<Vec<_>>());
            }
        }
        // gold facts absent from candidates
        let cand_ids: std::collections::HashSet<_> = scored.iter().map(|x| x.0).collect();
        for fact in store.active_facts() {
            let text = tok.decode(&fact.block.tokens);
            let subj = text.split(' ').next().unwrap_or("");
            if (subj == gold || subj.starts_with(&format!("{gold}::"))) && !cand_ids.contains(&fact.id) {
                println!("  NOT-CAND {text}");
            }
        }
    }
}
