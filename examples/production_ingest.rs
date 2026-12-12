//! Production-library measurement: ingest a statements file (one
//! atomic statement per line, produced by `tools/wikidata_fetch.py`)
//! through the ordinary write-time pipeline and report throughput,
//! storage, and supersession counts; then run sample queries from a
//! queries file (one per line) through retrieve -> gate -> bridge ->
//! pack and print each pack decoded to text.
//!
//! Usage: `cargo run --example production_ingest -- <statements.txt> [queries.txt] [pack_id] [aliases.jsonl]`
//!
//! Sample packs are built with the ingest day as the pack
//! reference day (SPEC §11.6 validity priority).
//!
//! With an alias sidecar as the fourth argument (SPEC §11.7),
//! statements are ingested through `ingest_with_aliases`,
//! registering the Japanese labels of each statement's entities
//! in the index surface.

#[path = "shared/alias_file.rs"]
mod alias_file;

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_with_aliases};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query, content_query_tokens, content_score};
use babelea::store::Store;
use babelea::tokenizer::{NaiveTokenizer, O200kTokenizer, Tokenizer};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

fn run<T: Tokenizer>(
    tok: &T,
    statements_path: &str,
    queries_path: Option<&str>,
    pack_id: &str,
    aliases_path: Option<&str>,
) {
    let text = std::fs::read_to_string(statements_path).unwrap_or_else(|e| {
        eprintln!("cannot read {statements_path}: {e}");
        std::process::exit(1);
    });
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();
    let aliases: Option<Vec<Vec<(String, String)>>> =
        aliases_path.map(|p| alias_file::read_aliases(p));
    if let Some(all) = &aliases {
        println!(
            "METRIC alias_lines={} alias_pairs={}",
            all.len(),
            all.iter().map(|p| p.len()).sum::<usize>()
        );
    }

    let mut store = Store::new();
    let mut index = Index::new();
    let base = today();
    let mut zero_fact_lines = 0usize;
    let mut multi_fact_lines = 0usize;
    let mut returned_ids = 0usize;

    let t0 = Instant::now();
    for (i, line) in lines.iter().enumerate() {
        let ids = match &aliases {
            Some(all) => ingest_with_aliases(
                &mut store,
                &mut index,
                &SentenceAtomizer,
                tok,
                line,
                &all.get(i).cloned().unwrap_or_default(),
                pack_id,
                base,
            ),
            None => ingest(
                &mut store,
                &mut index,
                &SentenceAtomizer,
                tok,
                line,
                pack_id,
                base,
            ),
        };
        returned_ids += ids.len();
        match ids.len() {
            0 => zero_fact_lines += 1,
            1 => {}
            _ => multi_fact_lines += 1,
        }
    }
    let ingest_secs = t0.elapsed().as_secs_f64();

    let total_facts = store.len();
    let active_facts = store.active_facts().count();
    let superseded = total_facts - active_facts;
    // The store exposes iteration over active facts; token payload is
    // reported for those (superseded facts remain in the store but are
    // never served, and the store API does not iterate them).
    let stored_tokens_all: usize = store.active_facts().map(|f| f.token_len()).sum();
    let entity_mentions: usize = store.active_facts().map(|f| f.entities.len()).sum();

    println!("tokenizer: {}", tok.id());
    println!("METRIC statements_in={}", lines.len());
    println!("METRIC fact_ids_returned={returned_ids}");
    println!("METRIC distinct_facts_stored={total_facts}");
    println!("METRIC active_facts={active_facts}");
    println!("METRIC superseded_facts={superseded}");
    println!("METRIC zero_fact_lines={zero_fact_lines}");
    println!("METRIC multi_fact_lines={multi_fact_lines}");
    println!("METRIC ingest_seconds={ingest_secs:.3}");
    println!(
        "METRIC statements_per_second={:.1}",
        lines.len() as f64 / ingest_secs
    );
    println!(
        "METRIC facts_per_second={:.1}",
        total_facts as f64 / ingest_secs
    );
    println!("METRIC active_stored_tokens={stored_tokens_all}");
    println!(
        "METRIC avg_tokens_per_active_fact={:.2}",
        stored_tokens_all as f64 / active_facts.max(1) as f64
    );
    println!(
        "METRIC token_payload_bytes_u32={}",
        stored_tokens_all * 4
    );
    println!("METRIC entity_mentions_active={entity_mentions}");
    println!("METRIC statements_file_bytes={}", text.len());

    if let Some(qp) = queries_path {
        let qtext = std::fs::read_to_string(qp).unwrap_or_else(|e| {
            eprintln!("cannot read {qp}: {e}");
            std::process::exit(1);
        });
        let cfg = PackConfig {
            reference_day: Some(base),
            ..PackConfig::default()
        };
        for query in qtext.lines().filter(|l| !l.trim().is_empty()) {
            let query_tokens = tok.encode_text(query);
            let (scored, _seeds) =
                candidates_for_query(&store, &index, tok, query, &[], 64);
            let top = scored.first().map(|(_, s)| *s).unwrap_or(0.0);
            let packed = pack(&store, &index, tok, &query_tokens, &scored, &cfg);
            let content_q = content_query_tokens(tok, &query_tokens);
            let gate_top = scored
                .iter()
                .filter_map(|(id, _)| store.get(*id))
                .filter(|f| f.superseded_by.is_none())
                .map(|f| content_score(&index, f, &content_q))
                .fold(0.0f64, f64::max);
            println!("\nQUERY {query}");
            println!(
                "  top_seed_score={top:.2} gate_content_score={gate_top:.2} gate_threshold={} pack_facts={} pack_tokens={}",
                cfg.min_top_score,
                packed.facts.len(),
                packed.total_tokens
            );
            // Scores for display: rebuild a lookup from `scored`.
            for id in &packed.facts {
                let s = scored
                    .iter()
                    .find(|(fid, _)| fid == id)
                    .map(|(_, s)| *s)
                    .unwrap_or(0.0);
                if let Some(f) = store.get(*id) {
                    println!("  [{s:6.2}] {}", tok.decode(&f.block.tokens));
                }
            }
        }
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        eprintln!("usage: production_ingest <statements.txt> [queries.txt] [pack_id] [aliases.jsonl]");
        std::process::exit(2);
    }
    let queries = args.get(1).map(|s| s.as_str());
    let pack_id = args.get(2).map(|s| s.as_str()).unwrap_or("wikidata-batch-001");
    let aliases = args.get(3).map(|s| s.as_str());
    match O200kTokenizer::try_new() {
        Some(tok) => run(&tok, &args[0], queries, pack_id, aliases),
        None => {
            eprintln!("warning: o200k_base failed to load; falling back to NaiveTokenizer");
            run(&NaiveTokenizer, &args[0], queries, pack_id, aliases)
        }
    }
}
