//! Two-layer LSM-style overlay engine: immutable `mmap`-backed `.bpack` base
//! + `.btomb` tombstone bitset + small live in-memory `Store`/`Index` delta.
//!
//! Designed for sub-millisecond cold start and live agent sessions:
//! - Base knowledge stays zero-copy in `.bpack` (Block-Max WAND).
//! - Live facts written during a session land in the tiny delta layer in O(1).
//! - Deletions / supersessions of base facts flip a bit in `.btomb`.
//! - `repack` runs directly against the 2-layer engine without rebuilding an
//!   in-memory `Store`/`Index` for the base corpus.
//! - `compact_to_path` merges base + delta - tombstones into a fresh `.bpack`.

use crate::bpack::{write_bpack, Bpack, BuildOptions, SearchStats, Tombstone};
use crate::fact::{Day, FactId, TokenId};
use crate::index::Index;
use crate::ingest::{ingest_raw_facts, RawFact};
use crate::repack::RepackRequest;
use crate::retrieve::candidates_for_query;
use crate::store::Store;
use crate::tokenizer::Tokenizer;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::io;
use std::path::{Path, PathBuf};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

/// Origin of a hit returned by [`OverlayEngine`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum OverlaySource {
    Base { dense_id: u32 },
    Delta,
}

/// One merged search hit from either the `.bpack` base or the live delta layer.
#[derive(Clone, Debug)]
pub struct OverlayHit {
    pub fact_id: FactId,
    pub source: OverlaySource,
    pub score: f64,
    pub anchor_matched: bool,
}

/// Diagnostic stats for an [`OverlayEngine`] search call.
#[derive(Clone, Copy, Debug, Default)]
pub struct OverlaySearchStats {
    pub base_stats: SearchStats,
    pub delta_candidates: usize,
    pub elapsed_us: u128,
}

/// Result of a fixed-budget pack or checkpoint repack over [`OverlayEngine`].
#[derive(Clone, Debug)]
pub struct OverlayPack {
    pub hits: Vec<OverlayHit>,
    pub tokens: Vec<TokenId>,
    pub text: String,
    pub total_tokens: usize,
    pub base_hits: usize,
    pub delta_hits: usize,
    pub gated_empty: bool,
    pub stats: OverlaySearchStats,
}

/// Summary statistics for the 2-layer engine.
#[derive(Clone, Copy, Debug)]
pub struct OverlayStats {
    pub base_facts: u32,
    pub base_dead: usize,
    pub base_live: usize,
    pub delta_facts: usize,
    pub total_live: usize,
}

/// Two-layer LSM-style retrieval & repack engine.
pub struct OverlayEngine {
    base: Bpack,
    tombstone: Tombstone,
    tombstone_path: Option<PathBuf>,
    delta_store: Store,
    delta_index: Index,
    delta_facets: HashMap<FactId, u64>,
    next_delta_salt: u64,
}

fn today_day() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

impl OverlayEngine {
    /// Open an immutable `.bpack` via `mmap` and attach an optional `.btomb`
    /// sidecar. If `tombstone_path` does not exist yet, starts with an empty
    /// tombstone bitset and saves to that path when mutated.
    pub fn open(bpack_path: &Path, tombstone_path: Option<&Path>) -> io::Result<Self> {
        let base = Bpack::open(bpack_path)?;
        let num_facts = base.num_facts();
        let tombstone = match tombstone_path {
            Some(p) if p.exists() => Tombstone::load_from_path(p)?,
            _ => Tombstone::new(num_facts),
        };
        Ok(Self {
            base,
            tombstone,
            tombstone_path: tombstone_path.map(Path::to_path_buf),
            delta_store: Store::new(),
            delta_index: Index::new(),
            delta_facets: HashMap::new(),
            next_delta_salt: 1,
        })
    }

