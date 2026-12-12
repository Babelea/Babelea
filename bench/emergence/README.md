# Cycle 18 emergence bench

Held-out compositional tasks (SPEC §12.18): 8 families x 12 =
96 tasks, 2-4 premise facts each, fictional entity names so the
reader's parametric knowledge cannot answer, and no single
premise states the conclusion. Families: transitive closure,
inheritance, dependency closure, constraint propagation,
set operations, comparison synthesis, arithmetic composition,
syllogism. Entity answers occur inside a premise (the chain
endpoint); what is held out is the conclusion statement.
Numeric answers occur in no premise (checked in the generator).

Separation of measurements:

- Premise presence: all needed premises in the pack, mean
  premise recall, conclusion-in-pack (a materialized derived
  fact stating the conclusion), reach = all-premises OR
  conclusion. Exported by `examples/emergence_export.rs`.
- Reader derivation: `oracle` condition gives the reader
  exactly the premises; accuracy there is derivation success
  given premises guaranteed, separate from pack presence.
- Conditions: none / raw250 (BM25 sentence units, ~250 proxy
  tokens) / babelea250 (avg ~72 tokens) / oracle.

Reproduce:

```
python3 generate.py 18 seed18
python3 generate.py 19 seed19
cargo run --release --example emergence_export -- \
  seed18_corpus.txt seed18_tasks.tsv prompts_seed18_after.jsonl
python3 merge_raw.py seed18_corpus.txt prompts_seed18_after.jsonl \
  prompts_seed18_reader.jsonl
# reader on Pi: READER_MODEL=qwen/qwen3.8-27b MAX_TOKENS=256 \
#   run_reader_on_pi.py prompts_seed18_reader.jsonl results_*.jsonl
python3 score.py seed18_tasks.jsonl prompts_seed18_reader.jsonl \
  results_seed18_qwen27b.jsonl
```

`BABELEA_EMERGE=0` disables the cycle-18 derivation algebra and
its ingest typing (before/after with one binary).
`BABELEA_DERIVED_FLOOR_EXEMPT=0` / `BABELEA_DERIVED_EVIDENCE=0`
disable the two algebra-conclusion pack exemptions.
