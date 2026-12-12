//! Cycle 15 external bench export (HotpotQA A/B): build one pooled
//! store from the sampled questions' distractor paragraphs and
//! export Babelea packs per question/condition as JSONL.
//!
//! Ingest: one paragraph per `ingest_with_title` call (cycle 17) —
//! the paragraph title is registered as an alias surface for every
//! fact atomized from it (index surface + gate entity route) and
//! carried as the fact's title field, so the default pack config
//! serializes it as a budget-charged prefix, like the raw
//! baseline's "Title: " sentence units. (Cycles 15/16 registered
//! the title as alias only and measured the serialization as an
//! opt-in variant.)
//! Pack config is the production default with only `budget_tokens`
//! set (250 / 500); `reference_day` stays `None` (Wikipedia text
//! carries no validity clauses to arbitrate).
//!
//! Conditions:
//! - `babelea250` / `babelea500`: full pipeline
//!   (`candidates_for_query`: anchor seeds + bridge expansion).
//! - `babelea250-nobridge`: ablation — anchor seeds only, same pack.
//! - `babelea250-nogate`: ablation — full candidates, gate off
//!   (`min_top_score = 0`), exported for pack-level diagnosis.
//!
//! Usage: `cargo run --release --example hotpot_export --
//! <corpus.tsv> <questions.tsv> <out.jsonl>`
//! corpus.tsv: `title \t paragraph text`; questions.tsv:
//! `id \t type \t answer \t question`.