    /// Construct an engine from an already-loaded [`Bpack`] (useful for tests).
    pub fn from_bpack(base: Bpack) -> Self {
        let num_facts = base.num_facts();
        Self {
            base,
            tombstone: Tombstone::new(num_facts),
            tombstone_path: None,
            delta_store: Store::new(),
            delta_index: Index::new(),
            delta_facets: HashMap::new(),
            next_delta_salt: 1,
        }
    }

    pub fn base(&self) -> &Bpack {
        &self.base
    }

    pub fn tombstone(&self) -> &Tombstone {
        &self.tombstone
    }

    pub fn delta_store(&self) -> &Store {
        &self.delta_store
    }

    pub fn stats(&self) -> OverlayStats {
        let base_facts = self.base.num_facts();
        let base_dead = self.tombstone.dead_count();
        let base_live = (base_facts as usize).saturating_sub(base_dead);
        let delta_facts = self.delta_store.len();
        OverlayStats {
            base_facts,
            base_dead,
            base_live,
            delta_facts,
            total_live: base_live + delta_facts,
        }
    }

    /// Binary-search `FactMeta` in the `mmap` base for `fact_id` (`O(log N)`).
    pub fn find_base_dense_id(&self, fact_id: FactId) -> Option<u32> {
        let n = self.base.num_facts();
        if n == 0 {
            return None;
        }
        let mut lo: u32 = 0;
        let mut hi: u32 = n;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let meta = self.base.fact_meta(mid)?;
            if meta.fact_id_hash == fact_id {
                return Some(mid);
            } else if meta.fact_id_hash < fact_id {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        None
    }

    /// Resolve a pack/facet name to its bitmask in the base `.bpack`.
    pub fn facet_mask_for_pack(&self, pack_name: &str) -> Option<u64> {
        self.base.facet_mask_for_pack(pack_name)
    }

    /// Insert one live fact into the in-memory delta layer.
    ///
    /// If `supersede_base_fact_id` is provided, the old base fact is marked
    /// dead in `.btomb` atomically.
    pub fn upsert_fact<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        text: &str,
        pack: &str,
        title: Option<&str>,
        aliases: Vec<(String, String)>,
        supersede_base_fact_id: Option<FactId>,
    ) -> io::Result<Vec<FactId>> {
        if let Some(old_id) = supersede_base_fact_id {
            self.tombstone_fact(old_id)?;
        }
        let raw = RawFact {
            statement: text.to_string(),
            source_span: (0, text.len()),
            aliases,
            title: title.map(str::to_string),
        };
        let ids = ingest_raw_facts(
            &mut self.delta_store,
            &mut self.delta_index,
            tokenizer,
            &[raw],
            pack,
            today_day(),
        );
        let facet_bit = self
            .base
            .facet_mask_for_pack(pack)
            .unwrap_or(u64::MAX);
        for &id in &ids {
            self.delta_facets.insert(id, facet_bit);
        }
        self.next_delta_salt = self.next_delta_salt.wrapping_add(1);
        Ok(ids)
    }

    /// Mark a fact dead (in `.btomb` if present in `base`, or removed from the
    /// delta layer if present in `delta_store`). Returns `true` if found.
    pub fn tombstone_fact(&mut self, fact_id: FactId) -> io::Result<bool> {
        let mut touched = false;
        if let Some(dense_id) = self.find_base_dense_id(fact_id) {
            self.tombstone.mark_dead(dense_id);
            touched = true;
            if let Some(path) = &self.tombstone_path {
                self.tombstone.save_to_path(path)?;
            }
        }
        if let Some(fact) = self.delta_store.remove(fact_id) {
            self.delta_index.remove(&fact);
            self.delta_facets.remove(&fact_id);
            touched = true;
        }
        Ok(touched)
    }

    /// Persist the current `.btomb` sidecar to `path`.
    pub fn save_tombstone(&self, path: &Path) -> io::Result<()> {
        self.tombstone.save_to_path(path)
    }

