use babelea::bpack::{write_bpack, BuildOptions};
use babelea::index::Index;
use babelea::ingest::{ingest_raw_facts, RawFact};
use babelea::overlay::{OverlayEngine, OverlaySource};
use babelea::repack::{Checkpoint, RepackRequest};
use babelea::serve::{parse_json, serve_stdio};
use babelea::store::Store;
use babelea::tokenizer::O200kTokenizer;
use std::collections::HashMap;
use std::io::Cursor;
use std::path::PathBuf;
use std::time::{Instant, SystemTime, UNIX_EPOCH};

fn temp_path(tag: &str, ext: &str) -> PathBuf {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    std::env::temp_dir().join(format!("babelea_{tag}_{nanos}.{ext}"))
}

fn raw(text: &str) -> RawFact {
    RawFact {
        statement: text.to_string(),
        source_span: (0, text.len()),
        aliases: Vec::new(),
        title: None,
    }
}

#[test]
fn overlay_upsert_tombstone_repack_and_compact() {
    let tok = O200kTokenizer::try_new().expect("o200k tokenizer");
    let mut store = Store::new();
    let mut index = Index::new();
    let auth_ids = ingest_raw_facts(
        &mut store,
        &mut index,
        &tok,
        &[
            raw("verify_jwt validates RS256 signatures and checks token expiry."),
            raw("legacy_auth_port is 8080 on staging."),
        ],
        "auth",
        20000,
    );
    let _net_ids = ingest_raw_facts(
        &mut store,
        &mut index,
        &tok,
        &[raw("retry_backoff uses exponential delay starting at 100ms.")],
        "net",
        20000,
    );

    let bpack_path = temp_path("overlay_base", "bpack");
    let tomb_path = temp_path("overlay_base", "btomb");
    let compact_path = temp_path("overlay_compact", "bpack");

    let mut facets = HashMap::new();
    facets.insert("auth".to_string(), 0);
    facets.insert("net".to_string(), 1);
    write_bpack(
        &bpack_path,
        &store,
        &index,
        &tok,
        &BuildOptions {
            pack_facets: facets,
        },
    )
    .unwrap();

    let mut engine = OverlayEngine::open(&bpack_path, Some(&tomb_path)).unwrap();
    assert_eq!(engine.stats().base_facts, 3);
    assert_eq!(engine.stats().delta_facts, 0);

    // Supersede legacy_auth_port (auth_ids[1]) with a live delta fact.
    let new_ids = engine
        .upsert_fact(
            &tok,
            "legacy_auth_port is 9443 with TLS enabled on staging.",
            "auth",
            Some("port-update"),
            Vec::new(),
            Some(auth_ids[1]),
        )
        .unwrap();
    assert_eq!(new_ids.len(), 1);
    assert_eq!(engine.stats().base_dead, 1);
    assert_eq!(engine.stats().delta_facts, 1);

    // Query should return the new delta fact (9443), not the tombstoned base fact (8080).
    let (hits, _) = engine.search(&tok, "legacy_auth_port staging", &[], None, 8);
    assert!(!hits.is_empty());
    let top_text = engine.hit_text(&tok, &hits[0]);
    assert!(top_text.contains("9443"), "expected delta fact, got: {top_text}");
    assert_eq!(hits[0].source, OverlaySource::Delta);
    for h in &hits {
        assert!(!engine.hit_text(&tok, h).contains("8080"));
    }

    // Checkpoint repack (OnError) with spec_texts anchor preservation.
    let req = RepackRequest {
        original_request: "Fix token expiry validation failure".to_string(),
        state_texts: vec!["error[E0308]: mismatched types in handler".to_string()],
        spec_texts: vec!["fn check() { verify_jwt(token) }".to_string()],
        next_task: None,
        checkpoint: Checkpoint::OnError,
    };
    let pack = engine.repack(&tok, &req, 128, None, 16);
    assert!(!pack.gated_empty);
    assert!(pack.text.contains("verify_jwt"), "pack text: {}", pack.text);

    // Unrelated query should be gated empty.
    let unrelated = RepackRequest {
        original_request: "xylophone quantum banana".to_string(),
        state_texts: Vec::new(),
        spec_texts: Vec::new(),
        next_task: None,
        checkpoint: Checkpoint::TurnBoundary,
    };
    let empty_pack = engine.repack(&tok, &unrelated, 128, None, 16);
    assert!(empty_pack.gated_empty);
    assert_eq!(empty_pack.total_tokens, 0);

    // Compact base + delta - tombstone into a fresh .bpack.
    let st = engine.compact_to_path(&tok, &compact_path).unwrap();
    assert_eq!(st.base_facts, 3);
    assert_eq!(st.base_dead, 0);
    assert_eq!(st.delta_facts, 0);

    let (hits_after, _) = engine.search(&tok, "legacy_auth_port staging", &[], None, 8);
    assert!(!hits_after.is_empty());
    assert!(engine.hit_text(&tok, &hits_after[0]).contains("9443"));
    assert!(matches!(hits_after[0].source, OverlaySource::Base { .. }));

    let _ = std::fs::remove_file(&bpack_path);
    let _ = std::fs::remove_file(&tomb_path);
    let _ = std::fs::remove_file(&compact_path);
}

