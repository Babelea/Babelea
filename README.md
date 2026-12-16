<p align="center">
  <img src="assets/babelea-icon.svg" alt="Babelea" width="128" height="128" />
</p>

<h1 align="center">Babelea</h1>

<p align="center">
  <strong>Local memory for LLM agents, packed into an exact token budget.</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <a href="https://crates.io/crates/babelea"><img src="https://img.shields.io/crates/v/babelea.svg" alt="crates.io" /></a>
  <a href="https://docs.rs/babelea"><img src="https://docs.rs/babelea/badge.svg" alt="docs.rs" /></a>
  <a href="https://github.com/Babelea/Babelea/actions/workflows/ci.yml"><img src="https://github.com/Babelea/Babelea/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
</p>

<p align="center"><strong>English</strong> | <a href="README.ja.md">日本語</a></p>

---

Babelea stores notes, conversations, and code facts in a local file, then returns only the pieces relevant to a question — fitted to an exact token budget you choose, such as 256 or 500 tokens. It uses no embeddings, no LLM calls, and no GPU. Everything runs in one Rust binary or library, and your data stays on your machine.

## What it does

- **Remembers.** Ingests text, chat turns, and source code, and organizes them at write time: splitting into single facts, resolving dates, and replacing outdated facts when newer ones contradict them.
- **Recalls within a budget.** At query time it selects the most relevant facts and packs them into exactly the token budget you set, ready to paste into a prompt.
- **Stays silent when it knows nothing.** If nothing matches, it injects zero tokens instead of irrelevant context.
- **Works where agents already are.** CLI, MCP server (16 tools), Rust library, and ready-made integrations for Hermes Agent and Claude Code.

## Where it fits

- Long-term memory for an agent across sessions, without sending history to a cloud service
- Project knowledge for a coding agent: sync a Rust/Python/TypeScript/Go tree and query it by meaning, dates, and relationships
- Small or local models with tight context windows, where every injected token counts
- Private or offline setups where an embedding API is not an option

It is not a general web search engine, not a hosted multi-user database, and not a replacement for a vector database over a huge fuzzy corpus. It is a local, deterministic memory file for one agent or one project.

## Install

```bash
cargo install babelea   # CLI / MCP server
cargo add babelea       # Rust library
```

Requires Rust 1.85+. Prebuilt binaries are not published yet, so installation builds from source. For the latest unreleased `main`, use `cargo install --git https://github.com/Babelea/Babelea`.

## Use it

### Try it from the CLI

```bash
echo "Prod moved to Tokyo region in December." > notes.txt
echo "The staging environment runs in Osaka." >> notes.txt

# Compile notes into a memory file
babelea export notes.txt knowledge.bpack --pack notes

# Ask; only the relevant fact comes back, within 256 tokens
babelea query-pack knowledge.bpack "What region is prod in?" --budget 256 --show-pack
# -> Prod moved to Tokyo region in December.
```

### As an MCP server

Point any MCP client at the same file:

```json
{
  "mcpServers": {
    "babelea": {
      "command": "babelea",
      "args": ["serve", "~/.babelea/memory.bpack",
               "--wal", "~/.babelea/memory.bwal",
               "--auto-compact", "2048"]
    }
  }
}
```

Ready-made setups for Hermes Agent and Claude Code (hooks included) are in [`integrations/`](integrations/README.md).

### As project knowledge

```bash
babelea sync ./src project_code.bpack
babelea query-pack project_code.bpack "Which worker handles batch jobs?" --budget 256 --show-pack
```

### As a Rust library

```rust
use babelea::memory::{MemoryConfig, MemoryIndex};
use babelea::tokenizer::O200kTokenizer;

let tok = O200kTokenizer::new();
let mut mem = MemoryIndex::new();
mem.add_turn(&tok, "s1", "t1", 19800, "Alice: I started learning pottery last week.");
mem.add_turn(&tok, "s2", "t2", 19807, "Bob: How is the ceramic mug coming along?");

let pack = mem.retrieve_and_pack(&tok, "What hobby did Alice pick up?", &MemoryConfig::default());
assert!(pack.total_tokens <= 500);
```

## How it works

Most RAG systems do their organizing at query time, with embeddings. Babelea does it at write time, with deterministic rules: text is split into single-proposition facts, dates are normalized, entities are typed, and contradictions supersede older facts. Facts are stored in a memory-mapped `.bpack` file with a write-ahead log, so reads are fast and crashes do not lose committed writes.

At query time there is no model in the loop. Retrieval combines keyword, stem, bigram, and cross-script phonetic matching (for example `キャッシュ` ↔ `cache`), follows entity relationships for multi-hop questions, and packs the result under your exact token budget. The same input always produces the same pack.

## Benchmarks

Conversational memory retrieval at an exact 500-token budget (`o200k_base`, no neural weights), as reported by the project. The reproduction harness is not published in this repository yet, so treat these as project-reported numbers.

| Benchmark | TURN | MEAN | SESSION |
|---|---:|---:|---:|
| LoCoMo (1,978 questions) | 88.1% | 91.6% | 96.4% |
| LongMemEval-S (479 questions) | 96.9% | 97.9% | 98.2% |

## Status

Babelea is at 0.2.0 and moving fast. The public API and the `.bpack` format may still change between minor versions; older `.bpack` files remain readable. If you depend on it, pin the version.

## Docs

- [Specification](docs/SPEC.md) — formats, pipeline, and contracts in detail
- [Integrations](integrations/README.md) — Hermes Agent, Claude Code, and MCP setup
- [API reference](https://docs.rs/babelea)
- [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## License

[MIT](LICENSE)
