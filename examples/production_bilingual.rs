//! Cross-lingual measurement (SPEC §11.7): ingest the production
//! statements twice — once plain, once with the Japanese alias
//! sidecar registered at write time — and run a Japanese query set
//! (whose English equivalents are verified against this store)
//! through retrieve -> bridge -> pack on both stores. Reports, per
//! query, the pack size and whether the gold fact is in the pack,
//! before vs after. English relevant/unrelated sets (the
//! production_gate lists) are re-run on the alias store to confirm
//! the English side is unchanged, and Japanese unrelated queries
//! must pack nothing on either store.
//!
//! Usage: `cargo run --release --example production_bilingual -- <statements.txt> <aliases.jsonl>`

#[path = "shared/alias_file.rs"]
mod alias_file;

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_with_aliases};
use babelea::pack::{pack, Pack, PackConfig};
use babelea::retrieve::{candidates_for_query, retrieve};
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

/// Japanese queries whose gold facts are in the batch-2 store;
/// gold = substrings that must all appear in one packed fact.
const JA_RELEVANT: [(&str, [&str; 2]); 11] = [
    ("オディシャ州の首都は？", ["capital of Odisha is", "Bhubaneswar"]),
    ("アインシュタインはどこで生まれた？", ["Einstein was born in", "Ulm"]),
    ("アインシュタインはいつ生まれた？", ["Einstein was born on", "1879"]),
    ("フランスの首都は？", ["capital of France is", "Paris"]),
    ("フランスの公用語は？", ["official language of France is", "French"]),
    ("ドイツの首都は？", ["capital of Germany is", "Berlin"]),
    ("カール・マルクスはどこで生まれた？", ["Karl Marx was born in", "Trier"]),
    ("日本の首都は？", ["capital of Japan is", "Tokyo"]),
    ("アイザック・ニュートンの職業は？", ["Newton's occupation is", ""]),
    ("イタリアの首都は？", ["capital of Italy is", "Rome"]),
    ("オリッサ州の首都は？", ["capital of Odisha is", "Bhubaneswar"]),
];

/// Japanese queries with no facts in an encyclopedic store: any
/// pack is gate leakage.
const JA_UNRELATED: [&str; 3] = [
    "チョコレートケーキの作り方は？",
    "自転車のタイヤはどうやって交換する？",
    "ギターを上手に弾くコツは？",
];

