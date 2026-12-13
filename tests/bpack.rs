//! Integration tests for `.bpack` v1 binary format, POSIX mmap loader,
//! Block-Max WAND exact top-K pruning, facet_mask isolation, `.btomb`
//! sidecar tombstones, and CSR relation graph lookups.

use babelea::atomize::SentenceAtomizer;
use babelea::bpack::{write_bpack, Bpack, BuildOptions, Tombstone};
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_with_title};
use babelea::retrieve::score;
use babelea::store::Store;
use babelea::tokenizer::{NaiveTokenizer, Tokenizer};
use std::collections::HashSet;

fn temp_path(name: &str) -> std::path::PathBuf {
    let mut p = std::env::temp_dir();
    p.push(format!("babelea_test_{}_{}", std::process::id(), name));
    p
}

#[test]
fn roundtrip_mmap_and_checksum_validation() {
    let tok = NaiveTokenizer;
    let mut store = Store::new();
    let mut index = Index::new();

    ingest_with_title(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "Albert Einstein was born in Ulm on 1879-03-14. Ulm is located in Germany.",
        "wikidata",
        "Albert Einstein",
        20_000,
    );
    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "Rust Arc::try_unwrap returns the inner value when the strong count is one.",
        "rust-std",
        20_000,
    );

    let path = temp_path("roundtrip.bpack");
    let written = write_bpack(&path, &store, &index, &tok, &BuildOptions::default())
        .expect("write_bpack failed");
    assert!(written >= 64);

    let pack = Bpack::open(&path).expect("mmap open failed");
    assert!(pack.verify_tokenizer(&tok));
    assert_eq!(pack.num_facts() as usize, store.len());
    assert_eq!(pack.doc_count(), index.doc_count);

    // Every fact's tokens and surprisal match in-memory store/index exactly.
    for dense_id in 0..pack.num_facts() {
        let meta = pack.fact_meta(dense_id).unwrap();
        let orig = store.get(meta.fact_id_hash).expect("missing fact in store");
        assert_eq!(pack.fact_tokens(dense_id), orig.block.tokens);
        assert_eq!(pack.fact_title(dense_id), orig.source.title.as_deref());
    }

    // Corrupting 1 byte must fail checksum verification.
    let mut corrupted = std::fs::read(&path).unwrap();
    let last = corrupted.len() - 1;
    corrupted[last] ^= 0xff;
    assert!(Bpack::from_bytes(corrupted).is_err());

    let _ = std::fs::remove_file(&path);
}

#[test]
fn block_max_wand_exact_match_and_block_skipping() {
    let tok = NaiveTokenizer;
    let mut store = Store::new();
    let mut index = Index::new();

    // Build a 1,500-fact corpus (>11 blocks of 128) with common filler terms and
    // a few high-surprisal target facts scattered across blocks.
    let mut corpus = String::new();
    for i in 0..1500 {
        if i == 5 || i == 17 || i == 42 || i == 612 || i == 1100 || i == 1337 {
            corpus.push_str(&format!(
                "System component{i} handles quantum mutex deadlock recovery safely. "
            ));
        } else if i % 5 == 0 {
            corpus.push_str(&format!(
                "System module{i} handles standard network packet routing quickly. "
            ));
        } else {
            corpus.push_str(&format!(
                "System record{i} stores routine telemetry counter value {i}. "
            ));
        }
    }

    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        &corpus,
        "bench-pack",
        20_000,
    );

    let path = temp_path("wand_exact.bpack");
    write_bpack(&path, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let pack = Bpack::open(&path).unwrap();

    let query = "System handles quantum mutex deadlock recovery";
    let q_tokens = tok.encode_text(query);
    let top_k = 5;

    let (hits, stats) = pack.search_block_max_wand(&q_tokens, None, None, top_k);
    assert_eq!(hits.len(), top_k);

    // Brute-force ground truth from in-memory Store + Index.
    let mut brute: Vec<(u64, f64)> = store
        .active_facts()
        .map(|f| (f.id, score(&index, f, &q_tokens)))
        .filter(|&(_, s)| s > 0.0)
        .collect();
    brute.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap()
            .then_with(|| a.0.cmp(&b.0))
    });
    brute.truncate(top_k);

    assert_eq!(hits.len(), brute.len());
    for (h, &(bf_id, bf_score)) in hits.iter().zip(brute.iter()) {
        assert_eq!(h.fact_id, bf_id, "top-K fact id mismatch");
        assert!(
            (h.score - bf_score).abs() < 1e-6,
            "score mismatch: {} vs {}",
            h.score,
            bf_score
        );
    }

    // Verify Block-Max WAND actually pruned blocks and scored far fewer docs than 1,500.
    assert!(
        stats.blocks_skipped > 0,
        "expected Block-Max WAND to skip blocks, stats={stats:?}"
    );
    assert!(
        stats.docs_scored < 300,
        "expected significant pruning vs 1500 docs, scored={}",
        stats.docs_scored
    );

    let _ = std::fs::remove_file(&path);
}

