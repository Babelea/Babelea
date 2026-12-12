//! Pack-precision measurement (SPEC §12.5, cycle 2): how much of a
//! pack is gold / subject-related, and where the rest comes from
//! (seed band vs bridge expansion), on two surfaces:
//!
//! - `prod <statements.txt>`: the batch-3 production store, the
//!   production_gate relevant set plus Odisha and a two-hop query,
//!   default PackConfig (budget 500, saturation 0.7) with the
//!   ingest day as reference day. Gold = substrings that must all
//!   appear in one packed fact; related = the fact mentions the
//!   query's subject entity (a generous upper bound on relevance).
//! - `coding <spec_facts.txt> <requests>`: the quorvex coding-bench
//!   store, requests in the coding_bench_packs separator format,
//!   bench config (budget 250, saturation off). Prints one TSV row
//!   per packed fact (id, origin seed/bridge, score, text) plus a
//!   per-pack summary line, for classification against gold API
//!   names on the Python side.
//!
//! `BABELEA_PRECISION_FLOOR=<f>` overrides
//! `PackConfig::min_relative_score` (0 reproduces pre-cycle-2
//! packing exactly), so before/after is one binary, one measurement.

use babelea::atomize::SentenceAtomizer;
use babelea::fact::{Day, FactId};
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, Pack, PackConfig};
use babelea::repack::{Checkpoint, RepackRequest};
use babelea::retrieve::{candidates_for_query, expand_bridge, retrieve};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashMap;
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

fn floor_override(cfg: &mut PackConfig) {
    if let Ok(v) = std::env::var("BABELEA_PRECISION_FLOOR") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.min_relative_score = f;
        }
    }
    cycle4_overrides(cfg);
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
    if std::env::var("BABELEA_DERIVED_EXEMPT").is_ok_and(|v| v == "0") {
        cfg.derived_predicate_exempt = false;
    }
    if std::env::var("BABELEA_DERIVED_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.derived_predicate_exempt = true;
    }
    if std::env::var("BABELEA_SUBJECT_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.predicate_exempt_requires_subject_anchor = true;
    }
    if std::env::var("BABELEA_SUBJECT_EXEMPT").is_ok_and(|v| v == "0") {
        cfg.predicate_exempt_requires_subject_anchor = false;
    }
}


/// One pipeline run with origin tracking: seeds (top 64) and bridge
/// facts (half the lowest seed score), exactly as `answer_query`.
struct Run {
    packed: Pack,
    seed_count: usize,
    bridge_count: usize,
    origin: HashMap<FactId, &'static str>,
    score: HashMap<FactId, f64>,
    top_score: f64,
    floor_seed_score: f64,
}

fn run_pipeline(
    tok: &O200kTokenizer,
    store: &Store,
    index: &Index,
    query: &str,
    extra_anchors: &[String],
    cfg: &PackConfig,
) -> Run {
    let qt = tok.encode_text(query);
    // BABELEA_PRECISION_OLD=1 reproduces the pre-cycle-2 candidate
    // pipeline (plain retrieve, flat bridge at half the lowest seed
    // score) for same-binary before/after; pair it with
    // BABELEA_PRECISION_FLOOR=0. Exact for the coding surface
    // (saturation off there); on production it still runs the new
    // per-predicate saturation, so the recorded pre-cycle-2
    // production numbers in SPEC §12.5 are the before column.
    let old = std::env::var("BABELEA_PRECISION_OLD").is_ok_and(|v| v == "1");
    let (scored, seed_count) = if old {
        let mut scored = retrieve(index, store, &qt, 64);
        let seed_count = scored.len();
        let floor = scored.iter().map(|(_, s)| *s).fold(f64::INFINITY, f64::min);
        let bridge = expand_bridge(store, &scored);
        if !bridge.is_empty() {
            let bs = if floor.is_finite() { floor * 0.5 } else { 0.0 };
            for id in bridge {
                scored.push((id, bs));
            }
        }
        (scored, seed_count)
    } else {
        candidates_for_query(store, index, tok, query, extra_anchors, 64)
    };
    let bridge_count = scored.len() - seed_count;
    let top_score = scored.iter().map(|(_, s)| *s).fold(0.0f64, f64::max);
    let floor_seed_score = scored[..seed_count]
        .iter()
        .map(|(_, s)| *s)
        .fold(f64::INFINITY, f64::min);
    let origin: HashMap<FactId, &'static str> = scored
        .iter()
        .enumerate()
        .map(|(i, (id, _))| (*id, if i < seed_count { "seed" } else { "bridge" }))
        .collect();
    let score: HashMap<FactId, f64> = scored.iter().copied().collect();
    let packed = pack(store, index, tok, &qt, &scored, cfg);
    Run {
        packed,
        seed_count,
        bridge_count,
        origin,
        score,
        top_score,
        floor_seed_score: if floor_seed_score.is_finite() {
            floor_seed_score
        } else {
            0.0
        },
    }
}

