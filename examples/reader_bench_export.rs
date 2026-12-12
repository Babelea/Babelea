//! Reader bench export: build a deterministic synthetic QA corpus and
//! write one JSONL row per (question, condition) with the full prompt
//! a reader model will receive.
//!
//! Corpus design follows `probe.rs` (same attr distractors and LCG
//! fillers) and adds a supersession section. 8 questions per category,
//! 4 categories (direct / paraphrase / bridge / supersession), 32
//! questions total. Three conditions per question, all at a 500-token
//! evidence budget:
//!
//! - `babelea`: the library pipeline (ingest with atomize / resolve /
//!   auto-supersession, surprisal retrieve, one bridge round, pack,
//!   canonical serialize), decoded back to text for the reader.
//! - `raw`: plain sentences from the same corpus, ranked only by
//!   distinct query-token overlap, cut at the same budget. No
//!   atomize / supersession / bridge processing.
//! - `none`: no evidence, question only.
//!
//! Pack saturation is disabled (1.0), as in the probe, so the bench
//! isolates retrieval + supersession + bridge from the saturation
//! draft rule. This is a measurement choice, not a design decision.
//!
//! Run with: `cargo run --example reader_bench_export -- <out.jsonl>`
//! (default output: `bench/prompts.jsonl`).
//!
//! Container variants (bench-only A/B, library defaults untouched):
//! `--variant V0|V1|V2|V3 [--categories direct,supersession,bridge]`
//! emits one row per question with `condition` set to the variant:
//! - `V0`: current form — instruction + labels + pack decoded with
//!   the o200k delimiter literal (identical prompt to `babelea`).
//! - `V1`: minimal prompt (evidence + question, no instruction, no
//!   labels) + current pack.
//! - `V2`: minimal prompt + readable container: score floor
//!   (facts scoring >= 0.5 x the top retrieve score only), facts
//!   joined by newlines instead of the delimiter literal, and the
//!   retrieval rank-0 fact moved to the tail of the pack.
//! - `V3`: V2 container + pattern completion: instead of a question,
//!   the prompt ends with a fact-shaped sentence stub whose natural
//!   continuation is the answer.

use babelea::atomize::SentenceAtomizer;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{expand_bridge, retrieve};
use babelea::serialize::serialize;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashSet;

const BUDGET: usize = 500;
const INSTRUCTION: &str =
    "Answer using only the evidence below. Reply with only the name of the answer, nothing else.";

struct Lcg(u64);
impl Lcg {
    fn next(&mut self) -> u64 {
        self.0 = self
            .0
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        self.0 >> 11
    }
    fn below(&mut self, n: usize) -> usize {
        (self.next() % n as u64) as usize
    }
}

const ATTRS: [(&str, &str); 19] = [
    ("works", "City"),
    ("lives", "Town"),
    ("plays", "Sport"),
    ("reads", "Book"),
    ("drives", "Car"),
    ("speaks", "Lang"),
    ("owns", "Pet"),
    ("wears", "Hat"),
    ("cooks", "Meal"),
    ("paints", "Art"),
    ("sings", "Song"),
    ("grows", "Plant"),
    ("fixes", "Tool"),
    ("rides", "Bike"),
    ("collects", "Coin"),
    ("watches", "Film"),
    ("writes", "Poem"),
    ("builds", "Model"),
    ("sails", "Boat"),
];
const VOCAB: [&str; 8] = [
    "market", "garden", "harbor", "timber", "velvet", "copper", "meadow", "lantern",
];

