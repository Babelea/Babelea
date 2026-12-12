//! Coding-bench pack builder: build initial packs and checkpoint
//! repacks for the fictional-library coding bench
//! (`bench/coding/`), through the library pipeline unchanged.
//!
//! The store is the quorvex spec facts (`bench/coding/spec_facts.txt`,
//! one atomic sentence per line, plus distractor and filler facts).
//! Requests arrive in a separator format (records split by \x1e,
//! fields by \x1f) because the repack requests depend on generated
//! code and test errors, which only exist mid-run:
//!
//! - `id \x1f initial \x1f <query>`
//! - `id \x1f repack \x1f <original request> \x1f <next task> \x1f
//!   <state text> [\x1f <state text> ...]`
//! - `id \x1f repack-fix \x1f <original request> \x1f <next task>
//!   \x1f <spec text (broken code)> \x1f <state text> [...]`
//!   (cycle 9: error checkpoint, spec-source identifiers retained)
//! - `id \x1f repack-spec \x1f <original request> \x1f <next task>
//!   \x1f <spec text (stage-1 attempt)> \x1f <state text> [...]`
//!   (cycle 12: stage-boundary checkpoint, spec-source retention
//!   for multi retries — the verified stage-1 attempt anchors the
//!   repack even when a later attempt dropped its identifiers)
//!
//! Output is JSONL: id, the pack decoded to text (facts joined by
//! newlines for the external reader), fact count, pack tokens, and
//! the exact query the pack was built from.
//!
//! Measurement choices, same isolation as the reader bench:
//! saturation disabled (1.0), relevance gate at the library default
//! (3.0), budget from the command line (the bench uses 400).
//!
//! Run: `cargo run --release --example coding_bench_packs --
//! <spec_facts.txt> <requests> <out.jsonl> <budget>`

use babelea::atomize::SentenceAtomizer;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, Pack, PackConfig};
use babelea::repack::{repack, Checkpoint, RepackRequest};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 8);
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

fn pack_text(store: &Store, tok: &O200kTokenizer, p: &Pack) -> String {
    p.facts
        .iter()
        .map(|id| tok.decode(&store.get(*id).expect("fact").block.tokens))
        .collect::<Vec<_>>()
        .join("\n")
}

