//! Deterministic retrieval: surprisal scoring and bridge expansion.
//!
//! Identical inputs produce identical candidate rankings: scores are
//! sorted by (score descending, fact id ascending), never by hash order
//! or floating-point noise from iteration order.

use crate::fact::{Fact, FactId, FactKind, TokenId};
use crate::index::Index;
use crate::store::Store;

/// Weight multiplier per fact kind (typed-term weighting).
pub fn kind_weight(kind: FactKind) -> f64 {
    match kind {
        FactKind::Event => 1.2,
        FactKind::Assertion => 1.0,
        FactKind::Preference => 1.0,
        FactKind::Instruction => 1.1,
    }
}

/// Score one fact against a query in token space: sum of surprisal over
/// shared surface tokens, weighted by fact kind.
pub fn score(index: &Index, fact: &Fact, query_tokens: &[TokenId]) -> f64 {
    let query_set: std::collections::HashSet<TokenId> = query_tokens.iter().copied().collect();
    let mut total = 0.0;
    let mut seen = std::collections::HashSet::new();
    for &t in &fact.surface_tokens {
        if query_set.contains(&t) && seen.insert(t) {
            total += index.surprisal(t);
        }
    }
    total * kind_weight(fact.kind)
}

/// Retrieve the top-`k` active facts for a query, deterministically.
pub fn retrieve(
    index: &Index,
    store: &Store,
    query_tokens: &[TokenId],
    k: usize,
) -> Vec<(FactId, f64)> {
    let mut scored: Vec<(FactId, f64)> = index
        .candidates(query_tokens)
        .into_iter()
        .filter_map(|id| store.get(id))
        .filter(|f| f.superseded_by.is_none())
        .map(|f| (f.id, score(index, f, query_tokens)))
        .filter(|(_, s)| *s > 0.0)
        .collect();
    scored.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then(a.0.cmp(&b.0))
    });
    scored.truncate(k);
    scored
}

/// One round of bridge expansion: active facts that share an entity
/// surface with any seed fact but were not themselves retrieved.
/// Round count is fixed by the structure, not decided by the reader.
pub fn expand_bridge(store: &Store, seeds: &[(FactId, f64)]) -> Vec<FactId> {
    let seed_ids: std::collections::HashSet<FactId> = seeds.iter().map(|(id, _)| *id).collect();
    let mut bridge_surfaces = std::collections::HashSet::new();
    for (id, _) in seeds {
        if let Some(f) = store.get(*id) {
            for e in &f.entities {
                bridge_surfaces.insert(e.surface.clone());
            }
        }
    }
    if bridge_surfaces.is_empty() {
        return Vec::new();
    }
    let mut out: Vec<FactId> = store
        .active_facts()
        .filter(|f| !seed_ids.contains(&f.id))
        .filter(|f| f.entities.iter().any(|e| bridge_surfaces.contains(&e.surface)))
        .map(|f| f.id)
        .collect();
    out.sort_unstable();
    out
}
