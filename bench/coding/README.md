# Coding bench: does a pack / checkpoint repack help a weak reader write code?

Fictional-library design (`quorvex`, invented for this bench): the
reader cannot know the API from pretraining, so any correct call
must come from spec facts a pack supplied. 15 tasks in three
categories (single API / multi-stage extension / broken-code fix),
three conditions (no pack / initial pack only / checkpoint
repack), identical two-stage harness for every condition, scoring
by executing the generated code against fixed inputs and comparing
to a reference solution. Full design and results: SPEC §12.

Files:

- `quorvex.py` — harness-side implementation of the fictional
  library (never shown to the reader).
- `spec_facts.txt` — atomic spec facts (signature, argument order,
  constraints, error codes) plus distractor-library facts and
  deterministic fillers; ingested into the store as-is.
- `coding_tasks.py` — tasks, reference solutions (the oracle),
  broken code for the fix category.
- `run_coding_bench.py` — orchestrator: builds packs through the
  Rust library (`examples/coding_bench_packs.rs`, 250-token budget,
  saturation off, gate at the library default), drives the reader
  on the Pi, executes generated code, scores. `--dry-run` prints
  pack gold-presence diagnostics without reader calls.
- `run_groq_coding_on_pi.py` — reader runner executed on the Pi
  (gpt-oss-20b, reasoning_effort=low, temperature 0).
- `prompts_stage{1,2}.jsonl`, `results_stage{1,2}.jsonl` — raw
  reader traffic. `results_coding.jsonl` — per task/condition
  records with generated code and errors. `summary_coding.json` —
  pass-rate table.
- `run_cycle1.py` — cycle-1 conditions (SPEC §12.4):
  `repack-fresh` (stage 2 without the reader's own code),
  `err-repack` (error-checkpoint repack before fix stage 1), and
  the `err-repack-fresh` combo. Reuses recorded cycle-0 stage-1
  attempts/packs where shared by construction. Artifacts:
  `prompts/results_cycle1_*.jsonl`, `results_cycle1.jsonl`,
  `summary_cycle1.json`. `--dry-run` for pack diagnostics.
- `run_cycle2.py` — cycle-2 pack-precision rules (SPEC §12.5):
  err-repack-fresh rerun on all 15 tasks with the new packs
  (14/15, fix 5/5). Artifacts: `prompts/results_cycle2_*.jsonl`,
  `results_cycle2.jsonl`, `summary_cycle2.json`.
- `run_cycle8.py` — cycle-8 re-verification (SPEC §12.8):
  err-repack-fresh rerun on all 15 tasks under the current
  pipeline (13/15; stage-2 gold 1/5 -> 4/5 multi, multi-read
  guess flip, multi-seal composition). Artifacts:
  `prompts/results_cycle8_*.jsonl`, `results_cycle8.jsonl`,
  `summary_cycle8.json`.
- `fix_extension_tasks.py` + `run_fix_extension.py` — cycle-8
  fix extension (SPEC §12.8): ten new constant-role-swap-centred
  fix tasks under repack / err-revision / err-fresh
  (6/10, 7/10, 8/10). Artifacts: `prompts/results_fixext_*.jsonl`,
  `results_fixext.jsonl`, `summary_fixext.json`.
- `cycle11_tasks.py` + `run_cycle11.py` — cycle-11 fresh set
  (SPEC §12.11): 7 multi aggregation + 7 fix literal-role/shape
  tasks under no-check / ladder / escalated-first /
  no-note-retry conditions (9/14, 11/14, 10/14, 10/14 with the
  extended check; pre-extension results in
  `results_cycle11_precheck.jsonl`). `audit_cycle11.py` —
  false-flag audit of the extended check.
