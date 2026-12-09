//! Structural invariants of the skeleton: exact budget, determinism,
//! supersession exclusion, snapshot pinning.

use babelea::fact::TokenId;
use babelea::index::Index;
use babelea::ingest::{ingest, Atomizer, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::reader::Reader;
use babelea::retrieve::retrieve;
use babelea::serialize::serialize;
use babelea::store::Store;
use babelea::tokenizer::NaiveTokenizer;
use babelea::{answer_query, tokenizer::Tokenizer};

struct LineAtomizer;
impl Atomizer for LineAtomizer {
    fn atomize(&self, source: &str) -> Vec<RawFact> {
        source
            .lines()
            .filter(|l| !l.trim().is_empty())
            .map(|l| RawFact {
                statement: l.to_string(),
                source_span: (0, l.len()),
            })
            .collect()
    }
}

struct EchoReader;
impl Reader for EchoReader {
    fn answer(&self, _query: &[TokenId], pack: &[TokenId]) -> String {
        pack.len().to_string()
    }
}

fn build_store() -> (Store, Index, NaiveTokenizer) {
    let mut store = Store::new();
    let mut index = Index::new();
    let tok = NaiveTokenizer;
    let src = "alice likes tea\nalice works in kyoto\nbob likes coffee\n\
               alice visited nara in spring\ncarol studies rust daily";
    ingest(&mut store, &mut index, &LineAtomizer, &tok, src, "pack-a", 0);
    (store, index, tok)
}

#[test]
fn pack_never_exceeds_exact_budget() {
    let (store, index, tok) = build_store();
    let q = tok.encode_text("alice likes");
    let scored = retrieve(&index, &store, &q, 64);
    let cfg = PackConfig {
        budget_tokens: 12,
        saturation: 0.7,
    };
    let p = pack(&store, &scored, &cfg);
    assert!(p.total_tokens <= 12, "pack exceeded budget: {}", p.total_tokens);
    let tokens = serialize(&store, &p, tok.delimiter());
    assert_eq!(tokens.len(), p.total_tokens - usize::from(!p.facts.is_empty()));
}

#[test]
fn query_pipeline_is_deterministic() {
    let (store, index, tok) = build_store();
    let cfg = PackConfig::default();
    let a = answer_query(&store, &index, &tok, &EchoReader, "alice likes tea", &cfg);
    let b = answer_query(&store, &index, &tok, &EchoReader, "alice likes tea", &cfg);
    assert_eq!(a, b);
    assert_ne!(a, "0", "expected a non-empty pack for a matching query");
}

#[test]
fn superseded_facts_are_never_packed() {
    let (mut store, mut index, tok) = build_store();
    let ids = ingest(
        &mut store,
        &mut index,
        &LineAtomizer,
        &tok,
        "alice likes coffee",
        "pack-b",
        1,
    );
    let new_id = ids[0];
    // Supersede the original "alice likes tea" fact.
    let old_id = store
        .active_facts()
        .find(|f| f.source.pack == "pack-a" && f.id != new_id)
        .map(|f| f.id);
    if let Some(old_id) = old_id {
        store.apply_supersession(new_id, old_id);
        let q = tok.encode_text("alice likes");
        let scored = retrieve(&index, &store, &q, 64);
        assert!(scored.iter().all(|(id, _)| *id != old_id));
    }
}

#[test]
fn snapshot_version_advances_on_write() {
    let (store, _, _) = build_store();
    let s1 = store.snapshot();
    assert!(s1.version > 0);
    let mut store2 = Store::new();
    let s0 = store2.snapshot();
    assert_eq!(s0.version, 0);
    let mut index = Index::new();
    let tok = NaiveTokenizer;
    ingest(&mut store2, &mut index, &LineAtomizer, &tok, "x y z", "p", 0);
    assert!(store2.snapshot().version > s0.version);
}
