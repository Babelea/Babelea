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


#[test]
fn v1_backward_compat_and_v2_u24_arena_and_separated_skip_wand_parity() {
    use babelea::bpack::{write_bpack_v1, BPACK_VERSION, BPACK_VERSION_V1};
    use babelea::tokenizer::O200kTokenizer;

    let tok = O200kTokenizer::new();
    let mut store = Store::new();
    let mut index = Index::new();

    let mut corpus = String::new();
    for i in 0..2500 {
        if i == 11 || i == 93 || i == 340 || i == 999 || i == 1750 || i == 2412 {
            corpus.push_str(&format!(
                "Shard node{i} coordinates distributed Raft consensus lease renewal. "
            ));
        } else if i % 4 == 0 {
            corpus.push_str(&format!(
                "Shard worker{i} processes routine background checkpoint batch {i}. "
            ));
        } else {
            corpus.push_str(&format!(
                "Shard metric{i} records periodic latency histogram sample {i}. "
            ));
        }
    }

    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        &corpus,
        "raft-cluster",
        20_100,
    );

    let p_v1 = temp_path("parity_v1.bpack");
    let p_v2 = temp_path("parity_v2.bpack");
    let bytes_v1 = write_bpack_v1(&p_v1, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let bytes_v2 = write_bpack(&p_v2, &store, &index, &tok, &BuildOptions::default()).unwrap();

    let pack_v1 = Bpack::open(&p_v1).unwrap();
    let pack_v2 = Bpack::open(&p_v2).unwrap();

    assert_eq!(pack_v1.version(), BPACK_VERSION_V1);
    assert!(!pack_v1.is_u24_arena());
    assert!(!pack_v1.has_separated_skip());
    assert!(!pack_v1.has_phonetic_index());
    assert!(!pack_v1.has_content_bloom());

    assert_eq!(pack_v2.version(), BPACK_VERSION);
    assert!(pack_v2.is_u24_arena(), "o200k_base tokens fit in u24 arena");
    assert!(pack_v2.has_separated_skip());
    assert!(pack_v2.has_phonetic_index());
    assert!(pack_v2.has_content_bloom());
    let arena_v1 = pack_v1.token_arena_byte_len();
    let arena_v2 = pack_v2.token_arena_byte_len();
    let total_toks = arena_v1 / 4;
    assert_eq!(
        arena_v2,
        total_toks * 3 + 1,
        "u24 TokenArena must shrink token storage by 25% ({arena_v2} vs {arena_v1}; files {bytes_v2} vs {bytes_v1})"
    );

    // Every fact's decoded TokenBlock matches identically across v1 and v2.
    assert_eq!(pack_v1.num_facts(), pack_v2.num_facts());
    for d in 0..pack_v2.num_facts() {
        assert_eq!(pack_v1.fact_tokens(d), pack_v2.fact_tokens(d));
    }

    // Exact Top-K WAND parity and block-skip parity across multi-term queries.
    for query in [
        "Shard coordinates distributed Raft consensus lease renewal",
        "Shard worker processes background checkpoint",
        "periodic latency histogram sample 1234",
    ] {
        let qt = tok.encode_text(query);
        let (h1, s1) = pack_v1.search_block_max_wand(&qt, None, None, 8);
        let (h2, s2) = pack_v2.search_block_max_wand(&qt, None, None, 8);
        assert_eq!(h1.len(), h2.len());
        for (a, b) in h1.iter().zip(h2.iter()) {
            assert_eq!(a.dense_id, b.dense_id);
            assert_eq!(a.fact_id, b.fact_id);
            assert!((a.score - b.score).abs() < 1e-9);
        }
        assert_eq!(s1.docs_scored, s2.docs_scored);
        assert!(s2.blocks_skipped > 0);
    }

    pack_v1.verify_integrity().unwrap();
    pack_v2.verify_integrity().unwrap();

    let _ = std::fs::remove_file(&p_v1);
    let _ = std::fs::remove_file(&p_v2);
}

