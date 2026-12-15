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
use crate::entities::extract_entities;
use crate::fact::{fnv1a, Day, FactId, TokenId};
use crate::index::Index;
use crate::ingest::{ingest_raw_facts, RawFact};
use crate::memory::{content_stems, MemoryConfig, MemoryIndex, MemoryPack};
use crate::repack::RepackRequest;
use crate::retrieve::candidates_for_query;
use crate::store::Store;
use crate::tokenizer::Tokenizer;
use std::collections::{BTreeMap, HashMap, HashSet};
use std::fs::{File, OpenOptions};
use std::io::{self, Read, Write};
use std::path::{Path, PathBuf};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

const BWAL_MAGIC: [u8; 8] = *b"BWAL\x00\x01\x00\x00";
const WAL_TAG_UPSERT: u8 = 1;
const WAL_TAG_TOMBSTONE: u8 = 2;
const WAL_TAG_MEMORY_TURN: u8 = 3;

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

/// Unified semantic (`.bpack` + delta) + episodic (`MemoryIndex`) pack within one exact token budget.
#[derive(Clone, Debug)]
pub struct HybridPack {
    pub knowledge_pack: OverlayPack,
    pub memory_pack: MemoryPack,
    pub tokens: Vec<TokenId>,
    pub text: String,
    pub total_tokens: usize,
}

/// Summary statistics for the 2-layer engine.
#[derive(Clone, Copy, Debug)]
pub struct OverlayStats {
    pub base_facts: u32,
    pub base_dead: usize,
    pub base_live: usize,
    pub delta_facts: usize,
    pub total_live: usize,
    pub memory_turns: usize,
}

/// Two-layer LSM-style retrieval, WAL persistence, and unified episodic memory engine.
pub struct OverlayEngine {
    base: Bpack,
    tombstone: Tombstone,
    tombstone_path: Option<PathBuf>,
    wal_path: Option<PathBuf>,
    auto_compact: Option<(usize, PathBuf)>,
    mem_repo_path: Option<PathBuf>,
    delta_store: Store,
    delta_index: Index,
    delta_facets: HashMap<FactId, u64>,
    memory: MemoryIndex,
    next_delta_salt: u64,
    pending_compaction: Option<PendingCompaction>,
    phonetic_index: std::sync::OnceLock<crate::reasoning::PhoneticBpackIndex>,
}

