# Babelea

A knowledge layer that sits one level above RAG.

Babelea moves the work that conventional RAG leaves to query time — fact
atomization, entity typing, date resolution, contradiction handling, and
budget packing — to write time, performed by deterministic code. At query
time it selects and packs atomic facts into a fixed token budget and hands
them to a reader model in a canonical serialized form. The reader model is
replaceable: the structure is designed to work with small models that have
no RL training and make no retrieval decisions.

Babelea is a component of the LLM, not a tool for human readers. Its
storage and pack formats are token-space and are optimized solely for the
model: facts are stored as token-ID blocks, and budgets are accounted in
exact tokens.

The name is a play on Borges' "The Library of Babel": a library that
contains everything is useless without a catalog and admission rules.

## Status

Design phase. The specification in [SPEC.md](SPEC.md) is a draft (v0.1).
A structural skeleton exists in Rust (`src/`): core types, the pipeline
stages (ingest, index, retrieve, pack, serialize), the reader contract,
and invariant tests (exact token budget, determinism, supersession
exclusion, snapshot pinning). Atomization, date resolution, and entity
typing are declared interfaces with naive stand-ins, not implementations.

## Design sources

The structure consolidates mechanisms from three earlier projects:

- **fatrag** — verbatim packs, deterministic search, Git-manageable
  hierarchical index (storage layer).
- **neveremem** — write-time atomization of conversations and documents
  into dated atomic facts (write layer).
- **ChronoResonance** — surprisal-weighted selection and submodular
  saturation packing under a fixed token budget (packing layer).

## License

MIT
