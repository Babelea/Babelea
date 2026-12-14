//! Federated multi-`.bpack` mount with deterministic query-surface routing,
//! persistent reusable Barrier worker thread pool (PR #3 port), conflict-safe
//! near-duplicate filtering, and unified exact-budget packing (E2).

use crate::fact::{FactId, TokenBlock, TokenId};
use crate::overlay::{OverlayEngine, OverlayHit};
use crate::text_norm::{DedupSignature, DEFAULT_DEDUP_THRESHOLD};
use crate::tokenizer::Tokenizer;
use std::collections::HashSet;
use std::io;
use std::path::Path;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Barrier, Mutex};
use std::thread::JoinHandle;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PackDomain {
    Code,
    Knowledge,
    Memory,
    General,
}

pub struct MountedPack {
    pub name: String,
    pub domain: PackDomain,
    pub engine: OverlayEngine,
}

#[derive(Clone, Debug)]
pub struct FederatedHit {
    pub mount_name: String,
    pub domain: PackDomain,
    pub hit: OverlayHit,
    pub routed_score: f64,
    pub tokens: Vec<TokenId>,
}

#[derive(Clone, Debug)]
pub struct FederatedPack {
    pub hits: Vec<FederatedHit>,
    pub tokens: Vec<TokenId>,
    pub text: String,
    pub total_tokens: usize,
}

#[derive(Clone, Copy)]
struct ErasedTokenizer(*const (dyn Tokenizer + Sync));

unsafe impl Send for ErasedTokenizer {}
unsafe impl Sync for ErasedTokenizer {}

impl Tokenizer for ErasedTokenizer {
    fn id(&self) -> &str {
        unsafe { (&*self.0).id() }
    }

    fn encode_fact(&self, text: &str) -> TokenBlock {
        unsafe { (&*self.0).encode_fact(text) }
    }

    fn encode_text(&self, text: &str) -> Vec<TokenId> {
        unsafe { (&*self.0).encode_text(text) }
    }

    fn decode(&self, tokens: &[TokenId]) -> String {
        unsafe { (&*self.0).decode(tokens) }
    }

    fn delimiter(&self) -> TokenId {
        unsafe { (&*self.0).delimiter() }
    }
}

#[derive(Clone, Copy)]
struct ScopedShardJob {
    mounts_ptr: *const MountedPack,
    mounts_len: usize,
    tok: ErasedTokenizer,
    query_ptr: *const u8,
    query_len: usize,
    anchors_ptr: *const String,
    anchors_len: usize,
    per_mount_k: usize,
    out_slots_ptr: *mut Vec<FederatedHit>,
}

impl Default for ScopedShardJob {
    fn default() -> Self {
        Self {
            mounts_ptr: std::ptr::null(),
            mounts_len: 0,
            tok: ErasedTokenizer(std::ptr::null::<crate::tokenizer::NaiveTokenizer>()),
            query_ptr: std::ptr::null(),
            query_len: 0,
            anchors_ptr: std::ptr::null(),
            anchors_len: 0,
            per_mount_k: 0,
            out_slots_ptr: std::ptr::null_mut(),
        }
    }
}

unsafe impl Send for ScopedShardJob {}
unsafe impl Sync for ScopedShardJob {}

struct SharedPoolControl {
    start_barrier: Barrier,
    end_barrier: Barrier,
    shutdown: AtomicBool,
    panicked: AtomicBool,
    job: Mutex<ScopedShardJob>,
}

struct ShardWorkerPool {
    num_workers: usize,
    ctrl: Arc<SharedPoolControl>,
    worker_slots: Vec<Vec<FederatedHit>>,
    merge_scratch: Vec<FederatedHit>,
    handles: Vec<JoinHandle<()>>,
}

