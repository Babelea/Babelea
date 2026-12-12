# SWE-bench subset localization + patch A/B (cycles 23-25, SPEC §12.23-12.25)

External SWE localization on real issues, then a small
patch-generation A/B. Results and interpretation: SPEC §12.23.

## Data and leakage discipline

- Source: `princeton-nlp/SWE-bench_Verified` on Hugging Face,
  `data/test-00000-of-00001.parquet` (500 instances, 2,096,679
  bytes, sha256
  `a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd`,
  local copy `data/verified.parquet`). The HF dataset card
  declares no license; the underlying repositories are permissive
  (MIT/BSD/Apache). Internal measurement only, no redistribution.
- The gold patch, test patch, and FAIL_TO_PASS/PASS_TO_PASS lists
  are **never ingested into a corpus and never shown to any
  condition**. The only gold-derived artifact is `gold.json`
  (file paths from gold-patch diff headers, scoring side only).
  `eval_resolved.py` is the sole reader of test_patch /
  FAIL_TO_PASS, after generation, in official harness order
  (model patch, then test patch, then tests).
- Corpus per instance: repository at `base_commit`, `*.py` only,
  tests excluded (any `tests/`/`test/` component, `test_*.py`,
  `*_test.py`, `conftest.py`). Query: issue text only
  (`hints_text` excluded).

## Subset

`prepare.py`: n=40, stratified by repository proportional to
Verified counts (largest remainder, min 1/repo), `Random(23)`
shuffle within repo. Allocation: django 18, sympy 6, sphinx 3,
astropy/matplotlib/xarray/scikit-learn 2 each,
seaborn/flask/requests/pylint/pytest 1 each. Gold files: 32
instances single-file, 8 multi-file (52 files total, none in
tests). `subset.jsonl` is query-side; `gold.json` scoring-side.

## Recipe

```sh
bench/external/.venv/bin/python bench/swe_bench/prepare.py
bench/external/.venv/bin/python bench/swe_bench/fetch_repos.py
# blobless fetch of the 40 base_commits (django/sympy/sphinx are
# full blobless clones from an earlier attempt; the rest are
# depth-1 fetch-by-SHA partial clones)
export PATH=$HOME/.cargo/bin:$PATH
cargo build --release --example swe_bench_export
bench/external/.venv/bin/python bench/swe_bench/run_instances.py
# per instance: git archive at base_commit -> tools/py_atomize.py
# -> examples/swe_bench_export.rs (packs at 250/500/1000/2000)
bench/external/.venv/bin/python bench/swe_bench/score.py
# localization gate: bm25-units / bm25-facts / babelea /
# babelea-code / babelea-nosat, any/all gold file in evidence
bench/external/.venv/bin/python bench/swe_bench/hybrid.py
# cycle 24 hybrid facts+source pack (facts250 + anchored source
# units from the 2000-token anchor beam, unit cap 150, neighbor /
# same-file fill): pack-level table (hybrid.txt) + hybrid_packs.jsonl
bench/external/.venv/bin/python bench/swe_bench/make_prompts.py
# patch prompts, 1000-token evidence,
# none/raw/bm25-facts/code/hybrid (200 rows, cycle 24);
# instance blocks shuffled Random(23) so a quota-truncated run
# still yields a paired-complete random subset
# reader on Pi (main: gpt-oss-20b, weak reader by design): \
#   READER_MODEL=openai/gpt-oss-20b \
#   run_patch_reader_on_pi.py patch_prompts.jsonl patch_results.jsonl
bench/external/.venv/bin/python bench/swe_bench/score_patches.py
bench/external/.venv/bin/python bench/swe_bench/eval_resolved.py
```

`instances/` (facts/units/packs per instance, ~1.3 GB) and
`repos/` are regenerable from the recipe and not committed
material; `localization.txt` records the gate output.

## Reader and quota (measured 2026-12-11)

Main reader is gpt-oss-20b (user direction 2026-12-11: weak
reader, so structure's contribution separates; qwen3.8-27b is
strong raw and auxiliary only). On 2026-12-11 Groq TPD (200k)
was exhausted same-day for gpt-oss-20b (used 199,775/200,000),
gpt-oss-120b (200,000/200,000) and qwen3.8-27b; DeepAI
qwen-3.8-flash was request-limited (HTTP 429 probe); allam-2-7b
probe produced malformed, max-token-rambling diffs. The patch
A/B therefore did not run in cycle 23. Cycle 24 added the
hybrid condition and re-froze `patch_prompts.jsonl` at 200
rows (the 160 pre-existing prompts byte-identical; est.
~440k tokens at ~2.2k/call, over two TPD windows); probes on
2026-12-11 evening JST still returned 429 (TPD used
199,410 then 199,583 of 200,000, retry-after ~16-17 min —
rolling window, refilled by other same-day usage). Prompts
and runner are staged on the Pi at `~/babelea-bench/swe24/`,
resumable by (id, condition).
`patch_results_aux120b_smoke.jsonl` holds 5 auxiliary gpt-oss-120b smoke rows
(1 paired-complete instance, no patch applied cleanly, diffs
lacked hunk headers; prompt template since fixed and prompts
regenerated). TPM is 8,000, so calls pace at ~2/min.

## Cycle 25: mentions facts + named-symbol pin (SPEC §12.25)