struct PendingCompaction {
    handle: std::thread::JoinHandle<io::Result<PathBuf>>,
    frozen_delta_ids: HashSet<FactId>,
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
            wal_path: None,
            auto_compact: None,
            mem_repo_path: None,
            delta_store: Store::new(),
            delta_index: Index::new(),
            delta_facets: HashMap::new(),
            memory: MemoryIndex::new(),
            next_delta_salt: 1,
            pending_compaction: None,
            phonetic_index: std::sync::OnceLock::new(),
        })
    }

    /// Open `.bpack` with an optional `.btomb` sidecar and crash-safe `.bwal` write-ahead log.
    /// Any committed records in `wal_path` are replayed deterministically into the live delta
    /// and episodic memory layers; torn trailing records at EOF are safely ignored.
    pub fn open_with_wal<T: Tokenizer>(
        bpack_path: &Path,
        tombstone_path: Option<&Path>,
        wal_path: Option<&Path>,
        tokenizer: &T,
    ) -> io::Result<Self> {
        let mut engine = Self::open(bpack_path, tombstone_path)?;
        if let Some(wp) = wal_path {
            if wp.exists() {
                engine.replay_wal(wp, tokenizer)?;
            }
            engine.wal_path = Some(wp.to_path_buf());
        }
        Ok(engine)
    }

    /// Configure automatic compaction to `out_path` whenever `delta_store.len() >= max_delta_facts`.
    pub fn set_auto_compact(&mut self, max_delta_facts: usize, out_path: PathBuf) {
        if max_delta_facts > 0 {
            self.auto_compact = Some((max_delta_facts, out_path));
        } else {
            self.auto_compact = None;
        }
    }

    /// Construct an engine from an already-loaded [`Bpack`] (useful for tests).
    pub fn from_bpack(base: Bpack) -> Self {
        let num_facts = base.num_facts();
        Self {
            base,
            tombstone: Tombstone::new(num_facts),
            tombstone_path: None,
            wal_path: None,
            auto_compact: None,
            mem_repo_path: None,
            delta_store: Store::new(),
            delta_index: Index::new(),
            delta_facets: HashMap::new(),
            memory: MemoryIndex::new(),
            next_delta_salt: 1,
            pending_compaction: None,
            phonetic_index: std::sync::OnceLock::new(),
        }
    }

    pub fn memory(&self) -> &MemoryIndex {
        &self.memory
    }

    pub fn memory_mut(&mut self) -> &mut MemoryIndex {
        &mut self.memory
    }

    pub fn base(&self) -> &Bpack {
        &self.base
    }

    /// Attach a default Neveremem structural Markdown repository directory for MCP `babelea serve`.
    pub fn set_mem_repo(&mut self, path: PathBuf) {
        self.mem_repo_path = Some(path);
    }

    /// Returns the attached default Neveremem repository directory, if configured.
    pub fn mem_repo(&self) -> Option<&Path> {
        self.mem_repo_path.as_deref()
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
            memory_turns: self.memory.len(),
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
        let day = today_day();
        let ids = self.upsert_fact_internal(tokenizer, text, pack, title, aliases, day);
        if let Some(wp) = self.wal_path.clone() {
            append_wal_upsert(&wp, day, pack, title, text)?;
        }
        self.maybe_auto_compact(tokenizer)?;
        Ok(ids)
    }

    fn upsert_fact_internal<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        text: &str,
        pack: &str,
        title: Option<&str>,
        aliases: Vec<(String, String)>,
        day: Day,
    ) -> Vec<FactId> {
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
            day,
        );
        let facet_bit = self
            .base
            .facet_mask_for_pack(pack)
            .unwrap_or(u64::MAX);
        for &id in &ids {
            self.delta_facets.insert(id, facet_bit);
        }
        self.next_delta_salt = self.next_delta_salt.wrapping_add(1);
        ids
    }

    /// Insert a live fact and automatically tombstone older live base `.bpack` facts
    /// sharing the same primary entity and predicate stems (cross-layer auto-supersession).
    /// Returns `(inserted_delta_ids, auto_superseded_base_ids)`.
    pub fn upsert_fact_auto_supersede<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        text: &str,
        pack: &str,
        title: Option<&str>,
        aliases: Vec<(String, String)>,
    ) -> io::Result<(Vec<FactId>, Vec<FactId>)> {
        let day = today_day();
        let ordered_stems = content_stems(text);
        let new_stems: HashSet<String> = ordered_stems.iter().cloned().collect();
        let mut subject_anchors: Vec<String> = Vec::new();
        if let Some(first_stem) = ordered_stems.first() {
            subject_anchors.push(first_stem.clone());
        }
        for e in extract_entities(text, tokenizer) {
            let low = e.surface.to_ascii_lowercase();
            if !subject_anchors.contains(&low) {
                subject_anchors.push(low);
            }
        }

        let mut superseded = Vec::new();
        if let Some(primary_ent) = subject_anchors.first() {
            let ent_stems: HashSet<String> = content_stems(primary_ent).into_iter().collect();
            let pred_stems: HashSet<String> = new_stems.difference(&ent_stems).cloned().collect();
            let q_toks = tokenizer.encode_text(text);
            let (cand_hits, _) =
                self.base
                    .search_block_max_wand(&q_toks, None, Some(&self.tombstone), 16);
            let mut cand_dense: Vec<(u32, FactId)> = cand_hits
                .into_iter()
                .map(|h| (h.dense_id, h.fact_id))
                .collect();
            if cand_dense.is_empty() && self.base.num_facts() <= 64 {
                for d in 0..self.base.num_facts() {
                    if !self.tombstone.is_dead(d) {
                        if let Some(m) = self.base.fact_meta(d) {
                            cand_dense.push((d, m.fact_id_hash));
                        }
                    }
                }
            }
            for (dense_id, fact_id) in cand_dense {
                let Some(meta) = self.base.fact_meta(dense_id) else {
                    continue;
                };
                if (meta.recorded_at as i64) > day {
                    continue;
                }
                let base_toks = self.base.fact_tokens(dense_id);
                let base_text = tokenizer.decode(&base_toks);
                if base_text.trim().eq_ignore_ascii_case(text.trim()) {
                    continue;
                }
                let base_low = base_text.to_ascii_lowercase();
                let base_stems: HashSet<String> = content_stems(&base_text).into_iter().collect();
                if !base_low.contains(primary_ent.as_str()) && !base_stems.contains(primary_ent.as_str()) {
                    continue;
                }
                let shared_pred = pred_stems.intersection(&base_stems).count();
                if shared_pred >= 1 && (shared_pred * 2 >= pred_stems.len().min(4)) {
                    self.tombstone_fact(fact_id)?;
                    superseded.push(fact_id);
                }
            }
        }

        let ids = self.upsert_fact(tokenizer, text, pack, title, aliases, None)?;
        Ok((ids, superseded))
    }

    /// Append one conversational turn into the resident [`MemoryIndex`] (and `.bwal` if attached).
    pub fn append_memory_turn<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        session_id: impl Into<String>,
        turn_id: impl Into<String>,
        day: Day,
        text: &str,
    ) -> io::Result<usize> {
        let sid = session_id.into();
        let tid = turn_id.into();
        let idx = self.memory.add_turn(tokenizer, sid.clone(), tid.clone(), day, text);
        if let Some(wp) = &self.wal_path {
            append_wal_memory_turn(wp, day, &sid, &tid, text)?;
        }
        Ok(idx)
    }

    /// Retrieve and pack conversational memory turns within an exact token budget.
    pub fn memory_pack<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query: &str,
        query_day: Option<Day>,
        cfg: &MemoryConfig,
    ) -> MemoryPack {
        self.memory.retrieve_and_pack_at(tokenizer, query, query_day, cfg)
    }

    /// Unified semantic (`.bpack` + delta) + episodic (`MemoryIndex`) pack within one exact
    /// `budget_tokens` cap. If either side produces fewer tokens than its share, the unused
    /// budget is automatically redistributed to the other side.
    pub fn hybrid_pack<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query: &str,
        query_day: Option<Day>,
        anchors: &[String],
        facet_filter: Option<u64>,
        budget_tokens: usize,
        memory_ratio: f64,
    ) -> HybridPack {
        let ratio = memory_ratio.clamp(0.0, 1.0);
        let mem_budget = if self.memory.is_empty() {
            0
        } else {
            ((budget_tokens as f64) * ratio).round() as usize
        };
        let mut mem_cfg = MemoryConfig::default();
        mem_cfg.budget_tokens = mem_budget;
        let memory_pack = if mem_budget > 0 {
            self.memory.retrieve_and_pack_at(tokenizer, query, query_day, &mem_cfg)
        } else {
            MemoryPack {
                hits: Vec::new(),
                tokens: Vec::new(),
                total_tokens: 0,
            }
        };

        let delim_cost = if memory_pack.total_tokens > 0 { 1 } else { 0 };
        let know_budget = budget_tokens.saturating_sub(memory_pack.total_tokens + delim_cost);
        let (hits, stats) = self.search(tokenizer, query, anchors, facet_filter, 32);
        let knowledge_pack = self.pack_hits(tokenizer, &hits, know_budget, 0.0, stats);

        let mut tokens = Vec::with_capacity(budget_tokens);
        tokens.extend_from_slice(&knowledge_pack.tokens);
        if !tokens.is_empty() && !memory_pack.tokens.is_empty() {
            tokens.push(tokenizer.delimiter());
        }
        tokens.extend_from_slice(&memory_pack.tokens);
        if tokens.len() > budget_tokens {
            tokens.truncate(budget_tokens);
        }
        let text = tokenizer.decode(&tokens);
        let total_tokens = tokens.len();
        HybridPack {
            knowledge_pack,
            memory_pack,
            tokens,
            text,
            total_tokens,
        }
    }

    /// Unified semantic + episodic pack with conflict-safe [`crate::text_norm::DedupSignature`]
    /// near-duplicate suppression (preserving digit and negation contrasts).
    #[allow(clippy::too_many_arguments)]
    pub fn hybrid_pack_dedup<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query: &str,
        query_day: Option<Day>,
        anchors: &[String],
        facet_filter: Option<u64>,
        budget_tokens: usize,
        memory_ratio: f64,
        dedup_threshold: f64,
    ) -> HybridPack {
        let ratio = memory_ratio.clamp(0.0, 1.0);
        let mem_budget = if self.memory.is_empty() {
            0
        } else {
            ((budget_tokens as f64) * ratio).round() as usize
        };
        let mut mem_cfg = MemoryConfig::default();
        mem_cfg.budget_tokens = mem_budget;
        let memory_pack = if mem_budget > 0 {
            self.memory
                .retrieve_and_pack_at(tokenizer, query, query_day, &mem_cfg)
        } else {
            MemoryPack {
                hits: Vec::new(),
                tokens: Vec::new(),
                total_tokens: 0,
            }
        };

        let delim_cost = if memory_pack.total_tokens > 0 { 1 } else { 0 };
        let know_budget = budget_tokens.saturating_sub(memory_pack.total_tokens + delim_cost);
        let (hits, stats) = self.search(tokenizer, query, anchors, facet_filter, 32);
        let knowledge_pack =
            self.pack_hits_dedup(tokenizer, &hits, know_budget, 0.0, dedup_threshold, stats);

        let mut tokens = Vec::with_capacity(budget_tokens);
        tokens.extend_from_slice(&knowledge_pack.tokens);
        if !tokens.is_empty() && !memory_pack.tokens.is_empty() {
            tokens.push(tokenizer.delimiter());
        }
        tokens.extend_from_slice(&memory_pack.tokens);
        if tokens.len() > budget_tokens {
            tokens.truncate(budget_tokens);
        }
        let text = tokenizer.decode(&tokens);
        let total_tokens = tokens.len();
        HybridPack {
            knowledge_pack,
            memory_pack,
            tokens,
            text,
            total_tokens,
        }
    }

    fn maybe_auto_compact<T: Tokenizer>(&mut self, tokenizer: &T) -> io::Result<()> {
        if let Some((threshold, out_path)) = self.auto_compact.clone() {
            if self.delta_store.len() >= threshold {
                self.compact_to_path(tokenizer, &out_path)?;
            }
        }
        Ok(())
    }

    fn replay_wal<T: Tokenizer>(&mut self, wal_path: &Path, tokenizer: &T) -> io::Result<()> {
        let mut buf = Vec::new();
        File::open(wal_path)?.read_to_end(&mut buf)?;
        if buf.len() < 8 || buf[..8] != BWAL_MAGIC {
            return Ok(());
        }
        let mut pos = 8usize;
        while pos + 5 <= buf.len() {
            let tag = buf[pos];
            let payload_len =
                u32::from_le_bytes(buf[pos + 1..pos + 5].try_into().unwrap()) as usize;
            let rec_end = pos + 5 + payload_len + 8;
            if rec_end > buf.len() {
                // Torn trailing record at EOF: stop cleanly.
                break;
            }
            let payload = &buf[pos + 5..pos + 5 + payload_len];
            let stored_crc = u64::from_le_bytes(
                buf[pos + 5 + payload_len..rec_end].try_into().unwrap(),
            );
            let mut check_slice = Vec::with_capacity(1 + payload.len());
            check_slice.push(tag);
            check_slice.extend_from_slice(payload);
            if fnv1a(&check_slice) != stored_crc {
                break;
            }
            pos = rec_end;

            match tag {
                WAL_TAG_UPSERT => {
                    let mut p = 0usize;
                    if let (Some(day), Some(pack), Some(has_title)) = (
                        read_i64(payload, &mut p),
                        read_str(payload, &mut p),
                        read_u8(payload, &mut p),
                    ) {
                        let title = if has_title != 0 {
                            read_str(payload, &mut p)
                        } else {
                            None
                        };
                        if let Some(text) = read_str(payload, &mut p) {
                            self.upsert_fact_internal(
                                tokenizer,
                                &text,
                                &pack,
                                title.as_deref(),
                                Vec::new(),
                                day,
                            );
                        }
                    }
                }
                WAL_TAG_TOMBSTONE => {
                    let mut p = 0usize;
                    if let Some(fid) = read_u64(payload, &mut p) {
                        if let Some(dense_id) = self.find_base_dense_id(fid) {
                            self.tombstone.mark_dead(dense_id);
                        }
                        if let Some(fact) = self.delta_store.remove(fid) {
                            self.delta_index.remove(&fact);
                            self.delta_facets.remove(&fid);
                        }
                    }
                }
                WAL_TAG_MEMORY_TURN => {
                    let mut p = 0usize;
                    if let (Some(day), Some(sid), Some(tid), Some(text)) = (
                        read_i64(payload, &mut p),
                        read_str(payload, &mut p),
                        read_str(payload, &mut p),
                        read_str(payload, &mut p),
                    ) {
                        self.memory.add_turn(tokenizer, sid, tid, day, &text);
                    }
                }
                _ => break,
            }
        }
        Ok(())
    }

    /// File-level incremental AST/source refresh (e.g. driven by `git diff`):
    /// tombstones all existing live facts whose title equals `file_path` in both
    /// base `.bpack` and live delta, then upserts `new_facts`.
    /// Returns `(removed_count, inserted_count)`.
    pub fn refresh_file_facts<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        file_path: &str,
        pack: &str,
        new_facts: &[String],
    ) -> io::Result<(usize, usize)> {
        let mut to_remove: Vec<FactId> = Vec::new();
        for d in 0..self.base.num_facts() {
            if !self.tombstone.is_dead(d) && self.base.fact_title(d) == Some(file_path) {
                if let Some(m) = self.base.fact_meta(d) {
                    to_remove.push(m.fact_id_hash);
                }
            }
        }
        for fact in self.delta_store.all_facts() {
            if fact.source.title.as_deref() == Some(file_path) {
                to_remove.push(fact.id);
            }
        }
        let mut removed = 0usize;
        for fid in to_remove {
            if self.tombstone_fact(fid)? {
                removed += 1;
            }
        }
        let mut inserted = 0usize;
        for text in new_facts {
            let ids = self.upsert_fact(tokenizer, text, pack, Some(file_path), Vec::new(), None)?;
            inserted += ids.len();
        }
        Ok((removed, inserted))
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
        if touched {
            if let Some(wp) = &self.wal_path {
                append_wal_tombstone(wp, fact_id)?;
            }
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

        // 3) Zero-dictionary Cross-Script Katakana <-> ASCII Metaphone Bridge:
        // Strictly matches opposite scripts (Katakana query <-> ASCII facts or vice versa).
        let q_phon = crate::reasoning::extract_phonetic_tokens(query_text);
        if !q_phon.is_empty() {
            let phon_idx = self.phonetic_index.get_or_init(|| {
                crate::reasoning::PhoneticBpackIndex::build(&self.base, tokenizer)
            });
            if q_phon.iter().any(|p| p.is_katakana) || phon_idx.has_katakana() {
                for ph in phon_idx.search_cross_script(
                    &self.base,
                    &q_phon,
                    facet_filter,
                    Some(&self.tombstone),
                    base_k,
                ) {
                    merged
                        .entry(ph.fact_id)
                        .and_modify(|e| e.score += ph.score)
                        .or_insert(OverlayHit {
                            fact_id: ph.fact_id,
                            source: OverlaySource::Base {
                                dense_id: ph.dense_id,
                            },
                            score: ph.score,
                            anchor_matched: false,
                        });
                }
            }
            if !self.delta_store.is_empty() {
                let total_docs =
                    (self.base.doc_count() + self.delta_store.len() as u64).max(2) as f64;
                let base_idf = (total_docs / 1.5).log2().max(1.5);
                for fact in self.delta_store.all_facts() {
                    if let Some(mask) = facet_filter {
                        let fbits = self.delta_facets.get(&fact.id).copied().unwrap_or(u64::MAX);
                        if (fbits & mask) == 0 {
                            continue;
                        }
                    }
                    let text = tokenizer.decode(&fact.block.tokens);
                    let f_phon = crate::reasoning::extract_phonetic_tokens(&text);
                    let xhits =
                        crate::reasoning::count_cross_script_phonetic_hits(&q_phon, &f_phon);
                    if xhits > 0 {
                        let add_sc = (xhits as f64) * base_idf * 2.2;
                        merged
                            .entry(fact.id)
                            .and_modify(|e| {
                                e.source = OverlaySource::Delta;
                                e.score += add_sc;
                            })
                            .or_insert(OverlayHit {
                                fact_id: fact.id,
                                source: OverlaySource::Delta,
                                score: add_sc,
                                anchor_matched: false,
                            });
                    }
                }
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

    /// 2–3 hop directional entity-chain search (`RHS(S_1) -> LHS(S_2) [-> LHS(S_3)]`)
    /// across both `mmap` `.bpack` and live delta overlay, pulling intermediate and
    /// terminal facts that share zero surface tokens with the original query.
    pub fn search_multihop<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query_text: &str,
        anchor_texts: &[String],
        facet_filter: Option<u64>,
        top_k: usize,
    ) -> (Vec<OverlayHit>, OverlaySearchStats) {
        let t0 = Instant::now();
        let (hop1, mut stats) =
            self.search(tokenizer, query_text, anchor_texts, facet_filter, top_k);
        if hop1.is_empty() || top_k == 0 {
            return (hop1, stats);
        }

        let mut merged: HashMap<FactId, OverlayHit> =
            hop1.iter().map(|h| (h.fact_id, h.clone())).collect();
        let mut queried_bridges: Vec<String> = Vec::new();
        let mut hop2_accepted: Vec<(OverlayHit, String)> = Vec::new();

        for seed in hop1.iter().take(6) {
            let seed_text = self.hit_text(tokenizer, seed);
            for b1 in crate::reasoning::extract_rhs_bridge_entities(&seed_text, query_text) {
                if queried_bridges.len() >= 6
                    || queried_bridges.iter().any(|x| x.eq_ignore_ascii_case(&b1))
                {
                    continue;
                }
                queried_bridges.push(b1.clone());
                let (cand2, st2) = self.search(tokenizer, &b1, &[], facet_filter, 8);
                stats.base_stats.docs_scored += st2.base_stats.docs_scored;
                stats.base_stats.blocks_skipped += st2.base_stats.blocks_skipped;
                stats.base_stats.blocks_decoded += st2.base_stats.blocks_decoded;
                stats.delta_candidates += st2.delta_candidates;
                for mut h2 in cand2 {
                    let t2 = self.hit_text(tokenizer, &h2);
                    if crate::reasoning::fact_lhs_mentions_entity(&t2, &b1) {
                        h2.score = (seed.score * 0.88).max(h2.score * 0.75);
                        merged
                            .entry(h2.fact_id)
                            .and_modify(|e| {
                                if h2.score > e.score {
                                    e.score = h2.score;
                                }
                            })
                            .or_insert_with(|| h2.clone());
                        if hop2_accepted.len() < 6
                            && !hop2_accepted.iter().any(|(x, _)| x.fact_id == h2.fact_id)
                        {
                            hop2_accepted.push((h2, t2));
                        }
                    }
                }
            }
        }

        let mut hop3_queries = 0usize;
        for (h2, t2) in &hop2_accepted {
            for b2 in crate::reasoning::extract_rhs_bridge_entities(t2, query_text) {
                if hop3_queries >= 6
                    || queried_bridges.iter().any(|x| x.eq_ignore_ascii_case(&b2))
                {
                    continue;
                }
                queried_bridges.push(b2.clone());
                hop3_queries += 1;
                let (cand3, st3) = self.search(tokenizer, &b2, &[], facet_filter, 8);
                stats.base_stats.docs_scored += st3.base_stats.docs_scored;
                stats.base_stats.blocks_skipped += st3.base_stats.blocks_skipped;
                stats.base_stats.blocks_decoded += st3.base_stats.blocks_decoded;
                stats.delta_candidates += st3.delta_candidates;
                for mut h3 in cand3 {
                    let t3 = self.hit_text(tokenizer, &h3);
                    if crate::reasoning::fact_lhs_mentions_entity(&t3, &b2) {
                        h3.score = (h2.score * 0.90).max(h3.score * 0.70);
                        merged
                            .entry(h3.fact_id)
                            .and_modify(|e| {
                                if h3.score > e.score {
                                    e.score = h3.score;
                                }
                            })
                            .or_insert(h3);
                    }
                }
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
        stats.elapsed_us = t0.elapsed().as_micros();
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

    /// Pack hits into an exact token budget while suppressing near-duplicate paraphrases
    /// via [`crate::text_norm::DedupSignature`] (preserving digit and negation contrasts).
    pub fn pack_hits_dedup<T: Tokenizer>(
        &self,
        tokenizer: &T,
        hits: &[OverlayHit],
        budget_tokens: usize,
        min_score: f64,
        dedup_threshold: f64,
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
        let mut dedup_pool: Vec<crate::text_norm::DedupSignature> = Vec::new();

        for hit in relevant {
            let toks = self.hit_tokens(&hit);
            if toks.is_empty() || !seen_tokens.insert(toks.clone()) {
                continue;
            }
            let delim_cost = if selected.is_empty() { 0 } else { 1 };
            if out_tokens.len() + delim_cost + toks.len() > budget_tokens {
                continue;
            }
            let decoded = tokenizer.decode(&toks);
            let sig = crate::text_norm::DedupSignature::from_text(&decoded);
            if sig.is_near_duplicate_of(&dedup_pool, dedup_threshold) {
                continue;
            }
            dedup_pool.push(sig);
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
        self.phonetic_index = std::sync::OnceLock::new();
        self.tombstone = Tombstone::new(self.base.num_facts());
        if let Some(p) = &self.tombstone_path {
            self.tombstone.save_to_path(p)?;
        }
        self.delta_store = Store::new();
        self.delta_index = Index::new();
        self.delta_facets.clear();
        if let Some(wp) = &self.wal_path {
            reset_wal(wp)?;
        }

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

fn append_wal_record(path: &Path, tag: u8, payload: &[u8]) -> io::Result<()> {
    let needs_header = !path.exists() || std::fs::metadata(path).map(|m| m.len() == 0).unwrap_or(true);
    let mut f = OpenOptions::new().create(true).append(true).open(path)?;
    if needs_header {
        f.write_all(&BWAL_MAGIC)?;
    }
    let mut check = Vec::with_capacity(1 + payload.len());
    check.push(tag);
    check.extend_from_slice(payload);
    let crc = fnv1a(&check);

    let mut rec = Vec::with_capacity(5 + payload.len() + 8);
    rec.push(tag);
    rec.extend_from_slice(&(payload.len() as u32).to_le_bytes());
    rec.extend_from_slice(payload);
    rec.extend_from_slice(&crc.to_le_bytes());
    f.write_all(&rec)?;
    f.sync_data()?;
    Ok(())
}

fn reset_wal(path: &Path) -> io::Result<()> {
    let mut f = File::create(path)?;
    f.write_all(&BWAL_MAGIC)?;
    f.sync_data()?;
    Ok(())
}

fn write_str(buf: &mut Vec<u8>, s: &str) {
    buf.extend_from_slice(&(s.len() as u32).to_le_bytes());
    buf.extend_from_slice(s.as_bytes());
}

fn append_wal_upsert(
    path: &Path,
    day: Day,
    pack: &str,
    title: Option<&str>,
    text: &str,
) -> io::Result<()> {
    let mut buf = Vec::new();
    buf.extend_from_slice(&day.to_le_bytes());
    write_str(&mut buf, pack);
    match title {
        Some(t) => {
            buf.push(1);
            write_str(&mut buf, t);
        }
        None => buf.push(0),
    }
    write_str(&mut buf, text);
    append_wal_record(path, WAL_TAG_UPSERT, &buf)
}

fn append_wal_tombstone(path: &Path, fact_id: FactId) -> io::Result<()> {
    append_wal_record(path, WAL_TAG_TOMBSTONE, &fact_id.to_le_bytes())
}

fn append_wal_memory_turn(
    path: &Path,
    day: Day,
    session_id: &str,
    turn_id: &str,
    text: &str,
) -> io::Result<()> {
    let mut buf = Vec::new();
    buf.extend_from_slice(&day.to_le_bytes());
    write_str(&mut buf, session_id);
    write_str(&mut buf, turn_id);
    write_str(&mut buf, text);
    append_wal_record(path, WAL_TAG_MEMORY_TURN, &buf)
}

fn read_u8(buf: &[u8], pos: &mut usize) -> Option<u8> {
    let v = *buf.get(*pos)?;
    *pos += 1;
    Some(v)
}

fn read_u32(buf: &[u8], pos: &mut usize) -> Option<u32> {
    let sl = buf.get(*pos..*pos + 4)?;
    *pos += 4;
    Some(u32::from_le_bytes(sl.try_into().ok()?))
}

fn read_i64(buf: &[u8], pos: &mut usize) -> Option<i64> {
    let sl = buf.get(*pos..*pos + 8)?;
    *pos += 8;
    Some(i64::from_le_bytes(sl.try_into().ok()?))
}

fn read_u64(buf: &[u8], pos: &mut usize) -> Option<u64> {
    let sl = buf.get(*pos..*pos + 8)?;
    *pos += 8;
    Some(u64::from_le_bytes(sl.try_into().ok()?))
}

fn read_str(buf: &[u8], pos: &mut usize) -> Option<String> {
    let len = read_u32(buf, pos)? as usize;
    let sl = buf.get(*pos..*pos + len)?;
    *pos += len;
    String::from_utf8(sl.to_vec()).ok()
}


impl OverlayEngine {
    // ========================================================================
    // U2: Async Double-Buffer Compaction (zero foreground stall)
    // ========================================================================

    /// Returns `true` if a background compaction thread is currently in flight.
    pub fn is_compacting(&self) -> bool {
        self.pending_compaction.is_some()
    }

    /// Snapshot live base + current delta facts and launch a background `std::thread`
    /// that writes the compacted `.bpack` to a temporary file and atomically renames
    /// it to `out_path`. Foreground `upsert` and `search` continue unblocked; any
    /// new delta facts written while compaction runs are preserved on swap.
    /// Returns `Ok(false)` if a compaction is already in flight.
    pub fn start_async_compaction<T: Tokenizer + Send + Sync + 'static>(
        &mut self,
        tokenizer: std::sync::Arc<T>,
        out_path: PathBuf,
    ) -> io::Result<bool> {
        if self.pending_compaction.is_some() {
            return Ok(false);
        }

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

        let mut frozen_delta_ids = HashSet::new();
        for fact in self.delta_store.all_facts() {
            frozen_delta_ids.insert(fact.id);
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
        let handle = std::thread::spawn(move || -> io::Result<PathBuf> {
            let mut merged_store = Store::new();
            let mut merged_index = Index::new();
            for (pack, raw_facts) in &by_pack {
                ingest_raw_facts(
                    &mut merged_store,
                    &mut merged_index,
                    tokenizer.as_ref(),
                    raw_facts,
                    pack,
                    today,
                );
            }
            let opts = BuildOptions {
                pack_facets: pack_to_bit,
            };
            let tmp_path = out_path.with_extension("bpack.tmp");
            write_bpack(&tmp_path, &merged_store, &merged_index, tokenizer.as_ref(), &opts)?;
            std::fs::rename(&tmp_path, &out_path)?;
            Ok(out_path)
        });

        self.pending_compaction = Some(PendingCompaction {
            handle,
            frozen_delta_ids,
        });
        Ok(true)
    }

    /// Non-blocking poll: if the background compaction thread has finished,
    /// atomically swaps `self.base` to the new `.bpack`, resets tombstones,
    /// drops only the frozen delta IDs (preserving concurrent writes), and
    /// returns `Ok(Some(stats))`.
    pub fn poll_compaction(&mut self) -> io::Result<Option<OverlayStats>> {
        let ready = self
            .pending_compaction
            .as_ref()
            .is_some_and(|p| p.handle.is_finished());
        if !ready {
            return Ok(None);
        }
        self.finish_compaction()
    }

    /// Block until any in-flight background compaction completes and swap it in.
    pub fn wait_compaction(&mut self) -> io::Result<Option<OverlayStats>> {
        if self.pending_compaction.is_none() {
            return Ok(None);
        }
        self.finish_compaction()
    }

    fn finish_compaction(&mut self) -> io::Result<Option<OverlayStats>> {
        let Some(pending) = self.pending_compaction.take() else {
            return Ok(None);
        };
        let out_path = pending.handle.join().map_err(|_| {
            io::Error::new(io::ErrorKind::Other, "background compaction thread panicked")
        })??;

        let new_base = Bpack::open(&out_path)?;
        let new_tomb = Tombstone::new(new_base.num_facts());
        self.base = new_base;
        self.phonetic_index = std::sync::OnceLock::new();
        self.tombstone = new_tomb;

        let mut surviving_store = Store::new();
        let mut surviving_index = Index::new();
        let mut surviving_facets = HashMap::new();
        for fact in self.delta_store.all_facts() {
            if !pending.frozen_delta_ids.contains(&fact.id) {
                let id = fact.id;
                if let Some(&mask) = self.delta_facets.get(&id) {
                    surviving_facets.insert(id, mask);
                }
                surviving_index.add(fact);
                surviving_store.insert(fact.clone());
            }
        }
        self.delta_store = surviving_store;
        self.delta_index = surviving_index;
        self.delta_facets = surviving_facets;

        if let Some(ref tp) = self.tombstone_path {
            self.tombstone.save_to_path(tp)?;
        }
        if let Some(ref wp) = self.wal_path {
            let _ = std::fs::write(wp, BWAL_MAGIC);
        }
        Ok(Some(self.stats()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tokenizer::O200kTokenizer;

    fn make_temp_bpack(dir: &Path, facts: &[&str]) -> PathBuf {
        let tok = O200kTokenizer::new();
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
        ingest_raw_facts(&mut store, &mut index, &tok, &raws, "base", 19000);
        let p = dir.join("base.bpack");
        write_bpack(&p, &store, &index, &tok, &BuildOptions::default()).unwrap();
        p
    }

    #[test]
    fn wal_replays_upserts_tombstones_and_memory_turns_and_auto_compacts() {
        let dir = std::env::temp_dir().join(format!(
            "babelea_overlay_wal_{}",
            SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()
        ));
        std::fs::create_dir_all(&dir).unwrap();
        let bpack_path = make_temp_bpack(&dir, &["Mercury is the closest planet to the Sun."]);
        let tomb_path = dir.join("base.btomb");
        let wal_path = dir.join("base.bwal");
        let tok = O200kTokenizer::new();

        {
            let mut eng = OverlayEngine::open_with_wal(
                &bpack_path,
                Some(&tomb_path),
                Some(&wal_path),
                &tok,
            )
            .unwrap();
            eng.upsert_fact(&tok, "Mars has two small moons.", "live", None, Vec::new(), None)
                .unwrap();
            eng.append_memory_turn(&tok, "s1", "t1", 19800, "Alice: I bought a ceramic teapot.")
                .unwrap();
            assert_eq!(eng.stats().delta_facts, 1);
            assert_eq!(eng.stats().memory_turns, 1);
        }

        // Reopen after simulated crash: WAL restores both delta fact and memory turn.
        let mut eng2 = OverlayEngine::open_with_wal(
            &bpack_path,
            Some(&tomb_path),
            Some(&wal_path),
            &tok,
        )
        .unwrap();
        assert_eq!(eng2.stats().delta_facts, 1);
        assert_eq!(eng2.stats().memory_turns, 1);

        // Unified hybrid pack combines knowledge + episodic memory within exact budget.
        let hp = eng2.hybrid_pack(&tok, "Mars moons ceramic teapot", None, &[], None, 64, 0.5);
        assert!(hp.total_tokens <= 64);
        assert!(!hp.knowledge_pack.hits.is_empty());
        assert!(!hp.memory_pack.hits.is_empty());

        // Auto-compaction merges delta into compacted .bpack when threshold is hit.
        let compact_path = dir.join("compacted.bpack");
        eng2.set_auto_compact(2, compact_path.clone());
        eng2.upsert_fact(&tok, "Jupiter is a gas giant.", "live", None, Vec::new(), None)
            .unwrap();
        assert_eq!(eng2.stats().delta_facts, 0);
        assert!(eng2.stats().base_facts >= 3);
        assert!(compact_path.exists());

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn cross_layer_auto_supersession_tombstones_older_base_fact() {
        let dir = std::env::temp_dir().join(format!(
            "babelea_overlay_super_{}",
            SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()
        ));
        std::fs::create_dir_all(&dir).unwrap();
        let bpack_path = make_temp_bpack(&dir, &["Alice works at Acme Corp in Tokyo."]);
        let tok = O200kTokenizer::new();
        let mut eng = OverlayEngine::open(&bpack_path, None).unwrap();
        assert_eq!(eng.stats().base_dead, 0);

        let (inserted, superseded) = eng
            .upsert_fact_auto_supersede(
                &tok,
                "Alice works at Globex Corp in Osaka.",
                "live",
                None,
                Vec::new(),
            )
            .unwrap();
        assert_eq!(inserted.len(), 1);
        assert_eq!(superseded.len(), 1);
        assert_eq!(eng.stats().base_dead, 1);

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn u2_async_double_buffer_compaction_preserves_concurrent_writes() {
        let tok = std::sync::Arc::new(O200kTokenizer::new());
        let dir = std::env::temp_dir().join(format!("babelea_u2_{}", std::process::id()));
        let _ = std::fs::create_dir_all(&dir);
        let base_path = dir.join("base.bpack");
        let out_path = dir.join("compacted.bpack");

        let mut st = Store::new();
        let mut ix = Index::new();
        crate::ingest::ingest(&mut st, &mut ix, &crate::atomize::SentenceAtomizer, tok.as_ref(), "Base fact alpha.", "base", 10);
        write_bpack(&base_path, &st, &ix, tok.as_ref(), &BuildOptions::default()).unwrap();

        let mut eng = OverlayEngine::open(&base_path, None).unwrap();
        eng.upsert_fact(tok.as_ref(), "Delta fact beta.", "live", None, vec![], None).unwrap();
        assert_eq!(eng.stats().delta_facts, 1);

        assert!(eng.start_async_compaction(std::sync::Arc::clone(&tok), out_path.clone()).unwrap());
        assert!(eng.is_compacting());

        // Write a concurrent fact while background compaction is running.
        eng.upsert_fact(tok.as_ref(), "Concurrent fact gamma.", "live", None, vec![], None).unwrap();

        let stats = eng.wait_compaction().unwrap().expect("compaction should complete");
        assert!(!eng.is_compacting());
        assert_eq!(stats.base_live, 2, "base + beta should be compacted");
        assert_eq!(stats.delta_facts, 1, "concurrent gamma must be preserved in delta");

        let _ = std::fs::remove_dir_all(&dir);
    }
}

