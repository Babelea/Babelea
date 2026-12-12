//! Failure analysis dump: for each bench question, emit the babelea
//! pack in presentation order with per-fact retrieve scores and token
//! offsets, so pack position / score-gap correlations can be computed
//! against the reader results in bench/.
//!
//! Corpus construction is identical to `reader_bench_export.rs`.
//! Run with: `cargo run --example failure_analysis -- <out.jsonl>`

use babelea::atomize::SentenceAtomizer;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{expand_bridge, retrieve};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};

const BUDGET: usize = 500;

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

struct Question {
    id: String,
    category: &'static str,
    retrieval_query: String,
    gold: String,
    gold_stmt: String,
    distractor_stmt: Option<String>,
}

fn main() {
    let out_path = std::env::args()
        .nth(1)
        .unwrap_or_else(|| "bench/failure_analysis.jsonl".to_string());
    let tok = O200kTokenizer::new();

    let mut sentences: Vec<String> = Vec::new();
    let mut questions: Vec<Question> = Vec::new();

    let d_persons = [
        "Aria", "Bruno", "Carla", "Dario", "Elena", "Felix", "Greta", "Hugo",
    ];
    let d_drinks = [
        "Zorba", "Yalba", "Xenra", "Wilto", "Vamra", "Ulba", "Tazra", "Solba",
    ];
    for (i, (p, d)) in d_persons.iter().zip(&d_drinks).enumerate() {
        sentences.push(format!("{p} likes {d} daily special"));
        sentences.push(format!("{p} likes Snack{i} daily special"));
        for (verb, obj) in ATTRS {
            sentences.push(format!("{p} {verb} {obj}{i} daily special"));
        }
        questions.push(Question {
            id: format!("direct-{i}"),
            category: "direct",
            retrieval_query: format!("{p} likes daily special"),
            gold: d.to_string(),
            gold_stmt: format!("{p} likes {d} daily special"),
            distractor_stmt: Some(format!("{p} likes Snack{i} daily special")),
        });
    }

    let p_persons = [
        "Iris", "Jonas", "Kira", "Liam", "Mona", "Nils", "Olga", "Petr",
    ];
    let p_works = [
        "Nordlab", "Estbank", "Sudwerk", "Vestholm", "Ostmark", "Alpbau", "Rinza", "Kalmo",
    ];
    for (i, (p, w)) in p_persons.iter().zip(&p_works).enumerate() {
        sentences.push(format!("{p} works at {w}"));
        for (verb, obj) in ATTRS.iter().filter(|(v, _)| *v != "works").take(10) {
            sentences.push(format!("{p} {verb} {obj}{i}"));
        }
        questions.push(Question {
            id: format!("paraphrase-{i}"),
            category: "paraphrase",
            retrieval_query: format!("{p} labors"),
            gold: w.to_string(),
            gold_stmt: format!("{p} works at {w}"),
            distractor_stmt: None,
        });
    }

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
        sentences.push(format!("{p} likes {d} daily special"));
        sentences.push(format!("{p} likes SnackB{i} daily special"));
        for (verb, obj) in ATTRS {
            sentences.push(format!("{p} {verb} {obj}B{i} daily special"));
        }
        sentences.push(format!("The chef serves {d} with {dish}"));
        questions.push(Question {
            id: format!("bridge-{i}"),
            category: "bridge",
            retrieval_query: format!("{dish} chef serves"),
            gold: p.to_string(),
            gold_stmt: format!("{p} likes {d} daily special"),
            distractor_stmt: Some(format!("{p} likes SnackB{i} daily special")),
        });
    }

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
        sentences.push(format!("{p} works in {old} since 2026-01-05"));
        for (verb, obj) in [
            ("reads", "Book"),
            ("owns", "Pet"),
            ("plays", "Sport"),
            ("sings", "Song"),
            ("drives", "Car"),
        ] {
            sentences.push(format!("{p} {verb} {obj}S{i}"));
        }
        sentences.push(format!("{p} works in {new} since 2026-06-01"));
        questions.push(Question {
            id: format!("supersession-{i}"),
            category: "supersession",
            retrieval_query: format!("{p} works in"),
            gold: new.to_string(),
            gold_stmt: format!("{p} works in {new} since 2026-06-01"),
            distractor_stmt: None,
        });
    }

    let mut rng = Lcg(0xBABE_1EA5);
    for _ in 0..200 {
        let a = VOCAB[rng.below(VOCAB.len())];
        let b = VOCAB[rng.below(VOCAB.len())];
        let c = VOCAB[rng.below(VOCAB.len())];
        sentences.push(format!("{a} {b} {c} report"));
    }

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
        let score_of: std::collections::HashMap<_, f64> = scored.iter().copied().collect();
        // Retrieval rank (score desc, id asc) as in retrieve().
        let mut ranked = scored.clone();
        ranked.sort_by(|a, b| {
            b.1.partial_cmp(&a.1)
                .unwrap_or(std::cmp::Ordering::Equal)
                .then(a.0.cmp(&b.0))
        });
        let rank_of: std::collections::HashMap<_, usize> = ranked
            .iter()
            .enumerate()
            .map(|(i, (id, _))| (*id, i))
            .collect();

        let packed = pack(&store, &index, &tok, &q_tokens, &scored, &cfg);
        let mut offset = 0usize;
        let mut facts_json: Vec<String> = Vec::new();
        for (pos, id) in packed.facts.iter().enumerate() {
            let f = store.get(*id).expect("fact exists");
            let stmt = tok.decode(&f.block.tokens);
            facts_json.push(format!(
                "{{\"pos\":{},\"stmt\":\"{}\",\"score\":{},\"rank\":{},\"tok_off\":{},\"tok_len\":{}}}",
                pos,
                json_escape(&stmt),
                score_of.get(id).copied().unwrap_or(f64::NAN),
                rank_of.get(id).copied().unwrap_or(usize::MAX),
                offset,
                f.token_len(),
            ));
            offset += f.token_len() + 1;
        }
        rows.push(format!(
            "{{\"id\":\"{}\",\"category\":\"{}\",\"gold\":\"{}\",\"gold_stmt\":\"{}\",\"distractor_stmt\":{},\"n_pack\":{},\"facts\":[{}]}}",
            json_escape(&q.id),
            q.category,
            json_escape(&q.gold),
            json_escape(&q.gold_stmt),
            match &q.distractor_stmt {
                Some(d) => format!("\"{}\"", json_escape(d)),
                None => "null".to_string(),
            },
            packed.facts.len(),
            facts_json.join(","),
        ));
    }
    std::fs::write(&out_path, rows.join("\n") + "\n").expect("write jsonl");
    eprintln!("wrote {} rows to {out_path}", rows.len());
}
