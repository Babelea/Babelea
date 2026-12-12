//! Pack candidate diagnostic (cycle 8): for repack requests in the
//! coding-bench separator format, print candidate scores, the
//! relative floor, and which candidates were packed. Used to
//! diagnose a gold fact missing from a stage-2 pack (multi-read's
//! qv_read, SPEC §12.8).
//!
//! Run: `cargo run --release --example pack_diag --
//! <spec_facts.txt> <requests> <budget>`

use babelea::atomize::SentenceAtomizer;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::PackConfig;
use babelea::repack::{repack, Checkpoint, RepackRequest};
use babelea::retrieve::fact_matches_anchor_texts;
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let spec_path = args.get(0).expect("spec facts path");
    let req_path = args.get(1).expect("requests path");
    let budget: usize = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(250);

    let tok = O200kTokenizer::new();
    let mut store = Store::new();
    let mut index = Index::new();
    for line in std::fs::read_to_string(spec_path).expect("read spec").lines() {
        let line = line.trim();
        if !line.is_empty() {
            ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line, "quorvex-spec", 0);
        }
    }
    let cfg = PackConfig {
        budget_tokens: budget,
        saturation: 1.0,
        ..PackConfig::default()
    };

    let requests = std::fs::read_to_string(req_path).expect("read requests");
    for record in requests.split('\u{1e}') {
        let record = record.trim_matches(|c| c == '\n' || c == '\r');
        if record.is_empty() {
            continue;
        }
        let fields: Vec<&str> = record.split('\u{1f}').collect();
        let (id, kind) = (fields[0], fields[1]);
        if !matches!(kind, "repack" | "repack-error" | "repack-fix" | "repack-spec") {
            continue;
        }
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
            checkpoint: if kind == "repack-error" || kind == "repack-fix" {
                Checkpoint::OnError
            } else {
                Checkpoint::StageBoundary
            },
            spec_texts: if kind == "repack-fix" || kind == "repack-spec" {
                vec![fields[4].to_string()]
            } else {
                Vec::new()
            },
        };
        let query = req.query_text();
        let anchors = req.anchor_texts();
        let (mut scored, seeds) =
            candidates_for_query(&store, &index, &tok, &query, &anchors, 64);
        let qt = tok.encode_text(&query);
        let packed = repack(&store, &index, &tok, &req, &cfg);
        let _ = &qt;
        let top = scored.iter().map(|(_, s)| *s).fold(0.0f64, f64::max);
        println!(
            "== {id}: seeds={seeds} candidates={} top={top:.2} floor={:.2} packed={} facts / {} tok",
            scored.len(),
            cfg.min_relative_score * top,
            packed.facts.len(),
            packed.total_tokens
        );
        println!("anchors: {}", anchors.join(" "));
        println!("named anchors: {}", req.state_anchor_texts().join(" "));
        scored.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
        for (rank, (fid, score)) in scored.iter().enumerate() {
            let text = tok.decode(&store.get(*fid).expect("fact").block.tokens);
            let mark = if packed.facts.contains(fid) { "PACK" } else { "    " };
            let fact = store.get(*fid).expect("fact");
            let res = fact_matches_anchor_texts(&tok, fact, &req.next_task_anchor_texts())
                && !fact_matches_anchor_texts(&tok, fact, &req.state_anchor_texts());
            let named = fact_matches_anchor_texts(&tok, fact, &req.state_anchor_texts());
            if rank < 24 || text.contains("qv_read") || text.contains("pair of") {
                println!("{rank:3} {mark} {score:7.2} ({:.3}x top) {}{} {text}",
                    score / top, if res { "RES " } else { "    " },
                    if named { "NAMED" } else { "     " });
            }
        }
    }
}