/// The production_gate English sets, re-run on the alias store.
const EN_RELEVANT: [&str; 14] = [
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

const EN_UNRELATED: [&str; 10] = [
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

fn run_query<T: Tokenizer>(
    tok: &T,
    store: &Store,
    index: &Index,
    query: &str,
    cfg: &PackConfig,
) -> Pack {
    let qt = tok.encode_text(query);
    let (scored, _seeds) = candidates_for_query(store, index, tok, query, &[], 64);
    pack(store, index, tok, &qt, &scored, cfg)
}

fn gold_in_pack<T: Tokenizer>(tok: &T, store: &Store, p: &Pack, gold: &[&str]) -> bool {
    p.facts.iter().filter_map(|id| store.get(*id)).any(|f| {
        let text = tok.decode(&f.block.tokens);
        gold.iter().filter(|g| !g.is_empty()).all(|g| text.contains(g))
    })
}

/// Rank (0-based) of the first gold-matching fact in the full
/// retrieval list, or None if it is not retrieved at all. Packing
/// only sees the top 64 seeds plus bridge facts, so a gold fact
/// ranked below that can be retrieved yet never packed.
fn gold_rank<T: Tokenizer>(
    tok: &T,
    store: &Store,
    index: &Index,
    query: &str,
    gold: &[&str],
) -> Option<usize> {
    let qt = tok.encode_text(query);
    let scored = retrieve(index, store, &qt, usize::MAX);
    scored.iter().position(|(id, _)| {
        store.get(*id).map(|f| {
            let text = tok.decode(&f.block.tokens);
            gold.iter().filter(|g| !g.is_empty()).all(|g| text.contains(g))
        }) == Some(true)
    })
}

fn build_store<T: Tokenizer>(
    tok: &T,
    lines: &[&str],
    aliases: Option<&[Vec<(String, String)>]>,
    base: Day,
) -> (Store, Index) {
    let mut store = Store::new();
    let mut index = Index::new();
    for (i, line) in lines.iter().enumerate() {
        match aliases {
            Some(all) => {
                let pairs = all.get(i).cloned().unwrap_or_default();
                ingest_with_aliases(
                    &mut store,
                    &mut index,
                    &SentenceAtomizer,
                    tok,
                    line,
                    &pairs,
                    "wikidata",
                    base,
                );
            }
            None => {
                ingest(
                    &mut store,
                    &mut index,
                    &SentenceAtomizer,
                    tok,
                    line,
                    "wikidata",
                    base,
                );
            }
        }
    }
    (store, index)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 2 {
        eprintln!("usage: production_bilingual <statements.txt> <aliases.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(&args[0]).unwrap_or_else(|e| {
        eprintln!("cannot read {}: {e}", args[0]);
        std::process::exit(1);
    });
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();
    let aliases = alias_file::read_aliases(&args[1]);
    println!(
        "statements={} alias_lines={} alias_pairs={}",
        lines.len(),
        aliases.len(),
        aliases.iter().map(|p| p.len()).sum::<usize>()
    );
    let base = today();
    let (plain_store, plain_index) = build_store(&tok, &lines, None, base);
    let (alias_store, alias_index) = build_store(&tok, &lines, Some(&aliases), base);
    for (label, store) in [("plain", &plain_store), ("alias", &alias_store)] {
        let alias_tokens: usize = store
            .active_facts()
            .map(|f| f.surface_tokens.len() - f.block.tokens.len())
            .sum();
        println!(
            "store[{label}]: facts={} active={} alias_tokens_registered={alias_tokens}",
            store.len(),
            store.active_facts().count()
        );
    }

    let cfg = PackConfig::default();
    let mut before_ok = 0usize;
    let mut after_ok = 0usize;
    println!("\nJAPANESE RELEVANT (gold in pack: before -> after)");
    for (q, gold) in JA_RELEVANT {
        let pb = run_query(&tok, &plain_store, &plain_index, q, &cfg);
        let pa = run_query(&tok, &alias_store, &alias_index, q, &cfg);
        let gb = gold_in_pack(&tok, &plain_store, &pb, &gold);
        let ga = gold_in_pack(&tok, &alias_store, &pa, &gold);
        before_ok += gb as usize;
        after_ok += ga as usize;
        let rank = |r: Option<usize>| r.map(|n| n.to_string()).unwrap_or_else(|| "-".into());
        println!(
            "  pack {:3} -> {:3}   gold {} -> {}   gold_rank {} -> {}   {q}",
            pb.facts.len(),
            pa.facts.len(),
            if gb { "YES" } else { "no" },
            if ga { "YES" } else { "no" },
            rank(gold_rank(&tok, &plain_store, &plain_index, q, &gold)),
            rank(gold_rank(&tok, &alias_store, &alias_index, q, &gold)),
        );
    }
    println!(
        "JAPANESE RELEVANT gold: {before_ok}/{} -> {after_ok}/{}",
        JA_RELEVANT.len(),
        JA_RELEVANT.len()
    );

    println!("\nJAPANESE UNRELATED (pack must be empty)");
    for q in JA_UNRELATED {
        let pb = run_query(&tok, &plain_store, &plain_index, q, &cfg);
        let pa = run_query(&tok, &alias_store, &alias_index, q, &cfg);
        println!("  pack {:3} -> {:3}   {q}", pb.facts.len(), pa.facts.len());
    }

    let en_rel = EN_RELEVANT
        .iter()
        .filter(|q| !run_query(&tok, &alias_store, &alias_index, q, &cfg).facts.is_empty())
        .count();
    let en_leak = EN_UNRELATED
        .iter()
        .filter(|q| !run_query(&tok, &alias_store, &alias_index, q, &cfg).facts.is_empty())
        .count();
    println!("\nENGLISH on alias store: relevant packs {en_rel}/{} non-empty, unrelated leaks {en_leak}/{}", EN_RELEVANT.len(), EN_UNRELATED.len());
}