#[test]
fn v2_o1_header_validation_on_mmap_open_and_explicit_verify_integrity() {
    use babelea::tokenizer::O200kTokenizer;

    let tok = O200kTokenizer::new();
    let mut store = Store::new();
    let mut index = Index::new();
    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "AegisDB replicates WAL segments synchronously across three availability zones.",
        "aegis",
        20_100,
    );

    let path = temp_path("o1_crc_v2.bpack");
    write_bpack(&path, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let orig = std::fs::read(&path).unwrap();

    // 1) Corrupting header or section directory fails Bpack::open in O(1).
    let mut bad_hdr = orig.clone();
    bad_hdr[24] ^= 0x01;
    let p_bad_hdr = temp_path("o1_bad_hdr.bpack");
    std::fs::write(&p_bad_hdr, &bad_hdr).unwrap();
    assert!(Bpack::open(&p_bad_hdr).is_err());

    let mut bad_dir = orig.clone();
    bad_dir[72] ^= 0x01;
    let p_bad_dir = temp_path("o1_bad_dir.bpack");
    std::fs::write(&p_bad_dir, &bad_dir).unwrap();
    assert!(Bpack::open(&p_bad_dir).is_err());

    // 2) Appending trailing garbage changes file size and fails O(1) header CRC immediately.
    let mut bad_len = orig.clone();
    bad_len.push(0xaa);
    let p_bad_len = temp_path("o1_bad_len.bpack");
    std::fs::write(&p_bad_len, &bad_len).unwrap();
    assert!(Bpack::open(&p_bad_len).is_err());

    // 3) Flipping a trailing payload byte does not stall mmap Bpack::open,
    //    and explicit verify_integrity() catches it immediately.
    let mut bad_pay = orig;
    let last = bad_pay.len() - 1;
    bad_pay[last] ^= 0xff;
    let p_bad_pay = temp_path("o1_bad_pay.bpack");
    std::fs::write(&p_bad_pay, &bad_pay).unwrap();
    let opened = Bpack::open(&p_bad_pay).expect("O(1) mmap open skips full payload scan");
    assert!(
        opened.verify_integrity().is_err(),
        "verify_integrity must detect 1-byte payload corruption"
    );

    let _ = std::fs::remove_file(&path);
    let _ = std::fs::remove_file(&p_bad_hdr);
    let _ = std::fs::remove_file(&p_bad_dir);
    let _ = std::fs::remove_file(&p_bad_len);
    let _ = std::fs::remove_file(&p_bad_pay);
}

