# Reader bench — pilot results (2026-12-09)

> **Correction (2026-12-10): the reader was NOT weak.**
> `inkling-2-mini` was chosen on the mistaken assumption that
> "Mini" meant smallest/weakest. It is in fact a strong ~26B-class
> model (reported above Qwen 3.8 27B). Therefore this pilot does
> **not** establish "a weak reader can answer from a Babelea pack."
> What remains valid is only the **within-reader comparison**:
> under the same (strong) reader, babelea 30/32 vs raw 23/32 vs
> none 0/32. Absolute-accuracy claims for weak / small readers
> (target: Llama 3.x 8B-class or below) are unestablished and
> require a re-run with a genuinely weak reader. Numbers below are
> unchanged.

End-to-end reader QA: can a reader answer from a Babelea pack,
compared with raw text and with no evidence?

## Setup

- Corpus: deterministic synthetic, 688 sentences (651 store facts),
  built by `examples/reader_bench_export.rs` on the `probe.rs` design
  plus a supersession section. 32 questions: direct / paraphrase /
  bridge / supersession, 8 each.
- Conditions (evidence budget 500 tokens for both evidence arms):
  - `babelea`: ingest (atomize/resolve/auto-supersede) → surprisal
    retrieve → 1 bridge round → pack (saturation off, as in probe) →
    canonical serialize, decoded to text.
  - `raw`: same corpus sentences ranked by distinct query-token
    overlap only, cut at the same budget. No supersession / bridge.
  - `none`: question only.
- Reader: `inkling-2-mini` (DeepAI Code, free tier) — see correction
  above: a strong ~26B-class model, not a weak reader. It was chosen
  as the weakest-looking of the three candidates that passed a Pi-routed
  connectivity probe (`inkling-2-mini`, `glyph-cluster`,
  `mimo-2.6-flash` — all three returned non-empty OK; a single-prompt
  diagnostic at max_tokens 1200 also passed for all three).
- Execution: on the Pi via the BOT DeepAI Code module's `chat()`
  (`bench/run_on_pi.py`), concurrency 2, up to 2 retries with
  backoff, `max_tokens=1200`. 96 calls, wall time ≈ 913 s.
- Scoring: `bench/score.py` — normalized substring match of the gold
  name in the answer. Errors count in n, never as correct.

## Results

| category | condition | n | correct | acc | errors |
|---|---|---:|---:|---:|---:|
| direct | babelea | 8 | 7 | 0.875 | 0 |
| direct | raw | 8 | 7 | 0.875 | 1 |
| direct | none | 8 | 0 | 0.000 | 0 |
| paraphrase | babelea | 8 | 8 | 1.000 | 0 |
| paraphrase | raw | 8 | 8 | 1.000 | 0 |
| paraphrase | none | 8 | 0 | 0.000 | 0 |
| bridge | babelea | 8 | 7 | 0.875 | 0 |
| bridge | raw | 8 | 0 | 0.000 | 0 |
| bridge | none | 8 | 0 | 0.000 | 1 |
| supersession | babelea | 8 | 8 | 1.000 | 0 |
| supersession | raw | 8 | 8 | 1.000 | 0 |
| supersession | none | 8 | 0 | 0.000 | 0 |
| **ALL** | **babelea** | **32** | **30** | **0.938** | **0** |
| **ALL** | **raw** | **32** | **23** | **0.719** | **1** |
| **ALL** | **none** | **32** | **0** | **0.000** | **1** |

Error rate overall: 2/96 (2.1%) — one empty answer (direct-4/raw),
one HTTP 408 (bridge-1/none).

## Reading of the numbers

- The babelea-vs-raw gap is carried by **bridge**: gold fact reached
  the pack in 8/8 babelea cases vs 1/8 raw cases (export diagnostic),
  and reader accuracy followed (7/8 vs 0/8; raw answers named the
  drink or an unrelated person instead of the person asked for).
- **Supersession did not differentiate at reader level**: pack-level
  exclusion is verified (old city in 0/8 babelea packs vs 8/8 raw
  packs), but the reader still picked the newer city from raw packs
  containing both dated facts. Claim only the pack-level effect.
