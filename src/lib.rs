//! Babelea — a knowledge layer one level above RAG.
//!
//! Pipeline stages, core types, and contracts from SPEC.md (v0.2).
//! Write time: sentence atomization, normalization, date resolution,
//! rule-based entity typing, and automatic supersession. Query time:
//! deterministic surprisal retrieval, bridge expansion, submodular
//! packing, and canonical serialization, all in token space. The
//! reader is a replaceable component behind the [`reader::Reader`]
//! trait.

pub mod atomize;
pub mod entities;
pub mod fact;
pub mod index;
pub mod ingest;
pub mod normalize;
pub mod pack;
pub mod reader;
pub mod resolve;
pub mod retrieve;
pub mod serialize;
pub mod store;
pub mod tokenizer;

use fact::TokenId;
use index::Index;
use pack::{pack as run_pack, Pack, PackConfig};
use reader::Reader;
use retrieve::{expand_bridge, retrieve};
use serialize::serialize;
use store::Store;
use tokenizer::Tokenizer;

/// End-to-end query: retrieve -> bridge-expand -> pack -> serialize ->
/// reader. The store snapshot is pinned at entry; if the store changes
/// mid-query the answer is still computed against the pinned version's
/// data, because facts are read through values already selected.
pub fn answer_query<R: Reader, T: Tokenizer>(
    store: &Store,
    index: &Index,
    tokenizer: &T,
    reader: &R,
    query_text: &str,
    cfg: &PackConfig,
) -> String {
    let _snapshot = store.snapshot();
    let query_tokens: Vec<TokenId> = tokenizer.encode_text(query_text);

    let mut scored = retrieve(index, store, &query_tokens, 64);
    // Bridge facts enter with half the lowest seed score, so they fill
    // the pack only after direct hits (draft rule).
    let bridge = expand_bridge(store, &scored);
    if !bridge.is_empty() {
        let floor = scored.iter().map(|(_, s)| *s).fold(f64::INFINITY, f64::min);
        let bridge_score = if floor.is_finite() { floor * 0.5 } else { 0.0 };
        for id in bridge {
            scored.push((id, bridge_score));
        }
    }

    let packed: Pack = run_pack(store, &scored, cfg);
    let tokens = serialize(store, &packed, tokenizer.delimiter());
    reader.answer(&query_tokens, &tokens)
}
