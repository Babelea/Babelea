//! The fact store, with snapshot pinning.
//!
//! One generation reads exactly one snapshot. Updates bump the version;
//! a snapshot taken before an update keeps referring to the old state
//! for the duration of that generation (structural guarantee: snapshots
//! are taken by value of the version counter, and the query pipeline
//! checks the version again before answering).

use crate::fact::{Fact, FactId};
use std::collections::HashMap;

#[derive(Default)]
pub struct Store {
    facts: HashMap<FactId, Fact>,
    version: u64,
}

/// A pinned view of the store at one version.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Snapshot {
    pub version: u64,
}

impl Store {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn version(&self) -> u64 {
        self.version
    }

    pub fn len(&self) -> usize {
        self.facts.len()
    }

    pub fn is_empty(&self) -> bool {
        self.facts.is_empty()
    }

    pub fn get(&self, id: FactId) -> Option<&Fact> {
        self.facts.get(&id)
    }

    pub fn insert(&mut self, fact: Fact) {
        self.facts.insert(fact.id, fact);
        self.version += 1;
    }

    pub fn snapshot(&self) -> Snapshot {
        Snapshot {
            version: self.version,
        }
    }

    /// Mark `old_id` as superseded by `new_id`: set the validity end of
    /// the old fact and link both directions. Nothing is deleted.
    pub fn apply_supersession(&mut self, new_id: FactId, old_id: FactId) {
        let new_valid_from = self.facts.get(&new_id).and_then(|f| f.valid_from);
        if let Some(old) = self.facts.get_mut(&old_id) {
            old.superseded_by = Some(new_id);
            if old.valid_to.is_none() {
                old.valid_to = new_valid_from;
            }
        }
        if let Some(new_fact) = self.facts.get_mut(&new_id) {
            new_fact.supersedes = Some(old_id);
        }
        self.version += 1;
    }

    /// All facts that are currently valid (not superseded).
    pub fn active_facts(&self) -> impl Iterator<Item = &Fact> {
        self.facts.values().filter(|f| f.superseded_by.is_none())
    }
}
