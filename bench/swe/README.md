# SWE localization bench (cycle 21, SPEC §12.21; mentions facts cycle 25, §12.25)

AST relation facts (`src/code.rs`) vs raw BM25 at equal o200k
evidence budgets, pack-level only, no reader calls. No SWE-bench
material (gold patches, test patches, or issue text) is read
anywhere in this bench.

## Corpora

- Main: this repository, `src/*.rs` + `tests/*.rs` excluding
  `src/code.rs` (written this cycle; its doc comments describe
  the bench) and `examples/` (harnesses). 19 files, 11,685 lines,
  377 symbols, 3,517 facts (3,140 + 377 mentions, §12.25).
- Validation (`fatrag/`): fatrag, a second repository by the
  same owner (MIT), 128 symbols, 971 facts (843 + 128 mentions). Tasks are
  graph-generated (`gen_validation.py`, Random(21)) from its
  resolved call edges, symbols, and doc facts — configuration
  validation, not issue realism; absolute recall is inflated
  for the fact representation because a caller task's gold edge
  exists in the fact set by construction.

## Tasks

`tasks.tsv`: 48 authored issue descriptions against the main
corpus, gold file + qualified symbol. Categories: symptom 24
(names neither gold symbol nor file; checked in `score.py`),
named 12 (names the symbol), caller 12 (names a caller, gold is
the callee). Issues paraphrase behavior documented in SPEC
§12.5–§12.20 and module docs; they are not copied from doc
comments, but author and fact-writer are the same agent, so
vocabulary overlap with purpose facts is a real bias — the
nodoc ablation bounds it.

## Conditions

- `bm25-units`: BM25 (k1=1.5, b=0.75) over file-prefixed code
  units (one item's doc + signature + body), greedy to budget.
- `bm25-facts`: BM25 over the AST fact statements themselves
  (title-prefixed) — isolates representation from packing.
- `babelea`: production pipeline, default `PackConfig`.
- Ablations: `-nobridge`, `-notitle`, `-nodoc`, `-nocalls`,
  `-depends` (call edges as typed `depends on`, transitive
  derivation on), and pack-config diagnostics `-floor35/20`,
  `-nofloor`, `-nosat`, `-nofloor-nosat` (= `code::code_pack_config`),
  each ± bridge where relevant.

Metric: gold file / gold qualified symbol present in the packed
evidence text, budgets 250/500/1000 o200k tokens.

## Recipe

```sh
export PATH=$HOME/.cargo/bin:$PATH
cargo run --release --example swe_export -- . bench/swe/tasks.tsv \
  bench/swe/packs.jsonl bench/swe/units.jsonl bench/swe/facts.jsonl
bench/external/.venv/bin/python bench/swe/score.py

# validation corpus (tasks already generated and frozen)
cargo run --release --example swe_export -- ~/workspace/fatrag \
  bench/swe/fatrag/tasks.tsv bench/swe/fatrag/packs.jsonl \
  bench/swe/fatrag/units.jsonl bench/swe/fatrag/facts.jsonl
bench/external/.venv/bin/python bench/swe/score.py bench/swe/fatrag
```

Export takes ~70s on the main corpus (bridge expansion per
query dominates) and ~15s on fatrag.