- Paraphrase tied at 1.000: with this corpus the person token alone
  plus a 500-token budget lets raw reach the gold too.
- `none` is 0/32 — the reader is not answering from prior knowledge;
  evidence is doing the work.

## Weak-reader route — determination and smoke (2026-12-10)

Route search for a genuinely weak reader (target: Llama 3.x 8B-class
or below), in priority order:

1. **Groq (adopted).** Via the Pi (direct calls from the bench VM are
   blocked by Cloudflare 403 / error 1010, before auth). The Pi BOT
   key's live `GET /openai/v1/models` returned exactly 11 models:
   `whisper-large-v3`, `whisper-large-v3-turbo`,
   `meta-llama/llama-prompt-guard-2-22m`,
   `meta-llama/llama-prompt-guard-2-86m`, `allam-2-7b`,
   `canopylabs/orpheus-v1-english`, `canopylabs/orpheus-arabic-saudi`,
   `openai/gpt-oss-20b`, `openai/gpt-oss-safeguard-20b`,
   `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`.
   **No chat Llama exists on this key**: `llama-3.1-8b-instant` was
   real-hit and returned 404 `model_not_found`; the only Llama
   entries are prompt-guard classifiers, not chat readers.
   Reader selected: **`openai/gpt-oss-20b`** — the weakest practical
   chat class available on the key (20B MoE, ~3.6B active). Note
   `allam-2-7b` (7B) also exists; gpt-oss-20b was taken as first
   candidate per the selection instruction.
2. **DeepAI main-side Llama (not usable).** The web chat catalog does
   list `llama-3.1-8b-instant` (unlocked, price 0), but there is no
   API-key-callable endpoint for it: the DeepAI Code backend was
   real-hit from the Pi with 8 ID variants (`llama-3.1-8b-instant`,
   `llama-3.1-8b-instruct`, `meta-llama-3.1-8b-instruct`,
   `meta-llama/llama-3.1-8b-instruct`,
   `meta-llama/Meta-Llama-3.1-8B-Instruct`, `llama-3.2-3b-instruct`,
   `meta-llama/llama-3.2-3b-instruct`, `llama-3.2-1b-instruct`) and
   returned 400 `model_not_found` for all of them. The web chat
   itself is session/cookie-based, not an API route.
3. Local llama.cpp + Llama 3.2 3B route was prepared as a fallback
   (GGUF download / build under `bench/llama-local/`) but is not the
   adopted route now that Groq works.

Smoke (gpt-oss-20b via Pi, `bench/run_groq_on_pi.py`, 1 question per
category, `babelea` condition only, temperature 0):

| id | gold | answer | result | seconds |
|---|---|---|---|---:|
| direct-0 | Zorba | (empty) | empty — reasoning ate the budget | 2.08 |
| paraphrase-0 | Nordlab | Nordlab | correct | 0.54 |
| bridge-0 | Quinn | Quinn | correct | 0.54 |
| supersession-0 | Anora | Anora | correct | 0.60 |

- direct-0's empty answer: `reasoning_tokens=1022` of
  `max_tokens=1024`. Re-run of the same prompt with
  `reasoning_effort="low"` answered `Zorba` correctly in 0.77 s
  (reasoning_tokens 57). **The full re-run must set
  `reasoning_effort="low"`.**
- Speed: 0.54–0.77 s/call when reasoning is capped → 96 calls
  estimate ≈ 1–3 min of API time (plus Pi/SSH overhead); even at the
  uncapped 2.08 s/call it is ≈ 3–4 min. Full 96-call re-run not yet
  executed.

## Operational findings

- Attempt 1 (discarded, kept as `results_attempt1_maxtokens256.jsonl`,
  15 rows): `max_tokens=256` returned empty answers on 8/15 rows,
  all on evidence-length prompts; short `none` prompts were fine.
  At `max_tokens=1200` a single-prompt diagnostic answered in
  4.8–14.0 s per model and the full run's error rate dropped to 2.1%.