#[test]
fn v2_fact_meta_64b_supports_over_65536_source_packs_and_64bit_spans() {
    use babelea::bpack::FactMetaV2;
    use babelea::fact::TokenBlock;

    assert_eq!(std::mem::size_of::<FactMetaV2>(), 64);

    // Verify 48-bit block_offset helper (> u32::MAX tokens).
    let sample_meta = FactMetaV2 {
        fact_id_hash: 42,
        facet_mask: 1,
        block_off_lo: 0x1234_5678,
        block_off_hi: 0x0003,
        block_len: 12,
        kind_flags: 0,
        title_len: 0,
        source_pack_id: 70_000,
        valid_from: i32::MIN,
        valid_to: i32::MIN,
        recorded_at: 20_000,
        title_off: 0,
        span_start: 5_000_000_000,
        content_bloom_and_span_len: (0x55aa_1122_33u64 << 24) | 128,
    };
    assert_eq!(sample_meta.block_offset(), (3u64 << 32) | 0x1234_5678);
    assert_eq!(sample_meta.span_len(), 128);
    assert_eq!(sample_meta.content_bloom40(), 0x55aa_1122_33);

    // Build a template fact and replicate across 66,000 distinct pack names (> u16::MAX = 65,535)
    // plus one fact with a > 4 GiB source_span on 64-bit targets.
    let tok = NaiveTokenizer;
    let mut tmpl_store = Store::new();
    let mut tmpl_index = Index::new();
    ingest(
        &mut tmpl_store,
        &mut tmpl_index,
        &SentenceAtomizer,
        &tok,
        "Module exports deterministic state entry.",
        "seed",
        20_100,
    );
    let template = tmpl_store.all_facts().next().unwrap().clone();

    let mut store = Store::new();
    let mut index = Index::new();
    for i in 0..66_000u32 {
        let mut f = template.clone();
        f.id = (i as u64) + 1;
        f.block = TokenBlock {
            tokens: vec![100 + (i % 97)],
        };
        f.surface_tokens = f.block.tokens.clone();
        f.source.pack = format!("repo/mod_{i:05}.rs");
        f.source.span = if i == 65_999 && usize::BITS >= 64 {
            (5_000_000_000usize, 5_000_000_064usize)
        } else {
            (0, 16)
        };
        index.add(&f);
        store.insert(f);
    }

    let p = temp_path("over_65k_packs.bpack");
    write_bpack(&p, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let pack = Bpack::open(&p).unwrap();
    assert_eq!(pack.num_facts(), 66_000);
    assert_eq!(pack.facet_names().len(), 66_000);

    // Dense IDs are sorted by FactId (1..=66_000), so dense_id == 65_999 is mod_65999.rs.
    let last_dense = 65_999u32;
    let m2 = pack.fact_meta_v2(last_dense).unwrap();
    assert_eq!(m2.source_pack_id, 65_999);
    assert_eq!(pack.fact_pack_name(last_dense), Some("repo/mod_65999.rs"));
    assert_eq!(pack.fact_pack_name(0), Some("repo/mod_00000.rs"));
    if usize::BITS >= 64 {
        assert_eq!(
            pack.fact_span(last_dense),
            Some((5_000_000_000usize, 5_000_000_064usize))
        );
    }

    let _ = std::fs::remove_file(&p);
}

#[test]
fn v2_write_time_phonetic_section_zero_decode_parity_and_overlay_search() {
    use babelea::overlay::OverlayEngine;
    use babelea::reasoning::{extract_phonetic_tokens, PhoneticBpackIndex};
    use babelea::tokenizer::O200kTokenizer;

    let tok = O200kTokenizer::new();
    let mut store = Store::new();
    let mut index = Index::new();

    let statements = [
        ("The Redis cache eviction policy is allkeys-lru.", "infra"),
        ("Primary PostgreSQL database listens on port 5432.", "infra"),
        ("Gateway rate limit is 1200 requests per minute.", "gateway"),
        ("Staging cluster deploys every Tuesday at 03:00 UTC.", "ops"),
        ("OAuth login session expires after 8 hours.", "auth"),
        ("メトリクスサーバーはポート9090で稼働しています。", "monitoring"),
        ("バックアップのリージョンは東京に配置されています。", "dr"),
    ];
    for (stmt, pack_name) in statements {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            stmt,
            pack_name,
            20_100,
        );
    }

    let path = temp_path("phonetic_v2.bpack");
    write_bpack(&path, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let pack = Bpack::open(&path).unwrap();

    assert!(pack.has_phonetic_index());
    assert!(pack.phonetic_has_katakana());

    let zero_copy_idx = PhoneticBpackIndex::build(&pack, &tok);
    assert!(
        zero_copy_idx.is_zero_copy_section(),
        "v2 Bpack must attach TAG_PHONETIC_INDEX without runtime BPE decoding"
    );
    let in_mem_idx = PhoneticBpackIndex::build_in_memory(&pack, &tok);

    for query in [
        "キャッシュのポリシーは？",
        "データベースのポート番号",
        "レートリミットの上限",
        "ステージングのデプロイ曜日",
        "ログインの有効期限",
        "Where is the metrics server running?",
        "Which backup region is configured?",
    ] {
        let q_phon = extract_phonetic_tokens(query);
        assert!(!q_phon.is_empty(), "expected phonetic tokens for {query}");
        let hits_v2 = zero_copy_idx.search_cross_script(&pack, &q_phon, None, None, 10);
        let hits_mem = in_mem_idx.search_cross_script(&pack, &q_phon, None, None, 10);
        assert!(!hits_v2.is_empty(), "expected cross-script hit for {query}");
        assert_eq!(hits_v2.len(), hits_mem.len(), "hit count mismatch on {query}");
        for (a, b) in hits_v2.iter().zip(hits_mem.iter()) {
            assert_eq!(a.dense_id, b.dense_id);
            assert_eq!(a.fact_id, b.fact_id);
            assert!((a.score - b.score).abs() < 1e-9);
        }
    }

    // Verify OverlayEngine::search uses both precompiled phonetic section and 40-bit content Bloom cleanly.
    let engine = OverlayEngine::open(&path, None).unwrap();
    let (ov_hits, _) = engine.search(&tok, "レートリミットは何件ですか？", &[], None, 5);
    assert!(!ov_hits.is_empty());
    assert!(engine.hit_text(&tok, &ov_hits[0]).contains("1200"));

    // Unrelated particle-only / stopword query returns zero noise hits.
    let (noise_hits, _) = engine.search(&tok, "それは何ですか？", &[], None, 5);
    assert!(noise_hits.is_empty());

    let _ = std::fs::remove_file(&path);
}


#[test]
fn phase2_zero_tokenizer_k_way_merge_bpacks_across_shards_tombstones_and_collisions() {
    use babelea::bpack::{merge_bpacks, BPACK_VERSION};
    use babelea::ingest::{ingest_raw_facts, RawFact};
    use babelea::reasoning::{extract_phonetic_tokens, PhoneticBpackIndex};
    use babelea::tokenizer::O200kTokenizer;

    let tok = O200kTokenizer::new();

    // Shard A (oldest): 2 facts (one will be tombstoned, one will collide with Shard C)
    let mut st_a = Store::new();
    let mut ix_a = Index::new();
    ingest_raw_facts(
        &mut st_a,
        &mut ix_a,
        &tok,
        &[
            RawFact {
                statement: "Deprecated proxy listens on port 8080.".to_string(),
                source_span: (10, 48),
                aliases: vec![],
                title: Some("OldProxy".to_string()),
            },
            RawFact {
                statement: "Shared cache cluster uses allkeys-lru eviction.".to_string(),
                source_span: (100, 147),
                aliases: vec![],
                title: Some("TitleV1".to_string()),
            },
        ],
        "pack_a",
        19_500,
    );
    let p_a = temp_path("p2_shard_a.bpack");
    write_bpack(&p_a, &st_a, &ix_a, &tok, &BuildOptions::default()).unwrap();
    let pack_a = Bpack::open(&p_a).unwrap();

    // Tombstone the "Deprecated proxy" fact in Shard A.
    let mut tomb_a = Tombstone::new(pack_a.num_facts());
    for d in 0..pack_a.num_facts() {
        if tok.decode(&pack_a.fact_tokens(d)).contains("8080") {
            tomb_a.mark_dead(d);
        }
    }
    assert_eq!(tomb_a.dead_count(), 1);

    // Shard B: 70 distinct packs + Katakana fact
    let mut st_b = Store::new();
    let mut ix_b = Index::new();
    for idx in 0..70usize {
        ingest_raw_facts(
            &mut st_b,
            &mut ix_b,
            &tok,
            &[RawFact {
                statement: format!("WorkerShard{idx} handles partition stream {idx}."),
                source_span: (idx * 100, idx * 100 + 40),
                aliases: vec![],
                title: None,
            }],
            &format!("mod_{idx:03}"),
            19_600 + (idx as i64),
        );
    }
    ingest_raw_facts(
        &mut st_b,
        &mut ix_b,
        &tok,
        &[RawFact {
            statement: "メトリクスサーバーはポート9090で監視を提供します。".to_string(),
            source_span: (9000, 9060),
            aliases: vec![],
            title: None,
        }],
        "monitoring",
        19_700,
    );
    let p_b = temp_path("p2_shard_b.bpack");
    write_bpack(&p_b, &st_b, &ix_b, &tok, &BuildOptions::default()).unwrap();
    let pack_b = Bpack::open(&p_b).unwrap();

    // Shard C (newest): collides on "Shared cache cluster uses allkeys-lru eviction." with updated title & recorded_at
    let mut st_c = Store::new();
    let mut ix_c = Index::new();
    ingest_raw_facts(
        &mut st_c,
        &mut ix_c,
        &tok,
        &[RawFact {
            statement: "Shared cache cluster uses allkeys-lru eviction.".to_string(),
            source_span: (500, 547),
            aliases: vec![],
            title: Some("TitleV2Newest".to_string()),
        }],
        "pack_c_new",
        20_200,
    );
    let p_c = temp_path("p2_shard_c.bpack");
    write_bpack(&p_c, &st_c, &ix_c, &tok, &BuildOptions::default()).unwrap();
    let pack_c = Bpack::open(&p_c).unwrap();

    // Pure binary token-space merge without passing ANY Tokenizer!
    let p_merged = temp_path("p2_merged.bpack");
    merge_bpacks(
        &[
            (&pack_a, Some(&tomb_a)),
            (&pack_b, None),
            (&pack_c, None),
        ],
        &p_merged,
        &BuildOptions::default(),
    )
    .unwrap();

    let merged = Bpack::open(&p_merged).unwrap();
    merged.verify_integrity().unwrap();
    assert_eq!(merged.version(), BPACK_VERSION);
    assert!(merged.is_u24_arena());
    assert_eq!(merged.num_facts(), 1 + 71);

    // Tombstoned 8080 fact must be absent.
    let (dead_hits, _) = merged.search_block_max_wand(&tok.encode_text("8080 Deprecated proxy"), None, None, 5);
    for h in &dead_hits {
        assert!(!tok.decode(&merged.fact_tokens(h.dense_id)).contains("8080"));
    }

    // FactId collision must retain Shard C's newest title, pack name, span, and recorded_at.
    let (cache_hits, _) = merged.search_block_max_wand(&tok.encode_text("allkeys-lru eviction"), None, None, 3);
    assert!(!cache_hits.is_empty());
    let top_d = cache_hits[0].dense_id;
    assert_eq!(merged.fact_title(top_d), Some("TitleV2Newest"));
    assert_eq!(merged.fact_pack_name(top_d), Some("pack_c_new"));
    assert_eq!(merged.fact_recorded_day(top_d), Some(20_200));
    assert_eq!(merged.fact_span(top_d), Some((500, 547)));

    // Cross-script TAG_PHONETIC_INDEX works in both directions after binary merge without re-decoding.
    let pidx = PhoneticBpackIndex::build(&merged, &tok);
    assert!(pidx.is_zero_copy_section());
    let ph_hits = pidx.search_cross_script(
        &merged,
        &extract_phonetic_tokens("キャッシュの設定"),
        None,
        None,
        5,
    );
    assert!(!ph_hits.is_empty());
    let ph_hits2 = pidx.search_cross_script(
        &merged,
        &extract_phonetic_tokens("metrics server port"),
        None,
        None,
        5,
    );
    assert!(!ph_hits2.is_empty());

    // Mismatched tokenizer shards must return Err(InvalidData).
    let mut st_naive = Store::new();
    let mut ix_naive = Index::new();
    ingest(
        &mut st_naive,
        &mut ix_naive,
        &SentenceAtomizer,
        &NaiveTokenizer,
        "Naive tokenizer fact.",
        "naive",
        20_000,
    );
    let p_naive = temp_path("p2_naive.bpack");
    write_bpack(&p_naive, &st_naive, &ix_naive, &NaiveTokenizer, &BuildOptions::default()).unwrap();
    let pack_naive = Bpack::open(&p_naive).unwrap();
    let p_bad = temp_path("p2_bad_merge.bpack");
    assert!(merge_bpacks(&[(&merged, None), (&pack_naive, None)], &p_bad, &BuildOptions::default()).is_err());

    let _ = std::fs::remove_file(&p_a);
    let _ = std::fs::remove_file(&p_b);
    let _ = std::fs::remove_file(&p_c);
    let _ = std::fs::remove_file(&p_merged);
    let _ = std::fs::remove_file(&p_naive);
    let _ = std::fs::remove_file(&p_bad);
}

#[test]
fn phase2_overlay_compaction_incurs_zero_base_bpe_decodes_and_preserves_64bit_spans_and_multi_entity_aliases() {
    use babelea::fact::TokenId;
    use babelea::ingest::{ingest_raw_facts, RawFact};
    use babelea::overlay::OverlayEngine;
    use babelea::tokenizer::O200kTokenizer;
    use std::sync::atomic::{AtomicUsize, Ordering};

    struct CountingTokenizer {
        inner: O200kTokenizer,
        decodes: AtomicUsize,
        encodes: AtomicUsize,
    }
    impl Tokenizer for CountingTokenizer {
        fn id(&self) -> &str {
            self.inner.id()
        }
        fn encode_fact(&self, text: &str) -> babelea::fact::TokenBlock {
            self.encodes.fetch_add(1, Ordering::Relaxed);
            self.inner.encode_fact(text)
        }
        fn encode_text(&self, text: &str) -> Vec<TokenId> {
            self.encodes.fetch_add(1, Ordering::Relaxed);
            self.inner.encode_text(text)
        }
        fn decode(&self, tokens: &[TokenId]) -> String {
            self.decodes.fetch_add(1, Ordering::Relaxed);
            self.inner.decode(tokens)
        }
        fn delimiter(&self) -> TokenId {
            self.inner.delimiter()
        }
    }

    let ctok = CountingTokenizer {
        inner: O200kTokenizer::new(),
        decodes: AtomicUsize::new(0),
        encodes: AtomicUsize::new(0),
    };

    let mut store = Store::new();
    let mut index = Index::new();
    let mut raws = Vec::with_capacity(601);
    for i in 0..600usize {
        raws.push(RawFact {
            statement: format!("TelemetryCollector{i} aggregates node counter sample {i}."),
            source_span: (i * 64, i * 64 + 52),
            aliases: Vec::new(),
            title: None,
        });
    }
    let big_span = if usize::BITS >= 64 {
        (6_000_000_000usize, 6_000_000_088usize)
    } else {
        (120_000usize, 120_088usize)
    };
    raws.push(RawFact {
        statement: "Paris is located in France.".to_string(),
        source_span: big_span,
        aliases: vec![
            ("Paris".to_string(), "光の都".to_string()),
            ("France".to_string(), "仏国".to_string()),
        ],
        title: Some("GeoAtlas".to_string()),
    });
    ingest_raw_facts(&mut store, &mut index, &ctok, &raws, "atlas", 20_050);

    let p_base = temp_path("p2_zero_dec_base.bpack");
    let p_out = temp_path("p2_zero_dec_out.bpack");
    write_bpack(&p_base, &store, &index, &ctok, &BuildOptions::default()).unwrap();

    let mut engine = OverlayEngine::open(&p_base, None).unwrap();
    engine
        .upsert_fact(
            &ctok,
            "ChronoRouter dispatches quorum heartbeats every 250ms.",
            "router",
            None,
            Vec::new(),
            None,
        )
        .unwrap();

    // Reset tokenizer counters right before compaction: 601 base facts must incur ZERO decodes & ZERO encodes!
    ctok.decodes.store(0, Ordering::SeqCst);
    ctok.encodes.store(0, Ordering::SeqCst);

    let st = engine.compact_to_path(&ctok, &p_out).unwrap();
    let dec_during_compact = ctok.decodes.load(Ordering::SeqCst);
    let enc_during_compact = ctok.encodes.load(Ordering::SeqCst);

    assert_eq!(st.base_facts, 602);
    assert_eq!(st.delta_facts, 0);
    assert_eq!(
        enc_during_compact, 0,
        "zero-retokenize compaction must run 0 BPE encode calls (got {enc_during_compact})"
    );
    assert!(
        dec_during_compact <= 1,
        "601 base facts must incur 0 BPE decodes (at most 1 delta fact decoded, got {dec_during_compact})"
    );

    // Verify 64-bit >4 GiB verbatim span AND both multi-entity aliases survived compaction intact!
    let mut found_paris = false;
    for d in 0..engine.base().num_facts() {
        if engine.base().fact_title(d) == Some("GeoAtlas") {
            assert_eq!(engine.base().fact_span(d), Some(big_span));
            assert_eq!(engine.base().fact_alias_token_seqs(d).len(), 2);
            found_paris = true;
        }
    }
    assert!(found_paris);

    let (h_alias1, _) = engine.search(&ctok, "光の都", &[], None, 4);
    let (h_alias2, _) = engine.search(&ctok, "仏国", &[], None, 4);
    assert!(!h_alias1.is_empty(), "first entity alias must match after compaction");
    assert!(!h_alias2.is_empty(), "second entity alias must match after compaction");

    let _ = std::fs::remove_file(&p_base);
    let _ = std::fs::remove_file(&p_out);
}

#[test]
fn phase2_localized_cross_layer_relational_derivation_and_retraction_across_compaction() {
    use babelea::overlay::OverlayEngine;
    use babelea::tokenizer::O200kTokenizer;

    let tok = O200kTokenizer::new();
    let mut store = Store::new();
    let mut index = Index::new();
    ingest(
        &mut store,
        &mut index,
        &SentenceAtomizer,
        &tok,
        "Albert Einstein was born in Ulm.",
        "bio",
        20_000,
    );
    for i in 0..200 {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            &format!("Unrelated background service{i} reports healthy status."),
            "ops",
            20_000,
        );
    }

    let p_base = temp_path("p2_rel_base.bpack");
    let p_c1 = temp_path("p2_rel_c1.bpack");
    let p_c2 = temp_path("p2_rel_c2.bpack");
    write_bpack(&p_base, &store, &index, &tok, &BuildOptions::default()).unwrap();

    // 1) Add second-hop relation in delta and compact -> localized 3-hop derivation must mint
    //    "Albert Einstein was born in Germany." without full-base re-ingestion.
    let mut engine = OverlayEngine::open(&p_base, None).unwrap();
    let ulm_ids = engine
        .upsert_fact(&tok, "Ulm is located in Germany.", "geo", None, Vec::new(), None)
        .unwrap();
    assert_eq!(ulm_ids.len(), 1);
    engine.compact_to_path(&tok, &p_c1).unwrap();

    let mut derived_found = false;
    for d in 0..engine.base().num_facts() {
        let txt = tok.decode(&engine.base().fact_tokens(d));
        if txt.contains("Albert Einstein was born in Germany") {
            assert!(engine.base().is_fact_derived(d));
            derived_found = true;
        }
    }
    assert!(derived_found, "cross-layer transitive conclusion must be derived on compaction");

    // 2) Tombstone "Ulm is located in Germany." and compact again -> derived conclusion must be retracted!
    assert!(engine.tombstone_fact(ulm_ids[0]).unwrap());
    engine.compact_to_path(&tok, &p_c2).unwrap();

    for d in 0..engine.base().num_facts() {
        let txt = tok.decode(&engine.base().fact_tokens(d));
        assert!(
            !txt.contains("Albert Einstein was born in Germany"),
            "retracted derived conclusion leaked after premise tombstone: {txt}"
        );
    }

    let _ = std::fs::remove_file(&p_base);
    let _ = std::fs::remove_file(&p_c1);
    let _ = std::fs::remove_file(&p_c2);
}

