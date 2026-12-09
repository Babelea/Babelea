//! Token-space index: document frequencies and posting lists.
//!
//! Scoring statistics live in token space, not word space, because the
//! store is token space: word-level IDF misprices fragmented dates and
//! numbers and single-token rare names.
//!
//! The hierarchical navigation index (fan-out [`FAN_OUT`]) is specified
//! in SPEC.md §6; this skeleton implements the flat scoring index and
//! declares the hierarchy node type.

use crate::fact::{Fact, FactId, TokenId};
use std::collections::HashMap;

/// Fan-out of the hierarchical index.
pub const FAN_OUT: usize = 60;

/// Hierarchy depth. UNDECIDED: 3 vs 4 (SPEC.md §6).
pub const MAX_LEVELS: usize = 3;

/// One node of the hierarchical navigation index.
pub struct IndexNode {
    pub id: u64,
    pub children: Vec<u64>,
    /// Summary of the subtree below this node, in token space.
    pub summary_tokens: Vec<TokenId>,
}

#[derive(Default)]
pub struct Index {
    /// Number of facts indexed.
    pub doc_count: u64,
    /// Document frequency per token id.
    pub df: HashMap<TokenId, u32>,
    /// Posting lists: token id -> facts whose surface contains it.
    pub postings: HashMap<TokenId, Vec<FactId>>,
}

impl Index {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn add(&mut self, fact: &Fact) {
        self.doc_count += 1;
        let mut seen = std::collections::HashSet::new();
        for &t in &fact.surface_tokens {
            if seen.insert(t) {
                *self.df.entry(t).or_insert(0) += 1;
                self.postings.entry(t).or_default().push(fact.id);
            }
        }
    }

    /// Shannon surprisal of a token under the store's distribution:
    /// `-log2(df / N)`. Rare tokens carry more information.
    pub fn surprisal(&self, token: TokenId) -> f64 {
        if self.doc_count == 0 {
            return 0.0;
        }
        let df = *self.df.get(&token).unwrap_or(&0) as f64;
        if df <= 0.0 {
            // Unseen token: maximum surprisal under this store.
            return (self.doc_count as f64 + 1.0).log2();
        }
        (self.doc_count as f64 / df).log2()
    }

    /// Candidate facts sharing at least one surface token with the query.
    pub fn candidates(&self, query_tokens: &[TokenId]) -> Vec<FactId> {
        let mut seen = std::collections::HashSet::new();
        let mut out = Vec::new();
        for &t in query_tokens {
            if let Some(list) = self.postings.get(&t) {
                for &id in list {
                    if seen.insert(id) {
                        out.push(id);
                    }
                }
            }
        }
        out
    }
}