- Supersession corpus design note: the entity typer does not surface
  a one-word sentence-initial name, so one-word person names made the
  two conflicting facts land on different subject keys (the cities)
  and never supersede. The bench uses two-word names; verified at
  export time (old city absent from all babelea packs).

## gpt-oss-20b — full run (2026-12-10)

Same 96 prompts (`bench/prompts.jsonl`, 32 questions × babelea /
raw / none), executed on the Pi via Groq
(`bench/run_groq_full_on_pi.py`, BOT venv python). Reader:
`openai/gpt-oss-20b` with **`reasoning_effort="low"`** (mandatory,
per the smoke finding), `max_tokens=1200`, temperature 0. Retries:
up to 2 per row (3 attempts) with 5 s / 15 s backoff, triggered by
exceptions and by empty answers; final failures are recorded, never
dropped. Results: `bench/results_groq_gptoss20b.jsonl`, summary in
`bench/summary_groq_gptoss20b.json`.

- Wall time: **278 s** for 96 calls (sum of per-call seconds 248.3).
- Errors: **0/96** final errors, no empty final answers. But
  **25/96 rows needed more than one attempt** (first attempt empty
  or errored, rescued by retry) — the retry layer is load-bearing
  for this reader.

| category | condition | n | correct | acc | errors |
|---|---|---:|---:|---:|---:|
| direct | babelea | 8 | 4 | 0.500 | 0 |
| direct | raw | 8 | 8 | 1.000 | 0 |
| direct | none | 8 | 0 | 0.000 | 0 |
| paraphrase | babelea | 8 | 8 | 1.000 | 0 |
| paraphrase | raw | 8 | 8 | 1.000 | 0 |
| paraphrase | none | 8 | 0 | 0.000 | 0 |
| bridge | babelea | 8 | 7 | 0.875 | 0 |
| bridge | raw | 8 | 0 | 0.000 | 0 |
| bridge | none | 8 | 0 | 0.000 | 0 |
| supersession | babelea | 8 | 8 | 1.000 | 0 |
| supersession | raw | 8 | 8 | 1.000 | 0 |
| supersession | none | 8 | 0 | 0.000 | 0 |
| **ALL** | **babelea** | **32** | **27** | **0.844** | **0** |
| **ALL** | **raw** | **32** | **24** | **0.750** | **0** |
| **ALL** | **none** | **32** | **0** | **0.000** | **0** |

### Comparison with the inkling pilot (same prompts)

| reader | babelea | raw | none | error rate | wall time |
|---|---:|---:|---:|---:|---:|
| inkling-2-mini (strong, ~26B class) | 30/32 (0.938) | 23/32 (0.719) | 0/32 | 2/96 (2.1%) | ≈913 s |
| gpt-oss-20b (20B MoE, ~3.6B active) | 27/32 (0.844) | 24/32 (0.750) | 0/32 | 0/96 | 278 s |

Reading:

- The **bridge gap survives the weaker reader**: 7/8 vs 0/8, the
  same shape as inkling. Structural reach, not reader strength, is
  doing that work.
- New failure the strong reader masked: **direct / babelea dropped
  to 4/8 while direct / raw was 8/8**. All 4 misses answered the
  in-pack hard distractor (`Snack{i}`, the same-entity "likes"
  fact) instead of the gold drink. The pack contains both facts;
  the weaker reader picks the wrong one. Pack-level distractor
  ordering / emphasis is a candidate structural lever (unverified).
- Supersession again tied at reader level (8/8 both arms), as with
  inkling.
- Of gpt-oss's 45 incorrect rows: 32 are the `none` condition
  (abstentions / no-evidence, incorrect by construction), 4 are the
  Snack distractor, 9 other wrong answers. No empty finals, no
  errors after retries.

## allam-2-7b — full run and 3-reader comparison (2026-12-10)

Same 96 prompts, same Pi/Groq route (`bench/run_groq_allam_on_pi.py`).
Reader: `allam-2-7b` (7B, not a reasoning model, so **no
reasoning_effort**), `max_tokens=1200`, temperature 0, same retry
policy (up to 2 retries, on exceptions and empty answers).
Results: `bench/results_groq_allam2_7b.jsonl`, summary in
`bench/summary_groq_allam2_7b.json`.