#[test]
fn phase2_mixed_v1_and_v2_streaming_merge_upgrades_cleanly() {
    use babelea::bpack::{merge_bpacks, merge_bpacks_with_tokenizer, write_bpack_v1, BPACK_VERSION};
    use babelea::reasoning::{extract_phonetic_tokens, PhoneticBpackIndex};
    use babelea::tokenizer::O200kTokenizer;

    let tok = O200kTokenizer::new();
    let mut s1 = Store::new();
    let mut i1 = Index::new();
    ingest(
        &mut s1,
        &mut i1,
        &SentenceAtomizer,
        &tok,
        "Legacy PostgreSQL database listens on port 5432.",
        "v1_pack",
        19_900,
    );
    let p_v1 = temp_path("p2_mix_v1.bpack");
    write_bpack_v1(&p_v1, &s1, &i1, &tok, &BuildOptions::default()).unwrap();
    let pack_v1 = Bpack::open(&p_v1).unwrap();

    let mut s2 = Store::new();
    let mut i2 = Index::new();
    ingest(
        &mut s2,
        &mut i2,
        &SentenceAtomizer,
        &tok,
        "Modern Redis cache expires keys after 600 seconds.",
        "v2_pack",
        20_100,
    );
    let p_v2 = temp_path("p2_mix_v2.bpack");
    write_bpack(&p_v2, &s2, &i2, &tok, &BuildOptions::default()).unwrap();
    let pack_v2 = Bpack::open(&p_v2).unwrap();

    let p_no_tok = temp_path("p2_mix_out_notok.bpack");
    let p_with_tok = temp_path("p2_mix_out_withtok.bpack");
    merge_bpacks(&[(&pack_v1, None), (&pack_v2, None)], &p_no_tok, &BuildOptions::default()).unwrap();
    merge_bpacks_with_tokenizer(
        &[(&pack_v1, None), (&pack_v2, None)],
        &p_with_tok,
        Some(&tok),
        &BuildOptions::default(),
    )
    .unwrap();

    let m_notok = Bpack::open(&p_no_tok).unwrap();
    let m_withtok = Bpack::open(&p_with_tok).unwrap();
    assert_eq!(m_notok.version(), BPACK_VERSION);
    assert_eq!(m_withtok.version(), BPACK_VERSION);
    assert!(m_notok.is_u24_arena());
    assert!(m_withtok.is_u24_arena());

    // WAND matches both v1 and v2 facts in both outputs.
    let (h_a, _) = m_notok.search_block_max_wand(&tok.encode_text("PostgreSQL 5432"), None, None, 4);
    let (h_b, _) = m_withtok.search_block_max_wand(&tok.encode_text("PostgreSQL 5432"), None, None, 4);
    assert!(!h_a.is_empty());
    assert_eq!(h_a, h_b);
    assert!(tok
        .decode(&m_notok.fact_tokens(h_a[0].dense_id))
        .contains("PostgreSQL"));

    // Upgraded v1 shard also gets zero-copy TAG_PHONETIC_INDEX entries when merged with tokenizer!
    let pidx = PhoneticBpackIndex::build(&m_withtok, &tok);
    assert!(pidx.is_zero_copy_section());
    let ph = pidx.search_cross_script(
        &m_withtok,
        &extract_phonetic_tokens("データベースのポート"),
        None,
        None,
        4,
    );
    assert!(!ph.is_empty());

    let _ = std::fs::remove_file(&p_v1);
    let _ = std::fs::remove_file(&p_v2);
    let _ = std::fs::remove_file(&p_no_tok);
    let _ = std::fs::remove_file(&p_with_tok);
}