#[test]
fn facet_mask_isolates_mixed_packs_and_tombstone_removes_patch() {
    let tok = NaiveTokenizer;
    let mut store = Store::new();
    let mut index = Index::new();

    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "C strlcpy copies a null-terminated string safely into a fixed buffer.",
        "c-musl",
        20_000,
    );
    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "Rust str copy slice copies bytes into a fixed buffer without null terminator.",
        "rust-std",
        20_000,
    );
    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "Paris is the capital of France and sits on the Seine river.",
        "wikidata",
        20_000,
    );

    let path = temp_path("facets.bpack");
    write_bpack(&path, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let pack = Bpack::open(&path).unwrap();

    let c_mask = pack.facet_mask_for_pack("c-musl").expect("c-musl facet");
    let rust_mask = pack.facet_mask_for_pack("rust-std").expect("rust-std facet");
    assert_ne!(c_mask, rust_mask);

    let q = tok.encode_text("copies string into fixed buffer");

    // Unfiltered returns both c-musl and rust-std facts.
    let (all_hits, _) = pack.search_block_max_wand(&q, None, None, 10);
    assert!(all_hits.len() >= 2);

    // Filtered to c-musl returns zero foreign facts.
    let (c_hits, _) = pack.search_block_max_wand(&q, Some(c_mask), None, 10);
    assert!(!c_hits.is_empty());
    for h in &c_hits {
        let meta = pack.fact_meta(h.dense_id).unwrap();
        assert_ne!(meta.facet_mask & c_mask, 0);
        assert_eq!(meta.facet_mask & rust_mask, 0);
    }

    // Sidecar .btomb removes c-musl non-destructively and survives save/load.
    let mut tomb = Tombstone::new(pack.num_facts());
    let masked = tomb.mask_out_facet(&pack, c_mask);
    assert!(masked >= 1);
    let tomb_path = temp_path("facets.btomb");
    tomb.save_to_path(&tomb_path).unwrap();
    let loaded_tomb = Tombstone::load_from_path(&tomb_path).unwrap();
    assert_eq!(loaded_tomb.dead_count(), masked);

    let (after_remove, _) = pack.search_block_max_wand(&q, None, Some(&loaded_tomb), 10);
    let hit_ids: HashSet<u32> = after_remove.iter().map(|h| h.dense_id).collect();
    for h in &c_hits {
        assert!(
            !hit_ids.contains(&h.dense_id),
            "tombstoned fact leaked into search"
        );
    }

    let _ = std::fs::remove_file(&path);
    let _ = std::fs::remove_file(&tomb_path);
}

#[test]
fn relation_graph_csr_bidirectional_lookup() {
    let tok = NaiveTokenizer;
    let mut store = Store::new();
    let mut index = Index::new();

    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "Albert Einstein was born in Ulm. Ulm is located in Germany.",
        "wikidata",
        20_000,
    );

    let path = temp_path("relations.bpack");
    write_bpack(&path, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let pack = Bpack::open(&path).unwrap();

    let ulm_edges = pack.relation_edges("Ulm");
    assert!(
        ulm_edges.iter().any(|e| e.direction == 0),
        "expected outgoing edge from Ulm (LocatedIn Germany)"
    );
    assert!(
        ulm_edges.iter().any(|e| e.direction == 1),
        "expected incoming edge to Ulm (Albert Einstein BornIn Ulm)"
    );

    let _ = std::fs::remove_file(&path);
}
