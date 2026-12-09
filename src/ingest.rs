//! Write-time pipeline: atomize -> normalize -> resolve -> supersede
//! -> index.
//!
//! All heavy processing happens here, at ingest. Text exists only at
//! this boundary; everything past it is token space.
//!
//! Per raw fact, ingest:
//! 1. normalizes the statement (see [`crate::normalize`]),
//! 2. tokenizes it independently into a token block,
//! 3. resolves the first date expression to `valid_from`
//!    (see [`crate::resolve`]),
//! 4. types its entities (see [`crate::entities`]),
//! 5. derives a subject key and auto-supersedes older facts.
//!
//! Automatic supersession (draft rule): a new fact supersedes an
//! existing active fact when subject and kind match, both facts have a
//! `valid_from`, and the new `valid_from` is not older than the old
//! one. Facts without a resolved date never auto-supersede.
//!
//! Subject key (draft rule): the surface of the fact's first entity in
//! text order; if the fact has no entities, the first
//! whitespace-delimited token of the normalized statement.

use crate::entities::extract_entities;
use crate::fact::{fact_id_for, Day, Entity, Fact, FactId, FactKind, SourceRef};
use crate::index::Index;
use crate::normalize::normalize_text;
use crate::resolve::find_dates;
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

/// Derive the subject key for a fact (draft rule, see module docs).
fn subject_key(statement: &str, entities: &[Entity]) -> Option<String> {
    if let Some(e) = entities.first() {
        return Some(e.surface.clone());
    }
    statement.split_whitespace().next().map(|s| s.to_string())
}

/// Ingest one source text into the store and index. `recorded_at` is
/// the base day relative dates resolve against, and the facts' record
/// time. Returns the ids of the facts created, in atomization order.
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
        let statement = normalize_text(&raw.statement, recorded_at);
        if statement.trim().is_empty() {
            continue;
        }
        let block = tokenizer.encode_fact(&statement);
        let id = fact_id_for(&block);
        let entities = extract_entities(&statement, tokenizer);
        let valid_from = find_dates(&statement, recorded_at)
            .first()
            .map(|m| m.day);
        let subject = subject_key(&statement, &entities);
        let kind = FactKind::Assertion;

        // Auto-supersession candidates among facts already stored.
        let mut old_ids: Vec<FactId> = Vec::new();
        if let (Some(subj), Some(vf)) = (&subject, valid_from) {
            old_ids = store
                .active_facts()
                .filter(|f| {
                    f.id != id
                        && f.subject.as_deref() == Some(subj.as_str())
                        && f.kind == kind
                        && f.valid_from.map(|old| old <= vf).unwrap_or(false)
                })
                .map(|f| f.id)
                .collect();
            old_ids.sort_unstable();
        }

        let fact = Fact {
            id,
            surface_tokens: block.tokens.clone(),
            block,
            entities,
            kind,
            valid_from,
            valid_to: None,
            recorded_at,
            supersedes: None,
            superseded_by: None,
            subject,
            source: SourceRef {
                pack: source_pack.to_string(),
                span: raw.source_span,
            },
        };
        index.add(&fact);
        store.insert(fact);
        for old_id in old_ids {
            store.apply_supersession(id, old_id);
        }
        ids.push(id);
    }
    ids
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::atomize::SentenceAtomizer;
    use crate::resolve::days_from_civil;
    use crate::tokenizer::NaiveTokenizer;

    #[test]
    fn ingest_fills_entities_and_valid_from() {
        let mut store = Store::new();
        let mut index = Index::new();
        let tok = NaiveTokenizer;
        let base = days_from_civil(2026, 12, 9);
        let ids = ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            "Alice Smith joined the lab on 2026-12-01.",
            "pack-x",
            base,
        );
        assert_eq!(ids.len(), 1);
        let f = store.get(ids[0]).unwrap();
        assert_eq!(f.valid_from, Some(days_from_civil(2026, 12, 1)));
        assert!(!f.entities.is_empty());
        assert_eq!(f.subject.as_deref(), Some("Alice Smith"));
    }

    #[test]
    fn auto_supersession_on_same_subject_and_kind() {
        let mut store = Store::new();
        let mut index = Index::new();
        let tok = NaiveTokenizer;
        let base = days_from_civil(2026, 12, 9);
        let first = ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            "Alice Smith works in Kyoto since 2026-01-05.",
            "pack-a",
            base,
        )[0];
        let second = ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            "Alice Smith works in Osaka since 2026-06-01.",
            "pack-b",
            base,
        )[0];
        assert_eq!(
            store.get(first).unwrap().superseded_by,
            Some(second),
            "older fact on the same subject must be superseded"
        );
        assert_eq!(store.get(second).unwrap().supersedes, Some(first));
        // The old fact's validity ends where the new one begins.
        assert_eq!(
            store.get(first).unwrap().valid_to,
            Some(days_from_civil(2026, 6, 1))
        );
    }

    #[test]
    fn no_auto_supersession_without_dates() {
        let mut store = Store::new();
        let mut index = Index::new();
        let tok = NaiveTokenizer;
        let a = ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            "Alice Smith likes tea.",
            "pack-a",
            0,
        )[0];
        let b = ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            "Alice Smith likes coffee.",
            "pack-b",
            0,
        )[0];
        assert_eq!(store.get(a).unwrap().superseded_by, None);
        assert_eq!(store.get(b).unwrap().superseded_by, None);
    }

    #[test]
    fn older_update_does_not_supersede_newer_fact() {
        let mut store = Store::new();
        let mut index = Index::new();
        let tok = NaiveTokenizer;
        let base = days_from_civil(2026, 12, 9);
        let newer = ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            "Alice Smith works in Osaka since 2026-06-01.",
            "pack-a",
            base,
        )[0];
        let _older = ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            "Alice Smith works in Kyoto since 2026-01-05.",
            "pack-b",
            base,
        )[0];
        assert_eq!(store.get(newer).unwrap().superseded_by, None);
    }
}