struct Question {
    id: String,
    category: &'static str,
    question: String,
    retrieval_query: String,
    gold: String,
    /// Pattern-completion prefix for the V3 variant: a fact-shaped
    /// sentence stub whose natural continuation is the gold answer.
    completion: String,
}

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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let out_path = args
        .iter()
        .find(|a| a.ends_with(".jsonl"))
        .cloned()
        .unwrap_or_else(|| "bench/prompts.jsonl".to_string());
    let flag = |name: &str| -> Option<String> {
        args.windows(2).find(|w| w[0] == name).map(|w| w[1].clone())
    };
    let variant = flag("--variant");
    let categories: Option<Vec<String>> =
        flag("--categories").map(|v| v.split(',').map(|s| s.trim().to_string()).collect());
    let tok = O200kTokenizer::new();

    // ---------- corpus + questions ----------
    let mut sentences: Vec<String> = Vec::new();
    let mut questions: Vec<Question> = Vec::new();
    let mut push = |sentences: &mut Vec<String>, s: String| sentences.push(s);

    // direct: "{P} likes {Drink} daily special"
    let d_persons = [
        "Aria", "Bruno", "Carla", "Dario", "Elena", "Felix", "Greta", "Hugo",
    ];
    let d_drinks = [
        "Zorba", "Yalba", "Xenra", "Wilto", "Vamra", "Ulba", "Tazra", "Solba",
    ];
    for (i, (p, d)) in d_persons.iter().zip(&d_drinks).enumerate() {
        push(&mut sentences, format!("{p} likes {d} daily special"));
        push(&mut sentences, format!("{p} likes Snack{i} daily special"));
        for (verb, obj) in ATTRS {
            push(&mut sentences, format!("{p} {verb} {obj}{i} daily special"));
        }
        questions.push(Question {
            id: format!("direct-{i}"),
            category: "direct",
            question: format!("Which daily special does {p} like?"),
            retrieval_query: format!("{p} likes daily special"),
            gold: d.to_string(),
            completion: format!("{p} likes"),
        });
    }

    // paraphrase: "{P} works at {Work}"; question uses "labor(s)".
    let p_persons = [
        "Iris", "Jonas", "Kira", "Liam", "Mona", "Nils", "Olga", "Petr",
    ];
    let p_works = [
        "Nordlab", "Estbank", "Sudwerk", "Vestholm", "Ostmark", "Alpbau", "Rinza", "Kalmo",
    ];
    for (i, (p, w)) in p_persons.iter().zip(&p_works).enumerate() {
        push(&mut sentences, format!("{p} works at {w}"));
        for (verb, obj) in ATTRS.iter().filter(|(v, _)| *v != "works").take(10) {
            push(&mut sentences, format!("{p} {verb} {obj}{i}"));
        }
        questions.push(Question {
            id: format!("paraphrase-{i}"),
            category: "paraphrase",
            question: format!("Where does {p} labor?"),
            retrieval_query: format!("{p} labors"),
            gold: w.to_string(),
            completion: format!("{p} works at"),
        });
    }

    // bridge: seed "The chef serves {Drink} with {Dish}" + gold
    // "{P} likes {Drink} daily special"; question asks who likes the
    // drink served with the dish (two hops via the drink entity).
    let b_persons = [
        "Quinn", "Rosa", "Sven", "Tara", "Umar", "Vera", "Walt", "Xenia",
    ];
    let b_drinks = [
        "Orba", "Palba", "Qirba", "Ralba", "Selba", "Torba", "Ulmi", "Velba",
    ];
    let b_dishes = [
        "Ashka", "Beshka", "Ceshka", "Deshka", "Eshka", "Feshka", "Geshka", "Heshka",
    ];
    for (i, ((p, d), dish)) in b_persons.iter().zip(&b_drinks).zip(&b_dishes).enumerate() {
        push(&mut sentences, format!("{p} likes {d} daily special"));
        push(&mut sentences, format!("{p} likes SnackB{i} daily special"));
        for (verb, obj) in ATTRS {
            push(
                &mut sentences,
                format!("{p} {verb} {obj}B{i} daily special"),
            );
        }
        push(&mut sentences, format!("The chef serves {d} with {dish}"));
        questions.push(Question {
            id: format!("bridge-{i}"),
            category: "bridge",
            question: format!("Who likes the drink that the chef serves with {dish}?"),
            retrieval_query: format!("{dish} chef serves"),
            gold: p.to_string(),
            completion: format!("The drink served with {dish} is liked by"),
        });
    }

    // supersession: old city (2026-01-05) then new city (2026-06-01),
    // same subject; the new fact must supersede the old at ingest.
    // Two-word names: the entity typer only surfaces multi-word
    // capitalized runs at sentence start, and the supersession
    // subject key is the first entity surface — a one-word name
    // would make the two work facts land on different subjects
    // (the cities) and never supersede. Verified by a debug run.
    let s_persons = [
        "Sana Park",
        "Teo Lin",
        "Uma Chen",
        "Vito Rey",
        "Wren Ho",
        "Yuri Tan",
        "Zara Kim",
        "Aldo Fox",
    ];
    let s_old = [
        "Anvik", "Belvik", "Corvik", "Danvik", "Ervik", "Falvik", "Gorvik", "Hanvik",
    ];
    let s_new = [
        "Anora", "Belora", "Corora", "Danora", "Erora", "Falora", "Gorora", "Hanora",
    ];
    for (i, ((p, old), new)) in s_persons.iter().zip(&s_old).zip(&s_new).enumerate() {
        push(
            &mut sentences,
            format!("{p} works in {old} since 2026-01-05"),
        );
        for (verb, obj) in [
            ("reads", "Book"),
            ("owns", "Pet"),
            ("plays", "Sport"),
            ("sings", "Song"),
            ("drives", "Car"),
        ] {
            push(&mut sentences, format!("{p} {verb} {obj}S{i}"));
        }
        push(
            &mut sentences,
            format!("{p} works in {new} since 2026-06-01"),
        );
        questions.push(Question {
            id: format!("supersession-{i}"),
            category: "supersession",
            question: format!("Which city does {p} work in now?"),
            retrieval_query: format!("{p} works in"),
            gold: new.to_string(),
            completion: format!("{p} works in"),
        });
    }

    // LCG fillers, same recipe as the probe.
    let mut rng = Lcg(0xBABE_1EA5);
    for _ in 0..200 {
        let a = VOCAB[rng.below(VOCAB.len())];
        let b = VOCAB[rng.below(VOCAB.len())];
        let c = VOCAB[rng.below(VOCAB.len())];
        push(&mut sentences, format!("{a} {b} {c} report"));
    }

    // ---------- ingest the whole corpus into Babelea ----------
    let mut store = Store::new();
    let mut index = Index::new();
    for s in &sentences {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            s,
            "bench",
            0,
        );
    }
    eprintln!(
        "corpus sentences: {}, store facts: {}",
        sentences.len(),
        store.len()
    );

    // ---------- per-question evidence ----------
    let cfg = PackConfig {
        budget_tokens: BUDGET,
        saturation: 1.0,
        predicate_class_saturation: false,
        min_top_score: 0.0,
        reference_day: None,
        min_relative_score: 0.0,
        entity_saturation: 1.0,
        min_marginal_gain_ratio: 0.0,
        predicate_evidence_exempt: false,
        derived_predicate_exempt: true,
        predicate_exempt_requires_subject_anchor: false,
        next_task_reserve_fraction: 0.0,
        next_task_reserve_floor_ratio: 0.0,
        next_task_reserve_at_risk_only: false,
        anchor_retention_floor_ratio: 0.0,
        anchor_retention_next_task: false,
        anchor_shape_retention: false,
        anchor_shape_retention_floor_ratio: 0.0,
        anchor_shape_retention_next_task: false,
        gain_length_exponent: 1.0,
        prose_floor_median_len: 0,
        prose_floor_ratio: 0.0,
        serialize_fact_titles: false,
    }; // gate and relative floor off: historical bench reproduction
    let mut rows: Vec<String> = Vec::new();
    for q in &questions {
        // (A) babelea pack
        let q_tokens = tok.encode_text(&q.retrieval_query);
        let mut scored = retrieve(&index, &store, &q_tokens, 512);
        let extra = expand_bridge(&store, &scored);
        if !extra.is_empty() {
            let floor = scored.iter().map(|(_, s)| *s).fold(f64::INFINITY, f64::min);
            let bridge_score = if floor.is_finite() { floor * 0.5 } else { 0.0 };
            for id in extra {
                scored.push((id, bridge_score));
            }
        }
        let packed = pack(&store, &index, &tok, &q_tokens, &scored, &cfg);
        let pack_tokens = serialize(&store, &packed, tok.delimiter());
        let babelea_text = tok.decode(&pack_tokens);
        let babelea_tokens = pack_tokens.len();

        // ---------- container variants (bench-only A/B) ----------
        if let Some(v) = variant.as_deref() {
            if let Some(cats) = &categories {
                if !cats.iter().any(|c| c == q.category) {
                    continue;
                }
            }
            let (evidence, ev_tokens, prompt) = match v {
                "V0" => (
                    babelea_text.clone(),
                    babelea_tokens,
                    format!(
                        "{INSTRUCTION}\n\nEvidence:\n{babelea_text}\n\nQuestion: {}\nAnswer:",
                        q.question
                    ),
                ),
                "V1" => (
                    babelea_text.clone(),
                    babelea_tokens,
                    format!("{babelea_text}\n\n{}", q.question),
                ),
                "V2" | "V3" => {
                    // Score floor on the retrieve scores (before the
                    // bridge additions), then the same bridge round
                    // from the surviving seeds, then packing.
                    let top = scored
                        .iter()
                        .map(|(_, s)| *s)
                        .fold(f64::NEG_INFINITY, f64::max);
                    let rank0 = retrieve(&index, &store, &q_tokens, 1)
                        .first()
                        .map(|(id, _)| *id);
                    let mut fscored: Vec<_> = retrieve(&index, &store, &q_tokens, 512)
                        .into_iter()
                        .filter(|(_, s)| *s >= 0.5 * top)
                        .collect();
                    let fextra = expand_bridge(&store, &fscored);
                    if !fextra.is_empty() {
                        let fl = fscored
                            .iter()
                            .map(|(_, s)| *s)
                            .fold(f64::INFINITY, f64::min);
                        let bs = if fl.is_finite() { fl * 0.5 } else { 0.0 };
                        for id in fextra {
                            fscored.push((id, bs));
                        }
                    }
                    let mut fpacked = pack(&store, &index, &tok, &q_tokens, &fscored, &cfg);
                    // Tail-top: retrieval rank-0 fact goes last.
                    if let Some(r0) = rank0 {
                        if let Some(pos) = fpacked.facts.iter().position(|id| *id == r0) {
                            let f = fpacked.facts.remove(pos);
                            fpacked.facts.push(f);
                        }
                    }
                    let ev = fpacked
                        .facts
                        .iter()
                        .map(|id| tok.decode(&store.get(*id).expect("fact").block.tokens))
                        .collect::<Vec<_>>()
                        .join("\n");
                    let prompt = if v == "V2" {
                        format!("{ev}\n\n{}", q.question)
                    } else {
                        format!("{ev}\n{}", q.completion)
                    };
                    (ev.clone(), fpacked.total_tokens, prompt)
                }
                other => panic!("unknown variant {other}"),
            };
            let gold_in = evidence.to_lowercase().contains(&q.gold.to_lowercase());
            rows.push(format!(
                "{{\"id\":\"{}\",\"category\":\"{}\",\"condition\":\"{}\",\"question\":\"{}\",\"gold\":\"{}\",\"evidence_tokens\":{},\"gold_in_evidence\":{},\"prompt\":\"{}\"}}",
                json_escape(&q.id),
                q.category,
                v,
                json_escape(&q.question),
                json_escape(&q.gold),
                ev_tokens,
                gold_in,
                json_escape(&prompt),
            ));
            continue;
        }

        // (B) raw arm: distinct query-token overlap, corpus order ties.
        let q_set: HashSet<u32> = q_tokens.iter().copied().collect();
        let mut raw_scored: Vec<(usize, usize, &String)> = sentences
            .iter()
            .enumerate()
            .map(|(idx, s)| {
                let st: HashSet<u32> = tok.encode_text(s).into_iter().collect();
                (idx, st.intersection(&q_set).count(), s)
            })
            .filter(|(_, sc, _)| *sc > 0)
            .collect();
        raw_scored.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
        let mut raw_parts: Vec<&str> = Vec::new();
        let mut raw_tokens = 0usize;
        for (_, _, s) in &raw_scored {
            let n = tok.encode_text(s).len() + 1;
            if raw_tokens + n > BUDGET {
                continue;
            }
            raw_tokens += n;
            raw_parts.push(s.as_str());
        }
        let raw_text = raw_parts.join("\n");

        for (condition, evidence, ev_tokens) in [
            ("babelea", babelea_text.as_str(), babelea_tokens),
            ("raw", raw_text.as_str(), raw_tokens),
            ("none", "", 0usize),
        ] {
            let prompt = if condition == "none" {
                format!(
                    "{INSTRUCTION}\n\nEvidence:\n(none)\n\nQuestion: {}\nAnswer:",
                    q.question
                )
            } else {
                format!(
                    "{INSTRUCTION}\n\nEvidence:\n{evidence}\n\nQuestion: {}\nAnswer:",
                    q.question
                )
            };
            let gold_in = if condition == "none" {
                false
            } else {
                evidence.to_lowercase().contains(&q.gold.to_lowercase())
            };
            rows.push(format!(
                "{{\"id\":\"{}\",\"category\":\"{}\",\"condition\":\"{}\",\"question\":\"{}\",\"gold\":\"{}\",\"evidence_tokens\":{},\"gold_in_evidence\":{},\"prompt\":\"{}\"}}",
                json_escape(&q.id),
                q.category,
                condition,
                json_escape(&q.question),
                json_escape(&q.gold),
                ev_tokens,
                gold_in,
                json_escape(&prompt),
            ));
        }
    }

    if let Some(parent) = std::path::Path::new(&out_path).parent() {
        if !parent.as_os_str().is_empty() {
            std::fs::create_dir_all(parent).expect("create output dir");
        }
    }
    std::fs::write(&out_path, rows.join("\n") + "\n").expect("write jsonl");
    eprintln!("wrote {} rows to {out_path}", rows.len());
}
