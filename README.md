<p align="center">
  <img src="assets/babelea-icon.svg" alt="Babelea" width="128" height="128" />
</p>

<h1 align="center">Babelea</h1>

<p align="center">
  <strong>A deterministic token-space knowledge layer one level above RAG.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/Rust-2021-orange.svg?logo=rust&logoColor=white" alt="Rust 2021" />
  <img src="https://img.shields.io/badge/Dependencies-tiktoken--rs%20only-22c55e.svg" alt="Single Dependency: tiktoken-rs" />
  <img src="https://img.shields.io/badge/Neural%20Weights-0-0ea5e9.svg" alt="Zero Neural Weights" />
  <img src="https://img.shields.io/badge/MCP-JSON--RPC%202.0-8b5cf6.svg" alt="MCP JSON-RPC 2.0" />
  <img src="https://img.shields.io/badge/Tokenizer-o200k__base%20%2B%20Pluggable%20BPE-f59e0b.svg" alt="Tokenizer: o200k_base + Pluggable BPE" />
  <img src="https://img.shields.io/badge/Tests-171%20Passing-16a34a.svg" alt="Tests: 171 Passing" />
</p>

---

**Babelea** moves the work that conventional RAG leaves to query time — fact atomization, entity typing, calendar date resolution, contradiction supersession, and exact-budget packing — to **write time**, performed by deterministic Rust code with zero neural weights and zero LLM calls.

At query time, Babelea selects and packs atomic facts (and conversational memory turns) into a **fixed, exact token budget** and hands them to a reader model in a **canonical, KV-cache-friendly serialized form**. The reader model is completely replaceable: small models with no RL training and no retrieval decisions can answer directly from the pack.

> The name is a play on Borges' *"The Library of Babel"*: a library that contains everything is useless without a catalog and admission rules.

## Key Capabilities

- **Write-Time Resolution (`ingest`, `normalize`, `resolve`, `entities`, `derive`)**
  - Sentence atomization, full-width folding, canonical dates (EN/JA absolute & relative), rule-based entity typing, relational derivation, and bi-temporal auto-supersession.
- **Zero-Copy `.bpack` Binary Format + 2-Layer LSM Overlay (`bpack`, `overlay`)**
  - `mmap`-backed (`madvise(MADV_RANDOM)`) immutable `.bpack` base with Block-Max WAND pruning, facet-mask isolation, verbatim span lookup, `.btomb` tombstones, crash-safe `.bwal` write-ahead log, cross-layer auto-supersession, and automatic compaction.
- **Intrinsic Pre-Existing Cognitive State (`L1` Epistemic Premise + `L2` Monotonic Resident KV + `L3` Sub-Conscious Delta Repack)**
  - Unlabeled world-state premise rendering (`render_intrinsic_premise` & `attach_memory_or_passthrough`: zero `[CURRENT]`/`<|endoftext|>` meta-tags, content-grounded `passthrough: true` / `0`-token silence with zero particle noise or refusal sentinels whenever Babelea has no match so the LLM behaves 100% normally, and natural `KnownUnknownBoundary` separation on entity-matched `U4` missing-attribute traps), append-only monotonic `SessionPacker` / `OverlayEngine::session_turn` preserving 100% LLM KV-cache prefixes across topic switches, and tool-free mid-thought / keystroke stream delta recall (`preconscious_delta_repack`).
- **Zero-Dictionary Cross-Script Phonetic & Multi-Hop Symbolic Reasoning (`reasoning`)**
  - Pure phonological Katakana ↔ ASCII Metaphone Consonant-Skeleton bridge (`キャッシュ ↔ cache`, `データベース ↔ database`, `レートリミット ↔ rate limit`, zero domain dictionary), 2–3 hop directional `RHS(S_1) -> LHS(S_2) [-> LHS(S_3)]` entity-chain expansion & synthesis, chained possessive target-attribute `U4` abstention gate, deterministic chronological/date-span/sum/count micro-operators, coordinated `AとB` / `A and B` multi-clause pairing, and dimension-generic unsupervised All-but-the-Top (`k = 2`) Whitened `SpanMaxSim`.
