//! Federated multi-`.bpack` mount with deterministic query-surface routing
//! and unified exact-budget packing (E2).
//!
//! Allows mounting multiple independent immutable `.bpack` packs (e.g.,
//! `rust-stdlib.bpack`, `repo-ast.bpack`, `project-spec.bpack`, `user-mem.bpack`)
//! without rebuilding or merging them on disk.

use crate::fact::{FactId, TokenId};
use crate::overlay::{OverlayEngine, OverlayHit};
use crate::tokenizer::Tokenizer;
use std::collections::HashSet;
use std::io;
use std::path::Path;

/// Coarse domain tag used by the deterministic query-surface budget router.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PackDomain {
    Code,
    Knowledge,
    Memory,
    General,
}

/// One mounted `.bpack` + overlay instance in a [`FederatedMount`].
pub struct MountedPack {
    pub name: String,
    pub domain: PackDomain,
    pub engine: OverlayEngine,
}

/// One search hit originating from a named mount in [`FederatedMount`].
#[derive(Clone, Debug)]
pub struct FederatedHit {
    pub mount_name: String,
    pub domain: PackDomain,
    pub hit: OverlayHit,
    pub routed_score: f64,
    pub tokens: Vec<TokenId>,
}

/// Exact-budget packed result merged across multiple mounted `.bpack` files.
#[derive(Clone, Debug)]
pub struct FederatedPack {
    pub hits: Vec<FederatedHit>,
    pub tokens: Vec<TokenId>,
    pub text: String,
    pub total_tokens: usize,
}

/// Federated mount managing `N` independent [`OverlayEngine`] instances.
pub struct FederatedMount {
    mounts: Vec<MountedPack>,
}

impl Default for FederatedMount {
    fn default() -> Self {
        Self::new()
    }
}

impl FederatedMount {
    pub fn new() -> Self {
        Self { mounts: Vec::new() }
    }

    pub fn mount(&mut self, name: impl Into<String>, domain: PackDomain, engine: OverlayEngine) {
        self.mounts.push(MountedPack {
            name: name.into(),
            domain,
            engine,
        });
    }

    pub fn mount_path(
        &mut self,
        name: impl Into<String>,
        domain: PackDomain,
        bpack_path: &Path,
        tombstone_path: Option<&Path>,
    ) -> io::Result<()> {
        let engine = OverlayEngine::open(bpack_path, tombstone_path)?;
        self.mount(name, domain, engine);
        Ok(())
    }

    pub fn len(&self) -> usize {
        self.mounts.len()
    }

    pub fn is_empty(&self) -> bool {
        self.mounts.is_empty()
    }

    pub fn get(&self, name: &str) -> Option<&MountedPack> {
        self.mounts.iter().find(|m| m.name == name)
    }

    pub fn get_mut(&mut self, name: &str) -> Option<&mut MountedPack> {
        self.mounts.iter_mut().find(|m| m.name == name)
    }

    /// Deterministic query-surface domain multiplier (zero neural weights).
    pub fn domain_multiplier(query: &str, domain: PackDomain) -> f64 {
        let is_code_query = query.contains("::")
            || query.contains("->")
            || query.contains("()")
            || query.contains(".rs")
            || query.contains(".py")
            || query.contains(".ts")
            || query.contains(".go")
            || query.split_whitespace().any(|w| {
                let t = w.trim_matches(|c: char| !c.is_alphanumeric() && c != '_');
                t.contains('_') && t.len() >= 4
            });
        let low = query.to_ascii_lowercase();
        let is_memory_query = low.contains("yesterday")
            || low.contains("last week")
            || low.contains("ago")
            || low.split_whitespace().any(|w| matches!(w, "i" | "my" | "me" | "we" | "our"));

        match domain {
            PackDomain::Code => {
                if is_code_query {
                    1.35
                } else {
                    0.95
                }
            }
            PackDomain::Memory => {
                if is_memory_query {
                    1.35
                } else {
                    1.0
                }
            }
            PackDomain::Knowledge => {
                if !is_code_query {
                    1.10
                } else {
                    0.95
                }
            }
            PackDomain::General => 1.0,
        }
    }

