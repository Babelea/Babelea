//! Production gate calibration: ingest a statements file (one atomic
//! statement per line, from `tools/wikidata_fetch.py`) with o200k and
//! report, for a fixed set of relevant and unrelated queries, the top
//! ranking score vs the top *content* score (the relevance gate's
//! evidence measure since the §8.2 recalibration) and the resulting
//! pack size under the default `PackConfig`.
//!
//! Usage: `cargo run --release --example production_gate -- <statements.txt>`

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query, content_query_tokens, content_score};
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

/// Queries whose gold facts are in the batch-1+ store (place, date,
/// occupation, capital, language facts about head entities).
const RELEVANT: [&str; 14] = [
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
];

/// Queries with no facts in an encyclopedic store: how-to, advice,
/// and ephemeral questions. Any pack for these is gate leakage.
const UNRELATED: [&str; 10] = [
    "How do I bake a chocolate cake?",
    "How do I fix a leaking faucet?",
    "What is the best way to learn guitar?",
    "How do I change a bicycle tire?",
    "What is a good recipe for pancakes?",
    "How can I improve my credit score?",
    "How do I remove a stripped screw?",
    "What should I pack for a beach vacation?",
    "How do I stop my dog from barking?",
    "How can I fall asleep faster?",
];

fn stats(label: &str, mut scores: Vec<f64>) {
    scores.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let n = scores.len();
    println!(
        "{label}: n={n} min={:.2} median={:.2} max={:.2}",
        scores.first().copied().unwrap_or(0.0),
        scores[n / 2],
        scores.last().copied().unwrap_or(0.0)
    );
}

fn cand_k() -> usize {
    // Bench-side pricing knob (cycle 68): CAND_K env, default 64
    // (the library caller default); no library behavior change.
    std::env::var("CAND_K")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(64)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        eprintln!("usage: production_gate <statements.txt>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(&args[0]).unwrap_or_else(|e| {
        eprintln!("cannot read {}: {e}", args[0]);
        std::process::exit(1);
    });
    let mut store = Store::new();
    let mut index = Index::new();
    let base = today();
    for line in text.lines().filter(|l| !l.trim().is_empty()) {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            line,
            "wikidata",
            base,
        );
    }
    println!(
        "store: {} facts, {} active",
        store.len(),
        store.active_facts().count()
    );
    let cfg = PackConfig::default();
    println!("gate threshold (min content score): {}", cfg.min_top_score);

    for (label, queries) in [("RELEVANT", &RELEVANT[..]), ("UNRELATED", &UNRELATED[..])] {
        let mut tops = Vec::new();
        let mut contents = Vec::new();
        let mut leaked = 0usize;
        for q in queries {
            let qt = tok.encode_text(q);
            let (scored, _seeds) = candidates_for_query(&store, &index, &tok, q, &[], cand_k());
            let top = scored.first().map(|(_, s)| *s).unwrap_or(0.0);
            let cq = content_query_tokens(&tok, &qt);
            let ctop = scored
                .iter()
                .filter_map(|(id, _)| store.get(*id))
                .filter(|f| f.superseded_by.is_none())
                .map(|f| content_score(&index, f, &cq))
                .fold(0.0f64, f64::max);
            let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
            if !packed.facts.is_empty() && label == "UNRELATED" {
                leaked += 1;
            }
            println!(
                "[{label}] top={top:6.2} content={ctop:6.2} pack={:3}  {q}",
                packed.facts.len()
            );
            tops.push(top);
            contents.push(ctop);
        }
        stats(&format!("{label} ranking top score"), tops);
        stats(&format!("{label} content top score"), contents);
        if label == "UNRELATED" {
            println!("UNRELATED packs leaked: {leaked}/{}", queries.len());
        }
    }
}