- **Unified Semantic + Episodic Memory (`memory`, `overlay::hybrid_pack`)**
  - Pure-IR `MemoryIndex` (4-pass morphological stemmer + CJK bigrams + cross-script phonetic postings, BM25, Per-Facet RRF, role-aware RM3 PRF, 1-hop/2-hop rare-stem bridges, relative date windows, optional caller-injected domain aliases) integrated directly into `OverlayEngine` and MCP.
- **Federated Multi-`.bpack` Mount & Multi-Wave Stigmergic Blackboard (`federated`)**
  - Mount multiple independent `.bpack` shards (`Code`, `Knowledge`, `Memory`, `General`) without rebuilding, with persistent Barrier worker pool, deterministic query-surface routing, and **Multi-Wave Stigmergic Blackboard Relay** (`pack_stigmergic` / `babelea_stigmergy`) waking dormant downstream shards via recalled callees, identifiers, and RHS entities (`Memory -> Code -> Knowledge`).
- **Built-In Multi-Language AST Atomizer (`code`)**
  - Zero-dependency source atomization for **Rust, Python, TypeScript/JavaScript, and Go**, paired with file-level incremental refresh (`OverlayEngine::refresh_file_facts`).
- **Token-Space Storage & KV-Cache Serialization (`tokenizer`, `serialize`)**
  - Exact `o200k_base` accounting via `tiktoken-rs` plus `PluggableBpeTokenizer` (`.tiktoken` loader & `cl100k_base`), two-tier canonical serialization (`serialize_two_tier`), and append-only `SessionPacker` to keep stable anchor prefixes byte-identical across turns.
- **Persistent Zero-Dependency MCP / JSON-RPC 2.0 Server (`serve`)**
  - Sub-millisecond stdio daemon (`babelea serve`) exposing **16 tools**: `babelea_query`, `babelea_reason`, `babelea_session_turn`, `babelea_preconscious`, `babelea_stigmergy`, `babelea_repack`, `babelea_upsert`, `babelea_tombstone`, `babelea_compact`, `babelea_memory_append`, `babelea_memory_pack`, `babelea_hybrid_pack`, `babelea_neveremem_ingest`, `babelea_neveremem_inject`, `babelea_neveremem_decay`, and `babelea_stats`.

## Conversational Memory Retrieval (Pure-IR, Exact 500-Token Budget)

Evaluated with `o200k_base`, `budget_tokens = 500`, `max_excerpt_tokens = 8`, **zero neural weights**, and **zero hardcoded concept thesaurus** (`MemoryIndex` v13 Pure-IR):

| Benchmark | TURN | MEAN | SESSION | Notes |
|---|---:|---:|---:|---|
| **LoCoMo** (`1,978` turn-evidence Q) | **88.1%** | **91.6%** | **96.4%** | `C1 MH 56.7%`, `C2 Temp 90.6%`, `C3 OD 56.2%`, `C4 SH 97.4%`, `C5 ADV 95.1%` |
| **LongMemEval-S** (`479` turn-evidence Q) | **96.9%** | **97.9%** | **98.2%** | `SSU 100%`, `SSA 100%`, `SSP 93.3%`, `Multi 94.4%`, `Temp 96.2%`, `KU 98.6%` |

See [SPEC.md](SPEC.md) for the full design specification, evaluation methodology, and cycle-by-cycle measurement logs.

## Quickstart

### Build & Test

```bash
cargo build --release
cargo test --release
```

### CLI Usage