fn text_of(tok: &O200kTokenizer, store: &Store, id: FactId) -> String {
    store
        .get(id)
        .map(|f| tok.decode(&f.block.tokens))
        .unwrap_or_default()
}

/// (query, gold substrings, subject mention)
const PROD_QUERIES: [(&str, &[&str], &str); 16] = [
    (
        "Where was Albert Einstein born?",
        &["Einstein was born in", "Ulm"],
        "Einstein",
    ),
    (
        "When was Albert Einstein born?",
        &["Einstein was born on", "1879"],
        "Einstein",
    ),
    (
        "Where did Albert Einstein die?",
        &["Einstein died in"],
        "Einstein",
    ),
    (
        "What is Albert Einstein's occupation?",
        &["Einstein's occupation is"],
        "Einstein",
    ),
    (
        "What is the capital of France?",
        &["capital of France is", "Paris"],
        "France",
    ),
    (
        "What is the official language of France?",
        &["official language of France is", "French"],
        "France",
    ),
    (
        "What is the capital of Germany?",
        &["capital of Germany is", "Berlin"],
        "Germany",
    ),
    (
        "Where was Karl Marx born?",
        &["Karl Marx was born in", "Trier"],
        "Karl Marx",
    ),
    (
        "When was Karl Marx born?",
        &["Karl Marx was born on", "1818"],
        "Karl Marx",
    ),
    (
        "What is the capital of Japan?",
        &["capital of Japan is", "Tokyo"],
        "Japan",
    ),
    (
        "What is the official language of Japan?",
        &["official language of Japan is", "Japanese"],
        "Japan",
    ),
    (
        "Where was Isaac Newton born?",
        &["Newton was born in"],
        "Newton",
    ),
    (
        "What is Isaac Newton's occupation?",
        &["Newton's occupation is"],
        "Newton",
    ),
    (
        "What is the capital of Italy?",
        &["capital of Italy is", "Rome"],
        "Italy",
    ),
    (
        "What is the capital of Odisha?",
        &["capital of Odisha is", "Bhubaneswar"],
        "Odisha",
    ),
    (
        "What is the capital of the country where Albert Einstein was born?",
        &["capital of Germany is", "Berlin"],
        "Einstein",
    ),
];