#[test]
fn mcp_jsonrpc_serve_stdio_end_to_end() {
    let tok = O200kTokenizer::try_new().expect("o200k tokenizer");
    let mut store = Store::new();
    let mut index = Index::new();
    let _auth_ids = ingest_raw_facts(
        &mut store,
        &mut index,
        &tok,
        &[raw("verify_jwt checks RS256 signatures for API auth.")],
        "auth",
        20000,
    );
    let cache_ids = ingest_raw_facts(
        &mut store,
        &mut index,
        &tok,
        &[raw("cache_ttl_sec defaults to 300 seconds in redis.")],
        "cache",
        20000,
    );

    let bpack_path = temp_path("mcp_serve", "bpack");
    write_bpack(&bpack_path, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let mut engine = OverlayEngine::open(&bpack_path, None).unwrap();

    let input = format!(
        concat!(
            "{{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{{}}}}\n",
            "{{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}}\n",
            "{{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\"}}\n",
            "{{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"tools/call\",\"params\":{{\"name\":\"babelea_query\",\"arguments\":{{\"query\":\"verify_jwt RS256\",\"top_k\":4}}}}}}\n",
            "{{\"jsonrpc\":\"2.0\",\"id\":4,\"method\":\"tools/call\",\"params\":{{\"name\":\"babelea_upsert\",\"arguments\":{{\"text\":\"cache_ttl_sec is now 600 seconds in redis.\",\"pack\":\"cache\",\"supersede_fact_id\":{}}}}}}}\n",
            "{{\"jsonrpc\":\"2.0\",\"id\":5,\"method\":\"tools/call\",\"params\":{{\"name\":\"babelea_repack\",\"arguments\":{{\"original_request\":\"Check redis cache ttl\",\"state_texts\":[\"cache_ttl_sec\"],\"checkpoint\":\"OnError\",\"budget_tokens\":128}}}}}}\n",
            "{{\"jsonrpc\":\"2.0\",\"id\":6,\"method\":\"babelea/stats\",\"params\":{{}}}}\n"
        ),
        cache_ids[0]
    );

    let mut out = Vec::new();
    serve_stdio(&mut engine, &tok, Cursor::new(input.as_bytes()), &mut out).unwrap();
    let out_str = String::from_utf8(out).unwrap();
    let lines: Vec<&str> = out_str.lines().collect();
    assert_eq!(lines.len(), 6, "output:\n{out_str}");

    let r1 = parse_json(lines[0]).unwrap();
    assert_eq!(
        r1.get("result")
            .and_then(|r| r.get("serverInfo"))
            .and_then(|s| s.get("name"))
            .and_then(|v| v.as_str()),
        Some("babelea")
    );

    let r2 = parse_json(lines[1]).unwrap();
    let tools = r2
        .get("result")
        .and_then(|r| r.get("tools"))
        .and_then(|t| t.as_arr())
        .unwrap();
    assert_eq!(tools.len(), 12);

    let r3 = parse_json(lines[2]).unwrap();
    let q_text = r3
        .get("result")
        .and_then(|r| r.get("structuredContent"))
        .and_then(|s| s.get("pack_text"))
        .and_then(|v| v.as_str())
        .unwrap();
    assert!(q_text.contains("verify_jwt"), "query pack: {q_text}");

    let r5 = parse_json(lines[4]).unwrap();
    let repack_text = r5
        .get("result")
        .and_then(|r| r.get("structuredContent"))
        .and_then(|s| s.get("pack_text"))
        .and_then(|v| v.as_str())
        .unwrap();
    assert!(repack_text.contains("600"), "expected updated delta fact in repack: {repack_text}");
    assert!(!repack_text.contains("300"), "tombstoned fact leaked: {repack_text}");

    let r6 = parse_json(lines[5]).unwrap();
    assert_eq!(
        r6.get("result")
            .and_then(|r| r.get("delta_facts"))
            .and_then(|v| v.as_u64()),
        Some(1)
    );
    assert_eq!(
        r6.get("result")
            .and_then(|r| r.get("base_dead"))
            .and_then(|v| v.as_u64()),
        Some(1)
    );

    let _ = std::fs::remove_file(&bpack_path);
}

#[test]
fn overlay_5000_fact_latency_benchmark() {
    let tok = O200kTokenizer::try_new().expect("o200k tokenizer");
    let mut store = Store::new();
    let mut index = Index::new();

    let mut by_pack: [Vec<RawFact>; 4] = [Vec::new(), Vec::new(), Vec::new(), Vec::new()];
    let pack_names = ["auth", "storage", "network", "billing"];
    for i in 0..5000 {
        let text = if i == 4321 {
            "verify_jwt enforces RS256 signature verification and 900s leeway for auth_gateway.".to_string()
        } else {
            format!(
                "service_{i} in module_{} handles workload_{} with shard_{} and retry_{}.",
                i % 97,
                i % 251,
                i % 31,
                i % 13
            )
        };
        by_pack[i % 4].push(raw(&text));
    }
    for (p, facts) in pack_names.iter().zip(by_pack.iter()) {
        ingest_raw_facts(&mut store, &mut index, &tok, facts, p, 20000);
    }

    let bpack_path = temp_path("bench_5k", "bpack");
    let mut facets = HashMap::new();
    facets.insert("auth".to_string(), 0);
    facets.insert("storage".to_string(), 1);
    facets.insert("network".to_string(), 2);
    facets.insert("billing".to_string(), 3);
    write_bpack(
        &bpack_path,
        &store,
        &index,
        &tok,
        &BuildOptions {
            pack_facets: facets,
        },
    )
    .unwrap();

    // Measure cold-start mmap open.
    let t_open = Instant::now();
    let mut engine = OverlayEngine::open(&bpack_path, None).unwrap();
    let open_us = t_open.elapsed().as_micros();

    // Add 10 live delta facts.
    for j in 0..10 {
        engine
            .upsert_fact(
                &tok,
                &format!("live_patch_{j} updates auth_gateway rate_limit to {} rps.", 100 + j),
                "auth",
                None,
                Vec::new(),
                None,
            )
            .unwrap();
    }

    // Measure 50 merged queries + repacks.
    let mut query_us = Vec::with_capacity(50);
    let mut repack_us = Vec::with_capacity(50);
    let mut skipped_total = 0usize;

    let req = RepackRequest {
        original_request: "Debug auth_gateway RS256 verification and rate_limit".to_string(),
        state_texts: vec!["auth_gateway failed at verify_jwt".to_string()],
        spec_texts: Vec::new(),
        next_task: None,
        checkpoint: Checkpoint::OnError,
    };

    for _ in 0..50 {
        let (hits, st) = engine.search(&tok, "verify_jwt RS256 auth_gateway rate_limit", &[], None, 10);
        assert!(!hits.is_empty());
        query_us.push(st.elapsed_us);
        skipped_total += st.base_stats.blocks_skipped;

        let t_r = Instant::now();
        let pack = engine.repack(&tok, &req, 256, None, 16);
        repack_us.push(t_r.elapsed().as_micros());
        assert!(!pack.gated_empty);
        assert!(pack.text.contains("verify_jwt"));
    }

    query_us.sort_unstable();
    repack_us.sort_unstable();
    let q_p50 = query_us[query_us.len() / 2];
    let q_p95 = query_us[(query_us.len() * 95) / 100];
    let r_p50 = repack_us[repack_us.len() / 2];
    let r_p95 = repack_us[(repack_us.len() * 95) / 100];

    println!(
        "BENCH_5K: open_us={open_us} query_p50_us={q_p50} query_p95_us={q_p95} repack_p50_us={r_p50} repack_p95_us={r_p95} blocks_skipped_total={skipped_total}"
    );

    let _ = std::fs::remove_file(&bpack_path);
}

#[test]
fn mcp_dedup_query_and_neveremem_ingest_inject_decay_end_to_end() {
    let tok = O200kTokenizer::try_new().expect("o200k tokenizer");
    let mut store = Store::new();
    let mut index = Index::new();
    ingest_raw_facts(
        &mut store,
        &mut index,
        &tok,
        &[
            raw("Pro plan subscription costs 8 dollars per month."),
            raw("Pro plan subscription costs 8 dollars a month."),
            raw("Starter plan subscription costs 4 dollars per month."),
        ],
        "billing",
        20000,
    );

    let bpack_path = temp_path("mcp_dedup_nv", "bpack");
    write_bpack(&bpack_path, &store, &index, &tok, &BuildOptions::default()).unwrap();
    let mem_repo = temp_path("mcp_nv_repo", "dir");
    let _ = std::fs::remove_dir_all(&mem_repo);

    let mut engine = OverlayEngine::open(&bpack_path, None).unwrap();
    engine.set_mem_repo(mem_repo.clone());

    let input = [
        r#"{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"babelea_query","arguments":{"query":"subscription costs dollars month","dedup":true,"emit_slots":true,"top_k":8,"budget_tokens":128}}}"#,
        r#"{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"babelea_neveremem_ingest","arguments":{"text":"私は丁寧な日本語で話す。本番環境は大阪リージョンで稼働している。","today":"2026-10-01"}}}"#,
        r#"{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"babelea_neveremem_ingest","arguments":{"text":"昨日、本番環境は東京リージョンへ移行した。","today":"2026-12-14"}}}"#,
        r#"{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"babelea_neveremem_inject","arguments":{"query":"本番環境はどのリージョンですか？","budget_tokens":64,"today":"2026-12-14"}}}"#,
        r#"{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"babelea_neveremem_decay","arguments":{"today":"2027-01-25"}}}"#,
    ]
    .join("\n")
        + "\n";

    let mut out = Vec::new();
    serve_stdio(&mut engine, &tok, Cursor::new(input.as_bytes()), &mut out).unwrap();
    let out_str = String::from_utf8(out).unwrap();
    let lines: Vec<&str> = out_str.lines().collect();
    assert_eq!(lines.len(), 5, "output:\n{out_str}");

    let r1 = parse_json(lines[0]).unwrap();
    let sc1 = r1.get("result").and_then(|r| r.get("structuredContent")).unwrap();
    let slots1 = sc1.get("slots").and_then(|s| s.as_arr()).unwrap();
    assert_eq!(slots1.len(), 2, "expected 2 conflict-distinct slots, got: {sc1:?}");

    let r3 = parse_json(lines[2]).unwrap();
    let sup = r3
        .get("result")
        .and_then(|r| r.get("structuredContent"))
        .and_then(|s| s.get("superseded_ids"))
        .and_then(|a| a.as_arr())
        .unwrap();
    assert_eq!(sup.len(), 1);

    let r4 = parse_json(lines[3]).unwrap();
    let sc4 = r4.get("result").and_then(|r| r.get("structuredContent")).unwrap();
    let pack4 = sc4.get("pack_text").and_then(|v| v.as_str()).unwrap();
    let used4 = sc4.get("used_tokens").and_then(|v| v.as_u64()).unwrap();
    assert!(used4 <= 64);
    assert!(pack4.contains("丁寧な日本語"));
    assert!(pack4.contains("東京リージョン"));

    let r5 = parse_json(lines[4]).unwrap();
    let upd5 = r5
        .get("result")
        .and_then(|r| r.get("structuredContent"))
        .and_then(|s| s.get("updated_count"))
        .and_then(|v| v.as_u64())
        .unwrap();
    assert!(upd5 >= 1);

    let _ = std::fs::remove_file(&bpack_path);
    let _ = std::fs::remove_dir_all(&mem_repo);
}