```bash
# Ingest a text file and pack top facts within 500 exact tokens
babelea run notes.txt "When is the Tokyo meeting?" --budget 500 --show-pack

# Compile facts into a zero-copy mmap .bpack binary
babelea export corpus.bfacts knowledge.bpack --pack wiki

# Query a .bpack with Block-Max WAND + cross-script phonetics + 2-3 hop reasoning
babelea query-pack knowledge.bpack "バッチ処理ワーカーのGPU構成は何ですか？" --budget 256 --reason --show-pack

# Auto-tune deterministic packing & attribute-aware U4 gate parameters against a QA JSONL benchmark
babelea tune knowledge.bpack --queries bench_qa.jsonl --budget 256 -o tuning.json

# Stream batch JSONL queries with multi-hop symbolic reasoning, U4 gating, conflict-safe dedup & slots
babelea pipe knowledge.bpack --budget 256 --gate --dedup --reason --emit-slots < queries.jsonl

# Benchmark single-shard or multi-shard FederatedMount throughput & latency percentiles
babelea bench knowledge.bpack --iters 500 --budget 256 --top-k 32

# Distill raw notes into a 3-layer Neveremem Markdown memory repo with auto-supersession & decay
babelea mem-ingest ./mem_repo "昨日、本番環境は東京リージョンへ移行した。" --today 2026-12-14
babelea mem-decay ./mem_repo --today 2027-01-20

# Start the persistent MCP / JSON-RPC 2.0 stdio server with WAL, peer shards & Stigmergy
babelea serve knowledge.bpack \
  --tombstone knowledge.btomb \
  --wal knowledge.bwal \
  --auto-compact 4096 \
  --mem-repo ./mem_repo \
  --mount code:repo=code.bpack \
  --mount memory:incidents=incidents.bpack
```

### Rust Library Example

```rust
use babelea::memory::{MemoryConfig, MemoryIndex};
use babelea::tokenizer::O200kTokenizer;

let tok = O200kTokenizer::new();
let mut mem = MemoryIndex::new();
mem.add_turn(&tok, "s1", "t1", 19800, "Alice: I started learning pottery last week.");
mem.add_turn(&tok, "s2", "t2", 19807, "Bob: How is the ceramic mug coming along?");

// Optional caller-injected domain alias (empty by default for 100% pure IR)
mem.add_alias("hobby", &["pottery", "ceramics"]);

let pack = mem.retrieve_and_pack(&tok, "What hobby did Alice pick up?", &MemoryConfig::default());
assert!(pack.total_tokens <= 500);
```

## Architecture & Module Map

| Module | Responsibility |
|---|---|
| `src/ingest.rs`, `atomize.rs`, `normalize.rs`, `resolve.rs`, `entities.rs`, `derive.rs` | Write-time fact distillation, EN/JA date resolution, entity typing, supersession, relational derivation |
| `src/bpack.rs`, `overlay.rs`, `federated.rs` | Zero-copy `mmap` `.bpack`, Block-Max WAND, `.btomb`/`.bwal`, session KV state, pre-conscious delta repack, multi-pack Stigmergic relay |
| `src/memory.rs`, `text_norm.rs` | Pure-IR conversational `MemoryIndex`, shared 4-pass stemmer + CJK bigrams, BM25/RRF/PRF, submodular gain |
| `src/reasoning.rs` | Zero-dict Katakana ↔ ASCII Metaphone bridge, 2–3 hop chains, possessive `U4` gate, `IntrinsicPremise` (`KnownUnknownBoundary`), symbolic ops, Whitened `SpanMaxSim` |
| `src/retrieve.rs`, `pack.rs`, `repack.rs`, `serialize.rs` | Surprisal retrieval, bridge expansion, checkpoint repacking, monotonic append-only `SessionPacker` & KV-cache serialization |
| `src/code.rs` | Built-in Rust, Python, TypeScript/JS, and Go AST atomizers |
| `src/tokenizer.rs` | `Tokenizer` trait, `O200kTokenizer`, `PluggableBpeTokenizer` (`.tiktoken` / `cl100k_base`) |
| `src/neveremem.rs` | 3-layer structural Markdown memory (`core/surface/settled`), zero-LLM write-time `ingest`, supersession & `decay` |
| `src/tune.rs` | Gradient-free coordinate-descent `BpackTuningProfile` / `MemoryConfig` auto-tuner and `bench` profiler |
| `src/serve.rs`, `main.rs` | Zero-dependency MCP / JSON-RPC 2.0 stdio daemon (16 tools) and CLI (`pipe`, `sync`, `tune`, `bench`, `mem-*`) |

## Design Sources

Babelea consolidates mechanisms from three earlier projects:

- **fatrag** — verbatim packs, deterministic search, Git-manageable hierarchical index (storage layer).
- **neveremem** — write-time atomization of conversations and documents into dated atomic facts (write layer).
- **ChronoResonance** — surprisal-weighted selection and submodular saturation packing under a fixed token budget (packing layer).

## License

[MIT](LICENSE)