/// Cycle-4 sweep overrides (SPEC §12.7):
/// BABELEA_ENTITY_SAT=<f>, BABELEA_MARGINAL_RATIO=<f>,
/// BABELEA_PRED_EXEMPT=1 (before = ENTITY_SAT=1,
/// MARGINAL_RATIO=0).
fn cycle4_overrides(cfg: &mut PackConfig) {
    if let Ok(v) = std::env::var("BABELEA_ENTITY_SAT") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.entity_saturation = f;
        }
    }
    if std::env::var("BABELEA_MARGINAL_FLOOR").is_ok_and(|v| v == "1") {
        cfg.min_marginal_gain_ratio = cfg.min_relative_score;
    }
    if let Ok(v) = std::env::var("BABELEA_MARGINAL_RATIO") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.min_marginal_gain_ratio = f;
        }
    }
    if std::env::var("BABELEA_PRED_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.predicate_evidence_exempt = true;
    }
    // Cycle-9 sweep overrides (SPEC §12.9):
    // BABELEA_RESERVE_FRACTION=<f>, BABELEA_RESERVE_FLOOR=<f>.
    if let Ok(v) = std::env::var("BABELEA_RESERVE_FRACTION") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.next_task_reserve_fraction = f;
        }
    }
    if let Ok(v) = std::env::var("BABELEA_RESERVE_FLOOR") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.next_task_reserve_floor_ratio = f;
        }
    }
    // Cycle-12 sweep overrides (SPEC §12.12):
    // BABELEA_RESERVE_AT_RISK=1, BABELEA_RETENTION_FLOOR=<f>,
    // BABELEA_RETENTION_NEXT=0.
    if std::env::var("BABELEA_RESERVE_AT_RISK").is_ok_and(|v| v == "1") {
        cfg.next_task_reserve_at_risk_only = true;
    }
    if std::env::var("BABELEA_RESERVE_AT_RISK").is_ok_and(|v| v == "0") {
        cfg.next_task_reserve_at_risk_only = false;
    }
    if let Ok(v) = std::env::var("BABELEA_RETENTION_FLOOR") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.anchor_retention_floor_ratio = f;
        }
    }
    if std::env::var("BABELEA_RETENTION_NEXT").is_ok_and(|v| v == "0") {
        cfg.anchor_retention_next_task = false;
    }
    // Cycle-14 sweep overrides (SPEC §12.14):
    // BABELEA_SHAPE_RETENTION=1/0, BABELEA_SHAPE_FLOOR=<f>,
    // BABELEA_SHAPE_NEXT=1.
    if std::env::var("BABELEA_SHAPE_RETENTION").is_ok_and(|v| v == "1") {
        cfg.anchor_shape_retention = true;
    }
    if std::env::var("BABELEA_SHAPE_RETENTION").is_ok_and(|v| v == "0") {
        cfg.anchor_shape_retention = false;
    }
    if let Ok(v) = std::env::var("BABELEA_SHAPE_FLOOR") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.anchor_shape_retention_floor_ratio = f;
        }
    }
    if std::env::var("BABELEA_SHAPE_NEXT").is_ok_and(|v| v == "1") {
        cfg.anchor_shape_retention_next_task = true;
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let spec_path = args.get(0).expect("spec facts path");
    let req_path = args.get(1).expect("requests path");
    let out_path = args.get(2).expect("output path");
    let budget: usize = args
        .get(3)
        .and_then(|s| s.parse().ok())
        .unwrap_or(400);

    let tok = O200kTokenizer::new();
    let mut store = Store::new();
    let mut index = Index::new();
    let spec = std::fs::read_to_string(spec_path).expect("read spec facts");
    for line in spec.lines() {
        let line = line.trim();
        if !line.is_empty() {
            ingest(
                &mut store,
                &mut index,
                &SentenceAtomizer,
                &tok,
                line,
                "quorvex-spec",
                0,
            );
        }
    }
    eprintln!("store facts: {}", store.len());

    let mut cfg = PackConfig {
        budget_tokens: budget,
        saturation: 1.0,
        ..PackConfig::default()
    };
    cycle4_overrides(&mut cfg);

    let requests = std::fs::read_to_string(req_path).expect("read requests");
    let mut rows: Vec<String> = Vec::new();
    for record in requests.split('\u{1e}') {
        let record = record.trim_matches(|c| c == '\n' || c == '\r');
        if record.is_empty() {
            continue;
        }
        let fields: Vec<&str> = record.split('\u{1f}').collect();
        let id = fields[0];
        let kind = fields[1];
        let (query, packed) = match kind {
            "initial" => {
                let query = fields[2].to_string();
                let q_tokens = tok.encode_text(&query);
                let (scored, _seeds) =
                    candidates_for_query(&store, &index, &tok, &query, &[], 64);
                let p = pack(&store, &index, &tok, &q_tokens, &scored, &cfg);
                (query, p)
            }
            "repack" | "repack-error" | "repack-fix" | "repack-spec" => {
                let req = RepackRequest {
                    original_request: fields[2].to_string(),
                    next_task: if fields[3].is_empty() {
                        None
                    } else {
                        Some(fields[3].to_string())
                    },
                    state_texts: if kind == "repack-fix" || kind == "repack-spec" {
                        fields[5..].iter().map(|s| s.to_string()).collect()
                    } else {
                        fields[4..].iter().map(|s| s.to_string()).collect()
                    },
                    spec_texts: if kind == "repack-fix" || kind == "repack-spec" {
                        vec![fields[4].to_string()]
                    } else {
                        Vec::new()
                    },
                    checkpoint: if kind == "repack-error" || kind == "repack-fix" {
                        Checkpoint::OnError
                    } else {
                        Checkpoint::StageBoundary
                    },
                };
                let query = req.query_text();
                let p = repack(&store, &index, &tok, &req, &cfg);
                (query, p)
            }
            other => panic!("unknown request kind {other}"),
        };
        rows.push(format!(
            "{{\"id\":\"{}\",\"pack_text\":\"{}\",\"fact_count\":{},\"pack_tokens\":{},\"query\":\"{}\"}}",
            json_escape(id),
            json_escape(&pack_text(&store, &tok, &packed)),
            packed.facts.len(),
            packed.total_tokens,
            json_escape(&query),
        ));
    }
    std::fs::write(out_path, rows.join("\n") + "\n").expect("write output");
    eprintln!("wrote {} packs to {out_path}", rows.len());
}
