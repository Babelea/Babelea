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

use crate::bpack::{
    compile_to_bytes, merge_bpacks_with_tokenizer, write_bpack, Bpack, BuildOptions, SearchStats,
    Tombstone,
};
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

/// Per-session monotonic resident KV & pre-conscious recall state (L1 + L2 + L3).
#[derive(Clone, Debug)]
pub struct OverlaySessionState {
    pub resident_anchors: Vec<(FactId, Vec<TokenId>)>,
    pub max_resident_anchors: usize,
    pub promotion_hits: usize,
    pub recency_decay: f64,
    pub seen_counts: HashMap<FactId, usize>,
    pub emitted_facts: HashSet<FactId>,
    pub seen_triggers: HashSet<String>,
    pub last_prefix_tokens: Vec<TokenId>,
}

impl Default for OverlaySessionState {
    fn default() -> Self {
        Self {
            resident_anchors: Vec::new(),
            max_resident_anchors: 12,
            promotion_hits: 2,
            recency_decay: 0.65,
            seen_counts: HashMap::new(),
            emitted_facts: HashSet::new(),
            seen_triggers: HashSet::new(),
            last_prefix_tokens: Vec::new(),
        }
    }
}

/// Output of one stateful session turn (`OverlayEngine::session_turn`, L1 + L2).
#[derive(Clone, Debug)]
pub struct OverlaySessionTurnResult {
    pub session_id: String,
    pub passthrough: bool,
    pub premise: crate::reasoning::IntrinsicPremise,
    pub resident_prefix_tokens: Vec<TokenId>,
    pub resident_prefix_text: String,
    pub fleeting_tail_tokens: Vec<TokenId>,
    pub fleeting_tail_text: String,
    pub shared_prefix_tokens: usize,
    pub prefix_reused: bool,
    pub best_synthesis: Option<String>,
    pub elapsed_us: u128,
}

/// Output of sub-conscious stream / thought delta repack (`OverlayEngine::preconscious_delta_repack`, L3).
#[derive(Clone, Debug)]
pub struct PreconsciousDeltaResult {
    pub session_id: String,
    pub triggered: bool,
    pub novel_triggers: Vec<String>,
    pub delta_premise: String,
    pub delta_slots: Vec<String>,
    pub delta_tokens: usize,
    pub resident_prefix_tokens: usize,
    pub elapsed_us: u128,
}

/// Output of multi-wave Stigmergic Blackboard recall over [`OverlayEngine`] + optional peer shards.
#[derive(Clone, Debug)]
pub struct OverlayStigmergyResult {
    pub passthrough: bool,
    pub waves_fired: usize,
    pub activated_shards: Vec<(String, usize, f64)>,
    pub blackboard_symbols: Vec<String>,
    pub intrinsic_premise: String,
    pub slots: Vec<String>,
    pub total_tokens: usize,
    pub elapsed_us: u128,
}

/// Two-layer LSM-style retrieval, WAL persistence, and unified episodic memory engine.
#[derive(Clone, Debug)]
struct WalTurnEntry {
    day: Day,
    session_id: String,
    turn_id: String,
    text: String,
}

type FileSig = (u64, u64, i64, i64);

#[cfg(unix)]
fn file_signature(path: &Path) -> Option<FileSig> {
    use std::os::unix::fs::MetadataExt;
    let m = std::fs::metadata(path).ok()?;
    Some((m.ino(), m.size(), m.mtime(), m.mtime_nsec()))
}

#[cfg(not(unix))]
fn file_signature(path: &Path) -> Option<FileSig> {
    let m = std::fs::metadata(path).ok()?;
    let (sec, nsec) = m
        .modified()
        .ok()
        .and_then(|t| t.duration_since(UNIX_EPOCH).ok())
        .map(|d| (d.as_secs() as i64, d.subsec_nanos() as i64))
        .unwrap_or((0, 0));
    Some((0, m.len(), sec, nsec))
}

#[cfg(unix)]
fn wal_ino_and_len(path: &Path) -> (u64, u64) {
    use std::os::unix::fs::MetadataExt;
    std::fs::metadata(path)
        .map(|m| (m.ino(), m.size()))
        .unwrap_or((0, 0))
}

#[cfg(not(unix))]
fn wal_ino_and_len(path: &Path) -> (u64, u64) {
    std::fs::metadata(path).map(|m| (0, m.len())).unwrap_or((0, 0))
}

struct StoreLockGuard {
    #[cfg(unix)]
    _file: Option<File>,
}

impl StoreLockGuard {
    fn acquire(anchor: Option<&Path>) -> io::Result<Self> {
        #[cfg(unix)]
        {
            use std::os::unix::io::AsRawFd;
            const LOCK_EX: i32 = 2;
            extern "C" {
                fn flock(fd: i32, operation: i32) -> i32;
            }
            if let Some(p) = anchor {
                let lock_path = PathBuf::from(format!("{}.lock", p.display()));
                if let Some(parent) = lock_path.parent() {
                    if !parent.as_os_str().is_empty() {
                        let _ = std::fs::create_dir_all(parent);
                    }
                }
                let f = OpenOptions::new()
                    .create(true)
                    .read(true)
                    .write(true)
                    .open(&lock_path)?;
                let rc = unsafe { flock(f.as_raw_fd(), LOCK_EX) };
                if rc != 0 {
                    return Err(io::Error::last_os_error());
                }
                return Ok(Self { _file: Some(f) });
            }
            Ok(Self { _file: None })
        }
        #[cfg(not(unix))]
        {
            let _ = anchor;
            Ok(Self {})
        }
    }
}

#[cfg(unix)]
impl Drop for StoreLockGuard {
    fn drop(&mut self) {
        use std::os::unix::io::AsRawFd;
        const LOCK_UN: i32 = 8;
        extern "C" {
            fn flock(fd: i32, operation: i32) -> i32;
        }
        if let Some(ref f) = self._file {
            unsafe {
                let _ = flock(f.as_raw_fd(), LOCK_UN);
            }
        }
    }
}

#[derive(Clone, Debug)]
struct WalUpsertEntry {
    ids: Vec<FactId>,
    day: Day,
    pack: String,
    title: Option<String>,
    aliases: Vec<(String, String)>,
    text: String,
}

pub struct OverlayEngine {
    base: std::sync::Arc<Bpack>,
    bpack_path: Option<PathBuf>,
    tombstone: Tombstone,
    tombstone_path: Option<PathBuf>,
    wal_path: Option<PathBuf>,
    last_bpack_sig: Option<FileSig>,
    last_tomb_sig: Option<FileSig>,
    last_wal_ino: u64,
    wal_read_offset: u64,
    auto_compact: Option<(usize, PathBuf)>,
    mem_repo_path: Option<PathBuf>,
    delta_store: Store,
    delta_index: Index,
    delta_facets: HashMap<FactId, u64>,
    delta_upsert_log: Vec<WalUpsertEntry>,
    memory: MemoryIndex,
    memory_turn_log: Vec<WalTurnEntry>,
    next_delta_salt: u64,
    pending_compaction: Option<PendingCompaction>,
    phonetic_index: std::sync::OnceLock<crate::reasoning::PhoneticBpackIndex>,
    sessions: HashMap<String, OverlaySessionState>,
    peer_mounts: Vec<(String, crate::federated::PackDomain, OverlayEngine)>,
}