    /// Fetch the raw token sequence for any [`OverlayHit`] without re-tokenizing.
    pub fn hit_tokens(&self, hit: &OverlayHit) -> Vec<TokenId> {
        match hit.source {
            OverlaySource::Base { dense_id } => self.base.fact_tokens(dense_id),
            OverlaySource::Delta => self
                .delta_store
                .get(hit.fact_id)
                .map(|f| f.block.tokens.clone())
                .unwrap_or_default(),
        }
    }

    /// Decode one hit's text via `tokenizer`.
    pub fn hit_text<T: Tokenizer>(&self, tokenizer: &T, hit: &OverlayHit) -> String {
        let toks = self.hit_tokens(hit);
        tokenizer.decode(&toks)
    }

    /// Merged deterministic search across `base` (Block-Max WAND + `.btomb`)
    /// and `delta_index` (in-memory live overlay), with optional anchor boost
    /// and `facet_filter` bitmask.
    pub fn search<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query_text: &str,
        anchor_texts: &[String],
        facet_filter: Option<u64>,
        top_k: usize,
    ) -> (Vec<OverlayHit>, OverlaySearchStats) {
        let t0 = Instant::now();
        if top_k == 0 || query_text.trim().is_empty() {
            return (Vec::new(), OverlaySearchStats::default());
        }

        let query_tokens = tokenizer.encode_text(query_text);
        let anchor_seqs: Vec<Vec<TokenId>> = anchor_texts
            .iter()
            .map(|a| tokenizer.encode_text(a))
            .filter(|s| !s.is_empty())
            .collect();

        // 1) Base layer: Block-Max WAND directly over mmap `.bpack`.
        let base_k = if anchor_seqs.is_empty() {
            top_k
        } else {
            (top_k * 2).max(32)
        };
        let (base_hits, base_stats) = self.base.search_block_max_wand(
            &query_tokens,
            facet_filter,
            Some(&self.tombstone),
            base_k,
        );

        let mut merged: HashMap<FactId, OverlayHit> = HashMap::new();
        for h in base_hits {
            let mut score = h.score;
            let mut anchor_matched = false;
            if !anchor_seqs.is_empty() {
                let toks = self.base.fact_tokens(h.dense_id);
                let matched_anchors = anchor_seqs
                    .iter()
                    .filter(|seq| contains_subseq(&toks, seq))
                    .count();
                if matched_anchors > 0 {
                    anchor_matched = true;
                    score += (matched_anchors as f64) * 4.0;
                }
            }
            merged.insert(
                h.fact_id,
                OverlayHit {
                    fact_id: h.fact_id,
                    source: OverlaySource::Base {
                        dense_id: h.dense_id,
                    },
                    score,
                    anchor_matched,
                },
            );
        }

        // 2) Delta layer: score using combined (base + delta) surprisal so a
        // tiny 1-fact delta never collapses to log2(1/1) == 0.0.
        let mut delta_candidates = 0usize;
        if !self.delta_store.is_empty() {
            let mut uniq_q = query_tokens.clone();
            uniq_q.sort_unstable();
            uniq_q.dedup();
            let total_docs = (self.base.doc_count() + self.delta_store.len() as u64).max(2) as f64;

            let mut delta_scores: HashMap<FactId, f64> = HashMap::new();
            for &tok in &uniq_q {
                if let Some(fids) = self.delta_index.postings.get(&tok) {
                    // Use base token surprisal if present; otherwise global fallback.
                    let base_s = self.base.token_surprisal(tok);
                    let w = if base_s > 0.0 {
                        base_s
                    } else {
                        (total_docs / (fids.len().max(1) as f64)).log2().max(0.5)
                    };
                    for &fid in fids {
                        *delta_scores.entry(fid).or_insert(0.0) += w;
                    }
                }
            }

            // Also include any bridge/folded hits from candidates_for_query.
            let (delta_scored, _) = candidates_for_query(
                &self.delta_store,
                &self.delta_index,
                tokenizer,
                query_text,
                anchor_texts,
                (top_k * 2).max(32),
            );
            for (fid, s) in delta_scored {
                let entry = delta_scores.entry(fid).or_insert(0.0);
                if s > *entry {
                    *entry = s;
                }
            }

            delta_candidates = delta_scores.len();
            for (fid, mut score) in delta_scores {
                if let Some(mask) = facet_filter {
                    let fbits = self.delta_facets.get(&fid).copied().unwrap_or(u64::MAX);
                    if (fbits & mask) == 0 {
                        continue;
                    }
                }
                let mut anchor_matched = false;
                if !anchor_seqs.is_empty() {
                    if let Some(fact) = self.delta_store.get(fid) {
                        let matched_anchors = anchor_seqs
                            .iter()
                            .filter(|seq| contains_subseq(&fact.block.tokens, seq))
                            .count();
                        if matched_anchors > 0 {
                            anchor_matched = true;
                            score += (matched_anchors as f64) * 4.0;
                        }
                    }
                }
                // Delta wins on FactId collision (newer version).
                merged.insert(
                    fid,
                    OverlayHit {
                        fact_id: fid,
                        source: OverlaySource::Delta,
                        score,
                        anchor_matched,
                    },
                );
            }
        }

        let mut results: Vec<OverlayHit> = merged.into_values().collect();
        results.sort_by(|a, b| {
            b.score
                .partial_cmp(&a.score)
                .unwrap_or(std::cmp::Ordering::Equal)
                .then_with(|| a.fact_id.cmp(&b.fact_id))
        });
        results.truncate(top_k);

        let stats = OverlaySearchStats {
            base_stats,
            delta_candidates,
            elapsed_us: t0.elapsed().as_micros(),
        };
        (results, stats)
    }

    /// Pack hits into an exact token budget with a deterministic relevance gate.
    ///
    /// If no hit clears `min_score` (and none matched an anchor), returns an
    /// empty pack with `gated_empty = true`.
    pub fn pack_hits<T: Tokenizer>(
        &self,
        tokenizer: &T,
        hits: &[OverlayHit],
        budget_tokens: usize,
        min_score: f64,
        stats: OverlaySearchStats,
    ) -> OverlayPack {
        let relevant: Vec<OverlayHit> = hits
            .iter()
            .filter(|h| h.anchor_matched || h.score >= min_score)
            .cloned()
            .collect();

        if relevant.is_empty() || budget_tokens == 0 {
            return OverlayPack {
                hits: Vec::new(),
                tokens: Vec::new(),
                text: String::new(),
                total_tokens: 0,
                base_hits: 0,
                delta_hits: 0,
                gated_empty: true,
                stats,
            };
        }

        let delim = tokenizer.delimiter();
        let mut selected = Vec::new();
        let mut out_tokens = Vec::new();
        let mut base_hits = 0usize;
        let mut delta_hits = 0usize;
        let mut seen_tokens: HashSet<Vec<TokenId>> = HashSet::new();

        for hit in relevant {
            let toks = self.hit_tokens(&hit);
            if toks.is_empty() || !seen_tokens.insert(toks.clone()) {
                continue;
            }
            let delim_cost = if selected.is_empty() { 0 } else { 1 };
            if out_tokens.len() + delim_cost + toks.len() > budget_tokens {
                continue;
            }
            if delim_cost == 1 {
                out_tokens.push(delim);
            }
            out_tokens.extend_from_slice(&toks);
            match hit.source {
                OverlaySource::Base { .. } => base_hits += 1,
                OverlaySource::Delta => delta_hits += 1,
            }
            selected.push(hit);
        }

        let text = tokenizer.decode(&out_tokens);
        let total_tokens = out_tokens.len();
        OverlayPack {
            hits: selected,
            tokens: out_tokens,
            text,
            total_tokens,
            base_hits,
            delta_hits,
            gated_empty: total_tokens == 0,
            stats,
        }
    }

    /// Run a deterministic checkpoint repack directly over the 2-layer engine
    /// (`mmap` `.bpack` + live delta + `.btomb`) without rebuilding `Store`.
    pub fn repack<T: Tokenizer>(
        &self,
        tokenizer: &T,
        request: &RepackRequest,
        budget_tokens: usize,
        facet_filter: Option<u64>,
        top_k: usize,
    ) -> OverlayPack {
        let query = request.query_text();
        let anchors = request.anchor_texts();
        let (hits, stats) = self.search(tokenizer, &query, &anchors, facet_filter, top_k);
        // Relevance gate floor: 1.0 surprisal bit (or any exact anchor hit).
        self.pack_hits(tokenizer, &hits, budget_tokens, 1.0, stats)
    }

    /// Compact `base` (excluding tombstoned facts) + `delta_store` into a new
    /// `.bpack` file at `out_path`, then swap `self.base` to the compacted
    /// `mmap` and clear the delta & tombstone layers.
    pub fn compact_to_path<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        out_path: &Path,
    ) -> io::Result<OverlayStats> {
        let mut merged_store = Store::new();
        let mut merged_index = Index::new();
        let mut pack_to_bit: HashMap<String, u8> = HashMap::new();
        let mut by_pack: BTreeMap<String, Vec<RawFact>> = BTreeMap::new();

        let bit_to_pack: HashMap<u8, String> = self
            .base
            .facet_names()
            .iter()
            .cloned()
            .collect();
        for (bit, name) in self.base.facet_names() {
            pack_to_bit.insert(name.clone(), *bit);
        }

        // 1) Carry over all live base facts grouped by pack.
        let n = self.base.num_facts();
        for dense_id in 0..n {
            if self.tombstone.is_dead(dense_id) {
                continue;
            }
            let Some(meta) = self.base.fact_meta(dense_id) else {
                continue;
            };
            let toks = self.base.fact_tokens(dense_id);
            let text = tokenizer.decode(&toks);
            let title = self.base.fact_title(dense_id).map(str::to_string);
            let pack = first_pack_name(meta.facet_mask, &bit_to_pack);
            by_pack.entry(pack).or_default().push(RawFact {
                source_span: (0, text.len()),
                statement: text,
                aliases: Vec::new(),
                title,
            });
        }

        // 2) Carry over all live delta facts grouped by pack.
        for fact in self.delta_store.all_facts() {
            let text = tokenizer.decode(&fact.block.tokens);
            let pack = fact.source.pack.clone();
            let next_bit = pack_to_bit.len().min(63) as u8;
            pack_to_bit.entry(pack.clone()).or_insert(next_bit);
            by_pack.entry(pack).or_default().push(RawFact {
                source_span: (0, text.len()),
                statement: text,
                aliases: Vec::new(),
                title: fact.source.title.clone(),
            });
        }

        let today = today_day();
        for (pack, raw_facts) in &by_pack {
            ingest_raw_facts(
                &mut merged_store,
                &mut merged_index,
                tokenizer,
                raw_facts,
                pack,
                today,
            );
        }

        let opts = BuildOptions {
            pack_facets: pack_to_bit,
        };
        write_bpack(out_path, &merged_store, &merged_index, tokenizer, &opts)?;

        // Swap to compacted mmap base and clear delta + tombstone.
        self.base = Bpack::open(out_path)?;
        self.tombstone = Tombstone::new(self.base.num_facts());
        if let Some(p) = &self.tombstone_path {
            self.tombstone.save_to_path(p)?;
        }
        self.delta_store = Store::new();
        self.delta_index = Index::new();
        self.delta_facets.clear();

        Ok(self.stats())
    }
}

fn contains_subseq(haystack: &[TokenId], needle: &[TokenId]) -> bool {
    if needle.is_empty() || needle.len() > haystack.len() {
        return false;
    }
    haystack.windows(needle.len()).any(|w| w == needle)
}

fn first_pack_name(facet_mask: u64, bit_to_pack: &HashMap<u8, String>) -> String {
    if facet_mask != 0 {
        let bit = facet_mask.trailing_zeros() as u8;
        if let Some(name) = bit_to_pack.get(&bit) {
            return name.clone();
        }
    }
    "default".to_string()
}