fn prod(path: &str) {
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(path).expect("read statements");
    let mut store = Store::new();
    let mut index = Index::new();
    let base = today();
    for line in text.lines().filter(|l| !l.trim().is_empty()) {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            line,
            "wikidata",
            base,
        );
    }
    println!(
        "store facts={} active={}",
        store.len(),
        store.active_facts().count()
    );
    let mut cfg = PackConfig {
        reference_day: Some(base),
        ..PackConfig::default()
    };
    floor_override(&mut cfg);
    println!("min_relative_score={}", cfg.min_relative_score);

    let (mut t_facts, mut t_gold, mut t_related, mut t_bridge, mut t_tokens, mut gold_q) =
        (0usize, 0usize, 0usize, 0usize, 0usize, 0usize);
    for (q, gold, subject) in PROD_QUERIES {
        let r = run_pipeline(&tok, &store, &index, q, &[], &cfg);
        let mut gold_n = 0usize;
        let mut related_n = 0usize;
        let mut bridge_n = 0usize;
        let mut predicates: HashMap<String, usize> = HashMap::new();
        let mut scores: Vec<f64> = Vec::new();
        for id in &r.packed.facts {
            let t = text_of(&tok, &store, *id);
            if gold.iter().all(|g| t.contains(g)) {
                gold_n += 1;
            }
            if t.contains(subject) {
                related_n += 1;
            }
            if r.origin.get(id) == Some(&"bridge") {
                bridge_n += 1;
            }
            if let Some(f) = store.get(*id) {
                *predicates
                    .entry(f.predicate.clone().unwrap_or_else(|| "-".into()))
                    .or_insert(0) += 1;
            }
            scores.push(r.score.get(id).copied().unwrap_or(0.0));
        }
        scores.sort_by(|a, b| b.partial_cmp(a).unwrap());
        let mut pred: Vec<(String, usize)> = predicates.into_iter().collect();
        pred.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
        let top_pred = pred
            .iter()
            .take(3)
            .map(|(p, n)| format!("{p:?}x{n}"))
            .collect::<Vec<_>>()
            .join(" ");
        let n = r.packed.facts.len();
        println!(
            "Q pack={n} tok={} gold={gold_n} related={related_n} bridge_in_pack={bridge_n} \
             seeds={} bridge_cand={} top={:.2} seed_floor={:.2} pack_score_med={:.2} min={:.2} | {q}",
            r.packed.total_tokens,
            r.seed_count,
            r.bridge_count,
            r.top_score,
            r.floor_seed_score,
            scores.get(n / 2).copied().unwrap_or(0.0),
            scores.last().copied().unwrap_or(0.0),
        );
        println!("    predicates: {top_pred}");
        t_facts += n;
        t_gold += gold_n;
        t_related += related_n;
        t_bridge += bridge_n;
        t_tokens += r.packed.total_tokens;
        gold_q += (gold_n > 0) as usize;
    }
    println!(
        "TOTAL queries={} gold_queries={gold_q} pack_facts={t_facts} avg_facts={:.1} avg_tokens={:.0} \
         gold_precision={:.3} related_precision={:.3} bridge_share={:.3}",
        PROD_QUERIES.len(),
        t_facts as f64 / PROD_QUERIES.len() as f64,
        t_tokens as f64 / PROD_QUERIES.len() as f64,
        t_gold as f64 / t_facts.max(1) as f64,
        t_related as f64 / t_facts.max(1) as f64,
        t_bridge as f64 / t_facts.max(1) as f64,
    );
}

