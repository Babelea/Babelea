use babelea::bpack::{compile_to_bytes, Bpack, BuildOptions};
use babelea::index::Index;
use babelea::overlay::OverlayEngine;
use babelea::serve::{handle_rpc_line, parse_json, JsonVal};
use babelea::store::Store;
use babelea::tokenizer::O200kTokenizer;

fn engine(tok: &O200kTokenizer) -> OverlayEngine {
    let bytes = compile_to_bytes(&Store::new(), &Index::new(), tok, &BuildOptions::default());
    OverlayEngine::from_bpack(Bpack::from_bytes(bytes).unwrap())
}

fn rpc(engine: &mut OverlayEngine, tok: &O200kTokenizer, method: &str, params: &str) -> JsonVal {
    let request = format!(r#"{{"jsonrpc":"2.0","id":42,"method":"{method}","params":{params}}}"#);
    parse_json(&handle_rpc_line(engine, tok, &request).unwrap()).unwrap()
}

#[test]
fn schemas_describe_string_arrays_and_both_fact_id_forms() {
    let tok = O200kTokenizer::new();
    let list = rpc(&mut engine(&tok), &tok, "tools/list", "{}");
    let tools = list
        .get("result")
        .unwrap()
        .get("tools")
        .unwrap()
        .as_arr()
        .unwrap();
    let prop = |name: &str, key: &str| {
        tools
            .iter()
            .find(|t| t.get("name").unwrap().as_str() == Some(name))
            .unwrap()
            .get("inputSchema")
            .unwrap()
            .get("properties")
            .unwrap()
            .get(key)
            .unwrap()
    };
    for key in ["state_texts", "spec_texts"] {
        let field = prop("babelea_repack", key);
        assert_eq!(
            field.get("items").unwrap().get("type").unwrap().as_str(),
            Some("string")
        );
    }
    for (name, key) in [
        ("babelea_tombstone", "fact_id"),
        ("babelea_upsert", "supersede_fact_id"),
        ("babelea_session_turn", "pin_fact_id"),
    ] {
        let types = prop(name, key).get("anyOf").unwrap().as_arr().unwrap();
        for ty in ["integer", "string"] {
            assert!(types
                .iter()
                .any(|t| t.get("type").unwrap().as_str() == Some(ty)));
        }
    }
}

#[test]
fn mcp_query_returns_an_exact_id_for_tombstone() {
    let tok = O200kTokenizer::new();
    let mut engine = engine(&tok);
    let mut call = |method, args: &str| {
        let params = format!(r#"{{"name":"{method}","arguments":{args}}}"#);
        let response = rpc(&mut engine, &tok, "tools/call", &params);
        let result = response.get("result").unwrap();
        assert_eq!(
            result.get("isError").unwrap().as_bool(),
            Some(false),
            "{result:?}"
        );
        result.get("structuredContent").unwrap().clone()
    };
    let add = call(
        "babelea_upsert",
        r#"{"text":"PgBouncer Postgres port runs on 6432 in staging.","pack":"test"}"#,
    );
    let id = add.get("fact_ids").unwrap().as_arr().unwrap()[0]
        .as_u64()
        .unwrap();
    assert!(id > (1 << 53));
    let hex = format!("0x{id:016x}");
    assert_eq!(
        add.get("fact_ids_hex").unwrap().as_arr().unwrap()[0].as_str(),
        Some(hex.as_str())
    );
    let query = call(
        "babelea_query",
        r#"{"query":"PgBouncer Postgres port 6432"}"#,
    );
    let hit = &query.get("hits").unwrap().as_arr().unwrap()[0];
    assert_eq!(hit.get("fact_id").unwrap().as_u64(), Some(id));
    let returned = hit.get("fact_id_hex").unwrap().as_str().unwrap();
    assert_eq!(returned, hex);
    let tomb = call(
        "babelea_tombstone",
        &format!(r#"{{"fact_id":"{returned}"}}"#),
    );
    assert_eq!(tomb.get("tombstoned").unwrap().as_bool(), Some(true));
    assert_eq!(tomb.get("fact_id_hex"), hit.get("fact_id_hex"));
    assert!(!engine.is_fact_alive(id));
}

#[test]
fn fact_id_inputs_are_exact_and_scoped_to_id_fields() {
    let tok = O200kTokenizer::new();
    let mut e = engine(&tok);
    for literal in [
        r#""0xffffffffffffffff""#,
        r#""18446744073709551615""#,
        "18446744073709551615",
    ] {
        let params = format!(r#"{{"fact_id":{literal}}}"#);
        let res = rpc(&mut e, &tok, "babelea/tombstone", &params);
        assert_eq!(
            res.get("result").unwrap().get("fact_id"),
            Some(&JsonVal::UInt(u64::MAX))
        );
    }
    for literal in [
        r#""0x""#,
        r#""0x+1""#,
        r#""18446744073709551616""#,
        "18446744073709551616",
        "-1",
        "1.5",
    ] {
        let params = format!(r#"{{"fact_id":{literal}}}"#);
        assert!(
            rpc(&mut e, &tok, "babelea/tombstone", &params)
                .get("error")
                .is_some(),
            "{literal}"
        );
    }
    assert_eq!(JsonVal::Str("0x1f".into()).as_usize(), None);
    let invalid = r#"{"text":"No insertion on a bad reference.","supersede_fact_id":"oops"}"#;
    assert!(rpc(&mut e, &tok, "babelea/upsert", invalid)
        .get("error")
        .is_some());
    assert_eq!(e.stats().delta_facts, 0);
}
