//! Production patch replacement measurement (SPEC §11): the
//! production library is updated by *replacing* a patch, never by
//! accumulating batches. This example ingests the old patch's
//! statements, then the new patch's statements, then removes the
//! old patch by batch id (`ingest::remove_patch`) and verifies the
//! resulting store is identical in counts to a fresh store holding
//! only the new patch. Sample queries run against the patched store.
//!
//! Usage: `cargo run --release --example production_patch -- \
//!   <old_statements.txt> <new_statements.txt> [queries.txt] \
//!   [old_pack_id] [new_pack_id]`
//!
//! Sample packs are built with the ingest day as the pack
//! reference day (SPEC §11.6 validity priority).

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, remove_patch};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query, content_query_tokens, content_score};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

const OLD_PACK: &str = "wikidata-batch-001";
const NEW_PACK: &str = "wikidata-batch-002";

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

fn ingest_file(
    store: &mut Store,
    index: &mut Index,
    tok: &O200kTokenizer,
    path: &str,
    pack: &str,
    base: Day,
) -> (usize, f64) {
    let text = std::fs::read_to_string(path).unwrap_or_else(|e| {
        eprintln!("cannot read {path}: {e}");
        std::process::exit(1);
    });
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();
    let t0 = Instant::now();
    for line in &lines {
        ingest(store, index, &SentenceAtomizer, tok, line, pack, base);
    }
    (lines.len(), t0.elapsed().as_secs_f64())
}

fn report(label: &str, store: &Store) {
    let total = store.len();
    let active = store.active_facts().count();
    let tokens: usize = store.active_facts().map(|f| f.token_len()).sum();
    println!(
        "METRIC {label}_facts={total} {label}_active={active} \
         {label}_superseded={} {label}_active_tokens={tokens}",
        total - active
    );
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 2 {
        eprintln!(
            "usage: production_patch <old_statements> <new_statements> [queries] [old_pack] [new_pack]"
        );
        std::process::exit(2);
    }
    let old_pack = args.get(3).map(|s| s.as_str()).unwrap_or(OLD_PACK);
    let new_pack = args.get(4).map(|s| s.as_str()).unwrap_or(NEW_PACK);
    let tok = O200kTokenizer::new();
    let base = today();
    let mut store = Store::new();
    let mut index = Index::new();

    let (old_lines, old_secs) = ingest_file(&mut store, &mut index, &tok, &args[0], old_pack, base);
    println!("METRIC old_statements={old_lines} old_ingest_seconds={old_secs:.3}");
    report("old_patch", &store);

    let (new_lines, new_secs) = ingest_file(&mut store, &mut index, &tok, &args[1], new_pack, base);
    println!("METRIC new_statements={new_lines} new_ingest_seconds={new_secs:.3}");
    report("mixed_transient", &store);

    let t0 = Instant::now();
    let removed = remove_patch(&mut store, &mut index, old_pack, &tok, base);
    println!(
        "METRIC removed_old_patch_facts={removed} remove_seconds={:.3}",
        t0.elapsed().as_secs_f64()
    );
    report("current_patch", &store);
    println!(
        "METRIC old_pack_facts_remaining={}",
        store.pack_fact_ids(old_pack).len()
    );

    // Cross-check: a fresh store with only the new patch must match
    // the patched store in every count.
    let mut fresh = Store::new();
    let mut fresh_index = Index::new();
    ingest_file(&mut fresh, &mut fresh_index, &tok, &args[1], new_pack, base);
    report("fresh_new_patch", &fresh);
    let patched_tokens: usize = store.active_facts().map(|f| f.token_len()).sum();
    let fresh_tokens: usize = fresh.active_facts().map(|f| f.token_len()).sum();
    println!(
        "METRIC patched_equals_fresh={}",
        store.len() == fresh.len()
            && store.active_facts().count() == fresh.active_facts().count()
            && patched_tokens == fresh_tokens
            && index.doc_count == fresh_index.doc_count
    );

    if let Some(qp) = args.get(2) {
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
                candidates_for_query(&store, &index, &tok, query, &[], 64);
            let top = scored.first().map(|(_, s)| *s).unwrap_or(0.0);
            let cq = content_query_tokens(&tok, &query_tokens);
            let gate_top = scored
                .iter()
                .filter_map(|(id, _)| store.get(*id))
                .filter(|f| f.superseded_by.is_none())
                .map(|f| content_score(&index, f, &cq))
                .fold(0.0f64, f64::max);
            let packed = pack(&store, &index, &tok, &query_tokens, &scored, &cfg);
            println!("\nQUERY {query}");
            println!(
                "  top_seed_score={top:.2} gate_content_score={gate_top:.2} gate_threshold={} pack_facts={} pack_tokens={}",
                cfg.min_top_score,
                packed.facts.len(),
                packed.total_tokens
            );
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
