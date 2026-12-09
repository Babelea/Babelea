//! Write-time pipeline: atomize -> resolve -> supersede -> index.
//!
//! All heavy processing happens here, at ingest. Text exists only at
//! this boundary; everything past it is token space.

use crate::fact::{fact_id_for, Day, Fact, FactId, FactKind, SourceRef};
use crate::index::Index;
use crate::store::Store;
use crate::tokenizer::Tokenizer;

/// A raw atomic fact at the ingest boundary, still in text form.
pub struct RawFact {
    pub statement: String,
    /// Byte span in the source text this fact was atomized from.
    pub source_span: (usize, usize),
}

/// Splits source text into atomic, self-contained facts.
///
/// Implementations may use an LLM offline; the rest of the pipeline is
/// deterministic. One claim per fact, no pronouns or context-dependent
/// references.
pub trait Atomizer {
    fn atomize(&self, source: &str) -> Vec<RawFact>;
}

/// Ingest one source text into the store and index.
///
/// Date resolution and entity typing are part of this stage in the full
/// design; in this skeleton, entities are left empty and dates unresolved
/// (TODO: resolver stage), which the type system surfaces via
/// `valid_from: None` on the produced facts.
pub fn ingest<A: Atomizer, T: Tokenizer>(
    store: &mut Store,
    index: &mut Index,
    atomizer: &A,
    tokenizer: &T,
    source_text: &str,
    source_pack: &str,
    recorded_at: Day,
) -> Vec<FactId> {
    let mut ids = Vec::new();
    for raw in atomizer.atomize(source_text) {
        let block = tokenizer.encode_fact(&raw.statement);
        let id = fact_id_for(&block);
        let fact = Fact {
            id,
            surface_tokens: block.tokens.clone(),
            block,
            entities: Vec::new(), // TODO: entity typing stage
            kind: FactKind::Assertion,
            valid_from: None, // TODO: date resolution stage
            valid_to: None,
            recorded_at,
            supersedes: None,
            superseded_by: None,
            source: SourceRef {
                pack: source_pack.to_string(),
                span: raw.source_span,
            },
        };
        index.add(&fact);
        store.insert(fact);
        ids.push(id);
    }
    ids
}
