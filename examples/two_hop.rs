//! Two-hop measurement (SPEC §9, cycle 5): questions no single
//! stored fact answers — the answer needs two facts combined
//! (born-in ∘ located-in, citizen-of ∘ capital, created-by ∘
//! born-in, ...). Every gold chain below was verified against the
//! batch-3 production store: both chain facts exist as active
//! facts (asserted at startup, so a store change that breaks a
//! chain fails loudly instead of silently scoring zero), and no
//! single stored fact states the answer (the `answer` substrings
//! match no active fact before derivation; that count is printed).
//!
//! Reach, per query: the pack contains BOTH chain facts (the
//! reader could combine them, at inference cost) OR one answer
//! fact stating the conclusion directly (a materialized derived
//! fact, §9.3 — the reader only quotes). The two are reported
//! separately: both-in-pack is the pre-derivation ceiling,
//! answer-in-pack is what derivation is for. Failure stage per
//! chain fact: packed / candidate-but-not-packed / not-a-candidate.
//!
//! Ingest is the production path (statements + Japanese alias
//! sidecar), pack config is the production default with the ingest
//! day as reference day (as `pack_precision prod`).
//!
//! Usage: `cargo run --release --example two_hop --
//! <statements.txt> <aliases.jsonl>`

#[path = "shared/alias_file.rs"]
mod alias_file;

use babelea::atomize::SentenceAtomizer;
use babelea::fact::{Day, FactId};
use babelea::index::Index;
use babelea::ingest::ingest_with_aliases;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

/// (category, query, chain fact 1 substrings, chain fact 2
/// substrings, answer-fact substrings). Substrings must all appear
/// in one fact's decoded block.
type Case = (
    &'static str,
    &'static str,
    &'static [&'static str],
    &'static [&'static str],
    &'static [&'static str],
);

const CASES: [Case; 20] = [
    // born-in ∘ located-in (country): "In which country was X born?"
    (
        "born-country",
        "In which country was Barack Obama born?",
        &["Barack Obama was born in Honolulu"],
        &["Honolulu is located in United States (from 1898"],
        &["Barack Obama was born in United States"],
    ),
    (
        "born-country",
        "In which country was Wolfgang Amadeus Mozart born?",
        &["Wolfgang Amadeus Mozart was born in Salzburg"],
        &["Salzburg is located in Austria"],
        &["Wolfgang Amadeus Mozart was born in Austria"],
    ),
    (
        "born-country",
        "In which country was Franz Kafka born?",
        &["Franz Kafka was born in Prague"],
        &["Prague is located in Czech Republic"],
        &["Franz Kafka was born in Czech Republic"],
    ),
    (
        "born-country",
        "In which country was Ludwig van Beethoven born?",
        &["Ludwig van Beethoven was born in Bonn"],
        &["Bonn is located in Germany"],
        &["Ludwig van Beethoven was born in Germany"],
    ),
    // died-in ∘ located-in (country)
    (
        "died-country",
        "In which country did Karl Marx die?",
        &["Karl Marx died in London"],
        &["London is located in United Kingdom (from 1922"],
        &["Karl Marx died in United Kingdom"],
    ),
    (
        "died-country",
        "In which country did Mahatma Gandhi die?",
        &["Mahatma Gandhi died in New Delhi"],
        &["New Delhi is located in India"],
        &["Mahatma Gandhi died in India"],
    ),
    // headquartered-in ∘ located-in (country)
    (
        "hq-country",
        "In which country is UNESCO headquartered?",
        &["UNESCO is headquartered in Paris"],
        &["Paris is located in France (from 1944"],
        &["UNESCO is headquartered in France"],
    ),
    (
        "hq-country",
        "In which country is NATO headquartered?",
        &["NATO is headquartered in Brussels"],
        &["Brussels is located in Belgium"],
        &["NATO is headquartered in Belgium"],
    ),
    (
        "hq-country",
        "In which country is the World Health Organization headquartered?",
        &["World Health Organization is headquartered in Geneva"],
        &["Geneva is located in Switzerland"],
        &["World Health Organization is headquartered in Switzerland"],
    ),
    // located-in ∘ located-in (transitive, no direct fact)
    (
        "located-transitive",
        "In which US state is the Statue of Liberty located?",
        &["Statue of Liberty is located in New York City"],
        &["New York City is located in New York"],
        &["Statue of Liberty is located in New York."],
    ),
    (
        "located-transitive",
        "In which county is Hollywood located?",
        &["Hollywood is located in Los Angeles"],
        &["Los Angeles is located in Los Angeles County"],
        &["Hollywood is located in Los Angeles County"],
    ),
    (
        "located-transitive",
        "In which province is Hagia Sophia located?",
        &["Hagia Sophia is located in Istanbul"],
        &["Istanbul is located in Istanbul Province"],
        &["Hagia Sophia is located in Istanbul Province"],
    ),
    // citizen-of ∘ capital (composition, not place propagation)
    (
        "citizen-capital",
        "What is the capital of the country Vladimir Putin is a citizen of?",
        &["Vladimir Putin is a citizen of Russia"],
        &["capital of Russia is Moscow"],
        &["Vladimir Putin", "capital", "Moscow"],
    ),
    (
        "citizen-capital",
        "What is the capital of the country Napoleon is a citizen of?",
        &["Napoleon is a citizen of France"],
        &["capital of France is Paris"],
        &["Napoleon", "capital", "Paris"],
    ),
    (
        "citizen-capital",
        "What is the capital of the country Pablo Picasso is a citizen of?",
        &["Pablo Picasso is a citizen of Spain"],
        &["capital of Spain is Madrid"],
        &["Pablo Picasso", "capital", "Madrid"],
    ),
    // created-by ∘ born-in
    (
        "creator-birthplace",
        "Where was the creator of Linux born?",
        &["Linux was created by Linus Torvalds"],
        &["Linus Torvalds was born in Helsinki"],
        &["Linux", "Helsinki"],
    ),
    (
        "creator-birthplace",
        "Where was the creator of Mickey Mouse born?",
        &["Mickey Mouse was created by Walt Disney"],
        &["Walt Disney was born in Chicago"],
        &["Mickey Mouse", "Chicago"],
    ),
    (
        "creator-birthplace",
        "Where was the creator of Facebook born?",
        &["Facebook was created by Mark Zuckerberg"],
        &["Mark Zuckerberg was born in White Plains"],
        &["Facebook", "White Plains"],
    ),
    // country-of-origin ∘ capital
    (
        "origin-capital",
        "What is the capital of the country of origin of pizza?",
        &["country of origin of pizza is Italy"],
        &["capital of Italy is Rome"],
        &["pizza", "capital", "Rome"],
    ),
    (
        "origin-capital",
        "What is the capital of the country of origin of anime?",
        &["country of origin of anime is Japan"],
        &["capital of Japan is Tokyo"],
        &["anime", "capital", "Tokyo"],
    ),
];

