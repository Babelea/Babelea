# Cycle 15 external bench: HotpotQA A/B

External A/B per the 2026-12-11 roadmap: same frozen reader, same
token budget, `none` / raw RAG / Babelea, plus ablation. Results and
interpretation live in SPEC §12.15; this file is the reproduction
recipe.

## Bench choice

HotpotQA, not LongMemEval. HotpotQA scoring is the official
deterministic EM/F1 (`hotpot_evaluate_v1.py` normalization).
LongMemEval's official judge is GPT-4o, which is not available here;
a substitute judge would break the official-metric requirement, and
its per-question haystacks (~115k tokens) make write-time ingest the
dominant cost of a first external run. LongMemEval remains the
supersession/knowledge-update test for a later cycle.

Data: `hotpotqa/hotpot_qa` (official org) on Hugging Face,
`distractor` config, `validation` split = HotpotQA dev distractor,
7,405 questions, all `level=hard`. The CMU host
(`curtis.ml.cmu.edu/datasets/hotpot/hotpot_dev_distractor_v1.json`)
returned empty replies from this VM, so the HF mirror of the same
release was used: `distractor/validation-00000-of-00001.parquet`,
27,452,575 bytes, sha256
`c20b638ca82b21d04fe12e14ff417ad05153d4d215a65de54497fca4e972f7c6`
(local copy `validation.parquet`).

Sample: `random.Random(15).sample(range(7405), 100)` in sample
order: 87 bridge / 13 comparison.

Corpus: the union of the 100 sampled questions' 10 distractor
paragraphs, deduplicated by (title, text): 996 paragraphs. This is a
shared closed corpus, not the per-question 10-paragraph distractor
setting; both retrievers search the same 996 paragraphs.

## Conditions (evidence budget in o200k tokens, same for raw/Babelea)

- `none`: question only.
- `raw250` / `raw500`: naive raw RAG — BM25 (k1=1.5, b=0.75) over
  4,345 title-prefixed sentence units (`"Title: sentence"`), ranked
  sentences packed greedily (skip-and-continue) to the budget,
  newline-joined. Sentence units, not paragraphs, so the baseline is
  not a chunking strawman (paragraph-level BM25 pack diagnosis:
  both-supporting-covered 27/100 @250, 59/100 @500, vs sentence
  35/100 and 59/100).