struct PendingCompaction {
    handle: std::thread::JoinHandle<io::Result<PathBuf>>,
    frozen_delta_ids: HashSet<FactId>,
    concurrent_tombstones: Vec<FactId>,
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
            base: std::sync::Arc::new(base),
            bpack_path: Some(bpack_path.to_path_buf()),
            tombstone,
            tombstone_path: tombstone_path.map(Path::to_path_buf),
            wal_path: None,
            last_bpack_sig: file_signature(bpack_path),
            last_tomb_sig: tombstone_path.and_then(file_signature),
            last_wal_ino: 0,
            wal_read_offset: 0,
            auto_compact: None,
            mem_repo_path: None,
            delta_store: Store::new(),
            delta_index: Index::new(),
            delta_facets: HashMap::new(),
            delta_upsert_log: Vec::new(),
            memory: MemoryIndex::new(),
            memory_turn_log: Vec::new(),
            next_delta_salt: 1,
            pending_compaction: None,
            phonetic_index: std::sync::OnceLock::new(),
            sessions: HashMap::new(),
            peer_mounts: Vec::new(),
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
        let _lock = StoreLockGuard::acquire(Some(bpack_path))?;
        let mut engine = Self::open(bpack_path, tombstone_path)?;
        if let Some(wp) = wal_path {
            if let Some(parent) = wp.parent() {
                if !parent.as_os_str().is_empty() {
                    std::fs::create_dir_all(parent)?;
                }
            }
            engine.wal_path = Some(wp.to_path_buf());
            if wp.exists() {
                let consumed = engine.replay_wal_from_offset(wp, 0, tokenizer)?;
                let (ino, _) = wal_ino_and_len(wp);
                engine.last_wal_ino = ino;
                engine.wal_read_offset = consumed;
            }
        }
        engine.refresh_disk_signatures();
        Ok(engine)
    }

    /// Ensure `bpack_path` exists on disk: if missing, create parent directories and write a valid
    /// empty `.bpack` header + empty index for `tokenizer`. Returns `Ok(true)` if newly created.
    pub fn ensure_bpack_exists<T: Tokenizer>(
        bpack_path: &Path,
        tokenizer: &T,
    ) -> io::Result<bool> {
        if bpack_path.exists() {
            return Ok(false);
        }
        if let Some(parent) = bpack_path.parent() {
            if !parent.as_os_str().is_empty() {
                std::fs::create_dir_all(parent)?;
            }
        }
        let empty_store = Store::new();
        let empty_index = Index::new();
        write_bpack(
            bpack_path,
            &empty_store,
            &empty_index,
            tokenizer,
            &BuildOptions::default(),
        )?;
        Ok(true)
    }

    /// Zero-friction open: automatically initializes an empty `.bpack` (and parent directories)
    /// when `bpack_path` does not exist yet, then opens it with optional `.btomb` and `.bwal`.
    pub fn open_or_create_with_wal<T: Tokenizer>(
        bpack_path: &Path,
        tombstone_path: Option<&Path>,
        wal_path: Option<&Path>,
        tokenizer: &T,
    ) -> io::Result<Self> {
        Self::ensure_bpack_exists(bpack_path, tokenizer)?;
        if let Some(tp) = tombstone_path {
            if let Some(parent) = tp.parent() {
                if !parent.as_os_str().is_empty() {
                    std::fs::create_dir_all(parent)?;
                }
            }
        }
        Self::open_with_wal(bpack_path, tombstone_path, wal_path, tokenizer)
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
            base: std::sync::Arc::new(base),
            bpack_path: None,
            tombstone: Tombstone::new(num_facts),
            tombstone_path: None,
            wal_path: None,
            last_bpack_sig: None,
            last_tomb_sig: None,
            last_wal_ino: 0,
            wal_read_offset: 0,
            auto_compact: None,
            mem_repo_path: None,
            delta_store: Store::new(),
            delta_index: Index::new(),
            delta_facets: HashMap::new(),
            delta_upsert_log: Vec::new(),
            memory: MemoryIndex::new(),
            memory_turn_log: Vec::new(),
            next_delta_salt: 1,
            pending_compaction: None,
            phonetic_index: std::sync::OnceLock::new(),
            sessions: HashMap::new(),
            peer_mounts: Vec::new(),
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

    pub fn bpack_path(&self) -> Option<&Path> {
        self.bpack_path.as_deref()
    }

    fn lock_anchor_path(&self) -> Option<PathBuf> {
        self.bpack_path.clone().or_else(|| self.wal_path.clone())
    }

    fn refresh_disk_signatures(&mut self) {
        self.last_bpack_sig = self.bpack_path.as_deref().and_then(file_signature);
        self.last_tomb_sig = self.tombstone_path.as_deref().and_then(file_signature);
        if let Some(ref wp) = self.wal_path {
            let (ino, len) = wal_ino_and_len(wp);
            self.last_wal_ino = ino;
            self.wal_read_offset = len;
        }
    }

    fn needs_external_sync(&self) -> bool {
        if let Some(ref bp) = self.bpack_path {
            if file_signature(bp) != self.last_bpack_sig {
                return true;
            }
        }
        if let Some(ref tp) = self.tombstone_path {
            if file_signature(tp) != self.last_tomb_sig {
                return true;
            }
        }
        if let Some(ref wp) = self.wal_path {
            if wal_ino_and_len(wp) != (self.last_wal_ino, self.wal_read_offset) {
                return true;
            }
        }
        false
    }

    /// Synchronize any external updates (`.bwal` appends, `.btomb` bit flips, or external
    /// `.bpack` compaction swaps) committed by sibling agent processes sharing the same store.
    /// Fast-paths in ~1 µs (`stat` only, zero locking) when no external files changed.
    pub fn sync_external_changes<T: Tokenizer>(&mut self, tokenizer: &T) -> io::Result<bool> {
        if self.pending_compaction.is_some() || !self.needs_external_sync() {
            return Ok(false);
        }
        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        self.sync_external_changes_locked(tokenizer)
    }

    fn sync_external_changes_locked<T: Tokenizer>(&mut self, tokenizer: &T) -> io::Result<bool> {
        if self.pending_compaction.is_some() || !self.needs_external_sync() {
            return Ok(false);
        }
        let bpack_changed = self
            .bpack_path
            .as_deref()
            .map(|bp| file_signature(bp) != self.last_bpack_sig)
            .unwrap_or(false);
        let (cur_wal_ino, cur_wal_len) = self
            .wal_path
            .as_deref()
            .map(wal_ino_and_len)
            .unwrap_or((0, 0));
        let wal_rotated = self.wal_path.is_some()
            && ((self.wal_read_offset > 0 && cur_wal_ino != self.last_wal_ino)
                || cur_wal_len < self.wal_read_offset);

        if bpack_changed || wal_rotated {
            if let Some(ref bp) = self.bpack_path {
                if bp.exists() {
                    self.base = std::sync::Arc::new(Bpack::open(bp)?);
                    self.phonetic_index = std::sync::OnceLock::new();
                }
            }
            let num_facts = self.base.num_facts();
            self.tombstone = match self.tombstone_path.as_deref() {
                Some(tp) if tp.exists() => Tombstone::load_from_path(tp)?,
                _ => Tombstone::new(num_facts),
            };
            self.delta_store = Store::new();
            self.delta_index = Index::new();
            self.delta_facets.clear();
            self.delta_upsert_log.clear();
            self.memory = MemoryIndex::new();
            self.memory_turn_log.clear();
            if let Some(wp) = self.wal_path.clone() {
                if wp.exists() {
                    let consumed = self.replay_wal_from_offset(&wp, 0, tokenizer)?;
                    let (ino, _) = wal_ino_and_len(&wp);
                    self.last_wal_ino = ino;
                    self.wal_read_offset = consumed;
                } else {
                    self.last_wal_ino = 0;
                    self.wal_read_offset = 0;
                }
            }
            self.last_bpack_sig = self.bpack_path.as_deref().and_then(file_signature);
            self.last_tomb_sig = self.tombstone_path.as_deref().and_then(file_signature);
            return Ok(true);
        }

        let mut changed = false;
        if let Some(ref tp) = self.tombstone_path {
            if file_signature(tp) != self.last_tomb_sig && tp.exists() {
                if let Ok(ext_tomb) = Tombstone::load_from_path(tp) {
                    for d in 0..self.base.num_facts() {
                        if ext_tomb.is_dead(d) {
                            self.tombstone.mark_dead(d);
                        }
                    }
                    changed = true;
                }
                self.last_tomb_sig = file_signature(tp);
            }
        }

        if let Some(wp) = self.wal_path.clone() {
            if wp.exists() && cur_wal_len > self.wal_read_offset {
                let start = if self.wal_read_offset >= 8 {
                    self.wal_read_offset
                } else {
                    0
                };
                let consumed = self.replay_wal_from_offset(&wp, start, tokenizer)?;
                self.last_wal_ino = cur_wal_ino;
                self.wal_read_offset = consumed;
                changed = true;
            }
        }
        Ok(changed)
    }

    /// Attach a default Neveremem structural Markdown repository directory for MCP `babelea serve`.
    pub fn set_mem_repo(&mut self, path: PathBuf) {
        self.mem_repo_path = Some(path);
    }

    /// Returns the attached default Neveremem repository directory, if configured.
    pub fn mem_repo(&self) -> Option<&Path> {
        self.mem_repo_path.as_deref()
    }

    /// Attach a secondary `.bpack` shard for cross-shard Multi-Wave Stigmergic Blackboard recall.
    pub fn add_peer_mount(
        &mut self,
        name: impl Into<String>,
        domain: crate::federated::PackDomain,
        engine: OverlayEngine,
    ) {
        self.peer_mounts.push((name.into(), domain, engine));
    }

    /// Returns `true` if `fact_id` is currently live in `delta_store` or non-tombstoned `base`.
    pub fn is_fact_alive(&self, fact_id: FactId) -> bool {
        if self.delta_store.get(fact_id).is_some() {
            return true;
        }
        if let Some(dense_id) = self.find_base_dense_id(fact_id) {
            return !self.tombstone.is_dead(dense_id);
        }
        false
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
        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        let _ = self.sync_external_changes_locked(tokenizer)?;
        self.upsert_fact_locked(tokenizer, text, pack, title, aliases, supersede_base_fact_id)
    }

    fn upsert_fact_locked<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        text: &str,
        pack: &str,
        title: Option<&str>,
        aliases: Vec<(String, String)>,
        supersede_base_fact_id: Option<FactId>,
    ) -> io::Result<Vec<FactId>> {
        if let Some(old_id) = supersede_base_fact_id {
            self.tombstone_fact_locked(old_id)?;
        }
        let day = today_day();
        let wal_aliases = aliases.clone();
        let ids = self.upsert_fact_internal(tokenizer, text, pack, title, aliases, day);
        if let Some(wp) = self.wal_path.clone() {
            append_wal_upsert(&wp, day, pack, title, text, &wal_aliases)?;
        }
        self.refresh_disk_signatures();
        self.maybe_auto_compact_locked(tokenizer)?;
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
        let saved_aliases = aliases.clone();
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
        if !ids.is_empty() {
            self.delta_upsert_log.push(WalUpsertEntry {
                ids: ids.clone(),
                day,
                pack: pack.to_string(),
                title: title.map(str::to_string),
                aliases: saved_aliases,
                text: text.to_string(),
            });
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
        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        let _ = self.sync_external_changes_locked(tokenizer)?;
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
                    self.tombstone_fact_locked(fact_id)?;
                    superseded.push(fact_id);
                }
            }

            // Also check live delta_store so back-to-back session / WAL updates supersede cleanly
            let delta_candidates: Vec<(FactId, String)> = self
                .delta_store
                .active_facts()
                .map(|f| (f.id, tokenizer.decode(&f.block.tokens)))
                .collect();
            for (dfid, dtext) in delta_candidates {
                if dtext.trim().eq_ignore_ascii_case(text.trim()) {
                    continue;
                }
                let dlow = dtext.to_ascii_lowercase();
                let dstems: HashSet<String> = content_stems(&dtext).into_iter().collect();
                if !dlow.contains(primary_ent.as_str()) && !dstems.contains(primary_ent.as_str()) {
                    continue;
                }
                let shared_pred = pred_stems.intersection(&dstems).count();
                if shared_pred >= 1 && (shared_pred * 2 >= pred_stems.len().min(4)) {
                    self.tombstone_fact_locked(dfid)?;
                    superseded.push(dfid);
                }
            }
        }

        let ids = self.upsert_fact_locked(tokenizer, text, pack, title, aliases, None)?;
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
        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        let _ = self.sync_external_changes_locked(tokenizer)?;
        let sid = session_id.into();
        let tid = turn_id.into();
        let idx = self.memory.add_turn(tokenizer, sid.clone(), tid.clone(), day, text);
        self.memory_turn_log.push(WalTurnEntry {
            day,
            session_id: sid.clone(),
            turn_id: tid.clone(),
            text: text.to_string(),
        });
        if let Some(wp) = &self.wal_path {
            append_wal_memory_turn(wp, day, &sid, &tid, text)?;
        }
        self.refresh_disk_signatures();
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

    fn maybe_auto_compact_locked<T: Tokenizer>(&mut self, tokenizer: &T) -> io::Result<()> {
        if let Some((threshold, out_path)) = self.auto_compact.clone() {
            if self.delta_store.len() >= threshold {
                self.compact_to_path_locked(tokenizer, &out_path)?;
            }
        }
        Ok(())
    }

    fn replay_wal_from_offset<T: Tokenizer>(
        &mut self,
        wal_path: &Path,
        start_offset: u64,
        tokenizer: &T,
    ) -> io::Result<u64> {
        let mut buf = Vec::new();
        File::open(wal_path)?.read_to_end(&mut buf)?;
        if buf.len() < 8 || buf[..8] != BWAL_MAGIC {
            return Ok(buf.len() as u64);
        }
        let mut pos = (start_offset as usize).max(8);
        if pos > buf.len() {
            return Ok(buf.len() as u64);
        }
        while pos.checked_add(5).map_or(false, |e| e <= buf.len()) {
            let tag = buf[pos];
            let payload_len =
                u32::from_le_bytes(buf[pos + 1..pos + 5].try_into().unwrap()) as usize;
            let Some(rec_end) = pos
                .checked_add(5)
                .and_then(|p| p.checked_add(payload_len))
                .and_then(|p| p.checked_add(8))
            else {
                break;
            };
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
                            let mut aliases = Vec::new();
                            if p + 4 <= payload.len() {
                                if let Some(na) = read_u32(payload, &mut p) {
                                    for _ in 0..(na as usize).min(256) {
                                        if let (Some(s), Some(a)) =
                                            (read_str(payload, &mut p), read_str(payload, &mut p))
                                        {
                                            aliases.push((s, a));
                                        } else {
                                            break;
                                        }
                                    }
                                }
                            }
                            self.upsert_fact_internal(
                                tokenizer,
                                &text,
                                &pack,
                                title.as_deref(),
                                aliases,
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
                        self.remove_delta_upsert_id(fid);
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
                        self.memory.add_turn(tokenizer, sid.clone(), tid.clone(), day, &text);
                        self.memory_turn_log.push(WalTurnEntry {
                            day,
                            session_id: sid,
                            turn_id: tid,
                            text,
                        });
                    }
                }
                _ => break,
            }
        }
        Ok(pos as u64)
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
        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        let _ = self.sync_external_changes_locked(tokenizer)?;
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
            if self.tombstone_fact_locked(fid)? {
                removed += 1;
            }
        }
        let mut inserted = 0usize;
        for text in new_facts {
            let ids =
                self.upsert_fact_locked(tokenizer, text, pack, Some(file_path), Vec::new(), None)?;
            inserted += ids.len();
        }
        Ok((removed, inserted))
    }

    /// Mark a fact dead (in `.btomb` if present in `base`, or removed from the
    /// delta layer if present in `delta_store`). Returns `true` if found.
    pub fn tombstone_fact(&mut self, fact_id: FactId) -> io::Result<bool> {
        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        if let Some(ref tp) = self.tombstone_path {
            if file_signature(tp) != self.last_tomb_sig && tp.exists() {
                if let Ok(ext_tomb) = Tombstone::load_from_path(tp) {
                    for d in 0..self.base.num_facts() {
                        if ext_tomb.is_dead(d) {
                            self.tombstone.mark_dead(d);
                        }
                    }
                }
            }
        }
        let res = self.tombstone_fact_locked(fact_id)?;
        self.refresh_disk_signatures();
        Ok(res)
    }

    fn tombstone_fact_locked(&mut self, fact_id: FactId) -> io::Result<bool> {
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
            self.remove_delta_upsert_id(fact_id);
            touched = true;
        }
        if touched {
            if let Some(pending) = self.pending_compaction.as_mut() {
                pending.concurrent_tombstones.push(fact_id);
            }
            if let Some(wp) = &self.wal_path {
                append_wal_tombstone(wp, fact_id)?;
            }
        }
        Ok(touched)
    }

    fn remove_delta_upsert_id(&mut self, fact_id: FactId) {
        for entry in &mut self.delta_upsert_log {
            entry.ids.retain(|&id| id != fact_id);
        }
        self.delta_upsert_log.retain(|e| !e.ids.is_empty());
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

        let q_matcher = crate::reasoning::QueryContentMatcher::new(query_text);
        let q_bloom = q_matcher.disjunctive_bloom40();
        let base_has_bloom = self.base.has_content_bloom();
        let mut results: Vec<OverlayHit> = merged
            .into_values()
            .filter(|h| {
                if h.anchor_matched {
                    return true;
                }
                if base_has_bloom {
                    if let (OverlaySource::Base { dense_id }, Some(qm)) = (&h.source, q_bloom) {
                        if (self.base.fact_content_bloom40(*dense_id) & qm) == 0 {
                            return false;
                        }
                    }
                }
                if q_matcher.matches_fact(&self.hit_text(tokenizer, h)) {
                    return true;
                }
                match h.source {
                    OverlaySource::Base { dense_id } => self
                        .base
                        .fact_alias_token_seqs(dense_id)
                        .into_iter()
                        .any(|(_, seq)| q_matcher.matches_fact(&tokenizer.decode(&seq))),
                    OverlaySource::Delta => self.delta_store.get(h.fact_id).is_some_and(|f| {
                        f.entities.iter().any(|e| {
                            e.alias_token_seqs
                                .iter()
                                .any(|seq| q_matcher.matches_fact(&tokenizer.decode(seq)))
                        }) || f
                            .predicate_token_seqs
                            .iter()
                            .any(|seq| q_matcher.matches_fact(&tokenizer.decode(seq)))
                    }),
                }
            })
            .collect();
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

    /// Prepare an $O(1)$-base-snapshot compaction plan that merges `base` + `delta_store`
    /// directly in binary token space (`0` BPE decodes on `.bpack` v2 base facts, preserving
    /// 64-bit `.bsrc` spans and multi-entity `AliasCsr` byte-for-byte), running localized
    /// `TAG_RELATION_CSR` neighborhood derivation strictly when relation edges were added or tombstoned.
    fn prepare_zero_retokenize_compaction<T: Tokenizer>(
        &self,
        tokenizer: &T,
    ) -> io::Result<(
        std::sync::Arc<Bpack>,
        Tombstone,
        Option<Bpack>,
        BuildOptions,
        HashSet<FactId>,
    )> {
        let base_arc = std::sync::Arc::clone(&self.base);
        let mut effective_tomb = self.tombstone.clone();

        let mut pack_to_bit: HashMap<String, u8> = HashMap::new();
        for (bit, name) in base_arc.facet_names() {
            pack_to_bit.insert(name.clone(), *bit);
        }
        let mut frozen_delta_ids = HashSet::new();
        for fact in self.delta_store.all_facts() {
            frozen_delta_ids.insert(fact.id);
            let next_bit = (pack_to_bit.len() % 64) as u8;
            pack_to_bit.entry(fact.source.pack.clone()).or_insert(next_bit);
        }
        let opts = BuildOptions {
            pack_facets: pack_to_bit,
        };

        let has_dead_rel = base_arc.has_dead_relation_edge(&effective_tomb);
        let has_delta_rel = self.delta_store.all_facts().any(|f| f.relation.is_some());

        let delta_bpack = if !has_dead_rel && !has_delta_rel {
            if self.delta_store.is_empty() {
                None
            } else {
                let bytes = compile_to_bytes(&self.delta_store, &self.delta_index, tokenizer, &opts);
                Some(Bpack::from_bytes(bytes)?)
            }
        } else {
            let rel_base_dense = if has_dead_rel {
                for d in 0..base_arc.num_facts() {
                    if base_arc.is_fact_derived(d) {
                        effective_tomb.mark_dead(d);
                    }
                }
                base_arc.all_live_relation_premise_dense_ids(Some(&effective_tomb))
            } else {
                let mut seed_hashes = Vec::new();
                for f in self.delta_store.active_facts() {
                    if let Some(ref rel) = f.relation {
                        seed_hashes.push(fnv1a(rel.subject.to_lowercase().as_bytes()));
                        seed_hashes.push(fnv1a(rel.object.to_lowercase().as_bytes()));
                    }
                }
                base_arc.collect_relation_neighborhood_dense_ids(
                    &seed_hashes,
                    usize::from(crate::derive::MAX_DERIVATION_DEPTH),
                    Some(&effective_tomb),
                )
            };

            if rel_base_dense.is_empty() && !has_dead_rel {
                if self.delta_store.is_empty() {
                    None
                } else {
                    let bytes =
                        compile_to_bytes(&self.delta_store, &self.delta_index, tokenizer, &opts);
                    Some(Bpack::from_bytes(bytes)?)
                }
            } else {
                let bit_to_pack: HashMap<u8, String> =
                    base_arc.facet_names().iter().cloned().collect();
                let fallback_day = today_day();
                let mut by_pack_day: BTreeMap<(String, Day), Vec<RawFact>> = BTreeMap::new();

                for &d in &rel_base_dense {
                    let Some(meta) = base_arc.fact_meta_v2(d) else {
                        continue;
                    };
                    let toks = base_arc.fact_tokens(d);
                    let text = tokenizer.decode(&toks);
                    let title = base_arc.fact_title(d).map(str::to_string);
                    let pack = base_arc
                        .fact_pack_name(d)
                        .map(str::to_string)
                        .unwrap_or_else(|| first_pack_name(meta.facet_mask, &bit_to_pack));
                    let rec_day = base_arc.fact_recorded_day(d).unwrap_or(fallback_day);
                    let span = base_arc.fact_span(d).unwrap_or((0, text.len()));
                    by_pack_day.entry((pack, rec_day)).or_default().push(RawFact {
                        source_span: span,
                        statement: text,
                        aliases: Vec::new(),
                        title,
                    });
                }

                for f in self.delta_store.active_facts() {
                    if !f.derived_from.is_empty() || f.relation.is_none() {
                        continue;
                    }
                    let text = tokenizer.decode(&f.block.tokens);
                    by_pack_day
                        .entry((f.source.pack.clone(), f.recorded_at))
                        .or_default()
                        .push(RawFact {
                            source_span: f.source.span,
                            statement: text,
                            aliases: Vec::new(),
                            title: f.source.title.clone(),
                        });
                }

                let mut rel_store = Store::new();
                let mut rel_index = Index::new();
                for ((pack, rec_day), raws) in &by_pack_day {
                    ingest_raw_facts(&mut rel_store, &mut rel_index, tokenizer, raws, pack, *rec_day);
                }

                let mut delta_merge_store = Store::new();
                let mut delta_merge_index = Index::new();
                for f in self.delta_store.all_facts() {
                    delta_merge_index.add(f);
                    delta_merge_store.insert(f.clone());
                }
                for df in rel_store.active_facts() {
                    if !df.derived_from.is_empty() && delta_merge_store.get(df.id).is_none() {
                        delta_merge_index.add(df);
                        delta_merge_store.insert(df.clone());
                    }
                }

                if delta_merge_store.is_empty() {
                    None
                } else {
                    let bytes = compile_to_bytes(
                        &delta_merge_store,
                        &delta_merge_index,
                        tokenizer,
                        &opts,
                    );
                    Some(Bpack::from_bytes(bytes)?)
                }
            }
        };

        Ok((base_arc, effective_tomb, delta_bpack, opts, frozen_delta_ids))
    }

    /// Compact `base` (excluding tombstoned facts) + `delta_store` into a new
    /// `.bpack` v2 file at `out_path` via zero-retokenize K-way binary merge,
    /// then swap `self.base` to the compacted `mmap` and clear the delta & tombstone layers.
    pub fn compact_to_path<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        out_path: &Path,
    ) -> io::Result<OverlayStats> {
        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        let _ = self.sync_external_changes_locked(tokenizer)?;
        self.compact_to_path_locked(tokenizer, out_path)
    }

    fn compact_to_path_locked<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        out_path: &Path,
    ) -> io::Result<OverlayStats> {
        let (base_arc, effective_tomb, delta_bpack, opts, _) =
            self.prepare_zero_retokenize_compaction(tokenizer)?;

        let tmp_bpack = PathBuf::from(format!(
            "{}.compact.{}.tmp",
            out_path.display(),
            std::process::id()
        ));
        match delta_bpack.as_ref() {
            Some(dbp) => {
                merge_bpacks_with_tokenizer(
                    &[(&base_arc, Some(&effective_tomb)), (dbp, None)],
                    &tmp_bpack,
                    Some(tokenizer),
                    &opts,
                )?;
            }
            None => {
                merge_bpacks_with_tokenizer(
                    &[(&base_arc, Some(&effective_tomb))],
                    &tmp_bpack,
                    Some(tokenizer),
                    &opts,
                )?;
            }
        }
        std::fs::rename(&tmp_bpack, out_path)?;

        // Swap to compacted mmap base and clear delta + tombstone, while durably
        // checkpointing any episodic memory turns into the rotated WAL.
        self.base = std::sync::Arc::new(Bpack::open(out_path)?);
        self.bpack_path = Some(out_path.to_path_buf());
        self.phonetic_index = std::sync::OnceLock::new();
        self.tombstone = Tombstone::new(self.base.num_facts());
        if let Some(p) = &self.tombstone_path {
            self.tombstone.save_to_path(p)?;
        }
        self.delta_store = Store::new();
        self.delta_index = Index::new();
        self.delta_facets.clear();
        self.delta_upsert_log.clear();
        if let Some(wp) = &self.wal_path {
            checkpoint_wal(wp, &self.memory_turn_log, &[])?;
        }
        self.refresh_disk_signatures();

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

fn encode_wal_record_into(out: &mut Vec<u8>, tag: u8, payload: &[u8]) {
    let mut check = Vec::with_capacity(1 + payload.len());
    check.push(tag);
    check.extend_from_slice(payload);
    let crc = fnv1a(&check);

    out.push(tag);
    out.extend_from_slice(&(payload.len() as u32).to_le_bytes());
    out.extend_from_slice(payload);
    out.extend_from_slice(&crc.to_le_bytes());
}

fn checkpoint_wal(
    path: &Path,
    turns: &[WalTurnEntry],
    surviving_upserts: &[WalUpsertEntry],
) -> io::Result<()> {
    let mut buf = Vec::with_capacity(8 + turns.len() * 64 + surviving_upserts.len() * 64);
    buf.extend_from_slice(&BWAL_MAGIC);

    for u in surviving_upserts {
        let mut payload = Vec::new();
        payload.extend_from_slice(&u.day.to_le_bytes());
        write_str(&mut payload, &u.pack);
        match &u.title {
            Some(t) => {
                payload.push(1);
                write_str(&mut payload, t);
            }
            None => payload.push(0),
        }
        write_str(&mut payload, &u.text);
        if !u.aliases.is_empty() {
            payload.extend_from_slice(&(u.aliases.len() as u32).to_le_bytes());
            for (s, a) in &u.aliases {
                write_str(&mut payload, s);
                write_str(&mut payload, a);
            }
        }
        encode_wal_record_into(&mut buf, WAL_TAG_UPSERT, &payload);
    }

    for t in turns {
        let mut payload = Vec::new();
        payload.extend_from_slice(&t.day.to_le_bytes());
        write_str(&mut payload, &t.session_id);
        write_str(&mut payload, &t.turn_id);
        write_str(&mut payload, &t.text);
        encode_wal_record_into(&mut buf, WAL_TAG_MEMORY_TURN, &payload);
    }

    let tmp_path = PathBuf::from(format!("{}.compact.{}.tmp", path.display(), std::process::id()));
    {
        let mut f = File::create(&tmp_path)?;
        f.write_all(&buf)?;
        f.sync_data()?;
    }
    std::fs::rename(&tmp_path, path)?;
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
    aliases: &[(String, String)],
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
    if !aliases.is_empty() {
        buf.extend_from_slice(&(aliases.len() as u32).to_le_bytes());
        for (s, a) in aliases {
            write_str(&mut buf, s);
            write_str(&mut buf, a);
        }
    }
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
    let end = pos.checked_add(4)?;
    let sl = buf.get(*pos..end)?;
    *pos = end;
    Some(u32::from_le_bytes(sl.try_into().ok()?))
}

fn read_i64(buf: &[u8], pos: &mut usize) -> Option<i64> {
    let end = pos.checked_add(8)?;
    let sl = buf.get(*pos..end)?;
    *pos = end;
    Some(i64::from_le_bytes(sl.try_into().ok()?))
}

fn read_u64(buf: &[u8], pos: &mut usize) -> Option<u64> {
    let end = pos.checked_add(8)?;
    let sl = buf.get(*pos..end)?;
    *pos = end;
    Some(u64::from_le_bytes(sl.try_into().ok()?))
}

fn read_str(buf: &[u8], pos: &mut usize) -> Option<String> {
    let len = read_u32(buf, pos)? as usize;
    let end = pos.checked_add(len)?;
    let sl = buf.get(*pos..end)?;
    *pos = end;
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

        let (base_arc, effective_tomb, delta_bpack, opts, frozen_delta_ids) =
            self.prepare_zero_retokenize_compaction(tokenizer.as_ref())?;

        let handle = std::thread::spawn(move || -> io::Result<PathBuf> {
            let tmp_path = PathBuf::from(format!(
                "{}.async.{}.tmp",
                out_path.display(),
                std::process::id()
            ));
            match delta_bpack.as_ref() {
                Some(dbp) => {
                    merge_bpacks_with_tokenizer(
                        &[(&base_arc, Some(&effective_tomb)), (dbp, None)],
                        &tmp_path,
                        Some(tokenizer.as_ref()),
                        &opts,
                    )?;
                }
                None => {
                    merge_bpacks_with_tokenizer(
                        &[(&base_arc, Some(&effective_tomb))],
                        &tmp_path,
                        Some(tokenizer.as_ref()),
                        &opts,
                    )?;
                }
            }
            std::fs::rename(&tmp_path, &out_path)?;
            Ok(out_path)
        });

        self.pending_compaction = Some(PendingCompaction {
            handle,
            frozen_delta_ids,
            concurrent_tombstones: Vec::new(),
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
        self.base = std::sync::Arc::new(new_base);
        self.phonetic_index = std::sync::OnceLock::new();
        self.tombstone = new_tomb;
        for fid in &pending.concurrent_tombstones {
            if let Some(dense_id) = self.find_base_dense_id(*fid) {
                self.tombstone.mark_dead(dense_id);
            }
        }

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

        for entry in &mut self.delta_upsert_log {
            entry.ids.retain(|id| !pending.frozen_delta_ids.contains(id));
        }
        self.delta_upsert_log.retain(|e| !e.ids.is_empty());

        let _lock = StoreLockGuard::acquire(self.lock_anchor_path().as_deref())?;
        self.bpack_path = Some(out_path);
        if let Some(ref tp) = self.tombstone_path {
            self.tombstone.save_to_path(tp)?;
        }
        if let Some(ref wp) = self.wal_path {
            checkpoint_wal(wp, &self.memory_turn_log, &self.delta_upsert_log)?;
        }
        self.refresh_disk_signatures();
        Ok(Some(self.stats()))
    }
}

impl OverlayEngine {
    // ========================================================================
    // L1 + L2 + L3 + Stigmergy: Pre-Existing Cognitive State Operations
    // ========================================================================

    /// Explicitly pin a live `FactId` into `session_id`'s monotonic append-only resident KV prefix.
    pub fn pin_session_anchor(&mut self, session_id: &str, fact_id: FactId) -> bool {
        let toks = if let Some(f) = self.delta_store.get(fact_id) {
            f.block.tokens.clone()
        } else if let Some(d) = self.find_base_dense_id(fact_id) {
            if self.tombstone.is_dead(d) {
                return false;
            }
            self.base.fact_tokens(d)
        } else {
            return false;
        };
        if toks.is_empty() {
            return false;
        }
        let sess = self.sessions.entry(session_id.to_string()).or_default();
        if !sess.resident_anchors.iter().any(|(id, _)| *id == fact_id)
            && sess.resident_anchors.len() < sess.max_resident_anchors
        {
            sess.resident_anchors.push((fact_id, toks));
            sess.emitted_facts.insert(fact_id);
            return true;
        }
        false
    }

    /// Execute one stateful session turn combining:
    /// - **L2 Monotonic Append-Only Resident KV Prefix** (never drops active anchors across topic switches),
    /// - **L1 Unlabeled Epistemic World-State Premise & `U4` Known-Unknown Boundary** (zero meta-tags,
    ///   0 tokens on unrelated queries when no resident anchors exist, explicit boundary on missing attributes).
    pub fn session_turn<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        session_id: &str,
        query: &str,
        budget_tokens: usize,
        resident_ratio: f64,
        top_k: usize,
    ) -> OverlaySessionTurnResult {
        let t0 = Instant::now();
        let delim = tokenizer.delimiter();
        let ratio = resident_ratio.clamp(0.10, 0.85);
        let resident_cap = ((budget_tokens as f64) * ratio).round() as usize;

        let alive_anchors: Vec<(FactId, Vec<TokenId>)> = {
            let existing = self
                .sessions
                .get(session_id)
                .map(|s| s.resident_anchors.clone())
                .unwrap_or_default();
            existing
                .into_iter()
                .filter(|(fid, _)| self.is_fact_alive(*fid))
                .collect()
        };

        let mut kept_anchors = Vec::new();
        let mut resident_prefix_tokens = Vec::new();
        let mut resident_sents = Vec::new();
        for (fid, toks) in alive_anchors {
            let dc = if resident_prefix_tokens.is_empty() { 0 } else { 1 };
            if resident_prefix_tokens.len() + dc + toks.len()
                <= resident_cap.max(toks.len()).min(budget_tokens)
            {
                if dc == 1 {
                    resident_prefix_tokens.push(delim);
                }
                let clean = crate::reasoning::clean_premise_sentence(&tokenizer.decode(&toks));
                if !clean.is_empty() {
                    resident_sents.push(clean);
                }
                resident_prefix_tokens.extend_from_slice(&toks);
                kept_anchors.push((fid, toks));
            }
        }
        let anchor_ids: HashSet<FactId> = kept_anchors.iter().map(|(id, _)| *id).collect();
        let resident_prefix_text = crate::reasoning::join_premise_sentences(&resident_sents);

        let (raw_hits, stats) = self.search_multihop(tokenizer, query, &[], None, top_k.max(16));
        let (seen_snapshot, recency_decay, last_prefix_snapshot, max_anchors, promotion_hits) = {
            let sess = self.sessions.entry(session_id.to_string()).or_default();
            sess.resident_anchors = kept_anchors.clone();
            (
                sess.seen_counts.clone(),
                sess.recency_decay,
                sess.last_prefix_tokens.clone(),
                sess.max_resident_anchors,
                sess.promotion_hits,
            )
        };

        let mut tail_candidates: Vec<OverlayHit> = raw_hits
            .iter()
            .filter(|h| !anchor_ids.contains(&h.fact_id))
            .map(|h| {
                let seen = seen_snapshot.get(&h.fact_id).copied().unwrap_or(0);
                let mut adj = h.clone();
                adj.score *= recency_decay.powi(seen.min(8) as i32);
                adj
            })
            .collect();
        tail_candidates.sort_by(|a, b| {
            b.score
                .partial_cmp(&a.score)
                .unwrap_or(std::cmp::Ordering::Equal)
                .then_with(|| a.fact_id.cmp(&b.fact_id))
        });

        let delim_between = if resident_prefix_tokens.is_empty() { 0 } else { 1 };
        let tail_budget = budget_tokens.saturating_sub(resident_prefix_tokens.len() + delim_between);
        let tail_packed = self.pack_hits_dedup(
            tokenizer,
            &tail_candidates,
            tail_budget,
            0.0,
            crate::text_norm::DEFAULT_DEDUP_THRESHOLD,
            stats,
        );

        let mut eval_scored: Vec<(f64, Vec<TokenId>)> = Vec::new();
        for h in &raw_hits {
            if anchor_ids.contains(&h.fact_id) {
                eval_scored.push((h.score, self.hit_tokens(h)));
            }
        }
        for h in &tail_packed.hits {
            eval_scored.push((h.score, self.hit_tokens(h)));
        }
        let any_resident_match = resident_sents
            .iter()
            .any(|s| crate::reasoning::fact_has_content_match(query, s));
        let (reasoning, turn_premise) = if raw_hits.is_empty() && !any_resident_match {
            (
                crate::reasoning::reason_over_pack(query, &[]),
                crate::reasoning::IntrinsicPremise {
                    mode: crate::reasoning::EpistemicMode::Silent,
                    premise_text: String::new(),
                    known_facts: Vec::new(),
                    unknown_boundary: None,
                },
            )
        } else {
            let conf = crate::pack::assess_hit_confidence(tokenizer, query, &eval_scored);
            let mut all_slots = resident_sents.clone();
            for ts in crate::serialize::split_pack_tokens_into_slots(tokenizer, &tail_packed.tokens)
            {
                if !all_slots.contains(&ts) {
                    all_slots.push(ts);
                }
            }
            let r = crate::reasoning::reason_over_pack(query, &all_slots);
            let tp = crate::reasoning::render_intrinsic_premise(query, &all_slots, &conf, &r);
            (r, tp)
        };

        let (fleeting_tail_tokens, fleeting_tail_text) = match turn_premise.mode {
            crate::reasoning::EpistemicMode::Silent => (Vec::new(), String::new()),
            crate::reasoning::EpistemicMode::KnownUnknownBoundary => {
                let tail_sents: Vec<String> = turn_premise
                    .known_facts
                    .iter()
                    .filter(|s| !resident_sents.contains(s))
                    .cloned()
                    .chain(turn_premise.unknown_boundary.clone())
                    .collect();
                let txt = crate::reasoning::join_premise_sentences(&tail_sents);
                let toks = if txt.is_empty() {
                    Vec::new()
                } else {
                    tokenizer.encode_text(&txt)
                };
                (toks, txt)
            }
            crate::reasoning::EpistemicMode::Intrinsic => {
                let tail_sents: Vec<String> = turn_premise
                    .known_facts
                    .iter()
                    .filter(|s| !resident_sents.contains(s))
                    .cloned()
                    .collect();
                let txt = crate::reasoning::join_premise_sentences(&tail_sents);
                let toks = if txt.is_empty() {
                    Vec::new()
                } else {
                    tokenizer.encode_text(&txt)
                };
                (toks, txt)
            }
        };

        let shared_prefix_tokens = last_prefix_snapshot
            .iter()
            .zip(resident_prefix_tokens.iter())
            .take_while(|(a, b)| a == b)
            .count();
        let prefix_reused = !last_prefix_snapshot.is_empty()
            && resident_prefix_tokens.starts_with(&last_prefix_snapshot);

        let tail_resolved: Vec<(FactId, Vec<TokenId>, String)> = tail_packed
            .hits
            .iter()
            .map(|h| {
                let ht = self.hit_tokens(h);
                let ch = crate::reasoning::clean_premise_sentence(&tokenizer.decode(&ht));
                (h.fact_id, ht, ch)
            })
            .collect();
        {
            let sess = self.sessions.entry(session_id.to_string()).or_default();
            sess.last_prefix_tokens = resident_prefix_tokens.clone();
            for k in crate::repack::extract_keys(query) {
                sess.seen_triggers.insert(k.to_ascii_lowercase());
            }
            for u in crate::reasoning::extract_content_units(query) {
                sess.seen_triggers.insert(u.to_ascii_lowercase());
            }
            if turn_premise.mode == crate::reasoning::EpistemicMode::Intrinsic {
                let mut proj_len = resident_prefix_tokens.len();
                for (fid, h_toks, clean_h) in tail_resolved {
                    if !turn_premise.known_facts.contains(&clean_h) {
                        continue;
                    }
                    sess.emitted_facts.insert(fid);
                    let cnt = sess.seen_counts.entry(fid).or_insert(0);
                    *cnt += 1;
                    if *cnt >= promotion_hits
                        && sess.resident_anchors.len() < max_anchors
                        && !sess.resident_anchors.iter().any(|(id, _)| *id == fid)
                    {
                        let dc = if proj_len == 0 { 0 } else { 1 };
                        if proj_len + dc + h_toks.len() <= resident_cap {
                            proj_len += dc + h_toks.len();
                            sess.resident_anchors.push((fid, h_toks));
                        }
                    }
                }
            }
        }

        let passthrough = turn_premise.mode == crate::reasoning::EpistemicMode::Silent;
        let full_premise_text = if passthrough {
            // Unmatched query: emit empty premise_text for clean normal LLM passthrough while
            // keeping resident_prefix_tokens intact in session state for future domain turns.
            String::new()
        } else if resident_prefix_text.is_empty() {
            fleeting_tail_text.clone()
        } else if fleeting_tail_text.is_empty() {
            resident_prefix_text.clone()
        } else {
            crate::reasoning::join_premise_sentences(&[
                resident_prefix_text.clone(),
                fleeting_tail_text.clone(),
            ])
        };
        let final_premise = crate::reasoning::IntrinsicPremise {
            mode: turn_premise.mode,
            premise_text: full_premise_text,
            known_facts: turn_premise.known_facts,
            unknown_boundary: turn_premise.unknown_boundary,
        };
        let best_synthesis = if turn_premise.mode == crate::reasoning::EpistemicMode::Intrinsic {
            reasoning.best_synthesis
        } else {
            None
        };

        OverlaySessionTurnResult {
            session_id: session_id.to_string(),
            passthrough,
            premise: final_premise,
            resident_prefix_tokens,
            resident_prefix_text,
            fleeting_tail_tokens,
            fleeting_tail_text,
            shared_prefix_tokens,
            prefix_reused,
            best_synthesis,
            elapsed_us: t0.elapsed().as_micros(),
        }
    }

    /// L3 Sub-Conscious Stream / Thought Delta Repack:
    /// inspects live user keystrokes or mid-generation `<think>` / code tokens, extracts
    /// **only newly appeared identifiers & entities** not yet processed in `session_id`,
    /// runs 2–3 hop + cross-script recall, and returns **only unseen delta facts** as
    /// unlabeled intrinsic prose.
    pub fn preconscious_delta_repack<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        session_id: &str,
        stream_text: &str,
        task_context: Option<&str>,
        budget_tokens: usize,
        top_k: usize,
    ) -> PreconsciousDeltaResult {
        let t0 = Instant::now();
        let resident_len = self
            .sessions
            .get(session_id)
            .map(|s| s.last_prefix_tokens.len())
            .unwrap_or(0);
        if stream_text.trim().is_empty() || budget_tokens == 0 {
            return PreconsciousDeltaResult {
                session_id: session_id.to_string(),
                triggered: false,
                novel_triggers: Vec::new(),
                delta_premise: String::new(),
                delta_slots: Vec::new(),
                delta_tokens: 0,
                resident_prefix_tokens: resident_len,
                elapsed_us: t0.elapsed().as_micros(),
            };
        }

        let mut candidate_triggers: Vec<String> = Vec::new();
        for id in crate::repack::extract_anchor_identifiers(stream_text) {
            if !candidate_triggers.contains(&id) {
                candidate_triggers.push(id);
            }
        }
        for k in crate::repack::extract_keys(stream_text) {
            if k.len() >= 4 && !candidate_triggers.iter().any(|x| x.eq_ignore_ascii_case(&k)) {
                candidate_triggers.push(k);
            }
        }
        for u in crate::reasoning::extract_content_units(stream_text) {
            if u.chars().count() >= 2
                && !candidate_triggers.iter().any(|x| x.eq_ignore_ascii_case(&u))
            {
                candidate_triggers.push(u);
            }
        }

        let (novel_triggers, already_emitted): (Vec<String>, HashSet<FactId>) = {
            let sess = self.sessions.entry(session_id.to_string()).or_default();
            let mut novel = Vec::new();
            for tr in candidate_triggers {
                let key = tr.to_ascii_lowercase();
                if sess.seen_triggers.insert(key) {
                    novel.push(tr);
                }
            }
            let mut emitted = sess.emitted_facts.clone();
            for (aid, _) in &sess.resident_anchors {
                emitted.insert(*aid);
            }
            (novel, emitted)
        };

        if novel_triggers.is_empty() {
            return PreconsciousDeltaResult {
                session_id: session_id.to_string(),
                triggered: false,
                novel_triggers,
                delta_premise: String::new(),
                delta_slots: Vec::new(),
                delta_tokens: 0,
                resident_prefix_tokens: resident_len,
                elapsed_us: t0.elapsed().as_micros(),
            };
        }

        let mut delta_q = novel_triggers.join(" ");
        if let Some(ctx) = task_context {
            if !ctx.trim().is_empty() {
                delta_q.push(' ');
                delta_q.push_str(ctx.trim());
            }
        }
        let anchors = crate::repack::extract_anchor_identifiers(stream_text);
        let (hits, _) = self.search_multihop(tokenizer, &delta_q, &anchors, None, top_k.max(16));

        let novel_phons: Vec<crate::reasoning::PhoneticToken> = novel_triggers
            .iter()
            .flat_map(|t| crate::reasoning::extract_phonetic_tokens(t))
            .collect();

        let mut unseen_decoded: Vec<(OverlayHit, Vec<TokenId>, String)> = Vec::new();
        for h in hits {
            if already_emitted.contains(&h.fact_id) {
                continue;
            }
            let toks = self.hit_tokens(&h);
            if toks.is_empty() {
                continue;
            }
            let dec = tokenizer.decode(&toks);
            unseen_decoded.push((h, toks, dec));
        }

        let mut active_bridges: Vec<String> = Vec::new();
        let mut keep = vec![false; unseen_decoded.len()];
        for (i, (_, _, dec)) in unseen_decoded.iter().enumerate() {
            let dec_low = dec.to_ascii_lowercase();
            let dec_ph = crate::reasoning::extract_phonetic_tokens(dec);
            let direct = novel_triggers
                .iter()
                .any(|nt| dec.contains(nt.as_str()) || dec_low.contains(&nt.to_ascii_lowercase()))
                || (!novel_phons.is_empty()
                    && crate::reasoning::count_cross_script_phonetic_hits(&novel_phons, &dec_ph)
                        > 0);
            if direct {
                keep[i] = true;
                for b in crate::reasoning::extract_rhs_bridge_entities(dec, &delta_q) {
                    if !active_bridges.iter().any(|x| x.eq_ignore_ascii_case(&b)) {
                        active_bridges.push(b);
                    }
                }
            }
        }
        for _hop in 0..2 {
            let mut next_b = Vec::new();
            for (i, (_, _, dec)) in unseen_decoded.iter().enumerate() {
                if keep[i] {
                    continue;
                }
                if active_bridges
                    .iter()
                    .any(|b| crate::reasoning::fact_lhs_mentions_entity(dec, b))
                {
                    keep[i] = true;
                    for nb in crate::reasoning::extract_rhs_bridge_entities(dec, &delta_q) {
                        if !active_bridges.iter().any(|x| x.eq_ignore_ascii_case(&nb))
                            && !next_b.iter().any(|x: &String| x.eq_ignore_ascii_case(&nb))
                        {
                            next_b.push(nb);
                        }
                    }
                }
            }
            if next_b.is_empty() {
                break;
            }
            active_bridges.extend(next_b);
        }

        let mut delta_slots = Vec::new();
        let mut used_tokens = 0usize;
        let mut dedup_pool: Vec<crate::text_norm::DedupSignature> = Vec::new();
        let mut newly_emitted_ids = Vec::new();

        for (i, (h, toks, dec)) in unseen_decoded.into_iter().enumerate() {
            if !keep[i] {
                continue;
            }
            let dc = if delta_slots.is_empty() { 0 } else { 1 };
            if used_tokens + dc + toks.len() > budget_tokens {
                continue;
            }
            let sig = crate::text_norm::DedupSignature::from_text(&dec);
            if sig.is_near_duplicate_of(&dedup_pool, crate::text_norm::DEFAULT_DEDUP_THRESHOLD) {
                continue;
            }
            dedup_pool.push(sig);
            used_tokens += dc + toks.len();
            newly_emitted_ids.push(h.fact_id);
            let clean = crate::reasoning::clean_premise_sentence(&dec);
            if !clean.is_empty() && !delta_slots.contains(&clean) {
                delta_slots.push(clean);
            }
        }

        if !newly_emitted_ids.is_empty() {
            let sess = self.sessions.entry(session_id.to_string()).or_default();
            for fid in newly_emitted_ids {
                sess.emitted_facts.insert(fid);
                *sess.seen_counts.entry(fid).or_insert(0) += 1;
            }
        }

        let delta_premise = crate::reasoning::join_premise_sentences(&delta_slots);
        PreconsciousDeltaResult {
            session_id: session_id.to_string(),
            triggered: !delta_slots.is_empty(),
            novel_triggers,
            delta_premise,
            delta_slots,
            delta_tokens: used_tokens,
            resident_prefix_tokens: resident_len,
            elapsed_us: t0.elapsed().as_micros(),
        }
    }

    /// Multi-Wave Stigmergic Blackboard Recall across the primary `OverlayEngine` and all
    /// attached `peer_mounts`.
    pub fn stigmergic_pack<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query: &str,
        anchors: &[String],
        budget_tokens: usize,
        top_k: usize,
        max_waves: usize,
    ) -> OverlayStigmergyResult {
        let t0 = Instant::now();
        if query.trim().is_empty() || budget_tokens == 0 || top_k == 0 {
            return OverlayStigmergyResult {
                passthrough: true,
                waves_fired: 0,
                activated_shards: Vec::new(),
                blackboard_symbols: Vec::new(),
                intrinsic_premise: String::new(),
                slots: Vec::new(),
                total_tokens: 0,
                elapsed_us: t0.elapsed().as_micros(),
            };
        }

        let total_waves = max_waves.clamp(1, 5);
        let search_all_shards = |q: &str, anc: &[String], k: usize| -> Vec<(String, OverlayHit, Vec<TokenId>)> {
            let q_units = crate::reasoning::extract_content_units(q);
            let q_phons = crate::reasoning::extract_phonetic_tokens(q);
            let score_adjust = |raw_sc: f64, mult: f64, live_docs: usize, dec: &str| -> f64 {
                let scale_norm = (3.0 / ((live_docs.max(1) as f64 + 1.0).log2().max(1.0))).clamp(1.0, 3.0);
                let dec_low = dec.to_ascii_lowercase();
                let u_hits = q_units
                    .iter()
                    .filter(|u| dec.contains(u.as_str()) || dec_low.contains(&u.to_ascii_lowercase()))
                    .count();
                let p_hits = if q_phons.is_empty() {
                    0
                } else {
                    crate::reasoning::count_cross_script_phonetic_hits(
                        &q_phons,
                        &crate::reasoning::extract_phonetic_tokens(dec),
                    )
                };
                raw_sc * scale_norm * mult + (u_hits as f64) * 2.5 + (p_hits as f64) * 2.5
            };

            let mut out = Vec::new();
            let p_mult = crate::federated::FederatedMount::domain_multiplier(
                q,
                crate::federated::PackDomain::General,
            );
            let p_live = self.stats().total_live;
            let (p_hits, _) = self.search(tokenizer, q, anc, None, k);
            for mut h in p_hits {
                let toks = self.hit_tokens(&h);
                let dec = tokenizer.decode(&toks);
                h.score = score_adjust(h.score, p_mult, p_live, &dec);
                out.push(("primary".to_string(), h, toks));
            }
            for (m_name, m_dom, m_eng) in &self.peer_mounts {
                let mult = crate::federated::FederatedMount::domain_multiplier(q, *m_dom);
                let m_live = m_eng.stats().total_live;
                let (m_hits, _) = m_eng.search(tokenizer, q, anc, None, k);
                for mut h in m_hits {
                    let toks = m_eng.hit_tokens(&h);
                    let dec = tokenizer.decode(&toks);
                    h.score = score_adjust(h.score, mult, m_live, &dec);
                    out.push((m_name.clone(), h, toks));
                }
            }
            out.sort_by(|a, b| {
                b.1.score
                    .partial_cmp(&a.1.score)
                    .unwrap_or(std::cmp::Ordering::Equal)
            });
            out
        };

        let wave1 = search_all_shards(query, anchors, top_k.max(16));
        if wave1.is_empty() {
            return OverlayStigmergyResult {
                passthrough: true,
                waves_fired: 0,
                activated_shards: Vec::new(),
                blackboard_symbols: Vec::new(),
                intrinsic_premise: String::new(),
                slots: Vec::new(),
                total_tokens: 0,
                elapsed_us: t0.elapsed().as_micros(),
            };
        }

        let top_w1 = wave1[0].1.score;
        let mut seen_keys: HashSet<(String, FactId)> = HashSet::new();
        let mut activated_shards: Vec<(String, usize, f64)> = Vec::new();
        let mut coalition: Vec<(String, OverlayHit, Vec<TokenId>, String)> = Vec::new();
        let mut frontier: Vec<(String, String)> = Vec::new();

        for (sh, h, toks) in &wave1 {
            if frontier.len() < 6 && h.score >= top_w1 * 0.45 {
                seen_keys.insert((sh.clone(), h.fact_id));
                let dec = tokenizer.decode(toks);
                if !activated_shards.iter().any(|(n, w, _)| n == sh && *w == 1) {
                    activated_shards.push((sh.clone(), 1, h.score));
                }
                coalition.push((sh.clone(), h.clone(), toks.clone(), dec.clone()));
                frontier.push((sh.clone(), dec));
            }
        }

        let mut blackboard: Vec<String> = Vec::new();
        let mut waves_fired = 1usize;

        for wave in 2..=total_waves {
            if frontier.is_empty() {
                break;
            }
            let mut wave_syms = Vec::new();
            for (_, text) in &frontier {
                for sym in crate::federated::extract_stigmergic_blackboard_symbols(text, query) {
                    if wave_syms.len() < 6
                        && !blackboard.iter().any(|b| b.eq_ignore_ascii_case(&sym))
                    {
                        blackboard.push(sym.clone());
                        wave_syms.push(sym);
                    }
                }
            }
            if wave_syms.is_empty() {
                break;
            }

            let relay_q = wave_syms.join(" ");
            let cands = search_all_shards(&relay_q, &wave_syms, top_k.max(16));
            let root_shard = frontier.first().map(|(s, _)| s.as_str()).unwrap_or("");
            let decay = 0.88_f64.powi((wave - 1) as i32);
            let mut next_frontier = Vec::new();

            for (sh, mut h, toks) in cands {
                if seen_keys.contains(&(sh.clone(), h.fact_id)) {
                    continue;
                }
                let dec = tokenizer.decode(&toks);
                let resonates = wave_syms
                    .iter()
                    .any(|sym| crate::federated::fact_resonates_with_blackboard_symbol(&dec, sym));
                if !resonates {
                    continue;
                }
                seen_keys.insert((sh.clone(), h.fact_id));
                let cross_bonus = if sh != root_shard { 1.18 } else { 1.00 };
                h.score = (top_w1 * decay * cross_bonus).max(h.score * 0.80);
                next_frontier.push((sh, h, toks, dec));
            }

            if next_frontier.is_empty() {
                break;
            }
            waves_fired = wave;
            next_frontier.sort_by(|a, b| {
                b.1.score
                    .partial_cmp(&a.1.score)
                    .unwrap_or(std::cmp::Ordering::Equal)
            });
            next_frontier.truncate(6);

            let mut nf_pairs = Vec::new();
            for (sh, h, toks, dec) in next_frontier {
                if !activated_shards
                    .iter()
                    .any(|(n, w, _)| n == &sh && *w == wave)
                {
                    activated_shards.push((sh.clone(), wave, h.score));
                }
                nf_pairs.push((sh.clone(), dec.clone()));
                coalition.push((sh, h, toks, dec));
            }
            frontier = nf_pairs;
        }

        let mut slots = Vec::new();
        let mut used_tokens = 0usize;
        let mut dedup_pool: Vec<crate::text_norm::DedupSignature> = Vec::new();

        for (_, _, toks, dec) in coalition {
            let dc = if slots.is_empty() { 0 } else { 1 };
            if used_tokens + dc + toks.len() > budget_tokens {
                continue;
            }
            let sig = crate::text_norm::DedupSignature::from_text(&dec);
            if sig.is_near_duplicate_of(&dedup_pool, crate::text_norm::DEFAULT_DEDUP_THRESHOLD) {
                continue;
            }
            dedup_pool.push(sig);
            used_tokens += dc + toks.len();
            let clean = crate::reasoning::clean_premise_sentence(&dec);
            if !clean.is_empty() && !slots.contains(&clean) {
                slots.push(clean);
            }
        }

        let passthrough = slots.is_empty();
        let intrinsic_premise = crate::reasoning::join_premise_sentences(&slots);
        OverlayStigmergyResult {
            passthrough,
            waves_fired,
            activated_shards,
            blackboard_symbols: blackboard,
            intrinsic_premise,
            slots,
            total_tokens: used_tokens,
            elapsed_us: t0.elapsed().as_micros(),
        }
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

        // Regression check (Issue #1): drop eng2 and reopen compacted .bpack with same WAL;
        // saved memory turns must survive compaction + restart without loss or duplication.
        drop(eng2);
        let mut eng3 = OverlayEngine::open_with_wal(
            &compact_path,
            Some(&tomb_path),
            Some(&wal_path),
            &tok,
        )
        .unwrap();
        assert_eq!(eng3.stats().delta_facts, 0);
        assert_eq!(eng3.stats().memory_turns, 1);
        let hp3 = eng3.hybrid_pack(&tok, "ceramic teapot", None, &[], None, 64, 0.5);
        assert_eq!(hp3.memory_pack.hits.len(), 1);
        assert_eq!(hp3.memory_pack.hits[0].turn_id, "t1");

        // Repeat compaction and reopening: turn must still be restored exactly once.
        eng3.compact_to_path(&tok, &compact_path).unwrap();
        drop(eng3);
        let eng4 = OverlayEngine::open_with_wal(
            &compact_path,
            Some(&tomb_path),
            Some(&wal_path),
            &tok,
        )
        .unwrap();
        assert_eq!(eng4.stats().memory_turns, 1);
        let hp4 = eng4.hybrid_pack(&tok, "ceramic teapot", None, &[], None, 64, 0.5);
        assert_eq!(hp4.memory_pack.hits.len(), 1);
        assert_eq!(hp4.memory_pack.hits[0].turn_id, "t1");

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

        // Also verify WAL durability across async compaction + restart (memory turns + concurrent delta).
        let wal_path = dir.join("async.bwal");
        let tomb_path = dir.join("async.btomb");
        let out_path2 = dir.join("compacted2.bpack");
        let mut weng = OverlayEngine::open_with_wal(
            &out_path,
            Some(&tomb_path),
            Some(&wal_path),
            tok.as_ref(),
        )
        .unwrap();
        weng.append_memory_turn(tok.as_ref(), "s1", "t1", 19810, "Bob: Keep the porcelain mug.")
            .unwrap();
        weng.upsert_fact(tok.as_ref(), "Delta fact delta.", "live", None, vec![], None)
            .unwrap();
        assert!(weng
            .start_async_compaction(std::sync::Arc::clone(&tok), out_path2.clone())
            .unwrap());
        weng.upsert_fact(tok.as_ref(), "Concurrent fact epsilon.", "live", None, vec![], None)
            .unwrap();
        weng.wait_compaction().unwrap();
        drop(weng);

        let reopened = OverlayEngine::open_with_wal(
            &out_path2,
            Some(&tomb_path),
            Some(&wal_path),
            tok.as_ref(),
        )
        .unwrap();
        assert_eq!(reopened.stats().memory_turns, 1);
        assert_eq!(reopened.stats().delta_facts, 1);
        let mp = reopened.memory_pack(tok.as_ref(), "porcelain mug", None, &MemoryConfig::default());
        assert_eq!(mp.hits.len(), 1);
        assert_eq!(mp.hits[0].turn_id, "t1");

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn multi_agent_shared_store_live_sync_and_compaction_prevent_lost_updates() {
        let tok = O200kTokenizer::new();
        let dir = std::env::temp_dir().join(format!(
            "babelea_shared_sync_{}",
            SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()
        ));
        std::fs::create_dir_all(&dir).unwrap();
        let bp = dir.join("shared.bpack");
        let tp = dir.join("shared.btomb");
        let wp = dir.join("shared.bwal");

        // Resident Agent A (e.g. Hermes `babelea serve`) and ephemeral Agent B (e.g. Claude Code `babelea hook`)
        let mut agent_a =
            OverlayEngine::open_or_create_with_wal(&bp, Some(&tp), Some(&wp), &tok).unwrap();
        let mut agent_b =
            OverlayEngine::open_or_create_with_wal(&bp, Some(&tp), Some(&wp), &tok).unwrap();

        agent_a
            .upsert_fact(&tok, "Auth token lifetime is 900 seconds.", "auth", None, vec![], None)
            .unwrap();
        agent_a
            .append_memory_turn(&tok, "hermes", "ha1", 20010, "User: Deploy target is Tokyo.")
            .unwrap();

        // Agent B writes externally without Agent A restarting
        agent_b
            .upsert_fact(&tok, "Redis pool max_connections is 64.", "redis", None, vec![], None)
            .unwrap();
        agent_b
            .append_memory_turn(&tok, "claude", "cc1", 20010, "User: Use cargo nextest locally.")
            .unwrap();

        // Agent A syncs and sees Agent B's knowledge + turn immediately, then compacts
        assert!(agent_a.sync_external_changes(&tok).unwrap());
        assert_eq!(agent_a.stats().delta_facts, 2);
        assert_eq!(agent_a.stats().memory_turns, 2);
        agent_a.compact_to_path(&tok, &bp).unwrap();
        assert_eq!(agent_a.stats().base_live, 2);
        assert_eq!(agent_a.stats().memory_turns, 2);

        // Agent B syncs after Agent A's external compaction and retains all facts & turns
        assert!(agent_b.sync_external_changes(&tok).unwrap());
        assert_eq!(agent_b.stats().base_live, 2);
        assert_eq!(agent_b.stats().delta_facts, 0);
        assert_eq!(agent_b.stats().memory_turns, 2);
        let (hits, _) = agent_b.search(&tok, "Auth token lifetime", &[], None, 4);
        assert!(!hits.is_empty());

        let _ = std::fs::remove_dir_all(&dir);
    }

    #[test]
    fn compaction_preserves_recorded_at_aliases_and_over_64_distinct_packs() {
        let tok = O200kTokenizer::new();
        let dir = std::env::temp_dir().join(format!(
            "babelea_lossless_compact_{}",
            SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos()
        ));
        std::fs::create_dir_all(&dir).unwrap();
        let bp = dir.join("many.bpack");

        let mut store = Store::new();
        let mut index = Index::new();
        for idx in 0..70usize {
            let pack_name = format!("src/mod_{idx:03}.rs");
            ingest_raw_facts(
                &mut store,
                &mut index,
                &tok,
                &[RawFact {
                    statement: format!("SymbolHandler{idx} processes batch queue {idx}."),
                    source_span: (0, 32),
                    aliases: if idx == 68 {
                        vec![("SymbolHandler68".to_string(), "キュー処理68".to_string())]
                    } else {
                        Vec::new()
                    },
                    title: Some(pack_name.clone()),
                }],
                &pack_name,
                19_000 + (idx as Day),
            );
        }
        write_bpack(&bp, &store, &index, &tok, &BuildOptions::default()).unwrap();

        let mut eng = OverlayEngine::open(&bp, None).unwrap();
        eng.compact_to_path(&tok, &bp).unwrap();

        // Verify all 70 distinct pack names, exact recorded_at dates, and alias survival
        let mut seen_packs = HashSet::new();
        let mut found_68 = false;
        for d in 0..eng.base().num_facts() {
            let pname = eng.base().fact_pack_name(d).unwrap().to_string();
            if pname == "src/mod_068.rs" {
                assert_eq!(eng.base().fact_recorded_day(d), Some(19_068));
                assert!(!eng.base().fact_alias_token_seqs(d).is_empty());
                found_68 = true;
            }
            seen_packs.insert(pname);
        }
        assert_eq!(seen_packs.len(), 70);
        assert!(found_68);

        let (alias_hits, _) = eng.search(&tok, "キュー処理68", &[], None, 4);
        assert!(!alias_hits.is_empty());

        let _ = std::fs::remove_dir_all(&dir);
    }
}

