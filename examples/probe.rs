//! Recall probe: on a deterministic synthetic corpus, measure how
//! often the gold fact for a query lands inside the pack at budgets
//! 100 / 250 / 500 (recall@budget).
//!
//! Corpus (fixed-seed LCG, fully reproducible): for each entity there
//! is one gold fact (`entN capital is capN`), three same-entity
//! distractor facts (other attributes, plus an outdated-capital fact
//! that shares the entity and attribute tokens but not the query's
//! full phrasing), and LCG-generated filler facts over a small
//! vocabulary. Cross-entity facts act as further distractors.
//!
//! Draft choices, made for measurement isolation rather than as
//! design decisions: the naive tokenizer is used (speed), and pack
//! saturation is disabled (1.0) so the probe isolates retrieval +
//! budget from the saturation rule.
//!
//! Run with: `cargo run --example probe`

use babelea::atomize::SentenceAtomizer;
use babelea::fact::FactId;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::retrieve;
use babelea::store::Store;
use babelea::tokenizer::{NaiveTokenizer, Tokenizer};

/// Knuth MMIX LCG constants; deterministic across runs and platforms.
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

const ENTITIES: usize = 48;
const FILLERS: usize = 200;
const VOCAB: [&str; 8] = [
    "market", "garden", "harbor", "timber", "velvet", "copper", "meadow", "lantern",
];

fn main() {
    let tok = NaiveTokenizer;
    let mut store = Store::new();
    let mut index = Index::new();
    let mut rng = Lcg(0xBABE_1EA5);

    // Gold facts: entity -> capital. Query "entN capital is" targets it.
    let mut gold: Vec<(String, FactId)> = Vec::new();
    for i in 0..ENTITIES {
        let fact = format!("ent{i} capital is cap{i}");
        let ids = ingest(&mut store, &mut index, &SentenceAtomizer, &tok, &fact, "probe", 0);
        gold.push((format!("ent{i} capital is"), ids[0]));
    }
    // Same-entity distractors.
    for i in 0..ENTITIES {
        for fact in [
            format!("ent{i} river is riv{i}"),
            format!("ent{i} mayor is may{i}"),
            format!("ent{i} capital was oldcap{i}"),
        ] {
            ingest(&mut store, &mut index, &SentenceAtomizer, &tok, &fact, "probe", 0);
        }
    }
    // LCG filler facts.
    for _ in 0..FILLERS {
        let a = VOCAB[rng.below(VOCAB.len())];
        let b = VOCAB[rng.below(VOCAB.len())];
        let c = VOCAB[rng.below(VOCAB.len())];
        let fact = format!("{a} {b} {c} report");
        ingest(&mut store, &mut index, &SentenceAtomizer, &tok, &fact, "probe", 0);
    }

    println!("corpus facts: {}", store.len());
    println!("queries: {}", gold.len());
    println!("budget\tqueries\thits\trecall@budget");
    for budget in [100usize, 250, 500] {
        let cfg = PackConfig {
            budget_tokens: budget,
            saturation: 1.0,
        };
        let mut hits = 0usize;
        for (query, gold_id) in &gold {
            let q = tok.encode_text(query);
            let scored = retrieve(&index, &store, &q, 512);
            let packed = pack(&store, &scored, &cfg);
            if packed.facts.contains(gold_id) {
                hits += 1;
            }
        }
        println!(
            "{budget}\t{}\t{hits}\t{:.3}",
            gold.len(),
            hits as f64 / gold.len() as f64
        );
    }
}