- `babelea250` / `babelea500`: full library pipeline, production
  `PackConfig` defaults with only `budget_tokens` set. Ingest is one
  paragraph per `ingest_with_aliases` call, paragraph title
  registered as alias surface for its facts (index surface only; the
  title is not serialized into the pack, unlike raw's prefix).
  Store: 4,812 facts, all active, 0 superseded, 0 derived —
  supersession and derivation do not fire on Wikipedia sentences, so
  what is measured is atomize + typing + anchor/bridge retrieval +
  gate/floors/saturation packing.
- `babelea250-nobridge`: ablation, anchor seeds only, same pack.
- Pack-level-only ablations (no reader calls): `babelea250-nogate`
  (gate off; byte-identical packs — the gate never binds here),
  `babelea250-nofloor`, `babelea250-k256`, `babelea250-nosat`.

Prompt template is identical for every evidence condition; Babelea
evidence is the canonical delimiter-joined serialization, raw
evidence is newline-joined. Instruction: answer using only the
evidence, reply with only the answer.

## Reader deviation (quota)

The task specified gpt-oss-20b (Pi via Groq, reasoning_effort=low,
temperature 0). Its Groq tokens-per-day quota was exhausted before
the run: TPD limit 200,000, used 199,987 at first measurement
(prior cycles the same day), freeing only as 24h-old usage expires.
The full design needs ~270k reader tokens, more than one day's
quota even from empty. Main A/B therefore ran on **allam-2-7b**
(7B, temperature 0; no reasoning_effort parameter) — also the
roadmap's few-B reader slot — plus a larger-model-alone reference,
**openai/gpt-oss-120b `none`** (reasoning_effort=low, temperature
0). `max_tokens=512` (prior cycles 1200; recorded completion max
285, and Groq counts the reservation against TPD). Prompts are
frozen in `prompts.jsonl`; re-running gpt-oss-20b later is
`READER_MODEL=openai/gpt-oss-20b run_reader_on_pi.py prompts.jsonl
results_cycle15.jsonl` on the Pi (resumable by id+condition).

Pilot: first 8 questions × 6 conditions on allam-2-7b validated
format/pacing and were reused in the main run (same prompts).

## Reproduce

```
python3 -m venv .venv && .venv/bin/pip install pyarrow tiktoken
.venv/bin/python prepare.py            # sample, corpus, raw packs
cargo run --release --example hotpot_export -- \
  bench/external/corpus.tsv bench/external/questions.tsv \
  bench/external/babelea_packs.jsonl
python3 merge_prompts.py               # prompts.jsonl (600 rows)
python3 pack_diag.py && .venv/bin/python pack_diag2.py
# reader on Pi: run_reader_on_pi.py prompts.jsonl results_*.jsonl
python3 score.py results_cycle15_allam.jsonl
```

Supporting-fact coverage: a supporting sentence counts as covered
when ≥80% of its normalized tokens appear in the pack texts
(atomizer fragments count jointly). 241 supporting sentences over
100 questions.

## Cycle 16 rerun

Same corpus/questions/budgets; library defaults changed
(SPEC §12.16). Packs: `babelea_packs_cycle16.jsonl` via the
same `hotpot_export` command (now also exports
`evidence_title`, the title-prefixed serialization variant).
Reader prompts `prompts_cycle16.jsonl`: babelea250 /
babelea500 / babelea250-title / babelea250-nobridge, same
template, allam-2-7b on the Pi
(`results_cycle16_allam.jsonl`). Component ablations are
env off-switches on the same binary: `BABELEA_GAIN_ALPHA=1.0`,
`BABELEA_SURFACE_FOLD=0`, `BABELEA_BRIDGE_MAX=0`,
`BABELEA_FLOOR_REGIME_LEN=0` (all four together reproduce
the cycle-15 packs exactly). Variant diagnosis:
`examples/cycle16_diag.rs`.

## Cycle 17 rerun

Same corpus/questions/budgets/template; library defaults changed
(SPEC §12.17): fact-level title field with budget-charged
serialization and redundant-title skip, prose-regime anchor
weight 1.25, word-channel hybrid (weight 0.75). Packs:
`babelea_packs_cycle17.jsonl` via the same `hotpot_export`
command (now `ingest_with_title`; conditions include
`babelea250-notitle` / `babelea500-notitle` ablations). Prompts:
`prompts_cycle17.jsonl` (all conditions) plus per-reader files.
Reader runs on the Pi: allam-2-7b
(`results_cycle17_allam.jsonl`), gpt-oss-20b partial 49/100 —
TPD limit 200,000 still exhausted
(`results_cycle17_gptoss20b.jsonl`), gpt-oss-120b
(`results_cycle17_gptoss120b.jsonl`), qwen/qwen3.8-27b
(`results_cycle17_qwen27b.jsonl`). Component ablations are env
off-switches on the same binary: `BABELEA_PROSE_ANCHOR_LEN=0`
(prose anchor + hybrid off), `BABELEA_WORD_HYBRID_WEIGHT=0`,
`BABELEA_TITLE_SKIP_REDUNDANT=0`. Variant diagnosis:
`examples/cycle17_diag.rs`. The reader script accepts
`PACE_SECONDS` for TPM pacing; error rows must be stripped
before resuming (resumable key is id+condition regardless of
error).

## Cycle 19 rerun: budget sweep x corpus scale

Same 100 questions/template. Budgets 100/250/500; small corpus as
cycle 15 (996 paragraphs) vs large corpus = union of all 7,405
validation questions' distractor paragraphs deduplicated
(66,635 paragraphs, 269,558 sentence units; `corpus_large.tsv`,
not the official fullwiki setting). Conditions: raw BM25,
Babelea current, Babelea cycle-15 configuration reproduced via
env off-switches (`BABELEA_GAIN_ALPHA=1.0 BABELEA_SURFACE_FOLD=0
BABELEA_BRIDGE_MAX=0 BABELEA_FLOOR_REGIME_LEN=0
BABELEA_PROSE_ANCHOR_LEN=0 BABELEA_WORD_HYBRID_WEIGHT=0
BABELEA_EMERGE=0`, untitled conditions; cycle-18 entity fixes
retained — reproduced packs identical to cycle 15 on 82/100
@250, 80/100 @500). `BABELEA_HOTPOT_MINIMAL=1` on `hotpot_export`
exports only the sweep conditions (identical packs, verified
600/600 small) for large-corpus runtime (~4s/question current,
candidates avg 64,192/query vs 1,305 small).

```
.venv/bin/python cycle19_prepare.py     # large corpus + raw packs
./target/release/examples/hotpot_export bench/external/corpus.tsv \
  bench/external/questions.tsv bench/external/babelea_packs_cycle19.jsonl
# + c15config env above -> babelea_packs_cycle19_c15config.jsonl
# + corpus_large.tsv, BABELEA_HOTPOT_MINIMAL=1 -> ..._large.jsonl
# + both -> ..._large_c15config.jsonl
python3 cycle19_pack_diag.py            # pack factorial table
python3 cycle19_prompts.py              # per-reader prompt files
python3 cycle19_score.py <one reader's results files>
```

Reader quota (2026-12-11): Groq TPD exhausted for every chat
model by prior cycles the same day (allam-2-7b 500k,
gpt-oss-20b/qwen3.8-27b 200k; gpt-oss-120b trickling), so the
full factorial also ran on DeepAI Code's free `qwen-3.8-flash`
from the Pi (`run_reader_deepai_on_pi.py`, same template,
temperature 0; max_tokens 512 then 2048 for empty-answer retries
after stripping error rows; sharded by condition). DeepAI chat
rejects the bench VM egress as VPN. Results and interpretation
in SPEC §12.19.

## Cycle 20 rerun: candidate-flood selection, store-scale ramp

Same corpora/questions/budgets as cycle 19. Pack-level sweep
first (`examples/cycle20_sweep.rs`, ~80 variants x 3 budgets,
bridge variants recomputed from raw seeds; the harness sets
`BABELEA_BRIDGE_MAX=0`, `BABELEA_PROSE_SATURATION=0.7`,
`BABELEA_TITLE_DEDUPE=0` internally so variants measure one
rule at a time against the cycle-19 base — an earlier sweep
that recomputed from bridge-max-raised seeds was discarded).
Adopted rules are scale-ramped (`retrieve::store_scale_ramp`):
prose bridge specificity exponent 1->2, prose saturation
floor 0.7->0.85, title dedupe at ramp >= 0.5. Env overrides:
`BABELEA_PROSE_BRIDGE_GAMMA=<f>`, `BABELEA_PROSE_SATURATION=<f>`,
`BABELEA_TITLE_DEDUPE=1/0` (fixed values reproduce the
pre-cycle-20 rule at 1.0 / 0.7 / 0).

```
./target/release/examples/cycle20_sweep bench/external/corpus_large.tsv \
  bench/external/questions.tsv /tmp/cycle20_sweep_large.jsonl
./target/release/examples/cycle20_sweep bench/external/corpus.tsv \
  bench/external/questions.tsv /tmp/cycle20_sweep_small.jsonl
python3 bench/external/cycle20_score.py /tmp/cycle20_sweep_*.jsonl
BABELEA_HOTPOT_MINIMAL=1 ./target/release/examples/hotpot_export \
  bench/external/corpus.tsv bench/external/questions.tsv \
  bench/external/babelea_packs_cycle20.jsonl
BABELEA_HOTPOT_MINIMAL=1 ./target/release/examples/hotpot_export \
  bench/external/corpus_large.tsv bench/external/questions.tsv \
  bench/external/babelea_packs_cycle20_large.jsonl
python3 bench/external/cycle20_pack_score.py \
  bench/external/babelea_packs_cycle20.jsonl \
  bench/external/babelea_packs_cycle20_large.jsonl
```

Results and interpretation in SPEC §12.20. Reader not
re-measured (Groq TPD exhausted same day, §12.19); the pack
files above are the reader input after quota reset.