    /// Search across all mounted packs in parallel (via `std::thread::scope` when
    /// multiple shards are mounted) and merge hits with deterministic domain routing.
    pub fn search<T: Tokenizer + Sync>(
        &self,
        tokenizer: &T,
        query: &str,
        anchors: &[String],
        top_k: usize,
    ) -> Vec<FederatedHit> {
        if top_k == 0 || self.mounts.is_empty() || query.trim().is_empty() {
            return Vec::new();
        }
        let per_mount_k = top_k.max(16);
        let mut all_hits: Vec<FederatedHit> = if self.mounts.len() <= 1 {
            let m = &self.mounts[0];
            let mult = Self::domain_multiplier(query, m.domain);
            let (hits, _) = m.engine.search(tokenizer, query, anchors, None, per_mount_k);
            hits.into_iter()
                .map(|h| {
                    let toks = m.engine.hit_tokens(&h);
                    let routed_score = h.score * mult;
                    FederatedHit {
                        mount_name: m.name.clone(),
                        domain: m.domain,
                        hit: h,
                        routed_score,
                        tokens: toks,
                    }
                })
                .collect()
        } else {
            std::thread::scope(|s| {
                let handles: Vec<_> = self
                    .mounts
                    .iter()
                    .map(|m| {
                        s.spawn(move || {
                            let mult = Self::domain_multiplier(query, m.domain);
                            let (hits, _) =
                                m.engine.search(tokenizer, query, anchors, None, per_mount_k);
                            hits.into_iter()
                                .map(|h| {
                                    let toks = m.engine.hit_tokens(&h);
                                    let routed_score = h.score * mult;
                                    FederatedHit {
                                        mount_name: m.name.clone(),
                                        domain: m.domain,
                                        hit: h,
                                        routed_score,
                                        tokens: toks,
                                    }
                                })
                                .collect::<Vec<FederatedHit>>()
                        })
                    })
                    .collect();
                let mut merged = Vec::new();
                for h in handles {
                    if let Ok(part) = h.join() {
                        merged.extend(part);
                    }
                }
                merged
            })
        };

        all_hits.sort_by(|a, b| {
            b.routed_score
                .partial_cmp(&a.routed_score)
                .unwrap_or(std::cmp::Ordering::Equal)
                .then_with(|| a.mount_name.cmp(&b.mount_name))
                .then_with(|| a.hit.fact_id.cmp(&b.hit.fact_id))
        });
        all_hits.truncate(top_k);
        all_hits
    }

    /// Search and pack deduplicated hits across all mounted packs within `budget_tokens`.
    pub fn pack<T: Tokenizer + Sync>(
        &self,
        tokenizer: &T,
        query: &str,
        anchors: &[String],
        budget_tokens: usize,
        top_k: usize,
    ) -> FederatedPack {
        let hits = self.search(tokenizer, query, anchors, top_k);
        let delim = tokenizer.delimiter();
        let mut selected = Vec::new();
        let mut out_tokens = Vec::new();
        let mut seen_tokens: HashSet<Vec<TokenId>> = HashSet::new();
        let mut seen_ids: HashSet<(String, FactId)> = HashSet::new();

        for fh in hits {
            if fh.tokens.is_empty()
                || !seen_ids.insert((fh.mount_name.clone(), fh.hit.fact_id))
                || !seen_tokens.insert(fh.tokens.clone())
            {
                continue;
            }
            let delim_cost = if selected.is_empty() { 0 } else { 1 };
            if out_tokens.len() + delim_cost + fh.tokens.len() > budget_tokens {
                continue;
            }
            if delim_cost == 1 {
                out_tokens.push(delim);
            }
            out_tokens.extend_from_slice(&fh.tokens);
            selected.push(fh);
        }

        let text = tokenizer.decode(&out_tokens);
        let total_tokens = out_tokens.len();
        FederatedPack {
            hits: selected,
            tokens: out_tokens,
            text,
            total_tokens,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::bpack::{compile_to_bytes, Bpack, BuildOptions};
    use crate::index::Index;
    use crate::ingest::{ingest_raw_facts, RawFact};
    use crate::store::Store;
    use crate::tokenizer::O200kTokenizer;

    fn make_engine(tok: &O200kTokenizer, pack_name: &str, facts: &[&str]) -> OverlayEngine {
        let mut store = Store::new();
        let mut index = Index::new();
        let raws: Vec<RawFact> = facts
            .iter()
            .map(|s| RawFact {
                statement: (*s).to_string(),
                source_span: (0, s.len()),
                aliases: Vec::new(),
                title: None,
            })
            .collect();
        ingest_raw_facts(&mut store, &mut index, tok, &raws, pack_name, 19800);
        let bytes = compile_to_bytes(&store, &index, tok, &BuildOptions::default());
        OverlayEngine::from_bpack(Bpack::from_bytes(bytes).unwrap())
    }

    #[test]
    fn federated_mount_routes_and_packs_across_multiple_bpacks() {
        let tok = O200kTokenizer::new();
        let mut fed = FederatedMount::new();
        fed.mount(
            "code",
            PackDomain::Code,
            make_engine(
                &tok,
                "code",
                &[
                    "fn parse_header() parses the 64-byte BPACK header in src/bpack.rs.",
                    "struct OverlayEngine manages base bpack and delta store.",
                ],
            ),
        );
        fed.mount(
            "wiki",
            PackDomain::Knowledge,
            make_engine(
                &tok,
                "wiki",
                &[
                    "Tokyo is the capital city of Japan.",
                    "Mount Fuji is the tallest mountain in Japan.",
                ],
            ),
        );

        let code_pack = fed.pack(&tok, "How does parse_header() work in src/bpack.rs?", &[], 64, 8);
        assert!(!code_pack.hits.is_empty());
        assert_eq!(code_pack.hits[0].mount_name, "code");
        assert!(code_pack.total_tokens <= 64);

        let wiki_pack = fed.pack(&tok, "What is the capital city of Japan?", &[], 64, 8);
        assert!(!wiki_pack.hits.is_empty());
        assert_eq!(wiki_pack.hits[0].mount_name, "wiki");
        assert!(wiki_pack.total_tokens <= 64);
    }
}
