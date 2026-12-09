# Babelea Specification

Status: Draft v0.2 (2026-12-09). Design as v0.1 (§1–§7), with a
working Rust implementation of the write-time stages and the query
pipeline; implementation status and the draft rules it currently
encodes are recorded in §8. Items marked **Undecided** are open
questions, not settled design.

## 1. Purpose

Babelea is a knowledge layer one level above RAG. Conventional RAG stores
document chunks and leaves selection, interpretation, and contradiction
handling to the reader model at query time. Babelea performs that work at
write time with deterministic code, so that at query time the reader model
receives a small, fixed-budget pack of pre-resolved atomic facts.

The reader model is a replaceable component. The system must work with a
small model that has no RL training. All decisions that can be made
structurally — what to retrieve, how many rounds of expansion, which of
two conflicting facts is current — are made by the structure, never by
the reader.

Babelea is a component of the LLM, not a tool for human readers. Human
readability is not a design goal and is never a reason to choose one
format over another. Every format decision — storage, serialization,
delimiters, redundancy — is made solely for the reader model: token
economy, unambiguous boundaries, and alignment with the model's token
distribution.

## 2. Principles

1. **Write-time processing.** Atomization, entity typing, temporal
   normalization, deduplication, and supersession happen at ingest.
   Query time does selection and packing only.
2. **Two-layer storage.** Source text is preserved verbatim. Atomic facts
   derived from it are used for indexing and packing, and each fact
   carries a reference back to its verbatim source span. Distillation
   never replaces the source.
3. **Deterministic retrieval and packing.** Selection uses lexical
   scoring with surprisal-based term weighting and typed-term weights.
   Packing is submodular saturation under a fixed token budget: each
   additional fact from the same source or session yields diminishing
   gain. Identical inputs produce identical packs.
4. **Canonical serialization.** A given fact set always serializes to the
   same byte sequence: fixed field order, deterministic sort (score,
   date, id), no timestamps or random identifiers inside the pack.
   This maximizes prefix/KV cache reuse.
5. **Snapshot pinning.** One generation reads exactly one index
   snapshot. Updates switch snapshots atomically between generations.
6. **Reader contract.** The reader composes an answer from the pack. It
   does not decide what to search, whether evidence is sufficient, or
   which conflicting fact wins; superseded facts are not packed.
7. **Token-space storage.** The canonical store is token space: each
   fact is stored as a fixed token-ID block for the paired tokenizer,
   tokenized independently so its token sequence never changes with
   position or neighbours, and joined by delimiter tokens at pack time.
   Retrieval scoring, packing, and budget accounting all operate on
   token IDs, which makes the token budget exact rather than estimated.
   Human-readable text exists only at the ingest boundary, as source
   material. Because the store is a component of a specific LLM,
   tokenizer coupling is accepted by design.

## 3. Pipeline

```
ingest ──► atomize ──► resolve ──► supersede ──► index
                                                    │
query ──► retrieve ──► expand (bridge) ──► pack ──► serialize ──► reader
```

- **Atomize**: split source text into self-contained atomic facts
  (one claim each, no pronouns or context-dependent references).
- **Resolve**: convert relative dates to absolute dates; link entity
  mentions to typed entity records.
- **Supersede**: when a new fact contradicts an existing fact on the
  same subject, mark the old fact superseded with a validity interval
  (bi-temporal: valid time and record time are stored separately).
  Nothing is deleted.
- **Index**: hierarchical index over packs (see §6).
- **Retrieve**: deterministic lexical scoring against the query.
- **Expand**: one or more fixed rounds of bridge expansion over shared
  entities, for multi-hop questions. Round count and stopping rule are
  fixed by the structure.
- **Pack**: submodular saturation packing under the token budget.
  Decisive facts are placed at the head and tail of the pack, not the
  middle (position bias).
- **Serialize**: canonical form per §2.4. Evidence is placed after any
  static prefix (system text, schema, profile), so the static prefix
  remains cacheable.

## 4. Fact record (draft)

| Field | Meaning |
|---|---|
| `id` | Stable identifier, derived from content |
| `statement` | Atomic, self-contained claim |
| `entities` | Typed entity references (person, place, date, number, …) |
| `type` | Fact type, used for typed-term weighting |
| `valid_from` / `valid_to` | Validity interval of the claim |
| `recorded_at` | When the fact entered the store |
| `supersedes` / `superseded_by` | Supersession links |
| `source` | Pack reference + verbatim span in the source |
| `keywords` | Index surface: synonyms and paraphrases, added at write time |

## 5. Evidence format rules

Established by the design research (see repository notes):

- Atomic propositions over raw chunks: finer granularity improves
  recall at small budgets.
- Plain text / light Markdown over JSON: JSON costs roughly 34–38%
  more tokens for the same content and burdens small readers.
  Evidence may be structured; the reader's answer stays free-form.
