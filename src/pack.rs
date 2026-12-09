//! Submodular saturation packing under an exact token budget.
//!
//! Greedy marginal-gain packing: at each step, take the fact with the
//! best gain per token, where gain is discounted by a saturation factor
//! for each fact already taken from the same source pack. The budget is
//! accounted in exact tokens (block length + 1 delimiter token), never
//! estimated.

use crate::fact::FactId;
use crate::store::Store;

#[derive(Clone, Copy, Debug)]
pub struct PackConfig {
    /// Hard token budget for the serialized pack.
    pub budget_tokens: usize,
    /// Per-source saturation: the n-th fact from one source pack yields
    /// `saturation^n` of its score. 1.0 disables saturation.
    pub saturation: f64,
}

impl Default for PackConfig {
    fn default() -> Self {
        Self {
            budget_tokens: 500,
            saturation: 0.7,
        }
    }
}

/// A packed set of facts, in presentation order.
#[derive(Clone, Debug, PartialEq)]
pub struct Pack {
    pub facts: Vec<FactId>,
    /// Exact serialized token count, delimiters included.
    pub total_tokens: usize,
}

/// Pack scored candidates into the budget.
///
/// Presentation order (draft rule, position bias): highest-scored fact
/// first, second-highest last, the rest between them by score. Facts
/// marked superseded are never packed.
pub fn pack(store: &Store, scored: &[(FactId, f64)], cfg: &PackConfig) -> Pack {
    // Candidates in deterministic order: score desc, id asc.
    let mut candidates: Vec<(FactId, f64)> = scored
        .iter()
        .copied()
        .filter(|(id, _)| {
            store
                .get(*id)
                .map(|f| f.superseded_by.is_none())
                .unwrap_or(false)
        })
        .collect();
    candidates.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then(a.0.cmp(&b.0))
    });

    let mut selected: Vec<(FactId, f64)> = Vec::new();
    let mut used = 0usize;
    let mut source_counts: std::collections::HashMap<String, usize> = std::collections::HashMap::new();

    loop {
        // Pick the remaining candidate with the best saturated gain/token.
        let mut best: Option<(usize, f64)> = None;
        for (i, (id, s)) in candidates.iter().enumerate() {
            if selected.iter().any(|(sid, _)| sid == id) {
                continue;
            }
            let fact = store.get(*id).expect("candidate fact exists");
            let cost = fact.token_len() + 1; // +1 delimiter
            if used + cost > cfg.budget_tokens {
                continue;
            }
            let n = *source_counts.get(&fact.source.pack).unwrap_or(&0);
            let gain = s * cfg.saturation.powi(n as i32);
            let ratio = gain / cost as f64;
            if best.map(|(_, r)| ratio > r).unwrap_or(true) {
                best = Some((i, ratio));
            }
        }
        let Some((i, _)) = best else { break };
        let (id, s) = candidates[i];
        let fact = store.get(id).expect("candidate fact exists");
        used += fact.token_len() + 1;
        *source_counts.entry(fact.source.pack.clone()).or_insert(0) += 1;
        selected.push((id, s));
    }

    // Presentation order: top fact at the head, second at the tail.
    let mut ordered: Vec<FactId> = selected.iter().map(|(id, _)| *id).collect();
    if ordered.len() >= 3 {
        let second = ordered.remove(1);
        ordered.push(second);
    }

    Pack {
        facts: ordered,
        total_tokens: used,
    }
}