```sh
cargo build --release --example cycle25_export
bench/external/.venv/bin/python bench/swe_bench/cycle25.py prep
# per instance under cycle25/<id>/: facts_mentions.tsv (frozen
# facts + mentions lines generated from units.jsonl with
# py_atomize.mentions_top, byte-identical to re-atomization),
# pin.tsv (§12.24 named-symbol rule, cap budget/4)
bench/external/.venv/bin/python bench/swe_bench/cycle25.py run
# base/mentions code packs 250-2000 + pin at 500/1000, 4 workers
bench/external/.venv/bin/python bench/swe_bench/cycle25.py score
bench/external/.venv/bin/python bench/swe_bench/cycle25.py hybrid
# hybrid rebuilt on mentions packs (worse: any 31/40, srcAny 27/40)
bench/external/.venv/bin/python bench/swe_bench/cycle25.py hybrid-pin
# hybrid with pin facts as the facts part (any 34/40, srcAny 31/40)
```

Headline (any/all gold file, code config): mentions
25/29/32/36 any at 250/500/1000/2000 vs base 24/28/32/35
(win/loss 1/0, 1/0, 0/0, 1/0); pin 32/27 at 500 and 33/28 at
1000 vs base 28/23 and 32/27 (win/loss 4/0, 1/0). Both adopted
(§12.25); hybrid construction keeps base packs (mentions in the
anchor beam hurt) and gains from pin as its facts part. The
frozen 200 patch prompts are unchanged; a pin/hybrid-pin patch
condition is a future freeze, not retrofitted. Patch A/B:
probes through 2026-12-11 18:35 JST still 429 (TPD
197,666-199,914/200,000, rolling window refilled by other
usage); first frozen row succeeded 18:40 JST (3,374 tokens) and
the patient runner (429 = sleep retry-after, unlimited) is
running on the Pi, resumable by (id, condition) in
`~/babelea-bench/swe24/patch_results.jsonl`.

## Test environments

No Docker/podman on this machine. `eval_resolved.py` uses
per-repo venvs on Python 3.12 (era deps where pure-Python).
Resolved = all FAIL_TO_PASS pass; PASS_TO_PASS not run
(deviation from the official harness). Infeasible environments
(compiled/old repos) are recorded per instance, not dropped.

## Cycle 26: sphinx-type countermeasures; patch readout (SPEC §12.26)

```sh
cargo build --release --example cycle26_export
bench/external/.venv/bin/python bench/swe_bench/cycle25.py prep
# regenerates cycle25 facts_mentions.tsv (deleted after cycle 25;
# pin.tsv is frozen and untouched by prep's mentions half)
bench/external/.venv/bin/python bench/swe_bench/cycle26.py prep
# per instance under cycle26/<id>/: facts_{covers,strings,reg,clean}.tsv
bench/external/.venv/bin/python bench/swe_bench/cycle26.py run mentions covers reg word
bench/external/.venv/bin/python bench/swe_bench/cycle26.py score
bench/external/.venv/bin/python bench/swe_bench/make_prompts_next.py
# successor freeze: hybrid_pin_packs.jsonl + patch_prompts_next.jsonl
# (160 rows, hybrid-pin/hybrid/code-pin/raw; not yet run)
```

Headline: no candidate adopted. Covers (file-vocabulary
facts) and reg (handler/registration edges) are exactly
neutral (any 32/33 at 500/1000, paired 0/0; the new facts
occupy 6 and 4 pack slots across 40 packs @1000 — seed
surfacing binds, not vocabulary absence). Module-doc/title
rescoring and length norm: zero paired wins, losses only.
Word-channel seed fusion: @1000 any 34/40 (win 1, loss 0),
@500 any 29/40 (0/3); email/http/Rust aggregate ~net-zero;
sphinx 1/3 throughout. Patch A/B: 12/200 rows, 2
paired-complete, applies 0/12 (11/11 diffs bare `@@`
headers); hunk-header repair metric in score_patches.py
recovers hybrid1000 to applies+gold 1/2, all else 0/2.
Variant facts_*.tsv under cycle26/ are regenerable via prep
and deleted after measurement to save disk; packs remain.

## Cycle 28: strict repair adopted; regime pricing; patch A/B (SPEC §12.28)

```sh
bench/external/.venv/bin/python bench/swe_bench/cycle28_repair.py test
# 16 synthetic strict-repair cases
bench/external/.venv/bin/python bench/swe_bench/cycle28_repair.py audit
# raw/loose/strict applies + diagnosis over frozen+next rows
# -> cycle28_repair_audit.jsonl
bench/external/.venv/bin/python bench/swe_bench/score_patches.py \
  bench/swe_bench/patch_results_next.jsonl bench/swe_bench/patch_scores_next.jsonl
REPAIR=strict bench/external/.venv/bin/python bench/swe_bench/eval_resolved.py <results>
# resolved under strict repair -> resolved_strict.jsonl
cargo build --release --example cycle28_export
bench/external/.venv/bin/python bench/swe_bench/cycle28.py run
# subset2 only, 8 regime variants from one ingest per instance
# (RegimeParams); serial, ~45-130s/instance on this machine
bench/external/.venv/bin/python bench/swe_bench/cycle28.py score
```

Headline: strict repair adopted as formal harness stage
(only headers/sentinels/exact copied context may change;
ambiguous or not-found context rejects). Applies raw 0/25,
loose 2/25, strict 4/25 (strict+gold 3/25); remaining
failures are context-not-found 11, target-missing 7, no-diff
3 — format ceiling reached. A `git apply` repo-discovery
skip bug (spurious rc=0) was found and fixed in all harness
apply checks. Regime pricing on subset 2: anchor weight
carries the bundle (removal −2/−3 any @500/@1000, addition
+3/+2), word ~0, gamma exactly 0 paired; nothing dropped.
Patch A/B: 12/160 rows, 6 paired headline instances,
strict-applies hybrid-pin 2/6 vs code-pin 0/6 at equal
gold-touch 3/6; resolved strict 0/1 feasible-applied.