fn matches(text: &str, substrings: &[&str]) -> bool {
    substrings.iter().all(|s| text.contains(s))
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 2 {
        eprintln!("usage: two_hop <statements.txt> <aliases.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(&args[0]).unwrap();
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();
    let aliases = alias_file::read_aliases(&args[1]);
    let base = today();
    let mut store = Store::new();
    let mut index = Index::new();
    let t0 = Instant::now();
    for (i, line) in lines.iter().enumerate() {
        let pairs = aliases.get(i).cloned().unwrap_or_default();
        ingest_with_aliases(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            line,
            &pairs,
            "wikidata",
            base,
        );
    }
    let ingest_secs = t0.elapsed().as_secs_f64();
    let active = store.active_facts().count();
    let derived = store
        .active_facts()
        .filter(|f| !f.derived_from.is_empty())
        .count();
    println!(
        "store facts={} active={} derived_active={} statements={} ingest_seconds={:.3} ingest_rate={:.0}/s",
        store.len(),
        active,
        derived,
        lines.len(),
        ingest_secs,
        lines.len() as f64 / ingest_secs
    );

    // Chain verification: both gold facts exist in the store
    // (active or superseded — a superseded chain fact is a
    // structural failure mode, reported per query, not a broken
    // measurement set); count how many answer facts already exist
    // active (0 before derivation).
    let active_texts: Vec<(FactId, String)> = store
        .active_facts()
        .map(|f| (f.id, tok.decode(&f.block.tokens)))
        .collect();
    if std::env::var("BABELEA_TWOHOP_DEBUG").is_ok_and(|v| v == "1") {
        for (cat, q, c1, c2, _ans) in CASES {
            for (label, subs) in [("chain1", c1), ("chain2", c2)] {
                let hits: Vec<String> = active_texts
                    .iter()
                    .filter(|(_, t)| matches(t, subs))
                    .map(|(_, t)| t.clone())
                    .collect();
                println!(
                    "DEBUG {cat} {label} active_hits={} {hits:?} | {q}",
                    hits.len()
                );
            }
        }
    }
    let all_texts: Vec<String> = store
        .active_facts()
        .map(|f| tok.decode(&f.block.tokens))
        .collect();
    // Superseded facts are not reachable through active_facts;
    // verify chain existence against the statement file lines the
    // store was built from instead (normalized dates differ, so
    // match on the pre-clause part of each substring).
    let mut answer_existing = 0usize;
    for (cat, q, c1, c2, ans) in CASES {
        for (label, subs) in [("chain1", c1), ("chain2", c2)] {
            let in_store = all_texts.iter().any(|t| matches(t, subs));
            let in_statements = lines.iter().any(|l| {
                subs.iter()
                    .all(|s| l.contains(s.split(" (from").next().unwrap()))
            });
            assert!(
                in_store || in_statements,
                "{cat} {q}: {label} gold fact not in store: {subs:?}"
            );
            if !in_store {
                println!("CHAIN-SUPERSEDED {cat} {label} {subs:?} | {q}");
            }
        }
        if active_texts.iter().any(|(_, t)| matches(t, ans)) {
            answer_existing += 1;
        }
    }
    println!(
        "answer facts already in store: {answer_existing}/{}",
        CASES.len()
    );
    {
        let mut by_kind: Vec<(String, usize)> = Vec::new();
        let mut by_depth: Vec<(u8, usize)> = Vec::new();
        for f in store.active_facts().filter(|f| !f.derived_from.is_empty()) {
            // Composition conclusions (§9.6) are terminal and
            // carry no relation edge; break them out by their
            // predicate label (the pattern's frame words).
            let kind = match &f.relation {
                Some(r) => format!("Some({:?})", r.kind),
                None => format!("compose:{}", f.predicate.as_deref().unwrap_or("?")),
            };
            match by_kind.iter_mut().find(|(k, _)| *k == kind) {
                Some(row) => row.1 += 1,
                None => by_kind.push((kind, 1)),
            }
            match by_depth.iter_mut().find(|(d, _)| *d == f.derivation_depth) {
                Some(row) => row.1 += 1,
                None => by_depth.push((f.derivation_depth, 1)),
            }
        }
        by_kind.sort();
        by_depth.sort();
        println!("derived by kind: {by_kind:?} by depth: {by_depth:?}");
    }

    let mut cfg = PackConfig {
        reference_day: Some(base),
        ..PackConfig::default()
    };
    // Cycle-7 sweep overrides: BABELEA_DERIVED_EXEMPT=0/1,
    // BABELEA_SUBJECT_EXEMPT=1/0 (with BABELEA_DERIVED_DISCOUNT
    // in retrieve) reproduce before/after with one binary.
    if std::env::var("BABELEA_DERIVED_EXEMPT").is_ok_and(|v| v == "0") {
        cfg.derived_predicate_exempt = false;
    }
    if std::env::var("BABELEA_DERIVED_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.derived_predicate_exempt = true;
    }
    if std::env::var("BABELEA_SUBJECT_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.predicate_exempt_requires_subject_anchor = true;
    }
    if std::env::var("BABELEA_SUBJECT_EXEMPT").is_ok_and(|v| v == "0") {
        cfg.predicate_exempt_requires_subject_anchor = false;
    }
    let (mut both, mut answer, mut reach, mut pack_facts, mut pack_tokens) =
        (0usize, 0usize, 0usize, 0usize, 0usize);
    let mut by_cat: Vec<(&str, usize, usize, usize)> = Vec::new();
    for (cat, q, c1, c2, ans) in CASES {
        let qt = tok.encode_text(q);
        let (scored, seed_count) = candidates_for_query(&store, &index, &tok, q, &[], 64);
        let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
        let packed_texts: Vec<String> = packed
            .facts
            .iter()
            .filter_map(|id| store.get(*id))
            .map(|f| tok.decode(&f.block.tokens))
            .collect();
        let stage = |subs: &[&str]| -> &'static str {
            if packed_texts.iter().any(|t| matches(t, subs)) {
                "packed"
            } else if scored.iter().any(|(id, _)| {
                store
                    .get(*id)
                    .map(|f| matches(&tok.decode(&f.block.tokens), subs))
                    .unwrap_or(false)
            }) {
                "candidate-not-packed"
            } else {
                "not-candidate"
            }
        };
        let (s1, s2) = (stage(c1), stage(c2));
        let both_in = s1 == "packed" && s2 == "packed";
        let answer_in = packed_texts.iter().any(|t| matches(t, ans));
        both += both_in as usize;
        answer += answer_in as usize;
        reach += (both_in || answer_in) as usize;
        pack_facts += packed.facts.len();
        pack_tokens += packed.total_tokens;
        match by_cat.iter_mut().find(|(c, _, _, _)| *c == cat) {
            Some(row) => {
                row.1 += 1;
                row.2 += both_in as usize;
                row.3 += answer_in as usize;
            }
            None => by_cat.push((cat, 1, both_in as usize, answer_in as usize)),
        }
        println!(
            "{cat:20} pack={:2} tok={:3} seeds={seed_count} chain1={s1} chain2={s2} both={} answer={} | {q}",
            packed.facts.len(),
            packed.total_tokens,
            if both_in { "YES" } else { "no" },
            if answer_in { "YES" } else { "no" },
        );
        if !(both_in || answer_in) {
            for t in &packed_texts {
                println!("    pack: {t}");
            }
        }
    }
    for (cat, n, b, a) in &by_cat {
        println!("CAT {cat}: n={n} both={b} answer={a}");
    }
    println!(
        "TOTAL n={} both_in_pack={both} answer_in_pack={answer} reach={reach} avg_pack={:.1}facts/{:.0}tok",
        CASES.len(),
        pack_facts as f64 / CASES.len() as f64,
        pack_tokens as f64 / CASES.len() as f64,
    );
}