- Wall time: **334 s** for 96 calls (sum of per-call seconds 304.2).
- Errors: **0/96** final errors, no empty final answers; 30/96 rows
  needed more than one attempt.

| category | condition | n | correct | acc | errors |
|---|---|---:|---:|---:|---:|
| direct | babelea | 8 | 5 | 0.625 | 0 |
| direct | raw | 8 | 3 | 0.375 | 0 |
| direct | none | 8 | 0 | 0.000 | 0 |
| paraphrase | babelea | 8 | 8 | 1.000 | 0 |
| paraphrase | raw | 8 | 8 | 1.000 | 0 |
| paraphrase | none | 8 | 0 | 0.000 | 0 |
| bridge | babelea | 8 | 3 | 0.375 | 0 |
| bridge | raw | 8 | 0 | 0.000 | 0 |
| bridge | none | 8 | 0 | 0.000 | 0 |
| supersession | babelea | 8 | 0 | 0.000 | 0 |
| supersession | raw | 8 | 2 | 0.250 | 0 |
| supersession | none | 8 | 0 | 0.000 | 0 |
| **ALL** | **babelea** | **32** | **16** | **0.500** | **0** |
| **ALL** | **raw** | **32** | **13** | **0.406** | **0** |
| **ALL** | **none** | **32** | **0** | **0.000** | **0** |

### allam failure breakdown (67 incorrect of 96)

- **Empty answers: 0.** No final empties; retries absorbed the
  transient ones.
- **Wrong-language answers: 0.** Despite allam being an
  Arabic-first model, every answer was in English / Latin script.
  The hypothesized language collapse did **not** occur.