impl ShardWorkerPool {
    fn new(num_workers: usize) -> Self {
        let ctrl = Arc::new(SharedPoolControl {
            start_barrier: Barrier::new(num_workers + 1),
            end_barrier: Barrier::new(num_workers + 1),
            shutdown: AtomicBool::new(false),
            panicked: AtomicBool::new(false),
            job: Mutex::new(ScopedShardJob::default()),
        });
        let mut handles = Vec::with_capacity(num_workers);
        for worker_id in 0..num_workers {
            let c = Arc::clone(&ctrl);
            handles.push(std::thread::spawn(move || {
                let mut local_scratch: Vec<FederatedHit> = Vec::with_capacity(32);
                loop {
                    c.start_barrier.wait();
                    if c.shutdown.load(Ordering::Acquire) {
                        break;
                    }
                    let job = *c.job.lock().unwrap();
                    let res = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                        local_scratch.clear();
                        let mounts =
                            unsafe { std::slice::from_raw_parts(job.mounts_ptr, job.mounts_len) };
                        let query = unsafe {
                            std::str::from_utf8_unchecked(std::slice::from_raw_parts(
                                job.query_ptr,
                                job.query_len,
                            ))
                        };
                        let anchors =
                            unsafe { std::slice::from_raw_parts(job.anchors_ptr, job.anchors_len) };

                        let mut idx = worker_id;
                        while idx < mounts.len() {
                            let m = &mounts[idx];
                            let mult = FederatedMount::domain_multiplier(query, m.domain);
                            let (hits, _) = m.engine.search(
                                &job.tok,
                                query,
                                anchors,
                                None,
                                job.per_mount_k,
                            );
                            for h in hits {
                                let toks = m.engine.hit_tokens(&h);
                                let routed_score = h.score * mult;
                                local_scratch.push(FederatedHit {
                                    mount_name: m.name.clone(),
                                    domain: m.domain,
                                    hit: h,
                                    routed_score,
                                    tokens: toks,
                                });
                            }
                            idx += num_workers;
                        }

                        let out_slot = unsafe { &mut *job.out_slots_ptr.add(worker_id) };
                        out_slot.clear();
                        out_slot.extend(local_scratch.drain(..));
                    }));
                    if res.is_err() {
                        c.panicked.store(true, Ordering::Release);
                    }
                    c.end_barrier.wait();
                }
            }));
        }

        Self {
            num_workers,
            ctrl,
            worker_slots: (0..num_workers).map(|_| Vec::with_capacity(32)).collect(),
            merge_scratch: Vec::with_capacity(num_workers * 32),
            handles,
        }
    }

    fn execute<T: Tokenizer + Sync>(
        &mut self,
        mounts: &[MountedPack],
        tokenizer: &T,
        query: &str,
        anchors: &[String],
        per_mount_k: usize,
    ) -> Vec<FederatedHit> {
        let dyn_tok: &(dyn Tokenizer + Sync) = tokenizer;
        // SAFETY: `raw_tok` is only dereferenced between `start_barrier` and `end_barrier`,
        // during which `tokenizer` remains borrowed by this stack frame, and is cleared
        // to null immediately after `end_barrier.wait()`.
        let raw_tok: *const (dyn Tokenizer + Sync + 'static) = unsafe {
            std::mem::transmute::<*const (dyn Tokenizer + Sync + '_), *const (dyn Tokenizer + Sync + 'static)>(
                dyn_tok as *const (dyn Tokenizer + Sync + '_),
            )
        };
        self.ctrl.panicked.store(false, Ordering::Release);
        {
            let mut job = self.ctrl.job.lock().unwrap();
            *job = ScopedShardJob {
                mounts_ptr: mounts.as_ptr(),
                mounts_len: mounts.len(),
                tok: ErasedTokenizer(raw_tok),
                query_ptr: query.as_ptr(),
                query_len: query.len(),
                anchors_ptr: anchors.as_ptr(),
                anchors_len: anchors.len(),
                per_mount_k,
                out_slots_ptr: self.worker_slots.as_mut_ptr(),
            };
        }

        self.ctrl.start_barrier.wait();
        self.ctrl.end_barrier.wait();

        *self.ctrl.job.lock().unwrap() = ScopedShardJob::default();
        assert!(
            !self.ctrl.panicked.load(Ordering::Acquire),
            "federated shard worker panicked during search"
        );

        self.merge_scratch.clear();
        for slot in &mut self.worker_slots {
            self.merge_scratch.append(slot);
        }
        self.merge_scratch.clone()
    }
}

impl Drop for ShardWorkerPool {
    fn drop(&mut self) {
        self.ctrl.shutdown.store(true, Ordering::Release);
        self.ctrl.start_barrier.wait();
        for h in self.handles.drain(..) {
            let _ = h.join();
        }
    }
}

pub struct FederatedMount {
    mounts: Vec<MountedPack>,
    pool: Mutex<Option<ShardWorkerPool>>,
    pool_dispatches: AtomicUsize,
}

impl Default for FederatedMount {
    fn default() -> Self {
        Self::new()
    }
}

impl FederatedMount {
    pub fn new() -> Self {
        Self {
            mounts: Vec::new(),
            pool: Mutex::new(None),
            pool_dispatches: AtomicUsize::new(0),
        }
    }

    fn invalidate_pool(&mut self) {
        if let Ok(mut guard) = self.pool.lock() {
            *guard = None;
        }
    }