- A dynamic evidence pack of ~500 tokens is below the minimum size of
  hosted prompt caches; cache the static prefix, append evidence last.
  On self-hosted inference, canonical serialization is what makes
  prefix reuse effective.

## 6. Capacity

The hierarchical index uses a fan-out of 60 entries per node.

| Depth | Packs | Body size (avg 2,800–4,000 chars/pack) |
|---|---|---|
| 3 levels | 216,000 | ~0.6–0.86 billion chars |
| 4 levels | 12,960,000 | ~36–52 billion chars |

Storage is not the binding constraint; selection precision is. Each
added level multiplies reach probability (p^depth) and thins the
discriminative power of top-level index entries. **Undecided:**
3 vs 4 levels.

## 7. Open questions (unverified)

1. Effect of fact delimiters alone on reader accuracy — no isolated
   measurement exists yet.
2. Per-session saturation as an isolated ablation.
3. Surprisal weighting vs BM25, head-to-head on memory benchmarks.
4. Admission criteria for the store: which statements qualify as
   facts, and how strict ingest must be as the store grows.
5. Whether derived artifacts (precomputed counts, resolved timelines,
   bridge edges) are stored as first-class records.
6. Evidence format freeze: the final pack format must be chosen by
   benchmarking the intended reader, not by preference.

## 8. Implementation status (v0.3)

Implemented in Rust (`src/`), all deterministic, sole external
dependency tiktoken-rs:

- **Tokenizer**: `Tokenizer` trait with two implementations —
  `O200kTokenizer` (o200k_base, facts encoded with `encode_ordinary`)
  and `NaiveTokenizer` (test/bring-up only). The trait also declares
  the pack delimiter token per binding (see the resolved delimiter
  rule below).
- **Normalize** (`normalize.rs`): full-width -> half-width, dates
  rewritten to the canonical `YYYY, Mon DD` form, long digit runs
  comma-grouped in threes.
- **Resolve** (`resolve.rs`): absolute dates (ISO, `YYYY/MM/DD`,
  `YYYY年M月D日`, English month-name forms, the canonical form) and
  relative dates (今日/昨日/明日/一昨日/明後日/先週/先月/去年/来年,
  N日前/N日後, today/yesterday/tomorrow) resolved against a base day
  via days-from-civil.
- **Entities** (`entities.rs`): rule-based typing v1 — dates, numbers,
  English capitalized-name runs, Japanese suffix patterns
  (さん/氏/先生, 県/市/区/町/村/駅, 株式会社/大学/学校).
- **Atomize** (`atomize.rs`): `SentenceAtomizer`, a mechanical
  sentence split with source spans. Multi-claim sentence splitting
  (LLM atomizer) is not implemented.
- **Ingest**: wires the stages above; `valid_from` is the first date
  in the statement; automatic supersession is active (draft rule
  below).
- **Query pipeline**: surprisal retrieval, one bridge-expansion round,
  submodular saturation packing, canonical serialization (skeleton,
  unchanged in v0.2).
- **CLI** (`babelea run <file> <query> [--budget N]`) and a recall
  probe (`examples/probe.rs`: synthetic corpus; direct, paraphrased,
  and bridge query sections with recall@budget and precision at
  100/250/500, plus bridge-expansion on/off recall).

Draft rules the implementation currently encodes (each also recorded
in the module's doc comments; none of these is a settled decision):

- Pack delimiter is declared by the tokenizer binding
  (`Tokenizer::delimiter`), not fixed by the serializer. Resolved:
  o200k_base uses its special token `<|endoftext|>` (199999) — facts
  are encoded with `encode_ordinary`, which never emits special
  tokens, so the delimiter cannot occur inside a fact block, and BPE
  never merges across a special token, so block concatenation cannot
  create boundary merges either. `NaiveTokenizer` uses id 0, which its
  own encoding never produces. (In v0.2 this was undecided: the
  serializer's fixed id 0 collided with o200k's real token "!".)
- Comma grouping applies to digit runs of length >= 5 only, and skips
  runs adjacent to `.` or an ASCII letter.
- Subject key = first entity surface in text order, else the
  statement's first whitespace-delimited token.
- Auto-supersession requires matching subject and kind, a resolved
  `valid_from` on both facts, and the new date not older than the old.
- 先月/去年/来年 shift by calendar months/years with day clamping
  (Mar 31 - 1 month = Feb 28/29; Feb 29 ± 1 year = Feb 28).
- Entity v1 heuristics: a lone sentence-initial capitalized English
  word is not an entity; Japanese entity stems stop at particle
  characters and at already-claimed entity spans, capped at 12 chars.
- Bridge facts enter packing at half the lowest seed score; pack
  saturation defaults to 0.7 per source pack.