- **Wrong answers: 67**, split as:
  - 32 × `none`-condition abstentions (`(none)` — incorrect by
    construction, evidence is doing the work as designed);
  - 15 × other wrong name (a real but incorrect entity);
  - 9 × sentence echo (a whole evidence sentence repeated instead
    of the answer name);
  - 8 × placeholder token (e.g. `CityB6`, `CityS3` — salient
    template tokens from *other* facts in the pack, not the asked
    person's resolved fact);
  - 3 × Snack hard-distractor picks.
- Worst cell: **supersession / babelea 0/8** (raw got 2/8). allam
  answered placeholder tokens (`CityB{i}` / `CityS{i}`) or echoed a
  fact sentence instead of the resolved city name that the pack
  does contain. This is an extraction-discipline failure of the
  reader, not missing evidence (gold_in_evidence is true for all
  supersession babelea packs).

### 3-reader comparison (same 96 prompts)

| reader | class | babelea | raw | none | errors | wall |
|---|---|---:|---:|---:|---:|---:|
| inkling-2-mini | strong ~26B | 30/32 (0.938) | 23/32 (0.719) | 0/32 | 2/96 | ≈913 s |
| gpt-oss-20b | 20B MoE (~3.6B active) | 27/32 (0.844) | 24/32 (0.750) | 0/32 | 0/96 | 278 s |
| allam-2-7b | 7B dense | 16/32 (0.500) | 13/32 (0.406) | 0/32 | 0/96 | 334 s |

- babelea > raw holds for **all three readers** on ALL, and the
  bridge ordering (babelea ≫ raw = 0) holds for all three too —
  the structural effect is reader-independent in direction, while
  absolute accuracy scales with reader strength.
- The genuinely weak reader (allam, 7B) still answers half the
  questions from the pack and 0 without evidence, but its failure
  mode shifts from "missing evidence" to "extraction discipline":
  placeholder tokens, sentence echoes, distractor picks.

## Failure analysis — position / score correlation (2026-12-10)

Pack internals dumped by `examples/failure_analysis.rs`
(`bench/failure_analysis.jsonl`), correlated with all three reader
result files by `bench/analyze_failures.py` (full tables in
`bench/failure_analysis_summary.txt`).

### (a) direct / gpt-oss Snack picks — a tie decided by position

- Gold and distractor scores are **exactly tied** in all 8 questions
  (16.562 vs 16.562, diff 0.000): the query shares every scored token
  with both facts, so retrieval cannot separate them. Which one is
  retrieval rank 0 is decided by the content-hash id tie-break
  (gold in 5/8, Snack in 3/8) — effectively arbitrary.
- The two facts always land at the pack's two extremes: the
  first-selected at the head (pos 0), the second-selected moved to
  the **tail** (pos 59) by the pack presentation rule. Which one is
  selected first is decided by the greedy gain/cost ratio: Snack's
  fact is 7 tokens vs the gold fact's 7–8, so a 1-token cost
  difference flips the order.
- Weak readers answer **whatever is at the tail**: tail-object match
  7/8 (gpt-oss-20b) and **8/8 (allam-2-7b)**. The strong reader
  (inkling) matches the tail in only 4/8 — it answers the gold in
  7/8 regardless of position. So the direct failures are a
  **position (recency) effect on a score tie**, not a score-gap or
  proximity effect: the pair sits at opposite ends of the pack, as
  far apart as possible.

### (b) supersession / allam placeholder picks — dilution + pattern competition

- The gold fact is **retrieval rank 0 with the top score in all 8**
  (ratio 1.000). Retrieval and scoring are not the problem.
- But the gold fact sits at pack position 4 of 52–55, and the pack
  is heavily diluted: 27–32 facts share the token "works", and
  11–16 are *other people's* "{person} works City…" facts whose
  object tokens have exactly the answer's shape.
- allam's wrong answers: 5/8 are a City token carried by a mid-pack
  filler fact (carrier positions 34–39); 3/8 are a blended token
  (`CityS{i}`) that does not occur in the pack at all — a pattern
  completion from the many `…S{i}` / `CityB{i}` surfaces. Failure
  mode: **pattern competition under dilution**, not missing
  evidence and not head/tail position.

## Entity-typer fix — sentence-initial one-word names (library, 2026-12-10)

The bench workaround (two-word names) is no longer needed for the
subject key. General rules, no case-specific handling
(`src/entities.rs`):

- A lone capitalized word counts as an entity anywhere, including
  sentence-initially, unless it is itself a closed-class function
  word (`FUNCTION_WORDS`: determiners, pronouns, prepositions,
  auxiliaries, conjunctions). "Will" is exempt (common name
  component). Month names remain excluded.
- Leading run-opener function words are trimmed from capitalized
  runs (`RUN_TRIM_WORDS`: "Is Carol here?" -> Carol; "The Kyoto
  University ..." -> Kyoto University), without trimming
  name-capable words ("Will Smith" stays intact).

Tests: new population matrix (position x run length x role, plus
ordinary sentence starts that must not become entities) and an
ingest-level regression test (one-word name supersession now fires:
subject "Aria" for both facts). **38 tests pass (34 lib + 4
structure), probe numbers unchanged** (direct recall 1.000,
paraphrase 0.833 @100, bridge 0.562 @500 — identical to baseline).
Side effect on the bench corpus: re-exporting `prompts.jsonl` with
the fixed typer changes 4 of 96 rows (supersession-1/2/5/7 babelea
packs, via richer bridge surfaces); direct/bridge packs are
byte-identical.

## Container variants A/B (2026-12-10)

Prompt minimalism as a fixed direction; the A/B axis is the
**container**, not instruction wording. Variants are bench-only
(exporter `--variant`); library defaults are unchanged. The runner
system message was held constant across all variants (and matches
the earlier runs), so the user prompt / container is the variable.
Note the container mismatch this exposes: in V0/V1 the pack is
decoded text joined by the literal string `<|endoftext|>` — a
special token only for the o200k tokenizer; to the Groq readers it
is just an odd string.

- **V0** current: instruction + `Evidence:`/`Question:`/`Answer:`
  labels + delimiter-joined pack.
- **V1** minimal prompt (evidence + question only, no instruction,
  no labels) + current pack.
- **V2** minimal prompt + readable container: score floor (facts
  scoring >= 0.5 x top retrieve score; supersession packs shrink
  52–55 -> 13 facts, direct 60 -> 31), facts joined by newlines,
  retrieval rank-0 fact moved to the tail.
- **V3** V2 container + pattern completion: the prompt ends with a
  fact-shaped stub ("{P} likes", "{P} works in", "The drink served
  with {dish} is liked by") instead of a question.

24 questions (direct / supersession / bridge x 8) x 4 variants x
2 readers = 192 calls, Pi/Groq, same retry policy, **0 final
errors** (6–13 of every 24 rows still needed a retry). Files:
`bench/prompts_V*.jsonl`, `bench/results_var_*.jsonl`, scored by
`bench/score_variants.py`. Fresh V0 reproduces the earlier runs
exactly (gpt-oss 4/8, 8/8, 7/8; allam 5/8, 0/8, 3/8).

### gpt-oss-20b (reasoning_effort=low)

| variant | direct | supersession | bridge | ALL |
|---|---:|---:|---:|---:|
| V0 | 4/8 | 8/8 | 7/8 | 19/24 |
| V1 | 4/8 | 8/8 | 5/8 | 17/24 |
| V2 | **8/8** | 8/8 | 6/8 | **22/24** |
| V3 | 6/8 | 4/8 | 7/8 | 17/24 |

### allam-2-7b (7B)

| variant | direct | supersession | bridge | ALL |
|---|---:|---:|---:|---:|
| V0 | 5/8 | 0/8 | 3/8 | 8/24 |
| V1 | 2/8 | 0/8 | 1/8 | 3/24 |
| V2 | 4/8 | **8/8** | 2/8 | **14/24** |
| V3 | 2/8 | 7/8 | 2/8 | 11/24 |

### Failure-class movement (incorrect rows)

- **Placeholder failures (allam supersession, 8/8 rows in V0 and
  V1) drop to 0 in V2 and V3.** The floor removed the competing
  "works City…" filler facts; with only ~13 facts in the pack the
  7B reader finds the gold fact. This is the single largest
  container effect in the bench.
- **Distractor (Snack) failures**: gpt-oss direct 4 in V0/V1 ->
  **0 in V2** (direct 8/8). allam direct stays distractor-driven
  in V0–V2 (3/6/4), and V1 (prompt minimalism alone) makes allam
  *worse* everywhere: distractor 6/8 on direct, echo 6/8 on bridge.
  For the weakest reader the instruction + labels were scaffolding,
  not noise — minimalism only pays when the container changes
  with it (V2/V3 vs V1).
- **Echo failures grow under V3** (gpt-oss 6, allam 7 across
  categories): pattern completion removes the instruction to be
  brief, so answers continue into full sentences; on supersession
  for gpt-oss this *costs* accuracy (8/8 -> 4/8, all echo-class —
  the continuation often completes a different pattern than the
  gold fact's). For allam, V3 supersession still reaches 7/8
  because the stub matches the gold fact's own surface pattern.
- Bridge is best served by V0/V3 for gpt-oss (7/8) and is allam's
  weakest category in every variant (<= 3/8); neither the floor
  nor completion fixes bridge for the 7B reader.
- V2 is also the fastest variant for both readers (sum of
  per-call seconds roughly half of V0/V1) — shorter packs.

### Reading (candidates, not decisions)

- V2's container (score floor + newline joining + rank-0 at tail)
  is the strongest candidate measured: best ALL for both readers,
  eliminates the placeholder failure class, fixes gpt-oss direct,
  and halves latency. Its direct gain for gpt-oss is *not*
  explained by tail placement alone (rank 0 is the Snack fact in
  3/8 direct questions, yet direct is 8/8) — the floor + readable
  separation appears to let the reader use the whole pack.
- Prompt minimalism alone (V1) is a **negative** candidate for the
  weakest reader; do not adopt it without the container change.
- Pattern completion (V3) is reader-dependent: it transfers the
  burden to surface-pattern matching, which helps only when the
  stub matches the gold fact's pattern (allam supersession) and
  hurts when continuations drift (gpt-oss supersession, bridge
  echoes). Weaker candidate than V2.
