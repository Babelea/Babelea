//! Reader pack export (cycle 6, SPEC §9.6): production-store
//! packs for a representative question set — English production
//! questions, Japanese questions, and two-hop composition
//! questions — exported as JSONL prompts for the reader model
//! (gpt-oss-20b via Groq on the Pi, `bench/run_groq_full_on_pi.py`
//! conditions: reasoning_effort=low, temperature 0). This checks
//! the reader still answers grounded from the small packs the
//! pack-precision cycles produced (~215–250 tokens), including
//! quoting materialized composition conclusions.
//!
//! Prompt form is the reader bench's V0 container (instruction +
//! Evidence label + serialized pack decoded to text + Question),
//! so results are comparable with the recorded bench. Pack config
//! is the production default with the ingest day as reference day
//! (as `two_hop` / `pack_precision prod`).
//!
//! Usage: `cargo run --release --example reader_pack_export --
//! <statements.txt> <aliases.jsonl> <out.jsonl>`

#[path = "shared/alias_file.rs"]
mod alias_file;

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::ingest_with_aliases;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::serialize::serialize;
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

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

/// (category, question, gold answer substring). Gold facts are
/// verified in the batch-3 store by the japanese_gate /
/// pack_precision / two_hop measurement sets these are drawn from.
const QUESTIONS: [(&str, &str, &str); 17] = [
    ("en-prod", "What is the capital of France?", "Paris"),
    (
        "en-prod",
        "What is the official language of Japan?",
        "Japanese",
    ),
    ("en-prod", "Where was Karl Marx born?", "Trier"),
    ("en-prod", "What is the capital of Germany?", "Berlin"),
    ("en-prod", "Where was Isaac Newton born?", "Woolsthorpe"),
    ("en-prod", "What is the capital of Italy?", "Rome"),
    ("ja", "フランスの首都は？", "Paris"),
    ("ja", "アインシュタインはどこで生まれた？", "Ulm"),
    ("ja", "日本の公用語は？", "Japanese"),
    ("ja", "ロシアの首都は？", "Moscow"),
    ("ja", "カール・マルクスはどこで生まれた？", "Trier"),
    ("ja", "エジプトの首都は？", "Cairo"),
    (
        "two-hop",
        "What is the capital of the country Vladimir Putin is a citizen of?",
        "Moscow",
    ),
    (
        "two-hop",
        "Where was the creator of Linux born?",
        "Helsinki",
    ),
    (
        "two-hop",
        "What is the capital of the country of origin of pizza?",
        "Rome",
    ),
    (
        "two-hop",
        "In which country was Barack Obama born?",
        "United States",
    ),
    // Unrelated: the gate must pack nothing; a grounded reader
    // has no evidence and must not invent an answer.
    ("unrelated", "How do I bake a chocolate cake?", ""),
];

const INSTRUCTION: &str =
    "Answer using only the evidence below. Reply with only the name of the answer, nothing else.";

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 3 {
        eprintln!("usage: reader_pack_export <statements.txt> <aliases.jsonl> <out.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(&args[0]).unwrap();
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();
    let aliases = alias_file::read_aliases(&args[1]);
    let base = today();
    let mut store = Store::new();
    let mut index = Index::new();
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
    let cfg = PackConfig {
        reference_day: Some(base),
        ..PackConfig::default()
    };
    let mut rows = Vec::new();
    for (i, (cat, q, gold)) in QUESTIONS.iter().enumerate() {
        let qt = tok.encode_text(q);
        let (scored, _seeds) = candidates_for_query(&store, &index, &tok, q, &[], 64);
        let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
        let pack_text = tok.decode(&serialize(&store, &packed, tok.delimiter()));
        let prompt = format!("{INSTRUCTION}\n\nEvidence:\n{pack_text}\n\nQuestion: {q}\nAnswer:");
        println!(
            "{cat:10} pack={:2} tok={:3} gold_in_pack={} | {q}",
            packed.facts.len(),
            packed.total_tokens,
            !gold.is_empty() && pack_text.contains(gold),
        );
        rows.push(format!(
            "{{\"id\":{},\"category\":\"{}\",\"condition\":\"babelea\",\"gold\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"prompt\":\"{}\"}}",
            i,
            json_escape(cat),
            json_escape(gold),
            packed.facts.len(),
            packed.total_tokens,
            json_escape(&prompt),
        ));
    }
    std::fs::write(&args[2], rows.join("\n") + "\n").unwrap();
    println!("wrote {} rows to {}", rows.len(), args[2]);
}