    pub fn mount(&mut self, name: impl Into<String>, domain: PackDomain, engine: OverlayEngine) {
        self.invalidate_pool();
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

    pub fn pool_dispatch_count(&self) -> usize {
        self.pool_dispatches.load(Ordering::Relaxed)
    }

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
            || query.contains("昨日")
            || query.contains("先週")
            || query.contains("日前")
            || low
                .split_whitespace()
                .any(|w| matches!(w, "i" | "my" | "me" | "we" | "our"));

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

    fn desired_workers(&self) -> usize {
        let hw = std::thread::available_parallelism()
            .map(|n| n.get())
            .unwrap_or(1);
        self.mounts.len().min(hw).min(32)
    }

    fn search_scoped_fallback<T: Tokenizer + Sync>(
        &self,
        tokenizer: &T,
        query: &str,
        anchors: &[String],
        per_mount_k: usize,
    ) -> Vec<FederatedHit> {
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
    }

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
        let workers = self.desired_workers();

        let mut all_hits: Vec<FederatedHit> = if self.mounts.len() <= 1 || workers <= 1 {
            let mut out = Vec::new();
            for m in &self.mounts {
                let mult = Self::domain_multiplier(query, m.domain);
                let (hits, _) = m.engine.search(tokenizer, query, anchors, None, per_mount_k);
                for h in hits {
                    let toks = m.engine.hit_tokens(&h);
                    let routed_score = h.score * mult;
                    out.push(FederatedHit {
                        mount_name: m.name.clone(),
                        domain: m.domain,
                        hit: h,
                        routed_score,
                        tokens: toks,
                    });
                }
            }
            out
        } else if let Ok(mut guard) = self.pool.try_lock() {
            let needs_init = guard
                .as_ref()
                .map_or(true, |p| p.num_workers != workers);
            if needs_init {
                *guard = Some(ShardWorkerPool::new(workers));
            }
            self.pool_dispatches.fetch_add(1, Ordering::Relaxed);
            guard
                .as_mut()
                .unwrap()
                .execute(&self.mounts, tokenizer, query, anchors, per_mount_k)
        } else {
            self.search_scoped_fallback(tokenizer, query, anchors, per_mount_k)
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

    pub fn pack_dedup<T: Tokenizer + Sync>(
        &self,
        tokenizer: &T,
        query: &str,
        anchors: &[String],
        budget_tokens: usize,
        top_k: usize,
        dedup_threshold: f64,
    ) -> FederatedPack {
        let hits = self.search(tokenizer, query, anchors, top_k);
        let delim = tokenizer.delimiter();
        let mut selected = Vec::new();
        let mut out_tokens = Vec::new();
        let mut seen_tokens: HashSet<Vec<TokenId>> = HashSet::new();
        let mut seen_ids: HashSet<(String, FactId)> = HashSet::new();
        let mut dedup_pool: Vec<DedupSignature> = Vec::new();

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
            let decoded = tokenizer.decode(&fh.tokens);
            let sig = DedupSignature::from_text(&decoded);
            if sig.is_near_duplicate_of(&dedup_pool, dedup_threshold) {
                continue;
            }
            dedup_pool.push(sig);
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

    pub fn pack_dedup_default<T: Tokenizer + Sync>(
        &self,
        tokenizer: &T,
        query: &str,
        anchors: &[String],
        budget_tokens: usize,
        top_k: usize,
    ) -> FederatedPack {
        self.pack_dedup(
            tokenizer,
            query,
            anchors,
            budget_tokens,
            top_k,
            DEFAULT_DEDUP_THRESHOLD,
        )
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

        let code_pack =
            fed.pack(&tok, "How does parse_header() work in src/bpack.rs?", &[], 64, 8);
        assert!(!code_pack.hits.is_empty());
        assert_eq!(code_pack.hits[0].mount_name, "code");
        assert!(code_pack.total_tokens <= 64);

        let wiki_pack = fed.pack(&tok, "What is the capital city of Japan?", &[], 64, 8);
        assert!(!wiki_pack.hits.is_empty());
        assert_eq!(wiki_pack.hits[0].mount_name, "wiki");
        assert!(wiki_pack.total_tokens <= 64);
    }

    #[test]
    fn persistent_worker_pool_reuses_threads_and_preserves_conflicts_in_pack_dedup() {
        let tok = O200kTokenizer::new();
        let mut fed = FederatedMount::new();
        fed.mount(
            "s1",
            PackDomain::Knowledge,
            make_engine(&tok, "s1", &["Pro subscription tier costs 8 dollars per month."]),
        );
        fed.mount(
            "s2",
            PackDomain::Knowledge,
            make_engine(&tok, "s2", &["Pro subscription tier costs 8 dollars a month."]),
        );
        fed.mount(
            "s3",
            PackDomain::Knowledge,
            make_engine(&tok, "s3", &["Basic subscription tier costs 4 dollars per month."]),
        );

        for _ in 0..16 {
            let p = fed.pack_dedup_default(&tok, "subscription tier costs dollars month", &[], 128, 8);
            assert_eq!(p.hits.len(), 2);
        }
        if std::thread::available_parallelism()
            .map(|n| n.get())
            .unwrap_or(1)
            >= 2
        {
            assert_eq!(fed.pool_dispatch_count(), 16);
        }

        std::thread::scope(|s| {
            for _ in 0..4 {
                s.spawn(|| {
                    let hits = fed.search(&tok, "subscription tier costs dollars", &[], 8);
                    assert_eq!(hits.len(), 3);
                });
            }
        });
    }
}