fn coding(spec_path: &str, req_path: &str) {
    let tok = O200kTokenizer::new();
    let spec = std::fs::read_to_string(spec_path).expect("read spec");
    let mut store = Store::new();
    let mut index = Index::new();
    for line in spec.lines().map(str::trim).filter(|l| !l.is_empty()) {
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
    eprintln!("store facts: {}", store.len());
    let mut cfg = PackConfig {
        budget_tokens: 250,
        saturation: 1.0,
        ..PackConfig::default()
    };
    floor_override(&mut cfg);
    eprintln!("min_relative_score={}", cfg.min_relative_score);

    let requests = std::fs::read_to_string(req_path).expect("read requests");
    for record in requests.split('\u{1e}') {
        let record = record.trim_matches(|c| c == '\n' || c == '\r');
        if record.is_empty() {
            continue;
        }
        let fields: Vec<&str> = record.split('\u{1f}').collect();
        let (id, kind) = (fields[0], fields[1]);
        let (query, anchors) = match kind {
            "initial" => (fields[2].to_string(), Vec::new()),
            "repack" | "repack-error" => {
                let req = RepackRequest {
                    original_request: fields[2].to_string(),
                    next_task: if fields[3].is_empty() {
                        None
                    } else {
                        Some(fields[3].to_string())
                    },
                    state_texts: fields[4..].iter().map(|s| s.to_string()).collect(),
                    checkpoint: if kind == "repack-error" {
                        Checkpoint::OnError
                    } else {
                        Checkpoint::StageBoundary
                    },
                    spec_texts: Vec::new(),
                };
                (req.query_text(), req.anchor_texts())
            }
            other => panic!("unknown request kind {other}"),
        };
        let r = run_pipeline(&tok, &store, &index, &query, &anchors, &cfg);
        println!(
            "PACK\t{id}\t{}\t{}\t{:.2}\t{:.2}\t{}",
            r.packed.facts.len(),
            r.packed.total_tokens,
            r.top_score,
            r.floor_seed_score,
            r.bridge_count
        );
        for fid in &r.packed.facts {
            println!(
                "FACT\t{id}\t{}\t{:.2}\t{}",
                r.origin.get(fid).copied().unwrap_or("?"),
                r.score.get(fid).copied().unwrap_or(0.0),
                text_of(&tok, &store, *fid)
            );
        }
    }
}

fn debug(path: &str, query: &str) {
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(path).expect("read statements");
    let mut store = Store::new();
    let mut index = Index::new();
    let base = today();
    for line in text.lines().filter(|l| !l.trim().is_empty()) {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            line,
            "wikidata",
            base,
        );
    }
    let qt = tok.encode_text(query);
    let scored = retrieve(&index, &store, &qt, 64);
    for (id, s) in scored.iter().take(12) {
        let f = store.get(*id).expect("fact");
        println!(
            "[{s:.2}] subj={:?} pred={:?} valid={:?}..{:?} explicit={} entities={:?} | {}",
            f.subject,
            f.predicate,
            f.valid_from,
            f.valid_to,
            f.validity_explicit,
            f.entities
                .iter()
                .map(|e| e.surface.as_str())
                .collect::<Vec<_>>(),
            format!(
                "cost={} src={} {}",
                f.token_len() + 1,
                f.source.pack,
                tok.decode(&f.block.tokens)
            )
        );
    }
    println!("today={base}");
    for (label, cfg) in [
        (
            "default+refday",
            PackConfig {
                reference_day: Some(base),
                ..PackConfig::default()
            },
        ),
        ("default", PackConfig::default()),
        (
            "sat1+refday",
            PackConfig {
                saturation: 1.0,
                reference_day: Some(base),
                ..PackConfig::default()
            },
        ),
    ] {
        let r = run_pipeline(&tok, &store, &index, query, &[], &cfg);
        let gold_in = r
            .packed
            .facts
            .iter()
            .any(|id| text_of(&tok, &store, *id).contains("France"));
        println!(
            "{label}: pack={} tok={} france_in_pack={gold_in}",
            r.packed.facts.len(),
            r.packed.total_tokens
        );
        for id in r.packed.facts.iter().take(5) {
            println!(
                "    [{:.2}] {}",
                r.score.get(id).copied().unwrap_or(0.0),
                text_of(&tok, &store, *id)
            );
        }
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(|s| s.as_str()) {
        Some("tokens") => {
            let tok = O200kTokenizer::new();
            for s in &args[1..] {
                let ids = tok.encode_text(s);
                println!(
                    "{s:?} -> {:?}",
                    ids.iter()
                        .map(|t| (*t, tok.decode(&[*t])))
                        .collect::<Vec<_>>()
                );
            }
        }
        Some("debug") => debug(&args[1], &args[2]),
        Some("prod") => prod(&args[1]),
        Some("coding") => coding(&args[1], &args[2]),
        _ => {
            eprintln!(
                "usage: pack_precision prod <statements.txt> | coding <spec_facts.txt> <requests>"
            );
            std::process::exit(2);
        }
    }
}