use babelea::atomize::SentenceAtomizer;
use babelea::index::Index;
use babelea::ingest::ingest_with_title;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query, query_anchors, retrieve_with_anchors};
use babelea::serialize::{serialize, serialize_with_titles};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::Instant;

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 3 {
        eprintln!("usage: hotpot_export <corpus.tsv> <questions.tsv> <out.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let corpus = std::fs::read_to_string(&args[0]).unwrap();
    let questions = std::fs::read_to_string(&args[1]).unwrap();

    let mut store = Store::new();
    let mut index = Index::new();
    let t0 = Instant::now();
    let mut paragraphs = 0usize;
    for line in corpus.lines() {
        let Some((title, text)) = line.split_once('\t') else {
            continue;
        };
        ingest_with_title(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            text,
            title,
            title,
            20_000,
        );
        paragraphs += 1;
    }
    let active = store.active_facts().count();
    let derived = store
        .active_facts()
        .filter(|f| !f.derived_from.is_empty())
        .count();
    eprintln!(
        "ingest paragraphs={paragraphs} facts={} active={active} superseded={} derived_active={derived} seconds={:.2}",
        store.len(),
        store.len() - active,
        t0.elapsed().as_secs_f64()
    );

    // Cycle 19: BABELEA_HOTPOT_MINIMAL=1 exports only the budget
    // sweep conditions (100/250/500, titled + notitle) and skips
    // the k256 / seeds-only candidate calls — for large corpora
    // where each candidate/pack call is expensive. Exported packs
    // are identical to the full mode's same-named conditions.
    let minimal = std::env::var("BABELEA_HOTPOT_MINIMAL").is_ok_and(|v| v == "1");
    let mut out = String::new();
    let mut qi = 0usize;
    for line in questions.lines() {
        let fields: Vec<&str> = line.splitn(4, '\t').collect();
        if fields.len() < 4 {
            continue;
        }
        qi += 1;
        if qi % 10 == 0 {
            eprintln!("question {qi} elapsed={:.1}s", t0.elapsed().as_secs_f64());
        }
        let (id, qtype, answer, question) = (fields[0], fields[1], fields[2], fields[3]);
        let qt = tok.encode_text(question);
        let (scored, seed_count) = candidates_for_query(&store, &index, &tok, question, &[], 64);
        let (scored_k256, _) =
            candidates_for_query(&store, &index, &tok, question, &[], 256);
        let anchors = query_anchors(&tok, question);
        let seeds_only = retrieve_with_anchors(&index, &store, &qt, &anchors, 64);

        // Cycle 16: BABELEA_HOTPOT_FLOOR overrides both floors of
        // the babelea250/500 conditions for floor sensitivity.
        let floor = std::env::var("BABELEA_HOTPOT_FLOOR")
            .ok()
            .and_then(|v| v.parse::<f64>().ok());
        let all_conditions: [(&str, &[(babelea::fact::FactId, f64)], PackConfig); 12] = [
            (
                "babelea250",
                &scored,
                PackConfig {
                    budget_tokens: 250,
                    min_relative_score: floor.unwrap_or(
                        PackConfig::default().min_relative_score,
                    ),
                    min_marginal_gain_ratio: floor.unwrap_or(
                        PackConfig::default().min_marginal_gain_ratio,
                    ),
                    ..PackConfig::default()
                },
            ),
            (
                "babelea500",
                &scored,
                PackConfig {
                    budget_tokens: 500,
                    min_relative_score: floor.unwrap_or(
                        PackConfig::default().min_relative_score,
                    ),
                    min_marginal_gain_ratio: floor.unwrap_or(
                        PackConfig::default().min_marginal_gain_ratio,
                    ),
                    ..PackConfig::default()
                },
            ),
            (
                "babelea250-nobridge",
                &seeds_only,
                PackConfig {
                    budget_tokens: 250,
                    ..PackConfig::default()
                },
            ),
            (
                "babelea250-nogate",
                &scored,
                PackConfig {
                    budget_tokens: 250,
                    min_top_score: 0.0,
                    ..PackConfig::default()
                },
            ),
            (
                "babelea250-nofloor",
                &scored,
                PackConfig {
                    budget_tokens: 250,
                    min_relative_score: 0.0,
                    min_marginal_gain_ratio: 0.0,
                    ..PackConfig::default()
                },
            ),
            (
                "babelea250-k256",
                &scored_k256,
                PackConfig {
                    budget_tokens: 250,
                    ..PackConfig::default()
                },
            ),
            (
                // Cycle 16: title serialization with the title
                // tokens charged to the 250 budget.
                "babelea250-titlebudget",
                &scored,
                PackConfig {
                    budget_tokens: 250,
                    serialize_fact_titles: true,
                    ..PackConfig::default()
                },
            ),
            (
                // Cycle 17: title-field opt-out — the cycle-16
                // default pack, for same-binary before/after.
                "babelea250-notitle",
                &scored,
                PackConfig {
                    budget_tokens: 250,
                    serialize_fact_titles: false,
                    ..PackConfig::default()
                },
            ),
            (
                "babelea500-notitle",
                &scored,
                PackConfig {
                    budget_tokens: 500,
                    serialize_fact_titles: false,
                    ..PackConfig::default()
                },
            ),
            (
                "babelea250-nosat",
                &scored,
                PackConfig {
                    budget_tokens: 250,
                    saturation: 1.0,
                    entity_saturation: 1.0,
                    ..PackConfig::default()
                },
            ),
            (
                // Cycle 19: budget sweep low end.
                "babelea100",
                &scored,
                PackConfig {
                    budget_tokens: 100,
                    ..PackConfig::default()
                },
            ),
            (
                "babelea100-notitle",
                &scored,
                PackConfig {
                    budget_tokens: 100,
                    serialize_fact_titles: false,
                    ..PackConfig::default()
                },
            ),
        ];
        let conditions: Vec<_> = all_conditions
            .into_iter()
            .filter(|(name, _, _)| {
                !minimal
                    || matches!(
                        *name,
                        "babelea100"
                            | "babelea250"
                            | "babelea500"
                            | "babelea100-notitle"
                            | "babelea250-notitle"
                            | "babelea500-notitle"
                            | "babelea250-nobridge"
                            | "babelea250-k256"
                    )
            })
            .collect();
        for (condition, candidates, cfg) in conditions {
            let packed = pack(&store, &index, &tok, &qt, candidates, &cfg);
            let evidence = if cfg.serialize_fact_titles {
                tok.decode(&serialize_with_titles(&store, &packed, tok.delimiter(), &tok))
            } else {
                tok.decode(&serialize(&store, &packed, tok.delimiter()))
            };
            let pack_texts: Vec<String> = packed
                .facts
                .iter()
                .filter_map(|fid| store.get(*fid))
                .map(|f| tok.decode(&f.block.tokens))
                .collect();
            // Cycle 16: title-serialized evidence variant — each
            // fact prefixed with its source paragraph title (the
            // raw baseline's asymmetry), same pack, delimiter
            // joined. Reader-side measurement only; the title
            // tokens are not charged to pack_tokens here, so this
            // is an upper bound on the title effect at equal pack.
            let evidence_title = packed
                .facts
                .iter()
                .filter_map(|fid| store.get(*fid))
                .map(|f| format!("{}: {}", f.source.title.as_deref().unwrap_or(&f.source.pack), tok.decode(&f.block.tokens)))
                .collect::<Vec<_>>()
                .join(&tok.decode(&[tok.delimiter()]));
            let texts_json = pack_texts
                .iter()
                .map(|t| format!("\"{}\"", json_escape(t)))
                .collect::<Vec<_>>()
                .join(",");
            out.push_str(&format!(
                "{{\"id\":\"{}\",\"category\":\"{}\",\"condition\":\"{}\",\"gold\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"seeds\":{},\"candidates\":{},\"evidence\":\"{}\",\"evidence_title\":\"{}\",\"pack_texts\":[{}]}}\n",
                json_escape(id),
                json_escape(qtype),
                condition,
                json_escape(answer),
                packed.facts.len(),
                packed.total_tokens,
                seed_count,
                candidates.len(),
                json_escape(&evidence),
                json_escape(&evidence_title),
                texts_json,
            ));
        }
    }
    std::fs::write(&args[2], out).unwrap();
    eprintln!("wrote {}", args[2]);

    // Candidate-level diagnosis sidecar (BABELEA_HOTPOT_CANDIDATES=path):
    // every scored candidate's rank/score/text, seeds first.
    if let Ok(path) = std::env::var("BABELEA_HOTPOT_CANDIDATES") {
        let mut diag = String::new();
        for line in questions.lines() {
            let fields: Vec<&str> = line.splitn(4, '\t').collect();
            if fields.len() < 4 {
                continue;
            }
            let (id, question) = (fields[0], fields[3]);
            let (scored, seed_count) =
                candidates_for_query(&store, &index, &tok, question, &[], 64);
            for (rank, (fid, score)) in scored.iter().enumerate() {
                let text = store
                    .get(*fid)
                    .map(|f| tok.decode(&f.block.tokens))
                    .unwrap_or_default();
                diag.push_str(&format!(
                    "{{\"id\":\"{}\",\"rank\":{},\"seed\":{},\"score\":{:.4},\"text\":\"{}\"}}\n",
                    json_escape(id),
                    rank,
                    rank < seed_count,
                    score,
                    json_escape(&text),
                ));
            }
        }
        std::fs::write(&path, diag).unwrap();
        eprintln!("wrote {path}");
    }
}
