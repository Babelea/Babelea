# Babelea Specification

Status: Draft v0.8 (2026-12-11). Design as v0.1 (§1–§7), plus
checkpoint repacking and the relevance gate (§8), plus relational
facts and write-time derivation (§9; located-in propagation adopted
on measurement in §9.5, non-place composition in §9.6, derivation's
pack costs cut in §9.7, reader confirmed at the halved
packs in §9.8, the rest undecided),
plus pack-precision rules (§12.5), plus Japanese gate calibration,
interrogative-to-property mapping, next-task anchoring, and
per-entity pack-volume rules (§11.7, §12.6, §12.7), plus the cycle-9
stage-boundary budget reserve, spec-source retention, and harness
constant-preservation check (§12.9), plus the cycle-10 harness
literal/shape check (§12.10), plus the cycle-11 fresh-set
ladder measurement and extended harness check (§12.11), plus
the cycle-12 pack gold retention (§12.12) and cycle-13
element/component and rival harness flags with predicate-class
saturation (§12.13), plus cycle-14 shape-fact retention and a
third fresh task set (§12.14), plus the cycle-15 external
HotpotQA A/B (§12.15), plus cycle-16 pack gain length
exponent, surface folding, bridge-max and prose-regime floor
(§12.16), plus cycle-17 fact-level title field, prose anchor
weight and word-channel hybrid (§12.17), plus cycle-18
emergence coverage: held-out compositional set and derivation
algebra (§12.18), plus cycle-19 budget sweep and corpus-scale
decomposition of the cycle-15 loss (§12.19), plus cycle-20
candidate-flood selection: store-scale ramp for bridge
specificity, prose saturation and title dedupe (§12.20), plus
SWE AST facts and localization recall (§12.21), plus Python AST atomizer and localization recall (§12.22), plus
SWE-bench subset localization gate (§12.23), plus hybrid
facts+source pack and sphinx/sympy miss diagnosis (§12.24), plus
body-identifier mentions facts and named-symbol pin, measured
in-pack and adopted (§12.25), plus sphinx-type miss
countermeasures measured and rejected, word-channel seed
fusion priced, and the patch A/B's first paired readout
(§12.26), plus the production
library's Wikidata ingest (§11, batches 1–3
measured, patch-replacement model, temporal qualifiers placed since
batch 3, §11.6); implementation status and the draft rules it
currently encodes are recorded in §10. Items marked
**Undecided** are open questions, not settled design.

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
   A checkpoint repack (§8) is a new query: it pins a fresh snapshot,
   it never mutates the pack a generation is already reading.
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

8. **No pack is also a decision.** Babelea supplements a small
   reader's thin background knowledge; it is not the reader's only
   voice. When no stored fact is actually related to the query, a
   pack of weakly related facts is not supplementation but noise, so
   the structure packs nothing and the reader answers from its own
   knowledge (§8). Whether to pack at all is a structural decision,
   made by the same deterministic scoring as selection — never by
   the reader.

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
- **Gate**: if the top seed score is below the relevance threshold,
  the pack is empty (§8). Weakly related facts are not packed.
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

The record above expresses one kind of knowledge only: a state
assertion about a subject. Its limits, and the relational extension
under consideration, are in §9.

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

## 8. Checkpoint repacking and the relevance gate

### 8.1 Checkpoint repacking

A pack is not built once per task. For a developing task — code
being written stage by stage, a conversation moving across turns —
facts that only become necessary later (the specification of a
function the reader has just called, the concept behind a compiler
error) share no token with the initial request, so a pack built from
that request alone can never contain them.

The structure therefore re-packs at checkpoints it defines:

- **stage boundaries** — one stage of a multi-stage task finishes,
  the next begins;
- **turn boundaries** — a new conversational turn starts;
- **error events** — a compiler, test runner, or tool reports an
  error.

The repack query is built deterministically from the current state,
never from the reader's intent or judgement:

```
query = original request
      + identifier keys mechanically extracted from state texts
        (code written so far, error logs, tool output)
      + the next task item, verbatim
```

Key extraction is a fixed character-level rule: identifier runs,
snake_case / camelCase decomposition, a closed keyword list, error
codes (`E0382`) included. No model is consulted, and the reader
never searches or re-searches mid-generation — the principle of §2.6
is unchanged. Each repack is an ordinary query (retrieve → gate →
expand → pack) against a fresh snapshot (§2.5).

### 8.2 Relevance gate

At pack time, if the top seed score is below a threshold
(`PackConfig::min_top_score`), the pack is empty: no evidence is
handed to the reader, and the reader answers from its own knowledge.
Knowledge that does not actually match the query is not
supplementation; for a small reader it is noise that competes with
the answer. Deciding not to pack is a structural decision (§2.8).

Calibration of the default threshold (3.0), measured 2026-12-10
with `examples/score_distribution.rs` (naive tokenizer; reproducible):

| Corpus | Query class | Top seed score |
|---|---|---|
| Probe corpus, 1,219 facts | relevant, direct | 9.53 |
| Probe corpus, 1,219 facts | relevant, paraphrased (entity token only) | 5.86 |
| Probe corpus, 1,219 facts | relevant, bridge seed | 14.92 |
| Probe corpus, 1,219 facts | weak (generic tokens only), n=5 | 0.55–9.33 (median 2.90; the 9.33 case is function-word-only, see below) |
| Probe corpus, 1,219 facts | unrelated (no shared token) | 0.00 |
| Coding corpus, 56 facts | relevant repack queries | ≥ 9.62 |
| Coding corpus, 56 facts | unrelated state text | 0.14 |

Known limits, measured not hypothetical:

- The gate is a floor, not a relevance guarantee. A weak query can
  exceed the threshold when its generic words are rare in the store:
  in the synthetic probe corpus, "the with" scores 9.33 because
  function words occur only in bridge-seed facts there. In natural
  corpora such words have high document frequency and low surprisal,
  but the failure mode exists wherever vocabulary distribution is
  skewed.
- Score scale depends on store size (surprisal ceiling is log2(N))
  and on the tokenizer. The threshold is a parameter: recalibrate
  per store with the score-distribution example before relying on
  the default, especially for very small stores.

Recalibration for the production store (2026-12-10, batch 1;
`examples/production_gate.rs`, o200k, 5,832 active facts). The
failure recorded in §11.4 was measured precisely: unrelated
queries reach *ranking* scores of 10.27–14.22 — above every
relevant minimum — because a single rare shared token (" I",
matched against "World War I") contributes its full surprisal.
No threshold on the ranking score separates those hits from
relevant ones, so the gate's evidence measure changed, in two
steps:

1. **Content score.** The gate scores candidates by shared
   *content tokens* only: a token whose decoded text, trimmed and
   lowercased, has at least two characters and is not on a closed
   function-word list (articles, pronouns, prepositions,
   auxiliaries, conjunctions, interrogatives). Function-word and
   one-character overlap contributes nothing. On the production
   store this alone drops 8 of 10 unrelated test queries to a
   content score of 0.00; relevant queries measure 8.06–14.81
   (median 12.96), so the 3.0 threshold stands, now with production
   margin.
2. **Evidence condition.** The remaining two unrelated queries
   reached content scores of 12.59 through a *single* generic
   content token with df 1 ("good" in "Wikipedia is a digital
   public good."; "score" in "film score composer"). A candidate
   therefore qualifies only if it shares at least two distinct
   content tokens with the query, or at least one shared content
   token that belongs to one of the fact's typed entities (a lone
   entity name is a specific anchor — this keeps the synthetic
   paraphrase case, which shares only the entity token, passing).
   With both steps, unrelated packs leaked 0/10 on the production
   store and all 14 relevant queries still pack.

On the naive test tokenizer every token classifies as content
(decode is a placeholder), so synthetic-corpus behaviour is
unchanged: probe and repack-demo results are identical before and
after the recalibration.

## 9. Relational facts and write-time derivation (located-in adopted, §9.5; non-place composition adopted, §9.6; pack costs cut, §9.7; rest undecided)

### 9.1 The limitation of the current representation

The current fact model (§4) expresses exactly one shape of
knowledge: **subject = current value**. A statement asserts the
present state of a subject, and supersession chains successive
values of that state over time. That is enough to *cite* knowledge —
a pack can quote the current value of anything — but it has no
extensibility: facts cannot be combined into conclusions that no
single stored fact states.

Missing entirely are relational shapes:

- **classification** — X is a Y (is-a), so what holds of Y should
  hold of X;
- **composition** — X is part of Y (part-of), so facts about Y's
  parts and the whole interact;
- **dependency** — X depends on Y (depends-on), so a change or a
  failure propagates along a chain;
- **procedure** — an ordered sequence of steps with an outcome;
- **condition** — a claim that holds only under a stated condition,
  including branching.

With state facts only, every multi-step conclusion must be produced
by the reader at query time — exactly the work Babelea exists to
take away from a small reader. A store that can only be quoted can
supplement recall; it cannot extend what the reader can conclude.

### 9.2 Direction: typed relations (candidates, not a decision)

Facts would gain typed relation edges between entities (or between
facts), with the relation type drawn from a closed set. Candidates
for the initial set, **undecided** — which types enter first, and
whether all of them should, is an open decision:

| Candidate type | Shape | What it buys |
|---|---|---|
| `is-a` | entity → class | attribute inheritance (§9.3) |
| `part-of` | entity → entity | whole/part fact interaction, transitive closure |
| `depends-on` | entity → entity | change/failure propagation chains |
| `procedure-step` | fact → fact, ordered | multi-step tasks cited as a unit |
| `condition` | fact → condition | conditional and branching claims |

Evaluation axes for choosing the first set (to be applied when the
decision is made, not pre-judged here):

- **Derivation yield**: how many useful derived facts per stored
  relation — the type must earn its storage.
- **Write-time extractability**: can the relation be typed by
  deterministic rules at ingest, like entity typing today, or does
  it need judgement the pipeline does not have?
- **Closure cost**: size of the materialized closure per added
  relation, against the capacity analysis of §6.
- **Reader gain**: does the derived form measurably change small
  reader accuracy (the §8.2 measurement style applies)?
- **Supersession interaction**: how a superseded premise retracts
  or re-derives its conclusions (see §9.3).

### 9.3 Write-time derivation (materialization)

Whichever relation types are adopted, derivation follows the core
principle of §2.1: **work happens at write time, never in the
reader**. Conclusions that follow deterministically from stored
relations are computed by the structure at ingest and stored as
first-class atomic facts, indistinguishable in the pack from
directly ingested facts:

- **Inheritance**: if `X is-a Y` and `Y has attribute A`, the
  derived fact `X has attribute A` is materialized at ingest.
- **Transitive closure**: `part-of` and `depends-on` chains are
  closed at ingest (`A part-of B`, `B part-of C` ⇒ materialize
  `A part-of C`), bounded by a fixed depth or closure budget set by
  the structure.
- **Provenance**: a derived fact records the facts and relation
  edges it was derived from. When a premise is superseded, its
  derived facts are retracted or re-derived in the same ingest
  transaction — a derived fact never outlives a dead premise.
- **No query-time inference**: the reader receives derived facts in
  the pack and quotes them like any other fact. It is never asked
  to traverse a relation, apply inheritance, or chain steps itself.

Costs are acknowledged, not waved away: materialization multiplies
store size by the closure factor, and retraction makes ingest
non-append-only for the derived subset. Both are write-time costs,
paid once, in exchange for zero inference burden at query time —
the same trade the rest of Babelea already makes.

### 9.4 Relation to bridge expansion

Bridge expansion (§3) and derivation are the same instinct at
different times, and they must not be confused:

| | Bridge expansion | Write-time derivation |
|---|---|---|
| When | query time | ingest time |
| What | finds stored facts sharing an entity with a seed fact | creates new facts from stored relations |
| Depth | one hop, fixed | multi-step closure, fixed bound |
| Output | existing facts enter the pack | derived facts exist in the store before any query |
| Reader burden | none (facts are quoted) | none (facts are quoted) |

Bridge expansion stays as it is: a retrieval mechanism over what
exists. Derivation changes what exists. If a conclusion can be
materialized, it should not be left for bridge expansion plus
reader inference to reconstruct per query.

### 9.5 Cycle 5: located-in propagation adopted, measured (2026-12-11)

The first relation type is adopted on measurement, not on the
candidate table's plausibility. The measurement set
(`examples/two_hop.rs`) is 20 questions no single stored fact
answers, built from batch-3 chains verified in the store
(born/died/headquartered-in ∘ located-in country ×9,
located-in ∘ located-in region ×3, citizen-of ∘ capital ×3,
created-by ∘ born-in ×3, country-of-origin ∘ capital ×2).
Reach = pack contains both chain facts, or one answer fact
stating the conclusion. Before (reproduced exactly with
`BABELEA_DERIVE=0`): **reach 0/20**. Chain 1 packed 19/20;
chain 2 was a candidate but not packed in 17/20 — bridge
expansion reaches the second fact, the pack's floors cut it —
and not a candidate in 3/20, where the located-in premise had
been superseded by a newer region edge ("London is located in
United Kingdom (from 1922)" superseded by "…in Greater London
(from 1965)"): multi-granularity containment was being read as
succession. The recorded Einstein two-hop failure is a
different shape: the premise does not exist (Ulm has no
located-in fact in batch 3), so no derivation can fix it.

Candidate yields on batch 3 (current-validity chains): pure
located-in transitivity is nearly empty (P131∘P131 with no
direct fact: 13 chains; to a country: 3, all label collisions)
because P17 usually states the country directly. Is-a
transitivity is large but unsound (P31∘P31: 2,061 current
chains concluding e.g. "France is an administrative territorial
entity type" — instance-of is not subclass-of, and the batch
has no P279; attribute inheritance has almost nothing to
inherit, P31∘P17 is 10 chains over 1 subject). Depends-on has
no extractable property in the batch. What is large, sound,
and extractable is located-in as the second hop of a
place-valued relation: born-in-country 152 distinct subjects,
died-in-country 171, headquartered-in-country 29.

Adopted rule (`src/derive.rs`): a place-valued fact
`A <kind> Y` (born-in, died-in, headquartered-in, located-in —
typed at ingest by the closed frame set, cross-checked against
registered predicate ids when present) composed with
`Y located-in Z` materializes `A <kind> Z` at ingest, closing
to depth 3. Conditions: both premises active, surfaces match
exactly, both validity intervals cover the ingest day (current
conclusions only — a historical located-in edge derives
nothing, so no "born in Byzantine Empire"), the conclusion not
already stated directly, no self-located place premise, and no
same-name administrative wrapper for born/died/headquartered
("born in Grand Paris" — 201 such facts crowded the Paris band
and pushed its gold out; located-in keeps wrappers, the
province answer). Provenance is alternative premise sets
(`Fact::derived_from`); a superseded or patch-removed premise
prunes its paths in the same operation, a conclusion with no
standing path is retracted cascading, and patch removal
re-derives conclusions a removed direct fact was blocking, so
patched and fresh stores match exactly (below). Relation-typed
facts of the same kind with different objects never supersede
each other (multi-valued containment). Derived facts inherit
the premises' alias and predicate registrations, so Japanese
queries reach them as they reach their premises. The reader
still only quotes.

After: **reach 12/20, answer fact in pack 12/20** — every
place-propagation category (born 4/4, died 2/2, headquartered
3/3, located-transitive 3/3); citizen-capital, creator-
birthplace, and origin-capital stay 0/8, chain 2 still
candidate-not-packed. Those are composition of two non-place
relations; no single relation type covers them, and they are
the next candidate, still undecided. Store: 19,844 → 20,485
facts (+641 derived, +3.2%; by kind born 246 / died 286 /
headquartered 46 / located 63, depth 1: 610, depth 2: 31),
active 19,367 → 20,321 (derived plus revived located-in
edges). Ingest rate unchanged within noise (~11.5k statements/s
both ways, median of 3). A country-only variant (born/died/
headquartered through P17 only) was measured and rejected:
511 derived, reach 11/20 — it loses a conclusion to a
duplicate statement registered once as P17 and once as P131,
and region conclusions are the located-transitive answers'
siblings, not noise.

Invariance, same binary: Japanese gold 30/30, predicate-less
22/22, Japanese leak 0/24, English gate leak 0/10, English
predicate-less gold 5/6 (unchanged; 4/6 before the wrapper
rule), production precision gold 15/16 with related precision
0.970 → 0.967 and average pack 18.9 facts/215 tok → 19.2/222,
probe direct/paraphrased/bridge recall unchanged (bridge
1.000 at 100/250/500), patch replacement batch 2 → 3 exact
(patched = fresh on every count, 20,485 facts; the first
implementation lost all 660 derived facts to old-patch filing,
then 20 to blocked conclusions and self-supporting provenance
— all three fixed above), tests 91/91 (81 + 10 new). One
adjacent fix: gate entity evidence now survives the BPE
boundary (sentence-initial "Napoleon" vs mid-query " Napoleon"
shared no token, so the gate emptied a pack whose gold fact
was the top seed); no leak change on any set.

Still undecided: is-a (needs P279 or a soundness rule),
depends-on (needs an extractable source), procedure, and
condition. Non-place composition (citizen/creator/origin ∘
attribute) — the measured 0/8 above is its case — was taken in
cycle 6 (§9.6) with a quotable statement form and a closure
bound.

### 9.6 Cycle 6: non-place composition adopted, measured (2026-12-11)

The remaining 0/8 of §9.5 is composition of two non-place
relations. Before adopting anything, the mass-production risk
was counted on batch 3 at statement level. Naive materialization
of every chain: citizen∘capital 1,102 chains / 987 distinct
conclusions (max 18 for one subject), origin∘capital 127/122,
creator∘born 13/13 — 1,122 distinct conclusions, +5.7% of the
no-derivation store, most of them historical (every wartime
capital of France minted per French citizen). Restricting both
premises to validity covering the ingest day (the §9.5
current-conclusions rule) cuts this to 366/346, 47/47, 13/13 —
406 distinct, max 6 per subject. In the actual store,
superseded premises remove 25 more: **381 conclusions**
(citizen 324, origin 44, creator 13).

Adopted rule (`src/derive.rs::compose_pair`): a closed set of
exactly three typed two-hop patterns, each with a fixed
conclusion template that names the intermediate entity, so the
reader quotes a statement that states why it holds:

- citizen-of ∘ capital ⇒ "X is a citizen of Y, whose capital
  is Z."
- country-of-origin ∘ capital ⇒ "The country of origin of X
  is Y, whose capital is Z."
- created-by ∘ born-in ⇒ "Y, a creator of X, was born in Z."
  ("a creator": multi-creator works mint one conclusion per
  creator, 13 conclusions over 10 works.)

Closure bound, designed before implementation: both premises
direct facts only (derivation depth 0 — a derived
born-in-country fact never feeds creator composition), both
active with validity covering the ingest day, exact surface
match at the intermediate entity, conclusion not already stated
directly (duplicate paths merge provenance, as §9.5). The
conclusion is terminal — it carries no relation edge, so it
cannot compose further or be lifted by located-in propagation;
depth is exactly 1 and the count is bounded by the three
patterns' premise-pair count. No per-subject cap is imposed: a
cap's selection would depend on ingest order and break
patch-replacement equivalence, and the measured maximum is 6.
Citizen∘located-in ("citizen of Europe") is not in the set and
mints nothing (tested). The four new relation kinds (citizen-of
P27, capital P36, created-by P170, country-of-origin P495) are
typed at ingest by the closed frame set, capital/origin by
their inverted prefix forms, cross-checked against registered
predicate ids; place-valued frames keep priority, so no
previously typed fact changes type. The multi-valued
supersession exemption stays place-valued only — a capital
succession supersedes the old capital and its conclusions are
retracted and re-composed in the same ingest step (tested).
Predicate registrations follow the first premise only, and
alias registrations carry over for the question-side entity X
only; both restrictions were measured, below.
`BABELEA_COMPOSE=0` reproduces cycle-5 packs exactly with the
same binary (verified byte-identical two-hop output).

After: **two-hop reach 12/20 → 20/20, answer fact in pack
20/20** (citizen-capital 3/3, creator-birthplace 3/3,
origin-capital 2/2; the place categories unchanged). Store
20,485 → 20,866 facts (+381, +1.9%; active 20,321 → 20,702;
derived total 1,022), ingest rate unchanged within noise
(~10k statements/s both ways, median of 3). Two-hop average
pack 11.6 facts/134 tok → 14.9/190.

Invariance, same binary: Japanese gold 30/30, predicate-less
22/22, Japanese leak 0/24, English gate leak 0/10, production
precision gold 15/16 with related precision 0.967 → 0.979 and
average pack 19.2 facts/222 tok → 20.7/246, Japanese relevant
average pack 26.1/277 → 26.2/278, probe recall identical,
patch replacement batch 2 → 3 exact (patched = fresh on every
count, 20,866 facts), tests 99/99 (91 + 8 new). One measured
cost: English predicate-less gold 5/6 → 4/6 ("Where is
Paris?" — its gold was the historical "Paris is located in
Kingdom of France" fact, priced out by entity-degree dilution
from conclusions mentioning Paris; the pack still contains
"The capital of France is Paris" and citizen-capital
conclusions, so the answer is in the pack, the gold substring
is not). Two variants were measured and rejected: unioning
both premises' predicate registrations put the 首都 registration
on all 324 citizen conclusions and pushed the Odisha-capital
gold out (Japanese gold 29/30, average pack 28.3/355); and
excluding derived facts from index document frequencies and
bridge entity degree — principled, but English predicate-less
fell to 3/6 and packs grew, so statistics still count derived
facts.

Reader check (the small-pack confirmation left from cycle 4):
17 production/Japanese/two-hop questions exported by
`examples/reader_pack_export.rs` (production default pack,
relevant average 22.8 facts/277 tok, median 242), answered by
gpt-oss-20b via Groq on the Pi, reasoning_effort=low,
temperature 0: **16/16 relevant correct**, including the four
two-hop questions quoting composition conclusions; the
unrelated question packed empty and the reader returned an
empty answer rather than inventing one
(`bench/reader_prompts_cycle6.jsonl`,
`bench/reader_results_cycle6.jsonl`).

Still undecided: is-a, depends-on, procedure, condition, and
any composition pattern beyond the closed three — each new
pattern needs its own chain count and quotable template first,
as this one did.

### 9.7 Cycle 7: cutting derivation's pack costs — subject-scoped exemption, anchor parity, derived discount (2026-12-11)

Cycle 6 left two measured costs: capital-query packs filled
the budget (France 37 facts / 498 tok, Japan 38 / 496, Germany
34 / 479, Italy 25 / 393; production average 20.7 facts /
246 tok), and English predicate-less gold fell 5/6 → 4/6
("Where is Paris?"). Diagnosis first, because both costs
turned out to be exemption/scoring shapes, not derivation
volume. On the France capital pack, 19 of 37 facts (288 of
498 tok) are derived conclusions: a citizen∘capital
conclusion's predicate signature embeds its second relation
word ("is a citizen of whose capital is"), so every such
conclusion carries predicate evidence for a capital query and
claims the cycle-4 exemption — the marginal-gain floor, the
volume rule's only stopping condition, never applies to the
band. The origin-capital two-hop pack is the same shape
extreme: 29 of 30 facts are origin conclusions (486 tok).
For Paris, the gold fact is not priced out by bridge degree:
Paris's entity degree is 93 active facts (62 direct, 31
derived), specificity 0.544, and counting degree over direct
facts only raises it to 0.585 — bridge score 9.88 → 10.62
against a 15.36 relative floor, still far under. The gold
fact is crowded out of the top-64 seeds: 31 derived
conclusions mentioning Paris mid-sentence sit at 24.72,
while the direct subject fact ("Paris is located in France
(from 1944)") is priced a third below the object-mention
band — the query's mid-sentence token form (" Paris") is not
in its sentence-initial block, so the plain score counts the
anchor zero times and it earns only the (ANCHOR_WEIGHT − 1)
bonus where an object-mention fact earns plain + bonus =
ANCHOR_WEIGHT times. The gold is a current fact, not the
historical Kingdom-of-France fact §9.6 named; the pack
contained the answer ("The capital of France is Paris") but
not the located-in statement, and the gold definition stands.

Candidates were swept on one measurement
(`examples/cycle7_sweep.rs`: production precision 16,
two-hop answer-in-pack 20, Japanese gold 30 / predicate-less
22 / leaks 24, English predicate-less 6 / leaks 10; the base
row reproduces cycle 6 exactly). Selected rows (production
average tok / capital-4 average tok / two-hop tok / Japanese
average tok, gold sets in the text):

| candidate | prod | capital | 2-hop | JA | verdict |
|---|---|---|---|---|---|
| base (cycle 6) | 246 | 466 | 190 | 278 | EN predicate-less 4/6 |
| derived facts lose exemption | 216 | 359 | 141 | 276 | **rejected**: two-hop 16/20 |
| subject-scoped exemption (strict) | 211 | 333 | 140 | 109 | JA gold 29/30 (Odisha) |
| derived seed discount 0.65 alone | 215 | 372 | 145 | 278 | Paris back, two-hop 19/20 |
| derived pack-gain discount 0.65 | 236 | 457 | 179 | 278 | rejected: exemption bypasses gain |
| derived-only relative floor 0.90 | 237 | 464 | 141 | 278 | rejected: band scores near gold |
| predicate saturation 0.30 | 238 | 452 | 188 | 277 | rejected: exempt band ignores it |
| entity saturation 0.90 | 166 | 410 | 155 | 244 | rejected: probe knee is 0.98 (§12.7) |
| bridge degree direct-only | 275 | 474 | 207 | 287 | rejected: related precision 0.866 |
| direct-first tie-break / tie-inclusive seeds | 245 / 247 | 466 / 474 | 190 | 278 / 277 | rejected: band is not tied, it is above |
| anchor parity alone | 247 | 406 | 192 | 279 | EN predicate-less 6/6, related 0.994 |
| subject-scoped (partial alias) + parity | 199 | 219 | 142 | 115 | all gold sets full |
| **+ derived seed discount 0.70** | **185** | **187** | **142** | **116** | **adopted** |

**Rules adopted** (general, no case keying):

1. **Subject-scoped predicate-evidence exemption**
   (`PackConfig::predicate_exempt_requires_subject_anchor`,
   default on): the cycle-4 exemption additionally requires
   the fact's subject to be named in the query — subject
   surface at a word boundary, a whole registered alias of
   the subject entity in the query tokens, or a partial
   alias match preserving its first and last tokens
   (transliteration variants: オディシャ州 in the query
   against the registered オリッサ州; the strict form lost
   exactly that gold, 29/30, and a plain two-token overlap
   re-exempted band facts sharing common kana, Japanese
   average 149 tok against 115). The query asks for a
   relation *of* its subject entity; object-mention band
   facts ("X is a prefectural capital of Japan", "Y died in
   Paris", citizen conclusions on a capital query) return to
   the volume rules. Derived facts keep the exemption when
   subject-anchored — closing it to derived facts outright
   was the rejected row above, because two-hop answer facts
   are derived by construction and selected late from their
   premise band.
2. **Anchor parity** (`retrieve::score_with_anchors`): a
   matched anchor's tokens count ANCHOR_WEIGHT times in
   total, topped up by whatever the plain score already
   counted of them, so sentence-initial subject facts are
   not priced a third below object-mention facts by a BPE
   boundary. Alone it restores English predicate-less gold
   4/6 → 6/6 (Paris, and the pre-existing "Who created
   Wikipedia?" miss — the same subject-initial shape) and
   lifts related precision 0.979 → 0.994.
3. **Derived seed-score discount**
   (`retrieve::DERIVED_SCORE_DISCOUNT = 0.70`): a conclusion
   restating its premises is second-hand evidence, priced
   like the bridge hop. The plateau with rules 1–2 is
   0.65–0.75 (production 185–186 tok, capital 187–191, all
   gold sets unchanged); at 0.60 a two-hop answer falls
   under the 0.55 relative floor (reach 19/20) and at 0.50
   most do (4/20), so the discount must stay above the floor
   with margin — 0.70 is the plateau's centre. Seed scores
   only; bridge facts are unchanged from the measured form.

**Before/after, same measurements** (before reproduced
exactly with the same binary:
`BABELEA_ANCHOR_PARITY=0 BABELEA_DERIVED_DISCOUNT=1
BABELEA_SUBJECT_EXEMPT=0`):

| measurement | before | after |
|---|---|---|
| Production precision gold / related precision | 15/16, 0.979 | 15/16, **0.992** |
| Production average pack | 20.7 facts / 246 tok | **16.1 / 185** |
| Capital packs FR / DE / JP / IT (tok) | 498 / 479 / 496 / 393 | **234 / 174 / 209 / 131** |
| Two-hop reach / answer in pack, average | 20/20, 14.9 / 190 | 20/20, **11.9 / 142** |
| Origin-capital pack (pizza) | 30 facts / 486 tok | **2 / 25** |
| JA relevant gold / average pack | 30/30, 26.2 / 278 | 30/30, **9.9 / 116** |
| JA predicate-less gold / average | 22/22, 21.5 / 241 | 22/22, **17.6 / 209** |
| JA unrelated leaks | 0/24 | 0/24 |
| EN predicate-less gold / average | 4/6, 20.3 / 249 | **6/6, 15.8 / 192** |
| EN relevant / unrelated leaks | 14/14 (22.6 / 270), 0/10 | 14/14 (**17.0 / 193**), 0/10 |
| Reader export, relevant average, gold in pack | 22.8 / 277, 16/16 | **12.1 / 143**, 16/16 |
| Probe direct / paraphrased / bridge recall | 1.000 / 0.833·1.000·1.000 / 1.000 | identical |
| Coding stage-1 packs | 106 facts / 2,343 tok | identical fact sets (order/scores move) |
| Patch replacement batch 2 → 3 | exact, 20,866 facts | exact, 20,866 facts |
| Test suite | 99 tests | 102 tests, all passing |

One cost moved the other way and is recorded: parity raises
subject-band scores generally, so person packs grew
(Einstein-born 14 facts / 134 tok → 21 / 253) even as the
production average fell — the subject band is now priced as
evidence, and the volume rules cut it only at the entity
saturation knee. Stronger entity saturation on top of the
adopted rules (0.95: production 130 tok, Japanese 88) was
measured and rejected: two-hop 19/20 and English
predicate-less 5/6, before the probe knee even binds. The
reader was not rerun this cycle; the export's gold facts are
all in pack at roughly half the cycle-6 token count, and a
reader check at ~143-token relevant packs is the next
confirmation, with person-subject band volume behind it.

### 9.8 Cycle 8: reader confirmation at the halved packs (2026-12-11)

The cycle-6 reader set (17 questions: English production 6,
Japanese 6, two-hop 4, unrelated 1; `reader_pack_export` on the
batch-3 store, V0 container) rerun unchanged under the cycle-7
pack rules, same reader and settings (gpt-oss-20b via Groq on
the Pi, reasoning_effort=low, temperature 0;
`bench/reader_prompts_cycle8.jsonl`,
`bench/reader_results_cycle8.jsonl`, runner
`bench/run_groq_reader_on_pi.py` — the cycle-6 runner with
parameterized paths, conditions identical):

| measurement | cycle 6 | cycle 8 |
|---|---|---|
| Relevant correct | 16/16 | **16/16** |
| Relevant average pack | 22.8 facts / 277 tok | **12.1 / 143** |
| Average prompt tokens (reader usage) | 510 | **323** |
| Unrelated (cake) | empty pack, empty answer | identical |
| Answers vs cycle 6 | — | identical, 17/17 |

No question regressed, so there is no pack breakdown to
diagnose; the two person-subject packs that grew in §9.7
(Einstein-born, Marx-born — 19 facts / 182–226 tok) still
answer correctly. The halved pack is reader-neutral on this
set: the volume cut in cycles 4–7 removed band facts the
reader was not using. n=16 relevant, one reader, temperature
0 — this confirms no regression at ~143-token packs, it does
not measure a reader benefit from smaller packs.

## 10. Implementation status (v0.4)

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
- **Checkpoint repacking** (`repack.rs`, §8.1): `RepackRequest`
  (original request, state texts, next task item, checkpoint kind),
  deterministic `extract_keys` (identifier runs, snake_case /
  camelCase decomposition, closed keyword list, error codes), and
  `repack`, which runs the ordinary query pipeline for the built
  query. Demo: `examples/repack_demo.rs` (below).
- **Relevance gate** (§8.2): `PackConfig::min_top_score`, default
  3.0 (`pack::DEFAULT_MIN_TOP_SCORE`); implemented inside `pack`, so
  every caller (CLI, `answer_query`, `repack`) is gated. 0.0
  disables it; the historical bench exports set 0.0 explicitly to
  reproduce their packs exactly. Calibration measurement:
  `examples/score_distribution.rs`.

Measured verification of §8 (2026-12-10, `examples/repack_demo.rs`,
naive tokenizer, 56-fact coding corpus, saturation off):

- Initial request only ("make a simple platformer game"): pack of 5
  generic facts; the `check_aabb_collision` and `apply_gravity`
  facts are absent (0/2 target facts) — they share no token with
  the request.
- Stage-boundary repack (state = code calling
  `check_aabb_collision` / `take_damage`): the collision fact is
  packed (top seed score 11.62).
- Error repack (state = `error[E0382]: borrow of moved value:
  velocity_y`): the `apply_gravity` fact is packed (top seed
  score 9.62).
- Unrelated turn (git operations; top seed score 0.14): gate on →
  pack is empty (0 facts, 0 tokens); gate off → 51 weak facts /
  417 tokens of noise are packed.
- The pre-existing probe is unchanged under the default gate:
  direct recall 1.000, paraphrased 0.833 / 1.000 / 1.000, bridge
  (on) 0.000 / 0.000 / 0.562 at budgets 100 / 250 / 500.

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
- Auto-supersession requires matching subject, predicate signature,
  and kind, a resolved `valid_from` on both facts, and the new date
  not older than the old. The predicate signature is the statement's
  frame words — everything except entity and date spans, lowercased
  and punctuation-trimmed ("was born on" ≠ "died on"); it was added
  after batch 1 showed cross-predicate supersession (§11.4).
- 先月/去年/来年 shift by calendar months/years with day clamping
  (Mar 31 - 1 month = Feb 28/29; Feb 29 ± 1 year = Feb 28).
- Entity v1 heuristics: a lone sentence-initial capitalized English
  word is an entity unless it is a closed-class function word
  (determiner / pronoun / preposition / auxiliary / conjunction);
  Japanese entity stems stop at particle
  characters and at already-claimed entity spans, capped at 12 chars.
- Bridge facts enter packing at half the lowest seed score; pack
  saturation defaults to 0.7 per source pack. (Superseded by
  §12.5: bridge facts are specificity-scored, saturation is keyed
  by predicate signature, retrieval is anchor-weighted, and
  packing stops at a relative score floor.)
- §9 (relational facts, write-time derivation): located-in
  propagation (§9.5, cycle 5) and non-place composition
  (§9.6, cycle 6) are implemented and adopted — typed relation
  edges on facts (`Fact::relation`, closed frame set),
  derivation at ingest with provenance and retraction
  (`src/derive.rs`), place-valued multi-valued supersession
  exemption. Is-a, depends-on, procedure, and condition
  remain design-only and undecided.
- **Production ingest** (§11): `tools/wikidata_fetch.py` (selection,
  fetch, conversion) and `examples/production_ingest.rs` (ingest
  measurement and sample packs over the converted statements).
- Explicit validity (§11.6): a trailing parenthesized clause in the
  statement — `(from A to B)`, `(from A)`, `(until B)`, `(on P)`,
  dates at year / month / day precision — is parsed at ingest into
  `valid_from`/`valid_to` (start resolves to the period's first
  day, end to its last) and marks the fact `validity_explicit`.
  The clause's span is excluded from the predicate signature.
- Supersession exceptions (§11.6): between two explicit-interval
  facts, supersession never fires when the intervals are disjoint,
  nor when the incoming interval is a bounded exception contained
  in the old fact's span. Partial overlaps that are neither
  resolve by the ordinary succession rule.
- Pack validity priority (§11.6): `PackConfig.reference_day`
  (default `None`, the pre-existing behaviour). When set, a
  candidate whose stated interval misses the day is shadowed by a
  currently-valid sibling value of the same assertion (same
  subject + predicate signature): shadowed candidates pack only
  with leftover budget, and a selected shadowing value leads the
  presentation order.
- Cross-lingual aliases (§11.7): `RawFact::aliases` and
  `ingest_with_aliases` register write-time alias tokens into a
  fact's index surface and the named entity's token ids (blocks,
  ids, and budget costs unchanged); for the production library
  the aliases are entities' Japanese labels/aliases/article
  titles and the batch properties' Japanese labels, carried in an
  `aliases.jsonl` sidecar next to `statements.txt`.
  `retrieve::is_content_token` treats a single CJK character as a
  content token (a script rule, not a length rule).
- Japanese gate calibration (§11.7, cycle 3): Japanese particles
  and orthographic fragments are function tokens, not content;
  property-id alias registrations are kept per fact as predicate
  token sequences (`Fact::predicate_token_seqs`), and for a CJK
  query a candidate carrying CJK predicate surfaces qualifies
  only with whole-predicate-word evidence plus entity evidence.
  Query anchors include katakana/kanji runs, and anchor matching
  is structural (block-contiguous, or whole registered alias /
  predicate sequence — never sequence-matching over the surface
  token bag). Possessive mentions extract the plain entity
  ("Newton's" -> Newton). The top-scored candidate is always
  packed first. Checkpoint repack anchors include the next task
  item's structured identifiers and content words (§12.6).
- Interrogative-to-property mapping (§11.7, cycle 4): property-id
  registrations are also kept as ids (`Fact::predicate_ids`), and
  a closed table maps interrogative / relation-class expressions
  （どこ/いつ/誰/何語/言語/何をしていた/どこの国, plus English
  where/when/who for exemption evidence) to property ids by
  answer type. For a CJK query, a candidate also qualifies when
  its property id matches the query's interrogative class and a
  whole registered entity alias occurs in the query. Alias
  registration falls back to the longest extracted entity whose
  surface is a word-boundary prefix of the registered surface
  ("Statue of Liberty" -> "Statue").
- Per-entity pack volume (§12.7, cycle 4): greedy gain carries
  per-entity saturation (0.98^n over already-selected mentions
  of the candidate's most-mentioned entity) beside per-predicate
  saturation, and a candidate packs only while its saturated
  gain stays at or above 0.55 × top score (the relative floor
  applied to marginal gain). Candidates with predicate evidence
  for the query are exempt from both and do not count toward
  entity volume.
- Derivation pack costs (§9.7, cycle 7): the predicate-evidence
  exemption is subject-scoped (the fact's subject must be named
  in the query, whole or first-and-last-token partial alias);
  anchor scoring has BPE-boundary parity (a matched anchor
  counts ANCHOR_WEIGHT times in total regardless of token
  form); derived facts' seed scores are discounted by 0.70.
  Env overrides (`BABELEA_SUBJECT_EXEMPT=0`,
  `BABELEA_ANCHOR_PARITY=0`, `BABELEA_DERIVED_DISCOUNT=1`)
  reproduce cycle-6 packs with the same binary.

## 11. Production library: Wikidata ingest

The store's content is a general knowledge layer, offered broadly.
Its population is Wikidata as a whole (CC0, structured — the only
realistic scale route), and admission is ordered by domain-neutral
criteria only: cross-domain importance (sitelink count, inlink
count), property generality, and structural completeness (labels,
aliases, types present). No domain, category, or topic is favoured
or excluded by hand.

**Patch model (operational rule).** The library is updated in
patches, and patches *replace*: when a new patch is applied, the
previous patch's facts are deleted, and the store afterwards holds
exactly the new patch's facts — batches never accumulate. Every
fact carries its patch id (`Fact.source.pack`, e.g.
`wikidata-batch-001`), and deletion is mechanical, by that id
(`ingest::remove_patch`): the patch's facts leave the store and
the index, and supersession links from surviving facts into the
removed set are cleared (a fact whose superseder is removed
becomes active again). A fact that arrives again in the new patch
keeps its content-derived id and simply changes patch ownership.
All production counts below are therefore reported per *current
patch*, never as cumulative totals. (Superseded facts *within* a
patch are a different mechanism — §3's supersession — and are not
deleted by patch replacement unless they belong to the old patch.)

### 11.1 Selection and fetch route (batch 1)

- **Criterion**: sitelink count, descending — how many Wikimedia
  wikis carry the entity. A property of the whole population, not
  of any field.
- **Ranking route**: the public QLever SPARQL endpoint over the
  Wikidata graph. Measured reason: a global sitelink sort on the
  official WDQS endpoints (query.wikidata.org and
  query-main.wikidata.org) times out — HTTP 500 at the 60 s limit,
  with and without a high threshold filter (2026-12-10). Entity
  content itself is fetched from the official Wikidata Action API.
- **Fetch**: `wbgetentities`, batches of 50 ids, sequential, with a
  pause between calls and a descriptive user agent. No `maxlag`:
  this is a read-only batch, and `maxlag=5` was measured to reject
  persistently under ordinary replication lag.
- **Batch 1 scope**: top 1,200 entities (sitelink counts 935–228).

Measured composition caveat: the sitelink head is partly
Wikimedia-internal — items that exist on every wiki by construction
(templates, categories, modules). In batch 1, 9.1% of statements
have such subjects (`Template:` / `Category:` / `Module:` /
`Project:` / `Special:` / `MediaWiki:`). This is a property of the
criterion, recorded here, not filtered out: removing them would be
an editorial selection. Whether meta-items are handled separately
in later batches is **Undecided**.

### 11.2 Conversion rules (batch 1)

Implemented in `tools/wikidata_fetch.py`:

- **Property set** (17, chosen by global usage and generality —
  identity, classification, place, time, person and work basics):
  P31 instance of, P17 country, P27 citizenship, P36 capital,
  P37 official language, P19/P20 place of birth/death, P50 author,
  P106 occupation, P131 located in, P159 headquarters, P170 creator,
  P495 country of origin; P569/P570 date of birth/death, P571
  inception, P577 publication date.
- **One atomic statement per claim value**, rendered by a fixed
  English template per property (e.g. P36 → "The capital of {S} is
  {V}.", P569 → "{S} was born on {YYYY-MM-DD}."). At most 10 values
  per (entity, property).
- **Ranks**: deprecated claims are excluded. **Qualifiers are
  ignored in batch 1** — the measured cost is in §11.4.
- **Value types**: entity ids (rendered by their English label) and
  times (precision ≥ 9, CE only). Other types are skipped and
  counted. Entities without an English label are skipped (batch 1
  is English-only).

### 11.3 Batch 1 measurements (2026-12-10)

Fetch and conversion (`tools/wikidata_fetch.py`):

| Stage | Result |
|---|---|
| Selection (QLever) | 1,200 entities in 2.9 s |
| Entity fetch (official API) | 1,200 / 1,200 fetched, 0 missing; 182.7 MB in 153 s |
| Value-label fetch | 1,977 referenced, 1,972 labelled; 0.2 MB in 68 s |
| Total fetch+convert | 227 s end to end (≈5.3 entities/s) |
| Claims seen (17 props, non-deprecated) | 6,751 |
| Statements emitted | 6,043 from 1,180 labelled entities (20 entities had no English label) |
| Skips | value cap 592; BCE/unparsed time 65; no-value 27; missing value label 13; low-precision time 11; deprecated excluded separately: 138 |
| Claims whose qualifiers were dropped | 1,882 (27.9% of claims seen) |

Ingest (`examples/production_ingest.rs`, release build, o200k):

| Measure | Result |
|---|---|
| Statements in | 6,043 |
| Fact ids returned | 6,166 (90 lines, 1.5%, split into fragments — §11.4) |
| Distinct facts stored | 5,891 (275 exact duplicates collapsed) |
| Active / superseded | 5,775 / 116 (2.0% superseded) |
| Ingest time | 0.212 s → 28,566 statements/s, 27,848 facts/s |
| Stored size | 50,797 tokens over active facts; 8.80 tokens/fact; token payload ≈ 203 KB (≈35 B/fact) |
| Source layer | statements file 237 KB; raw entity JSON 196 MB (30.7 MB gzipped) |

Scaling picture (measured; routes are candidates, not targets):

- **Atomization is not the current bottleneck.** At 6k facts the
  whole write-time pipeline runs at ~28k statements/s.
- **End-to-end throughput is fetch-bound.** wbgetentities returns
  each entity's full claim set (183 MB for 1,200 entities) while
  batch 1 uses 17 properties. A property-filtered fetch
  (SPARQL-side claim extraction) is the candidate route change for
  larger batches.
- **Latent ingest ceiling**: the supersession check scans all
  active facts for every dated fact — O(dated facts × store size).
  Invisible at 6k facts; it grows quadratically and will bind
  before storage does.
- **Storage is not the binding constraint** (consistent with §6):
  ~35 B of token payload per fact at batch-1 density.

### 11.4 Quality observations (batch 1, measured on sample packs)

Sample queries over the batch-1 store (`bench/production/`,
8 queries, budget 500, gate at the §8.2 default):

- **Direct questions work**: for place / occupation / language
  questions the gold fact is in the pack and top-scored (e.g.
  "Where was Albert Einstein born?" → "Albert Einstein was born in
  Ulm." at 16.40, rank 1). Packs are dilute, though: ~50 facts fill
  the 500-token budget, most of them same-template facts about
  other entities tied at one score (the 8.27 band of "X was born in
  Y" facts). Precision at rank 1 is good; pack-level precision is
  ~2–10%.
- **False supersession is real and verified.** The draft rule
  (subject + kind + date) supersedes *across predicates*: a
  subject's dated facts supersede each other newest-first
  regardless of what they assert. "Albert Einstein was born on
  1879-03-14." is superseded by "Albert Einstein died on
  1955-04-18." (mechanism reproduced in isolation via the CLI), so
  the birth-date fact appears in no pack — "When was Albert
  Einstein born?" can only be answered with the birth *place*.
  116 facts (2.0%) are superseded in batch 1. **Fixed after
  batch 1**: the supersession key now includes a predicate
  signature — the statement's frame words (everything except
  entity and date spans, lowercased, punctuation-trimmed), so
  "was born on" and "died on" key differently while successive
  values of one assertion still supersede. Regression tests pin
  both directions (cross-predicate never fires; same-predicate
  newer date still fires). Re-ingesting the batch-1 statements
  with the fix: superseded facts drop 116 → 59 (the remaining 59
  are same-predicate), and "Albert Einstein was born on 1879,
  Mar 14." is back in the "When was Albert Einstein born?" pack
  at 16.40.
- **Qualifier loss is visible.** With point-in-time and start/end
  qualifiers dropped, "What is the capital of France?" packs eight
  tied "The capital of France is …" facts (Paris, Versailles,
  Vichy, Bayeux, Tours, Bordeaux, Algiers, Brazzaville; London in
  the population-query pack) — historical capitals
  indistinguishable from the current one. Temporal qualifiers are
  the first qualifier class to model; timing is **Undecided**.
- **The gate fails on real data in the §8.2 predicted way.** The
  unrelated query "How do I bake a chocolate cake?" scores 11.66 —
  far above the 3.0 threshold — through a single rare shared token
  ("I", matched against "World War I"), and receives a 56-fact
  noise pack. The 3.0 default was calibrated on synthetic corpora;
  on this store the surprisal scale differs. **Fixed after
  batch 1** by the §8.2 recalibration (content score + evidence
  condition; the threshold value 3.0 itself was not the problem):
  the cake query now packs 0 facts, and the 10-query unrelated
  set leaks 0 packs on this store.
- **Two-hop chains stop at the selection cut.** Bridge expansion
  traverses facts whose *subject* is stored; value entities below
  the cut (e.g. Ulm) have no subject facts, so "the capital of the
  country where Einstein was born" cannot complete its chain in
  batch 1. This is a coverage property of any top-N batch, noted
  for interpreting later recall measurements.
- **Label punctuation fragments facts.** Labels containing ". "
  ("St. Louis", "U.S. state") are split by the sentence atomizer:
  90 statement lines (1.5%) produced fragment facts ("Michael
  Jackson was born in St.", "Florida is an U."). **Fixed after
  batch 1, on the conversion side**: the atomizer's
  one-sentence-one-fact rule is general ingest behaviour for
  arbitrary text, while label punctuation is a property of this
  data source, so `tools/wikidata_fetch.py` sanitizes labels
  (dotted initialisms "U.S." → "US", a closed abbreviation list
  "St." → "St", "Dr." → "Dr") before rendering. In batch 2 this
  sanitized 87 labels and multi-fact (fragmented) lines fell from
  1.5% to 0.14% (28 of 20,114); 6 subject labels still contain
  sentence punctuation outside the closed rules, so a small
  residue remains.

### 11.5 Batch 2: property-filtered fetch, patch replacement (2026-12-10)

Batch 2 is patch `wikidata-batch-002`: the top 5,000 entities by
sitelink count (935–150), fetched in five rank bands of 1,000.
Under the patch model it **replaces** batch 1; all counts below
are the current patch's, not cumulative.

Fetch route change (the batch-1 bottleneck, §11.3): claims are
extracted SPARQL-side, filtered to the batch's 17 properties, via
the QLever endpoint (which also moved hosts:
`qlever.cs.uni-freiburg.de` now 308-redirects POSTs to
`qlever.dev`). Two measured constraints shaped the implementation
in `tools/wikidata_fetch.py`:

- One query spanning all properties exceeds the public endpoint's
  per-query cost limit (HTTP 429; the error body reports a sort
  timeout) — both with variable predicates bound by VALUES and
  with a 13-branch UNION at 200 entities. The route therefore
  issues one fixed-predicate query per (500-entity chunk,
  property): 225 requests for the batch, each ~1 s.
- Labels and qualifier counts ride along as separate
  fixed-predicate queries (labels by entity id; qualifier counts
  by VALUES-bound statement IRIs), so per-statement qualifier
  accounting survives the route change.

Route parity, measured on the batch-1 range (top 1,200): the
SPARQL route emits 6,026 statements against the API route's 6,043
(Δ0.28%); deprecated (138) and value-cap (592) skips match
exactly; the residual delta is dump vintage (QLever indexes a
dump, the API is live) and no-value representation details.

| Measure | Batch 1 (API route) | Batch 2 (SPARQL route) |
|---|---|---|
| Entities selected | 1,200 | 5,000 |
| Fetch payload | 182.7 MB | 10.81 MB |
| Payload per entity | ≈152 KB | ≈2.2 KB (≈70× less) |
| Fetch+convert, end to end | 227 s (≈5.3 entities/s) | 332 s (≈15 entities/s) |
| Statements emitted | 6,043 | 20,114 |
| Claims seen (17 props, non-deprecated) | 6,751 | 21,762 |
| Claims whose qualifiers were dropped | 1,882 (27.9%) | 5,153 (23.7%) |

Ingest of the current patch (`examples/production_ingest.rs`,
release, o200k): 20,114 statements in 0.71 s (28,184
statements/s); 19,571 distinct facts (543 exact duplicates
collapsed), 19,477 active / 94 superseded (0.5%); 182,135 stored
tokens over active facts, 9.35 tokens/fact, token payload
≈ 729 KB (≈37 B/fact). Storage remains non-binding; ingest speed
is unchanged in character from batch 1.

Patch replacement, measured (`examples/production_patch.rs`):
batch 1 ingested (5,891 facts), batch 2 ingested on top (mixed
transient state 19,965 facts — facts present in both patches keep
their content-derived ids and change ownership to batch 2), then
`remove_patch` deleted the 394 facts still owned by batch 1 in
0.010 s. The resulting store matches a fresh batch-2-only store
on every count — facts, active, superseded, stored tokens, and
index document count. Balancing the index required one ingest
correction: a statement collapsing onto an already-stored fact id
no longer re-registers in the index (previously each duplicate
inflated df and posting counts, so removal could never balance).
Probe results are unchanged by the correction.

Gate on the batch-2 store (`examples/production_gate.rs`):
relevant queries' top content scores rose with store size to
11.65–22.28 (median 15.13); unrelated queries still leak 0/10 —
their content scores reach 14.26 (the cake query), above the
relevant minimum, and are blocked by the §8.2 evidence condition,
not by the threshold. The threshold's role is confined to the
content-score floor; single-token accidents are the evidence
condition's job at every store size measured so far.

Quality on the current patch (sample packs, `queries.txt`):

- Direct questions still work, gold present in pack: the Einstein
  birth-date fact (17.30) and birth-place fact are both in the
  "When was Albert Einstein born?" pack; pack sizes are 44–51
  facts per 500-token budget, so pack-level precision stays at
  batch-1 character (~2–10%, gold-dependent).
- **Qualifier loss persists, by design of this batch.** With
  point-in-time / start / end qualifiers still unmodelled
  (5,153 claims, 23.7%), "What is the capital of France?" packs
  nine tied "The capital of France is …" facts (Paris,
  Versailles, London, Tours, Bayeux, Vichy, Algiers, Brazzaville,
  Bordeaux) — the current capital remains indistinguishable from
  historical ones in the pack. This is the largest known quality
  defect of the current patch; modelling temporal qualifiers is
  still **Undecided**. (Resolved in §11.6: temporal qualifiers
  are placed mechanically since batch 3.)
- The two-hop cut persists in kind: value entities below the
  selection cut have no subject facts, though the cut is now at
  rank 5,000 instead of 1,200.

### 11.6 Batch 3: temporal qualifiers placed mechanically (2026-12-10)

Batch 3 is patch `wikidata-batch-003`: the same range as batch 2
(top 5,000 entities by sitelink count), re-fetched and re-ingested
under the patch model; it replaces batch 2. The batch-2 defect it
closes: 5,153 claims (23.7% of claims seen) carried qualifiers
that were all dropped, leaving historical and current values
indistinguishable in packs.

**What is placed, and the line.** Wikidata qualifiers are
structured data; the ones that state a claim's validity interval
are placed mechanically, with no language-model judgment anywhere
in the path:

- **Placed**: P580 (start time), P582 (end time), P585 (point in
  time) on entity-valued claims. The SPARQL route fetches them
  (`pqv:` value nodes, with precision) alongside the claim; the
  converter renders them as a trailing validity clause on the
  statement — `(from 1940 to 1944)`, `(from 1945)`, `(until
  1944)`, `(on 1889-05-06)` — at the precision the source states
  (year / month / day). Ingest parses the clause into the fact's
  `valid_from`/`valid_to` (a start resolves to the first day of
  its period, an end to the last day) and marks the fact
  `validity_explicit`; the period stays readable in the statement
  text itself.
- **Not placed**: every other qualifier property — reason for
  deprecation (P2241), determination method (P459), sourcing
  circumstances (P1480), "of" (P642), applies to part (P518),
  statement is subject of (P805), and the rest. These qualify
  provenance or scope, not validity; several need a sentence of
  their own, so they are not mechanical placements. Qualifiers on
  date-valued claims (P569/P570/P571/P577) are also not placed:
  those claims assert an instant, not a state over an interval.
  (Noted candidate, deferred: P1319/P1326, earliest/latest date,
  bound a date value's uncertainty — a different mechanism from
  validity placement.) The batch-1 API route does not place
  qualifiers; placement is on the SPARQL route, the production
  route since batch 2.

**How placed intervals behave** (all deterministic, in the
existing validity/supersession machinery):

- Supersession gains two exceptions between explicit-interval
  facts: disjoint intervals never supersede (both are true at
  different times), and a bounded interval contained in the old
  fact's span is an exception within it, not a successor (a
  wartime capital does not supersede the open-ended capital fact
  whose span contains it). An open-ended successor still
  supersedes an open-ended predecessor, and partial overlaps that
  are neither disjoint nor containment resolve by the ordinary
  succession rule. Patch removal never strips an explicit
  interval end.
- Packing gains validity priority within an assertion
  (`PackConfig::reference_day`, set by the production examples to
  the ingest day): a candidate whose stated interval misses the
  reference day is shadowed by a currently-valid sibling value of
  the same assertion — it packs only with leftover budget, and
  the current value leads the presentation order. Validity
  arbitrates between values of one assertion, never between
  assertions.

Fetch and conversion (`tools/wikidata_fetch.py`, batch 3):

| Measure | Batch 2 | Batch 3 |
|---|---|---|
| Fetch payload | 10.81 MB | 16.32 MB (361 requests) |
| Fetch+convert, end to end | 332 s | 770 s |
| Statements emitted | 20,114 | 20,113 |
| Claims seen (17 props, non-deprecated) | 21,762 | 21,761 |
| Claims carrying qualifiers | 5,153 (23.7%) | 5,153 (23.7%) |
| Claims carrying temporal qualifiers | — (not fetched) | 2,806 (54.5% of qualifier-bearing) |
| Temporal qualifier values seen / placed | 0 / 0 | 4,488 / 4,114 (91.7%) |
| Statements carrying a validity clause | 0 | 2,598 |

The unplaced 374 temporal values are itemized: 47 BCE or
unparseable, 48 below year precision, 1 point-in-time shadowed by
a range on the same claim, and 278 duplicate values beyond the
first of the same qualifier property on one statement (the first,
in rank/label order, is placed). Claims still dropping at least
one qualifier value number 5,150 of 5,153 — under the strict
accounting (any qualifier value dropped counts), almost every
qualifier-bearing claim also carries a non-temporal qualifier,
which is unplaced by the line above; only 3 claims had all their
qualifier values temporal and placed. The *temporal* loss is
what this batch closes: of the values that state when a claim
held, 91.7% now reach the store as validity.

Ingest and patch replacement (`examples/production_ingest.rs`,
`examples/production_patch.rs`, release, o200k): 20,113
statements in 1.30 s (15,421 statements/s; batch 2: 28,184/s —
clause facts carry `valid_from`, so the §11.3 latent ceiling, the
O(dated facts × store) supersession scan, begins to show; not
binding at this scale) → 19,844 distinct facts, 19,367 active /
477 superseded (batch 2: 94 — succession now also fires among
dated and clause-bearing facts, e.g. duplicate capital claims);
204,091 stored tokens over active facts, 10.54 tokens/fact
(batch 2: 9.35; the clause text is the difference). Replacing
batch 2 with batch 3 removed the 2,249 facts still owned by
batch 2 in 0.061 s, and the patched store matches a fresh
batch-3 store on every count (`patched_equals_fresh=true`).

Quality on the current patch:

- **"What is the capital of France?"** — all ten capital facts
  still tie in retrieval (14.39; batch 2: nine at 14.48): Paris
  (from 1789-10-05, open), Versailles (1682–1789), Versailles
  (1871–1879), Tours (1940-06-10–13), Bordeaux (1940-06-14–28),
  London (1940-06–1942), Brazzaville (1940–1942), Vichy
  (1940-07–1944-08-20), Algiers (1942–1944), Bayeux
  (1944-06 – 1944-09). Paris is the only one whose interval contains
  the reference day, and the pack (47 facts, 499 tokens) now
  *leads* with it — "The capital of France is Paris (from 1789,
  Oct 5)." is the pack's first fact and its only France-capital
  fact. Eight capitals remain active: Paris plus seven
  historical ones, which are shadowed and would enter only with
  leftover budget. Two are superseded by partial-overlap
  succession: London and Brazzaville, both superseded by Vichy,
  whose interval overlaps theirs but is contained in neither.
- **Two design corrections were forced by measurement.** (1) A
  global validity phase in packing (every currently-valid fact
  before every undated one) failed: thousands of clause-bearing
  facts ("X is located in Y (from 1990)") are currently valid,
  and their low scores (3.87) exhausted the budget ahead of the
  Einstein birth fact (25.73), which fell out of its pack. The
  shipped rule is assertion-local shadowing (above); a
  regression test pins the Einstein shape. (2) A disjoint-only
  supersession guard failed on Paris itself: the open-ended
  Paris interval *contains* the wartime capitals, so Algiers
  superseded Paris on ingest until the containment exception
  was added. Both corrections are pinned by unit tests.
- **No regression elsewhere**: the Einstein packs again carry
  both gold facts ("born in Ulm", "born on 1879, Mar 14", 17.36);
  the gate on this store is unchanged in character (relevant
  content scores 11.56–22.32, median 15.10; unrelated packs leak
  0/10); the probe baseline is untouched (direct 1.000,
  paraphrased 0.833 / 1.000 / 1.000, bridge on 0.562 @ 500);
  the full test suite passes (67 tests, 8 of them new here).

Note: the band directories for ranks 1,000–5,000 also carry an
`aliases.jsonl` sidecar from a parallel workstream (§11.7);
statements and every count above are unaffected by it.

### 11.7 Cross-lingual alias registration (2026-12-10)

**The defect (measured, user-reported).** The store's facts are
English; a Japanese query shares no token with them, so retrieval
finds nothing and the pack is empty — in the chat UI,
「オディシャ州の首都は？」 returned "pack 0 facts" and the reader
answered from its own knowledge while "The capital of Odisha is
Bhubaneswar." sat in the store. Cross-lingual reach cannot be a
reader task (§2.6) and cannot use a translation model (the
pipeline is deterministic); it has to be write-time structure.
Wikidata's labels are themselves multilingual structured data,
so the bridge is mechanical:

- **Fetch** (`tools/wikidata_fetch.py`): for every subject and
  value entity of the batch, the Japanese `rdfs:label` and
  `skos:altLabel` forms (SPARQL) and the jawiki article title
  (official API, `wbgetentities` sitelinks — QLever's public
  graph exposes no `schema:about` sitelink triples; measured
  zero bindings). Plus the Japanese labels/aliases of the
  batch's 17 properties. Batch 2's artifacts were retrofitted
  offline (`--from-rows` over each band's stored rows; the
  regenerated statements match `statements.txt` exactly, band by
  band), and the live SPARQL route now fetches the same data.
- **Registration** (`ingest_with_aliases`): alias texts are
  tokenized once at ingest. Their tokens join the fact's index
  surface (`Fact.surface_tokens`) and the token ids of the
  entity whose surface the registration names — so the gate's
  entity route recognises an alias-only hit as an entity hit.
  Property registrations are keyed by property id (never an
  entity surface) and join the surface only: a Japanese query's
  predicate word (首都, 公用語, 職業) then matches the Japanese
  label of the property a fact was asserted through, the
  mechanical counterpart of the English frame words the
  statements already carry. Blocks, fact ids, and budget costs
  are unchanged — aliases are an index surface, never packed.
- **Sidecar**: `aliases.jsonl`, one JSON array per
  `statements.txt` line, entries `[entity surface, Japanese
  alias]` and `[property id, Japanese property label]`. Batch 2:
  252,175 pairs (138,076 of them property pairs); all 20,114
  statements carry at least one pair; 511,800 alias tokens
  registered over the store's 19,477 active facts.
- **Gate script rule**: `retrieve::is_content_token` now treats
  a single CJK character as a content token. o200k splits many
  Japanese words into single kana/kanji tokens (ドイツ ->
  ド/イ/ツ; オリッサ -> オ/リ/ッ/サ), and the pre-existing
  two-character floor discarded exactly the tokens a Japanese
  query shares with an alias surface, so label-exact queries
  (ドイツの首都は？) packed nothing. Single Latin letters and
  digits stay non-content — the §8.2 accident class (" I",
  " a") is unchanged.

**Measurements** (`examples/production_bilingual.rs`, batch-2
store, o200k, default gate; the same statements ingested plain
vs with the sidecar):

- Japanese relevant set — 11 queries whose English equivalents
  are verified on this store: packs formed **0/11 -> 11/11**;
  gold fact in pack **0/11 -> 9/11**. Gold retrieval ranks after
  registration: 0 (Newton occupation), 2 (Italy capital, Odisha
  capital via オリッサ州), 13 (Germany capital), 19 (France
  official language), 21 (France capital), 52 (Einstein birth
  place), 53 (Japan capital); before registration no gold fact
  was retrieved at all.
- The two remaining misses are coverage facts, not mechanism
  failures. 「オディシャ州の首都は？」 (gold rank 110): Wikidata
  has **no** オディシャ surface form — the ja label and the
  jawiki title are both オリッサ州, the older transliteration;
  the modern spelling the user typed exists nowhere in the
  structured data, so no mechanical registration can reach it.
  「カール・マルクスはどこで生まれた？」 (gold rank 80): property
  labels are nouns (出生地, 生誕地) and share only 生 with the
  query's verb form 生まれた, so birth-place facts stay weakly
  discriminated.
- **English invariance**: on the alias store, the
  production-gate English sets pack 14/14 relevant and leak
  0/10 unrelated; on the plain store the gate reproduces §11.5
  exactly (relevant content scores 11.65–22.28, median 15.13;
  leaks 0/10) and the probe is unchanged (direct 1.000;
  paraphrased 0.833 / 1.000 / 1.000; bridge on 0.562 @ 500).
  Store counts are identical with and without the sidecar
  (19,571 facts, 19,477 active). The full test suite passes
  (67 tests, 3 of them new here).
- **Known side effect (measured here, fixed in cycle 3 below)**:
  Japanese *unrelated* queries leaked packs — 3/3 in the
  measurement set (how-to questions about chocolate cake, bicycle
  tires, guitars; packs of 47–58 facts). The things those
  questions name are themselves store entities with Japanese
  surfaces, and the gate's evidence rules, calibrated on English,
  passed on two shared Japanese content tokens. The packs were
  topical entity facts, not answers; by §2.8's standard they are
  noise.

#### Japanese gate calibration (cycle 3, 2026-12-11)

Measured on the batch-3 store with the alias sidecar aligned to
it (`bench/production3/aliases.jsonl`: batch 2's sidecar minus
the one statement batch 3 dropped, verified line by line against
the validity-clause-stripped statements; 19,844 facts, 19,367
active). Note the §11.7 gold figure 9/11 was the batch-2 store;
on batch 3 the same 11 queries measured gold 6/11 before this
cycle (validity clauses lengthen gold facts, and no anchor rule
reached Japanese names). Query sets
(`examples/japanese_gate.rs`): 30 Japanese relevant (the §11.7
eleven plus verified capitals/languages/occupations), 12
unrelated how-to naming store entities, 12 unrelated plain, and
the English gate sets as invariance control.

**Before**: relevant packs 30/30, gold 20/30, avg pack 44.6
facts / 490 tokens; unrelated leaked **24/24** (entity-howto
12/12 avg 37.8 facts, plain 12/12 avg 33.8). The distributions
explain why no threshold or shared-count rule can fix this:
best content score median 24.01 relevant vs 22.70 entity-howto
vs 18.50 plain (ranges overlap almost completely), shared
content tokens 4–13 relevant vs 2–7 unrelated, entity-shared on
both sides. Particles （は/の/を) counted as content tokens in
nearly every shared set. Anchors extracted from Japanese
queries: **0 of 30** — anchor weighting (§12.5) never reached
Japanese entity names, because the entity rules extract no
suffix-less Japanese name.

**Rules adopted** (all deterministic, no case-specific rules):

1. **Japanese function tokens**: particles, sentence-final
   particles, and orthographic fragments (・, ー) are not content
   tokens — the closed-class counterpart of the English function
   list, under the CJK script rule.
2. **Predicate-word evidence**: property-id registrations are
   kept per fact as predicate token sequences. For a CJK query, a
   candidate carrying CJK predicate surfaces qualifies only if
   the query shares a *whole* registered predicate word with it
   （首都, 公用語, 職業, 生まれ — token-sequence match, not
   fragments) plus entity evidence (shared entity token, or ≥3
   shared content tokens). This is the measured discriminator:
   relevant queries ask about a stored relation and share its
   word; how-to queries share only procedure vocabulary （作り方,
   コツ, 方法) that no stored relation is asserted through.
   Candidates without registered predicate structure, and
   non-CJK queries, keep the §8.2 token-evidence rule unchanged.
3. **Japanese anchors**: katakana/kanji runs in the query
   （フランス, 首都, 日本, カール・マルクス) are anchors, and
   anchor matching is structural — contiguous in the statement
   block, or equality with a whole registered alias/predicate
   sequence. Sequence-matching over the surface token bag was
   measured to tie 60+ Paris facts with the France-capital gold
   fact (Paris's descriptive alias フランスの首都 makes
   フランス "contiguous" in the bag); whole-alias matching
   separates them.
4. **Possessive entity surface**: "Isaac Newton's occupation"
   extracts Isaac Newton. Before, every possessive-mention fact
   (all occupation facts) missed alias registration keyed by the
   plain surface, and its gold facts fell under the relative
   floor once sibling facts earned the entity anchor.
5. **Top seed always packed**: gain-per-token greedy dropped the
   top-scored fact when it was a few tokens longer than its
   template band （フランスの公用語は？: gold top seed 65.16,
   absent from a 51-fact pack). The top candidate packs first;
   the greedy race decides the rest.

**After**: Japanese unrelated leaks **0/24** (predicate-word
shared 0/24 vs 30/30 relevant); relevant packs 30/30, gold
**30/30**, avg pack 31.9 facts / 343 tokens. The original
eleven: batch 3 gold 6/11 -> **11/11**, batch 2 gold 9/11 ->
10/11, unrelated 3/3 -> 0/3 on both. English invariance:
relevant 14/14, unrelated leaks 0/10, content-score distribution
identical (11.56–22.32, median 15.10); production precision
(§12.5 measurement) gold 15/16 unchanged, related precision
0.967 -> 0.976, avg pack 26.9 -> 28.2 facts (possessive anchors
now attach); probe unchanged (direct 1.000, paraphrased
0.833/1.000/1.000, bridge on 1.000 at every budget); patch
replacement batch 2 -> batch 3 still
`patched_equals_fresh=true`; repack demo unchanged; coding
stage-1 packs byte-identical (106 facts, §12.6); full test
suite passes (78 tests, 5 new).

Known limit at the end of cycle 3, stated plainly: a relevant
Japanese query that names no predicate word （フランスの言語は？,
フランスはどこにある？) gated to empty on a predicate-registered
store — the price of requiring relation evidence. Cycle 4 below
removes it.

#### Interrogative-to-property mapping (cycle 4, 2026-12-11)

**Measurement first.** `examples/japanese_gate.rs` gained a
predicate-word-less relevant set: 22 Japanese queries asking
about a stored relation through an interrogative or
relation-class expression instead of the property's Japanese
label （フランスの言語は？/何語が話されている？, パリはどこに
ある？, 亡くなったのはいつ？/どこ？, 誰が作った？, 何をしていた
人？, どこの国の人？, 中心都市はどこ？), gold facts and Japanese
surfaces verified in the batch-3 store, plus a 6-query English
control of the same shapes. Before: Japanese packs **0/22**,
gold 0/22, predicate-word shared 0/22 (the set is clean), while
candidate content scores were already high (median 21.28) — the
evidence existed, the gate's relation condition rejected it.
English control: packs 6/6, gold 5/6 — the English gate has no
predicate-word condition, so the same-shape defect does not
exist there (the one miss, "Who created Wikipedia?", is a
ranking/floor miss, not a gate miss).

**Rule adopted** (deterministic, closed classes, no
query-specific entries): a correspondence table in the
structure (`retrieve::INTERROGATIVE_PROPERTIES`) maps
interrogative expressions to property ids grouped by answer
type — place （どこ/どちら/どの場所 -> P19/P20/P36/P131/P17/
P159/P495), date （いつ/何月何日/何年に/何年の -> P569/P570/
P571/P577), person （誰/だれ/どなた -> P50/P170), language
（何語/言語 -> P37; 言語 is the hypernym of the registered
公用語）, occupation-as-activity （何をしていた/何をしている
-> P106), country of a person （どこの国/どこの出身 ->
P27/P17/P19). Property ids are kept per fact at ingest
(`Fact::predicate_ids`, registered even when the label is one
character, 国 for P17). For a CJK query, a candidate carrying
registered predicate surfaces now also qualifies when its
property id matches the query's interrogative class **and** a
whole registered entity alias occurs in the query as a
contiguous token sequence. The entity bar is deliberately
higher than the predicate-word route's (shared entity token or
≥3 shared content tokens): answer-type evidence is weaker than
a named relation, and the measured unrelated shape carrying an
interrogative — 近くのコンビニはどこにある？ — names only an
alias fragment （コンビニ for コンビニエンスストア; no whole
alias コンビニ exists in the store), so it stays blocked. Bare
何 （何がいい/何を食べればいい are advice shapes), どう
(procedure), and 何人 (count vs nationality ambiguous) are
deliberately unmapped. English rows (where/when/who/language/
for a living/which country) exist for the pack's
predicate-evidence exemption (§12.7), not the gate.

One ingest fix fell out of the measurement: 自由の女神像は誰が
作った？ stayed empty although its gold facts were the top
seeds, because entity extraction splits "Statue of Liberty"
into "Statue"/"Liberty" and the alias registration naming the
whole name attached to no entity, losing its alias sequence.
Alias registration now falls back to the longest extracted
entity whose surface is a word-boundary prefix of the
registered surface.

**After** (interrogative route alone, before §12.7's volume
rules): predicate-word-less Japanese packs 0/22 -> **22/22**,
gold 0/22 -> **22/22**, avg pack 27.0 facts / 302 tokens;
Japanese unrelated leaks stay **0/24** (interrogative route
fires on 0/24); Japanese relevant unchanged (gold 30/30, avg
31.9 facts / 343 tokens, identical); English sets unchanged
(relevant 14/14, unrelated 0/10, predicate-less control gold
5/6). With §12.7's volume rules the same sets measure gold
22/22 at avg 20.5 facts / 229 tokens and relevant gold 30/30
at 26.0 / 277.

### 11.8 Supersession scan: bucketed candidates (2026-12-10)

The §11.3 latent ceiling — the supersession check scanning every
active fact for every dated incoming fact, O(dated facts ×
store) — is removed. The store now maintains a candidate index:
active facts that carry a subject, bucketed by the supersession
key itself (subject + predicate signature + kind), maintained on
every mutation path (`insert`, `remove`, `apply_supersession`,
and `clear_dangling_links`, where reactivated facts rejoin their
bucket). Ingest applies the unchanged §10 filter to the incoming
fact's bucket only. The index is a pure acceleration structure:
no rule, exception, or ordering changed (the candidate list is
still sorted before supersession is applied).

Equivalence, measured with `examples/supersession_bench.rs`
(canonical per-fact dump: id, subject, predicate, kind, validity,
both supersession links, sorted by id) on the batch-3 statements:
the dump after the change is **byte-identical** to the dump
before it — 19,844 distinct facts, 19,367 active / 477
superseded, every supersession link the same. Patch replacement
still verifies (`patched_equals_fresh=true`), the probe baseline
is unchanged (direct 1.000; paraphrased 0.833 / 1.000 / 1.000;
bridge on 0.562 @ 500), and the full test suite passes
(68 tests, 1 new pinning bucket membership across supersession
and patch-removal reactivation).

Rates (release, o200k, same machine, median of 5 runs of the
batch-3 statements): ingest **9,453 -> 31,496 statements/s**
(3.3×; run-to-run spread also collapsed, min 7,076 -> 31,238).
The scale curve is the substantive change (synthetic dated
facts, distinct subjects, marginal rate per 10k chunk):

| Store size | Before | After |
|---|---|---|
| 10,000 | 11,736 /s | 59,867 /s |
| 20,000 | 4,057 /s | 48,515 /s |
| 40,000 | 969 /s | 64,198 /s |
| 80,000 | 326 /s | 63,216 /s |

Same-subject updates against the 80k store: 643 -> 62,281 /s,
with the active count identical (80,000). The marginal ingest
rate no longer degrades with store size; what remains is the
per-fact pipeline cost itself (normalize, tokenize, entity
typing), which is O(fact), not O(store).

## 12. Coding bench: pack and checkpoint repack for code generation (2026-12-10)

Question: coding is where small models are weakest, and the
standing analysis is that a pack can supply knowledge while
procedure, planning, and self-correction belong to the harness.
This bench measures the knowledge part in isolation, and whether
checkpoint repacking (§8) adds anything over an initial pack.

### 12.1 Design

Fictional library `quorvex` (`bench/coding/quorvex.py`, invented
for this bench, 14 functions with idiosyncratic names, argument
orders, constraints, and ZV-xxx error codes). The reader cannot
know the API from pretraining: without a pack it can only guess
function names, with a pack it can read the spec. The spec is
ingested as atomic facts (`bench/coding/spec_facts.txt`: signature,
argument order, constraints, error codes per function, plus
distractor-library facts and deterministic fillers; 226 facts in
store). The harness-side implementation is never shown to the
reader; generated code runs against it.

15 tasks, three categories of five (`bench/coding/coding_tasks.py`):

- **single**: one API function; the stage-1 request names the
  operation in domain words, so an initial pack built from the
  request alone should contain the spec.
- **multi**: stage 1 builds part of the solution with one API;
  stage 2 extends it with API functions the stage-1 request never
  mentions. Only a stage-boundary repack (query from code
  identifiers + the next task item) can supply their spec.
- **fix**: broken code plus its real error. The stage-1 request
  is generic ("fix solve"), so an initial pack built from the
  request alone gates to empty (measured: 0 facts on all five);
  only an error-checkpoint repack (query from code identifiers +
  error code) can supply the spec that explains the failure.

Protocol, identical call structure per condition: stage 1 writes
`solve()` from the request; the harness executes it and records
the real result/error; stage 2 revises with the previous code and
the test result (skipped for single/fix tasks already passing —
a harness stops when tests pass; multi tasks always extend).
Conditions differ only in the pack: **none** (no pack),
**initial** (initial pack at both stages), **repack** (initial
pack at stage 1, checkpoint repack at stage 2). Reader:
gpt-oss-20b via Groq on the Pi, reasoning_effort=low,
temperature 0, max_tokens 2000 — the reader bench's weak reader
and route. Packs: 250-token budget, saturation off (measurement
isolation, as in the reader bench), relevance gate at the
library default, facts newline-joined for the external reader.
Scoring is deterministic execution: final code runs on fixed
inputs, outputs compared to a reference solution.

Pack diagnostics (measured before any reader call): every
single/multi stage-1 pack contains its gold function facts; the
stage-2 gold leaks into the initial pack in two multi tasks
(multi-checksum: one qv_checksum fact; multi-seal: qv_prime
facts but not qv_seal). Every repack contains all its gold
function facts. Evidence arrival is therefore not the variable
that differs between initial and repack at stage 2 except where
noted — extraction and composition are.

### 12.2 Results

Final test pass rates (74 reader calls total; errors 0 after
retries):

| Category | none | initial | repack |
|---|---|---|---|
| single | 0/5 | 5/5 | 5/5 |
| multi | 0/5 | 3/5 | 3/5 |
| fix | 2/5 | 2/5 | 2/5 |
| **all** | **2/15** | **10/15** | **10/15** |

Calls per condition: none 28, initial 23, repack 23 (pack
conditions stop after stage 1 more often).

What the numbers say:

- **Knowledge supplementation works for coding, cleanly.**
  Single-API tasks go 0/5 -> 5/5 with a pack; without one the
  reader hallucinates function names (`quorvex.encode`,
  `quorvex.deduplicate`, ...). This is the fictional-API
  separation working as designed: the pack is the only source
  of the API, and the weak reader uses it correctly when the
  task is one call.
- **Repack did not beat the initial pack overall (10/15 both),
  but the wins and losses are different tasks.** Repack's clean
  win is multi-read: with only the initial pack the reader
  guessed the reading semantics (`state & 0xFFF`, wrong); the
  repack supplied qv_read and it passed. Initial's wins are
  multi-checksum (the leaked qv_checksum fact made the initial
  pack sufficient) and multi-window, where the repack condition
  failed on composition (`qv_dedup(merged, keep=True)` instead
  of `keep="first"`, although the dedup spec facts were in the
  repack). Multi-seal failed under both pack conditions on
  composition (initial: guessed seal semantics, wrong tag;
  repack: `packet.extend(rec[1])` on an int).
- **The fix category is the honest negative.** Two of five
  broken programs are fixable from the broken code alone
  (argument swap, upper->lower), and every condition including
  none fixes exactly those. The other three fail under every
  condition — including repack, where the gold spec facts are
  verifiably in the pack. The failures are anchoring and
  misreading, not evidence absence: the reader kept its own
  stage-1 misinterpretation (priming with the packet, inventing
  a `qv_prime()` seed for the checksum, changing the seed
  constant 99 to 4) and revised around it instead of applying
  the spec in front of it. This matches the reader bench's
  weak-reader failure mode: evidence arrives, extraction
  discipline fails.
- **Procedure is still the ceiling, as predicted.** Every
  pack-condition failure in multi/fix is a composition,
  anchoring, or constant-preservation error with the needed
  spec present in the pack. The pack removes the knowledge
  bottleneck; it does not supply planning or self-correction,
  and the stage-2 revision prompt (previous code included)
  actively anchors the weak reader to its first attempt.

### 12.3 Limits of this measurement

- n=5 per category, one reader, one run at temperature 0. The
  initial-vs-repack tie is within noise of a handful of tasks;
  the per-task breakdown is the result, not the tie itself.
- The fix category's initial pack is empty by construction
  (generic request, gate on), so initial and none coincide
  there; the category discriminates repack against nothing,
  not against a code-aware initial pack.
- Two multi tasks leak stage-2 spec into the initial pack
  (above), which flatters the initial condition.
- The fictional API is small and its spec fits a 250-token
  pack; a real library's spec would compete for budget, and
  pack precision (measured ~2-10% on the production store,
  §11) would bite harder.
- Untested harness variants that the failure analysis points
  at: repack with a fresh rewrite instead of revision (no
  anchoring code in the prompt), and error-checkpoint repack
  immediately at stage 1 for fix tasks rather than after a
  failed attempt. Both are harness decisions, not pack
  decisions, which is itself the finding.

Artifacts: `bench/coding/` (library, spec facts, tasks,
orchestrator, raw prompts/results, per-task records),
`examples/coding_bench_packs.rs` (pack builder through the
library pipeline). Full test suite unchanged (68 tests).

### 12.4 Cycle 1: fresh rewrite and immediate error repack (2026-12-10)

The two untested variants from §12.3, measured on the same 15
tasks and scoring (`bench/coding/run_cycle1.py`; 17 new reader
calls, same reader/settings). Cycle-0 results are reused where a
condition shares them by construction: at temperature 0, and for
fresh rewrite the recorded stage 1 is the exact counterfactual
(same first attempt, different stage-2 prompt).

- **repack-fresh**: stage 2 keeps the identical repack pack
  (extracted from the recorded prompt, gold set asserted equal)
  and test-result line, but the reader's own stage-1 code is
  removed. Multi requests fully specify the task, so removal is
  pure. Fix requests are generic and the spec (constants, call
  structure) lives only in the broken code, so the reader's code
  block is replaced by the original broken code + its original
  error — the spec source, not the reader's misreading of it.
- **err-repack**: fix only in substance. The broken code and its
  real error are known before the first call, yet cycle 0 waited
  for a failed attempt (stage-1 pack gated empty). Here the
  error-checkpoint repack (query from broken-code identifiers +
  error, `Checkpoint::OnError`; all five packs contain their gold
  facts, 12 facts / 245–250 tokens) is given at stage 1; stage 2
  if needed is the standard revision. Single/multi have no
  pre-stage-1 error, so they coincide with repack (inherited).
- **err-repack-fresh** (exploratory combo): err-repack stage 1,
  fresh stage 2.

| Category | none | initial | repack | repack-fresh | err-repack | err+fresh |
|---|---|---|---|---|---|---|
| single | 0/5 | 5/5 | 5/5 | 5/5 | 5/5* | 5/5* |
| multi | 0/5 | 3/5 | 3/5 | 3/5 | 3/5* | 3/5* |
| fix | 2/5 | 2/5 | 2/5 | 3/5 | 3/5 | 4/5 |
| **all** | **2/15** | **10/15** | **10/15** | **11/15** | **11/15** | **12/15** |

(* inherited from repack, no calls.) Logical call totals:
repack 23, repack-fresh 23, err-repack 22, err+fresh 22
(fix-only calls 8 -> 7 under err-repack: more stage-1 passes).

Per-task fix breakdown (the only category that moved; multi
passed/failed exactly the same tasks under fresh):

| fix task | repack | fresh | err | err+fresh |
|---|---|---|---|---|
| fix-fold-order | F | **P** | **P** (stage 1) | P |
| fix-checksum-order | F | F | F | F |
| fix-encode-case | P | P | P (stage 1) | P |
| fix-seal-order | F | F | **P** (stage 1) | P |
| fix-window-swap | P | P | **F** | **P** |

What the numbers say:

- **Anchoring is supported, but it is not the whole cause.**
  Two clean same-attempt/same-pack pairs flip on code removal
  alone: fix-fold-order (revision kept the invented seed 4;
  fresh re-read `qv_prime(99, 4)` from the broken code and
  passed) and fix-window-swap under err-repack (revision
  anchored on its invented `qv_braskel` and produced
  `qv_braskel_window`; fresh dropped it and passed). Against
  that, multi fresh changed nothing (3/5, same tasks;
  `qv_dedup(merged, keep=True)` was reproduced with no previous
  code in the prompt, so that error is spec misreading, not
  anchoring), and fix-seal fresh fixed the argument order but
  returned the sealed bytes instead of the tag.
- **Immediate error repack works at stage 1 and can also
  poison.** It fixed both hard tasks it was aimed at
  (fold, seal pass at stage 1; fix stage-1 pass 2/5 -> 3/5),
  but broke the previously-passing fix-window-swap: a distractor
  fact ("The braskel window function keeps the final partial
  window") in the 12-fact pack led the reader to invent
  `quorvex.qv_braskel`. Net fix 3/5 with a different composition
  — pack precision, not evidence absence, is the cost side.
- **The combo is the best measured harness (12/15, fix 4/5) at
  no extra call cost.** Fresh stage 2 is also the recovery path
  for immediate-repack poisoning (window above).
- **fix-checksum-order fails under every variant measured**
  (cycle 0 x3, fresh, err, err+fresh). The reader persistently
  maps the broken code's constants by constraint salience —
  17 must be rounds because rounds are odd, 5 becomes the seed —
  although the pack states the argument order. This is
  anchoring to the broken code's constant roles, which neither
  variant removes; it points at a harness-side constant
  preservation check (generated constants vs broken-code
  constants), not at pack timing.
- Multi composition failures (window `keep=True`, seal packet
  construction) are untouched by both variants, as §12.2
  predicted: procedure, not knowledge or anchoring.

Limits: n=5 per category, one reader, temperature 0, reused
cycle-0 cells as noted. The fix-category movements are 1–2 tasks
each; the per-task pairs above are the evidence, not the totals.
Next candidates in order: validate fresh+immediate on a larger
fix set (especially constant-role swaps); pack-precision /
distractor suppression for identifier-anchored repacks;
mechanical constant-preservation checking in the harness.

Artifacts: `bench/coding/run_cycle1.py`,
`prompts/results_cycle1_*.jsonl`, `results_cycle1.jsonl`,
`summary_cycle1.json`. The library itself is unchanged (the pack builder
example now maps `repack-error` to `Checkpoint::OnError`, which
is recorded-but-mechanically-identical per §8); full test suite
passes (68 tests) and the probe baseline is unchanged (direct
1.000, paraphrased 0.833/1.000/1.000, bridge on 0.562 @ 500).

### 12.5 Cycle 2: pack precision — anchor weighting, specificity bridge, relative floor (2026-12-10)

Cycle 1's cost side was pack precision: the immediate error repack
that fixed fold/seal also broke fix-window-swap through a distractor
fact in a 12-fact pack, and production packs measured ~2–10% gold
precision (§11.4). This cycle measures that directly on both
surfaces (`examples/pack_precision.rs`), then changes the structure
— no case-specific rules — and remeasures.

**Before, production** (batch-3 store, 16 queries: the 14
production-gate relevant queries + Odisha capital + a two-hop
capital query; budget 500, default config with reference day;
gold = the query's answer fact, related = the fact mentions the
query's subject entity, a generous relevance bound): 786 pack
facts total, avg 49.1 facts / 498 tokens per pack, gold in pack
14/16 queries, gold precision 0.046, related precision 0.375,
bridge-origin share 0.142. The mechanisms, per query:

- **Template band fill.** Seeds are the gold fact plus a tied band
  sharing only frame words ("the official language of … is" at
  10.93 against gold 17.77; "was born in" at 7.73 against 25.73).
  Packing filled the whole budget from the band; worse, the band's
  shorter facts win the gain-per-token race, so "The official
  language of France is French (from 1992, Jun 25)." (17.77, cost
  18) fell out of its own pack entirely — related precision 0/50.
- **Hub bridge flood.** Every bridge fact entered at half the
  lowest seed score, so a fact reached through a hub entity
  ("… is located in India") tied with one reached through the
  query's subject, and short hub facts won on gain/token:
  Einstein-die packed 44 bridge facts of 61 (28 "is located in …"),
  Odisha capital 51 facts with 2 related, from 4,309 bridge
  candidates.
- **Saturation was inert.** Saturation keyed by source pack
  discounted every candidate uniformly on a single-source store,
  so the same-template band ("X is a citizen of France" ×13) never
  discounted against itself.

**Before, coding** (15 deterministic packs: initial for all tasks,
immediate error repack for fix; budget 250, saturation off):
182 facts, avg 12.1/pack; gold-function facts 50 (0.275),
distractor-library facts 50 (0.275), other quorvex 78, filler 4;
gold function present 15/15. In fix-window-swap's immediate pack
the braskel distractor scored 18.91 against a top seed of 32.89 —
it shares the identifier *part* "window" plus domain words
(final/partial/function) with the repack query, whose keys flatten
whole identifiers and their parts at equal weight. Bridge
expansion is not the coding problem (0–1 candidates/pack); seed
band composition is.

**Rules adopted** (all deterministic, in the shared candidate
pipeline `retrieve::candidates_for_query`, used by `answer_query`,
repack, the CLI, and the measurement examples; recorded bench
exports keep the old pipeline and floor 0 to reproduce their
packs):

1. **Anchor weighting** (`retrieve::score_with_anchors`,
   `ANCHOR_WEIGHT = 3.0`): a fact containing a query anchor as an
   exact token sequence — a typed entity from the query, or a
   whole structured identifier from checkpoint state (underscore /
   digit / camelCase; plain lowercase words are keys, not anchors)
   — counts the anchor tokens' surprisal three times. Partial
   overlap (identifier part, name part) earns nothing. Anchors
   match standalone and space-prefixed token variants (BPE
   boundary: "France" vs " France" — without the variant the gold
   capital fact earned no bonus). Date/number/function-word query
   entities are not anchors ("I" in a cake query otherwise anchors
   against "World War I", the §8.2 accident amplified).
2. **Specificity-scored bridge** (`expand_bridge_scored`):
   bridge score = introducing seed score × 0.65 ×
   log2(N/degree)/log2(N) over the bridge entity's degree in the
   store. The hop is priced by how much the entity narrows the
   store, in the same surprisal currency as seeds.
3. **Relative score floor** (`PackConfig::min_relative_score`,
   default 0.55): candidates below 0.55 × top candidate score are
   not packed at all — the budget is a ceiling, not a target
   (§2.8 extended from "no pack" to "smaller pack"). 0 disables.
4. **Per-predicate saturation**: the saturation count keys on the
   fact's predicate signature (frame words), not its source pack,
   so a repeated template discounts against itself.

Calibration was by sweep on both surfaces, and two settings were
forced by failures: bridge discount 0.5 with a 0.5 floor pushed
every bridge fact under the floor (specificity < 1) and probe
bridge recall collapsed 0.562 → 0.000; discount 0.8 re-flooded
production packs through hub-adjacent bridge facts. Floor 0.6
collapsed fix-fold-order's repack to its single top fact
(argument-order gold under the floor). Anchor weight 2 left the
braskel fact above a 0.5 floor; weight 3 excludes it and raised
gold retention on both surfaces. Anchoring every state identifier
(including locals like `state`/`value`) stacked bonuses until
fix packs collapsed to 1–2 facts; the structured-identifier
restriction is the fix.

**After, production** (same 16 queries/measurement): 430 pack
facts, avg 26.9 facts / 320 tokens, gold in pack 15/16 (the
two-hop capital query still misses; France official language is
back), gold precision 0.046 → 0.086, related precision
0.375 → 0.967, bridge share 0.142 → 0.035. Odisha capital:
51 facts / 2 related → 4 facts / 4 related, gold present.
Einstein-die: 61 facts / 44 bridge → 24 facts / 0 bridge.
Capital-of-France packs stay large (43 facts, 38 related): the
related band itself (citizens/communes of France) now clears the
floor, so precision there is bounded by subject-related volume,
not noise.

**After, coding packs** (same 15 packs): 106 facts, avg 7.1/pack;
gold-function 51 (0.481), distractor-library 19 (0.179), gold
function present 15/15. The braskel fact is out of
fix-window-swap's pack (5 facts, 4 of them qv_window facts).

**After, coding reader** (err-repack-fresh rerun on all 15 tasks
with the new packs, `bench/coding/run_cycle2.py`, 20 reader calls,
same reader/settings): **14/15** — single 5/5, multi 4/5, fix 5/5
(all five fix tasks pass at stage 1, including fix-checksum-order,
which had failed every previous variant, and fix-window-swap).
Cycle-1 comparison: 12/15 (fix 4/5, multi 3/5) at 22 calls.
The one remaining failure, multi-seal, is the precision/recall
edge in the other direction: its stage-2 repack is 3 facts and
the qv_seal facts fell under the floor, so the reader invented
`quorvex.key_state`. n=5/category, one run at temperature 0: the
per-task movement (window, checksum, multi-window now pass;
multi-seal still fails, now for a pack reason) is the evidence,
not the total alone.

**Invariants**: full test suite passes (73 tests, 5 new pinning
anchor/bridge/floor behaviour); probe direct recall 1.000 and
paraphrased 0.833/1.000/1.000 unchanged, direct precision
@500 0.012 → 0.048, bridge-on recall 0.562 @500 → 1.000 at every
budget (100/250/500 — the specific-entity bridge fact now clears
the floor while the chef band does not); English gate on batch 3
still leaks 0/10 unrelated, relevant 14/14; patch replacement
batch 2 → batch 3 still `patched_equals_fresh=true` (ingest
unchanged); Japanese alias measurement unchanged in outcome
(gold 9/11, English leak 0/10; Japanese unrelated packs still
leak, the §11.7 open question — Japanese packs also stay large,
44–58 facts, because alias-surface bands tie above the floor).
Repack demo still passes its targets, with smaller packs
(initial 5 → 2 facts).

Next candidates, in order: a per-subject volume cap or
predicate-diversity term strong enough for capital-of-France
style related-band packs; bridge-fact admission when the stage-2
gold is a function the state never names (multi-seal shape —
next-task anchors are currently only query entities, not
structured identifiers in the next task item); Japanese-side
anchor/gate calibration (§11.7).

Artifacts: `examples/pack_precision.rs`,
`bench/coding/run_cycle2.py`, `prompts/results_cycle2_*.jsonl`,
`results_cycle2.jsonl`, `summary_cycle2.json`.

### 12.6 Cycle 3: next-task anchoring for stage-2 gold (2026-12-11)

The remaining cycle-2 failure, multi-seal, was a pack-composition
failure: its stage-2 repack was 3 qv_rank facts and the qv_seal
facts fell under the relative floor. The proposed fix — anchor
structured identifiers in the next task item — is inert on this
bench as stated: no next-task item contains a structured
identifier; stage-2 functions are named in prose ("seal the
packet with a key state primed with seed 42 and 3 rounds") and
appear nowhere in state code, so they earned only plain
query-word weight against the stage-1 function's anchor bonus.
Measured generally, stage-2 gold functions were present in only
1/5 multi repacks (rebuilt from the cycle-2 stage-1 reader code;
the cycle-2 run's own stage-2 packs likewise lacked gold for
read/window/clamp/seal, and the reader passed three of those by
guessing names).

Rule adopted: checkpoint repack anchors include the next task
item's structured identifiers **and its content words** (lowercase
word runs ≥3 chars with a letter, minus closed keyword/function
lists; pure numbers excluded). The next task item is the
checkpoint's one piece of new specification; the original
request's words and plain state words remain unanchored (§12.5's
collapse measurement stands).

Measured: stage-2 gold present 1/5 -> **5/5** multi tasks
(multi-seal pack 3 facts / 71 tokens -> 6 facts / 136 tokens,
qv_seal and qv_prime both in; with the cycle-2 error text
included, 4/5 — multi-read's gold still misses). Stage-1 packs
byte-identical (106 facts over 15 tasks, gold present 15/15), so
nothing stage 1 measured moved. Reader check (multi stage 2
only, cycle-2 stage-1 code, fresh rewrite, same reader/settings,
5 calls; `prompts/results_cycle3_multi_stage2.jsonl`): 3/5 pass
vs cycle 2's 4/5 multi. Multi-seal still fails, now purely on
composition — the reader used qv_seal/qv_prime with correct
signatures from the pack but sealed each record separately and
returned a list of tags. Multi-read regressed: qv_read is still
absent from its pack and the reader guessed `state & 0xFFF`,
the cycle-1 failure shape. Evidence arrival — the structure's
job — improved decisively; composition remains the reader/harness
ceiling §12.2 identified. Kept on that basis, with the reader
regression recorded, not hidden.

Next candidates, in order: interrogative-to-property mapping for
predicate-word-less Japanese queries (§11.7); per-subject volume
cap for related-band packs (§12.5, still open); stage-2 pack
composition for the reader (evidence present but misapplied —
harness-side, e.g. fresh-rewrite variants already measured in
cycle 1).

### 12.7 Cycle 4: per-entity pack volume — entity saturation, marginal-gain floor, predicate-evidence exemption (2026-12-11)

The remaining §12.5 item: related-band packs. Capital of France
packed 43 facts (38 related) — not noise, but subject-related
volume: citizens, communes, and regions of France tied at one
anchor-only score (23.19 against gold 28.08) clearing the
relative floor. The band shares the query's subject *entity*,
not a predicate and not a subject key (each band fact's subject
is a different person or commune), so neither per-predicate
saturation nor a literal per-subject cap can see it. Three
mechanisms were swept on the same measurements (production
precision 16 queries, Japanese gate sets incl. the new
predicate-word-less set, English control, probe, coding
stage-1 packs), via env overrides in the measurement examples
so before/after is one binary:

- **Hard per-entity cap** (max N selected facts mentioning any
  one entity): rejected. Without exemption, cap 12 took
  production gold 15/16 -> 9/16 and probe paraphrased recall
  1.000 -> 0.729; even cap 28 with exemption lost an English
  control gold ("Where is Paris?", whose gold fact is an
  indistinguishable band member until the English interrogative
  row marks it). Gold facts sit in the tied band and are
  selected late by gain-per-token — short band facts win the
  race — so any unexempted volume rule fills or closes on the
  band first and then blocks the gold fact itself.
- **Marginal-gain floor alone** (pack only while saturated
  gain ≥ 0.55 × top score; saturation previously only
  reordered a budget-filling greedy, it never stopped it):
  production avg 28.2 -> 20.5 facts but gold 15/16 -> 13/16
  (Einstein-die, Germany capital), Japanese relevant gold
  30/30 -> 29/30. A higher ratio (0.65) is just a higher raw
  floor and broke probe bridge recall 1.000 -> 0.000 (bridge
  gold sits at ~0.6 × top, §12.5's calibration).
- **Predicate-evidence exemption** is what makes volume rules
  safe: candidates carrying relation evidence for the query —
  shared registered predicate word, interrogative-matched
  property id (§11.7), or a predicate-signature content word
  shared with the query (exact or prefix, "die" against "died
  in") — are exempt from the volume rules and do not count
  toward entity volume. With it, every swept variant recovered
  production gold 15/16 and Japanese gold 30/30 + 22/22.

**Rules adopted** (defaults in `PackConfig`): per-entity
saturation 0.98^n in the greedy gain (n = largest
already-selected mention count over the candidate's entities),
beside the existing per-predicate saturation 0.7^n; marginal-
gain floor at 0.55 × top score, the same value as the relative
score floor — the same floor applied to saturated gain instead
of raw score; predicate-evidence exemption on. The entity
saturation knee is the probe's paraphrased section, where gold
is an indistinguishable member of a 22-fact same-entity band:
0.98^21 ≈ 0.65 stays above the 0.55 marginal floor (recall
unchanged), 0.97^21 ≈ 0.53 falls under it (recall 0.958), 0.95
gives 0.729. Interaction with predicate saturation is
multiplicative in one gain: repeated templates discount fast
(0.7^n), same-entity diverse-predicate bands discount slowly
(0.98^n), and the marginal floor is the single stopping rule
for both. Bench configs that disable predicate saturation
(probe, coding) inherit the entity rule; measured there it is
inert (below).

**Before/after, same measurements** (before = end of cycle 3,
including the interrogative route's own effect where noted):

| measurement | before | after |
|---|---|---|
| JA relevant gold / avg pack | 30/30, 31.9 facts / 343 tok | 30/30, 26.0 / 277 |
| JA predicate-word-less gold / avg pack | 0/22, empty | 22/22, 20.5 / 229 |
| JA unrelated leaks | 0/24 | 0/24 |
| EN relevant / unrelated leaks | 14/14, 0/10 (avg 30.1 / 363) | 14/14, 0/10 (avg 20.6 / 236) |
| EN predicate-less control gold / avg pack | 5/6, 27.2 / 315 | 5/6, 18.7 / 214 |
| Production precision gold / avg pack | 15/16, 28.2 / 340 | 15/16, 18.9 / 215 |
| Production gold precision / related precision | 0.082 / 0.976 | 0.129 / 0.970 |
| Capital of France pack | 43 facts / 497 tok, 38 related | 30 / 423, 27 related |
| Probe direct / paraphrased / bridge recall | 1.000 / 0.833·1.000·1.000 / 1.000 | identical |
| Coding stage-1 packs | 106 facts / 2,343 tok, gold 15/15 | identical |
| Patch replacement batch 2 -> 3 | `patched_equals_fresh=true` | unchanged |
| Test suite | 78 tests | 81 tests, all passing |

Related precision dips slightly (0.976 -> 0.970) because the
facts cut are mostly related band facts; gold precision and
token cost are what improve. Capital-of-France-style packs
stay large-ish (30 facts): the band's predicates are diverse,
so neither saturation discounts it quickly, and every stronger
setting measured broke a gold set somewhere (probe paraphrased
at entity saturation ≤0.97, English control under caps,
bridge at marginal ratio >0.55). That is the measured frontier,
not a tuning oversight.

Next candidates, in order: reader check on the smaller packs
(coding bench rerun — pack composition changed on production/
Japanese surfaces, coding stage-1 packs are byte-identical, so
the open question is reader behaviour at ~215-token production
packs); the "Who created Wikipedia?" ranking miss (English
predicate-less control 5/6 — gold below the relative floor,
interrogative evidence currently opens gates and exempts, it
does not score); instance-of interrogatives （何ですか/とは何
-> P31), deliberately unmapped this cycle for lack of a
measurement set; stage-2 pack composition for the reader
(§12.6, still open).

### 12.8 Cycle 8: current-pipeline re-verification and fix extension (2026-12-11)

No library rule changed this cycle; the cycle measured what
cycles 3–7 did to the two reader surfaces. Reader confirmation
at the halved production packs is §9.8 (16/16, answers
identical to cycle 6, relevant packs 22.8 facts / 277 tok →
12.1 / 143).

**Coding bench, err-repack-fresh rerun on all 15 tasks**
(`bench/coding/run_cycle8.py`, same reader/settings/scoring,
20 calls). Stage-1 packs are identical to cycle 2 in facts and
tokens on all 15 tasks (106 facts / 2,343 tok total), as §9.7
recorded; stage-2 packs are where cycles 3–7 show.

| Category | cycle 2 | cycle 8 |
|---|---|---|
| single | 5/5 | 5/5 |
| multi | 4/5 | 3/5 |
| fix | 5/5 (all stage 1) | 5/5 (all stage 1) |
| **all** | **14/15** | **13/15** |

Per-task, the evidence moved one way and the reader the other.
Stage-2 gold functions present in multi repacks: 1/5 (cycle 2)
→ 4/5 (cycle 8) — qv_dedup/qv_window (multi-window),
qv_clamp_snap (multi-clamp), and qv_seal/qv_prime (multi-seal)
now arrive via next-task anchoring (§12.6), and the reader now
actually calls them where cycle 2 passed window/clamp by
hand-rolling the operation. The one remaining absence is
multi-read's qv_read, missing in both cycles: its signature
fact scores 0.532× the top candidate against the 0.55 relative
floor, and its width fact (0.622× top, above the floor) is cut
by budget exhaustion — the error band (ZV-114 lane facts from
the stage-1 failure) fills 244 of 250 tokens first
(`examples/pack_diag.rs`). Cycle 2 passed multi-read by
guessing `qv_read(state, 12)` with no qv_read fact in pack;
cycle 8 guessed `state & 0xFFF` instead, the same guess shape
§12.6 recorded. That single guess flip is the whole 14→13
movement; no task lost evidence. Multi-seal still fails, now
purely on composition with correct signatures in pack and used:
the reader sealed `ranked[0][1]` (a scalar) instead of the
packet list — the §12.6 composition ceiling, unchanged in
kind. Fix is 5/5 at stage 1 again, including
fix-checksum-order.

**Fix extension: ten new tasks, three conditions**
(`bench/coding/fix_extension_tasks.py`,
`run_fix_extension.py`; constant-role swaps centred —
seed/rounds, rounds/seed ×2, step/bias, hi/snap, size/stride,
alphabet/shift — plus three argument-order swaps; intended
solution determined by the broken code's constants plus pack
facts; 33 actual reader calls, err conditions share stage 1):

| condition | stage 1 | final | logical calls |
|---|---|---|---|
| repack (cycle-0 harness) | 3/10 | 6/10 | 17 |
| err-revision | 7/10 | 7/10 | 13 |
| err-fresh | 7/10 | **8/10** | 13 |

The err+fresh advantage is not n=5 noise in direction: on
fresh tasks it beats the cycle-0 harness by 2 tasks at fewer
calls, and the decomposition matches cycles 1–2 — immediate
error repack carries most of it (stage-1 pass 3/10 → 7/10,
initial packs gated empty on all ten), fresh rewrite adds one
(fix2-checksum-swap: revision re-anchored on the broken
(23, 7) roles, fresh swapped to rounds=7, seed=23). Combined
fix evidence is now 15 tasks: err-fresh 5/5 + 8/10.

Two tasks fail under every condition, both constant-role
salience, both with gold facts in the err pack:
fix2-checksum-even-seed (broken `qv_checksum(data, 42, 5)`) —
the reader satisfies the odd-rounds constraint by mutating the
constant (rounds=43 at stage 1, 41 at fresh stage 2, seed kept
at 5) instead of swapping roles to rounds=5, seed=42; and
fix2-quantize-swap (broken `qv_quantize(v, 3, 10)`) — the err
stage-1 attempt hand-rolled nearest-multiple rounding without
calling quorvex at all, after which the stage-2 repack
collapsed to a single distractor fact (the halvorn
nearest-multiple fact, 1 fact / 17 tok): state text with no
structured identifiers and a wrong-vocabulary error summary
gives the repack nothing true to anchor on, and the fresh
attempt invented a `nearest=True` keyword. The first failure
is the §12.4 candidate made concrete — a mechanical
constant-preservation check in the harness (generated numeric
constants vs broken-code constants) would flag 43/41/0-style
inventions deterministically. The second says checkpoint state
for fix tasks should retain the broken code's identifiers, not
only the reader's attempt: the spec source's anchors are lost
exactly when the reader abandons the library vocabulary.

**Invariants**: test suite 102/102; probe direct 1.000,
paraphrased 0.833/1.000/1.000, bridge 1.000 at every budget;
cycle-7 sweep adopted row reproduced exactly (production
15/16, related precision 0.992, 16.1 facts / 185 tok; Japanese
gold 30/30, predicate-less 22/22, leaks 0/24; English
predicate-less 6/6, leaks 0/10; two-hop 20/20); patch
replacement batch 2 → 3 `patched_equals_fresh=true`,
20,866 facts.

Next candidates, in order: (1) harness constant-preservation
check for fix tasks (flag generated constants absent from the
broken code; measured failure mode above, deterministic, no
pack change); (2) stage-2 pack budget allocation — next-task
gold crowded out by the stage-1 error band (multi-read:
signature fact at 0.532× top under the floor, width fact cut
by budget), e.g. a reserved share for next-task-anchored
candidates, swept against probe/gold sets before adoption;
(3) broken-code identifiers retained in fix checkpoint state
(quantize stage-2 collapse); (4) person-subject band volume
(§9.7, still open — reader-neutral so far at 19 facts).

### 12.9 Cycle 9: constant-preservation check, stage-2 budget reserve, spec-source retention (2026-12-11)

The three §12.8 residual candidates, implemented as general
deterministic rules and measured on the main 15 + fix-extension
10 under err-repack-fresh, same reader/settings/scoring
(`bench/coding/run_cycle9.py`). Stage-1 packs/prompts are
constructed exactly as cycle 8 / fix-extension err and asserted
prompt-identical to the recorded ones (25/25), so recorded
stage-1 attempts are reused verbatim; a stage-2 prompt that
comes out identical to the recorded one likewise reuses its
attempt. Only three tasks' prompts changed at all (multi-read,
fix2-checksum-even-seed, fix2-quantize-swap); the other 22
outcomes are inherited by prompt identity, not re-guessed.

**1. Stage-boundary budget reserve** (`PackConfig::
next_task_reserve_fraction` / `next_task_reserve_floor_ratio`,
applied in `repack::repack` only for `StageBoundary`
checkpoints with a next-task item; `pack` itself ignores the
fields, so every non-repack surface is unchanged by
construction). A stage-2 pack serves two evidence sources — the
previous stage's state/error band and the next task's new spec —
and one greedy over one budget lets the older band spend first.
The reserve packs candidates anchored by the next task but by
no state/spec identifier (new-spec evidence only) into a fixed
fraction of the budget above a lower relative floor, then fills
the rest under the ordinary floors kept absolute against the
global top score. Swept on the five recorded multi stage-2 jobs
(`bench/coding/sweep_cycle9.py`, no reader calls):

| reserve frac / floor | stage-2 gold | facts | tok | noise facts |
|---|---|---|---|---|
| 0 (cycle 8) | 6/7 | 37 | 852 | 4 |
| 0.15 / 0.55 | 7/7 (width fact only) | 37 | 854 | 4 |
| **0.20 / 0.50 (adopted)** | **7/7 (signature + width)** | **37** | **843** | **4** |
| 0.25 / 0.50 | 7/7 | 37 | 843 | 4 |
| 0.35 / 0.45 | 7/7 | 40 | 891 | 5 |
| 0.50 / 0.25 | 7/7 | 51 | 1058 | 5 |

Adopted 0.20 / 0.50: the smallest reserve that brings in both
qv_read facts (signature at 0.532× top, under the ordinary 0.55
floor; width above it but previously cut by exhaustion), on a
plateau (0.25/0.50 identical), before larger reserves start
buying noise. Stage-1 gold retained 6/6 at every setting.
Presentation order of the merged set follows the ordinary pack
order (top score first, rest by gain/token, second pick last):
reserve-first ordering was measured first and rejected — it
changed no fact set on multi-window/clamp/seal yet flipped
multi-window's reader from `keep='first'` to `keep=True`. With
ordinary-order merge, the four multi packs whose set the reserve
leaves unchanged are byte-identical to cycle 8; only multi-read
changes (+qv_read signature/width, −sealing-rounds and
prime-rounds facts, 10 facts 244 → 235 tok).

**2. Spec-source retention** (`RepackRequest::spec_texts`): the
broken code is passed as a spec text on fix stage-2 repacks; its
structured identifiers anchor the pack and its keys join the
query deduplicated against the state keys, so a reader attempt
that kept the vocabulary produces the identical query and pack,
and one that dropped it no longer loses the spec anchors.
Measured on all 15 fix tasks' recorded stage-1 attempts as
hypothetical stage-2 packs: 14/15 packs byte-identical;
fix2-quantize-swap recovers from the collapsed 1 fact / 17 tok
distractor pack to 6 facts / 136 tok with qv_quantize gold in.

**3. Harness constant-preservation check**
(`bench/coding/harness_checks.py`): numeric literals in the
generated code (AST; subscript/slice indices exempt — position
is often stated in words; magnitudes compared) must appear in
{broken code, task description, pack}. A flag on a failed
attempt gates a mechanical note into the next fresh prompt —
generic first (no invented value, no reader code, fresh form
preserved); a second consecutive flag earns one extra fresh
retry (stage 3, skipped on prompt identity) with an escalated
note naming the invented constants as forbidden and listing the
given constants to preserve by role assignment. Audited on all
63 recorded cycle-8/fix-extension attempts: 0/38 passing
attempts flagged, 10/25 failing attempts flagged. Known escape,
by construction of the allowed set: an invented 0 passes when
the pack states a range containing 0 (fix2-checksum-swap's
seed=0 stage 1 is not flagged).

**Reader before/after** (logical calls count each stage once;
the final design submitted 5 new prompts, 30 attempts reused by
prompt identity; 11 distinct new reader calls were spent across
the cycle including the rejected reserve-first ordering):

| set | cycle 8 | cycle 9 | logical calls |
|---|---|---|---|
| main single | 5/5 | 5/5 | 5 → 5 |
| main multi | 3/5 | **4/5** | 10 → 10 |
| main fix | 5/5 | 5/5 | 5 → 5 |
| **main all** | **13/15** | **14/15** | 20 → 20 |
| fix extension | 8/10 | **10/10** | 13 → 15 |
| fix combined | 13/15 | **15/15** | 18 → 20 |

Per-task movement is exactly the three targeted failures.
Multi-read now calls `qv_read(state, 12)` with the signature in
pack (reserve; its stage-1 lane=0 invention also drew the
generic constant note, so the reader-level attribution is joint
— the pack-level sweep above isolates the reserve).
Fix2-checksum-even-seed repeated rounds=43 verbatim under the
generic note, then swapped to rounds=5, seed=42 under the
escalated note at stage 3. Fix2-quantize-swap, with gold back
in pack via spec retention, gamed the generic note (bias=0,
the preserved 3 parked in an unused variable), then produced
`qv_quantize(v, 10, 3)` under the escalated note. The generic
note alone stopped neither invention; escalation stopped both,
at +1 call each. Multi-seal still fails on composition with
correct signatures in pack (seals `ranked[0][1]`, a scalar,
instead of the packet list) — its prompt is byte-identical to
cycle 8, the §12.6 composition ceiling, now the only main-set
failure.

**Invariants**: test suite 104/104 (102 + spec-retention and
reserve tests); probe direct 1.000, paraphrased
0.833/1.000/1.000, bridge 1.000 at every budget; cycle-7 sweep
adopted row reproduced exactly (production gold 15/16, related
precision 0.992, 16.1 facts / 185 tok; Japanese gold 30/30,
predicate-less 22/22, leaks 0/24; English predicate-less 6/6,
leaks 0/10; two-hop 20/20); patch replacement batch 2 → 3
`patched_equals_fresh=true`, 20,866 facts; repack demo
unchanged.

Next candidates, in order: (1) multi-seal composition — the
last main-set failure is evidence present but misapplied
(scalar vs packet list); a harness shape check (seal argument
must be a list construction) or a pack-composition variant are
the two routes, neither measured yet; (2) escalated constant
note at stage 2 directly, skipping the generic note — would
save the stage-3 call on both measured tasks, at the anchoring
risk the ladder was designed to defer; needs fresh flagged
tasks to measure, not these two; (3) string/boolean literal
preservation as the same check's other half (the measured
`keep=True` invention shape); (4) person-subject band volume
(§9.7, still open — reader-neutral so far).

### 12.10 Cycle 10: literal/shape preservation check — composition failure closed (2026-12-11)

The two §12.9 residual candidates, measured in order: multi-seal
composition (evidence present, scalar sealed instead of the
packet list) and string/boolean literal preservation (the
`keep=True` invention shape). Same reader/settings/scoring,
main 15 + fix-extension 10 under err-repack-fresh
(`bench/coding/run_cycle10.py`); stage-1 prompts asserted
identical to recorded (25/25) and every later prompt identical
to a recorded cycle-8/fixext/cycle-9 prompt reuses its attempt,
so only changed prompts cost calls.

**Diagnosis first: pack-composition variant rejected**
(`bench/coding/run_cycle10_packvariant.py`, 3 new calls; two
multi prompts came out unchanged and were reused). General
rule: next-task signature/shape facts first in stage-2 pack
presentation, fact set and everything else exactly cycle 9.
Multi measured **3/5 vs cycle-9 4/5**: multi-seal still sealed
a scalar (now per record in a loop, returning a tag list) and
multi-window flipped `keep='first'` → `keep=True` again, the
presentation-order volatility §12.9 already recorded. The seal
shape fact was already second in its 7-fact pack; ordering is
not the missing evidence. The harness route was chosen because
it is gated on a flagged failure: passing tasks' prompts are
byte-identical by construction.

**Literal/shape check** (`bench/coding/harness_checks.py`,
`literal_shape_flags`): everything derived mechanically from
the pack and spec texts (broken code + task), no per-task
rules — signatures from `name(p1, p2, ...)` facts; collection
parameters from signature facts mentioning a list/packet/
sequence/records; scalar parameters from "one value" facts;
string enums from "The X argument of f must be the string ..."
facts; boolean parameters from "X is/set to True/False";
return shapes from "f returns ..." facts and from the task
request's return clause ("return only the tag" is one value,
"return the list of windows" a collection). Argument shape is
a small AST dataflow (literals/arithmetic/double subscripts/
loop-element subscripts scalar-shaped; list/tuple/comprehension
/slice collection-shaped; names inherit their assignment;
unknown never flagged). Flags: scalar↔collection argument
mismatch, solve() return-shape mismatch, boolean literal for a
non-boolean parameter, single-token string literal absent from
the spec texts (enum refinement: if the spec texts mention an
enum value only that value is preserved — amber where the
broken code says velvet flags; if they mention none, any enum
value the pack states is allowed), and keyword names absent
from the pack signature. Error-message strings and exception
constructors are exempt; constants/words in a raised-error
message the harness itself showed are given, not invented
(returned/expected values in the summary are not).

**Audit before connecting** (`bench/coding/audit_cycle10.py`):
140 unique recorded attempts (cycles 0/1/2/8/9 + fix
extension) against the full spec corpus as pack superset:
**0/69 passing attempts flagged, 15/71 failing flagged**
(shape 6, bool 4, return-shape 2, kwarg 2, string 3, enum 1;
kinds overlap). Cycle-9 lineage with real packs: 0/28 passing,
1/7 failing (multi-seal; the other failures are
constant-flagged). Both pack-variant failures flag against
their reordered packs. Connected on that basis, unified with
the cycle-9 constant ladder: generic notes (kinds only) on a
first flag, escalated notes naming each flagged
argument/constant on a consecutive second flag, flagged
failures earning fresh retries up to stage 4, skipped on
prompt identity.

**Reader before/after** (logical calls count each stage once):

| set | cycle 9 | cycle 10 | logical calls |
|---|---|---|---|
| main single | 5/5 | 5/5 | 5 → 5 |
| main multi | 4/5 | **5/5** | 10 → 12 |
| main fix | 5/5 | 5/5 | 5 → 5 |
| **main all** | **14/15** | **15/15** | 20 → 22 |
| fix extension | 10/10 | 10/10 | 15 → 15 |
| fix combined | 15/15 | 15/15 | 20 → 20 |

Per-task movement is exactly multi-seal, in two flagged steps
that mirror the constant ladder's shape. Stage 2 (reused)
sealed `ranked[0][1]` → shape flag → stage 3 generic shape
note: the reader fixed the argument shape (`packet = [value]`)
but kept per-record composition, sealing each element and
returning a tag list — caught by the return-shape flag (the
argument check alone passes a singleton list), which was added
as a general rule at that point and re-audited (0/69 above
includes it) → stage 4 escalated note naming the return-shape
break and the aggregation rule (collect every element into a
single collection, one call, return the single result):
`packet = [rec[1] for rec in ranked]`, one `qv_seal`, tag
returned. Generic note alone again did not finish the repair;
escalation did, at +2 logical calls on the one task. No other
task's prompt changed at any stage (stage-1 literal/shape
flags: none; all stage-2 prompts identical to recorded).
Distinct new reader calls spent across the cycle: 6 (pack
variant 3, seal stage 3, one superseded stage-4 attempt under
a pre-refinement note that flagged the reader's error-message
string and the ZV-302 range constants — the two exemptions
above — and the final stage 4); the final design submits 2
new prompts.

**Invariants**: test suite 104/104; probe direct 1.000,
paraphrased 0.833/1.000/1.000, bridge 1.000 at every budget;
cycle-7 sweep adopted row reproduced exactly (production gold
15/16, related precision 0.992, 16.1 facts / 185 tok; Japanese
gold 30/30, predicate-less 22/22, leaks 0/24; English
predicate-less 6/6, leaks 0/10; two-hop 20/20); patch
replacement batch 2 → 3 `patched_equals_fresh=true`, 20,866
facts; repack demo unchanged. No library (Rust) rule changed
this cycle; both measures are harness-side.

**Saturation, honestly**: the coding bench is now saturated —
main 15/15 and fix 15/15 leave no failure in-set to measure
against, and the production/Japanese/two-hop rows have not
moved since cycle 7 (gold 15/16, precision 0.992, 16.1/185)
because cycles 8–10 changed only harness behaviour around
unchanged packs. Further tuning on this set would measure
prompt-identity reuse, not improvement. Next candidates, in
order: (1) fresh task sets in the same frame (new multi
aggregation shapes, new fix literal-role swaps) to measure
whether the check ladder generalises or was fitted to
multi-seal's two steps — the audit says the flags are general,
the note efficacy is n=1 task at escalation; (2) escalated
note at the first retry, skipping generic — would have saved
one call on multi-seal and both cycle-9 tasks, at the
anchoring risk the ladder defers; needs the fresh flagged
tasks from (1); (3) person-subject band volume (§9.7, still
open — reader-neutral so far).

### 12.11 Cycle 11: fresh task set — ladder generalisation measured, escalated-first rejected (2026-12-11)

The two §12.10 candidates, measured on a fresh set
(`bench/coding/cycle11_tasks.py`, 14 tasks, none overlapping the
main 15 or fix-extension 10; `run_cycle11.py`, same
reader/settings/scoring, err-repack-fresh): 7 multi aggregation /
shape-transform tasks (window heads -> seal packet, ranked third
elements -> checksum, dedup -> fold -> read, merge -> quantize ->
windows, clamp -> seal returning only the sealed list,
seal -> unseal -> checksum, merge -> dedup -> checksum) and 7 fix
tasks (string-enum role swaps dedup keep/items and decode
shift/alphabet, bool/int role swap rank flip/key_index, shape
mismatches seal-of-scalar, per-element checksum, collection to a
scalar parameter, unseal order). Gold spec is in the stage-1 pack
for every task's stage-1 API and in the stage-2 pack for all but
one stage-2 API (below). Conditions share stage 1; identical
later prompts reuse attempts (temperature-0 identity); logical
calls count every stage run. A fourth diagnostic condition
(no notes, any failure earns fresh retries to stage 4) separates
the extra-call effect from the note effect.

**First measurement (cycle-10 checks unchanged), 40 reader
calls:**

| condition | multi | fix | all | logical calls |
|---|---|---|---|---|
| (a) err+fresh, no checks | 3/7 | 6/7 | 9/14 | 22 |
| (b) + ladder generic->escalated | 3/7 | 7/7 | 10/14 | 26 |
| (c) + escalated from first retry | 3/7 | 7/7 | 10/14 | 27 |
| (d) no notes, retries to stage 4 | 3/7 | 7/7 | 10/14 | 32 |

Stage 1: multi 6/7 partial (seal-unseal returned the pair),
fix 6/7 solved outright — the literal-role swaps the ladder was
built around mostly no longer reach it. The one fix failure
(rank bool swap: hallucinated `qv_prime(records)`, then wrong
key_index with an invented seed 0) is where conditions separate:
generic note repaired it at stage 3, escalated-first made it
worse first (invented 123, shape+bool flags) and needed stage 4,
no-note retries also needed stage 4. Multi stage 2 failed 4/7
with gold in pack, in four distinct shapes, only two flagged:
window-seal discarded the `qv_seal` result and invented the tag
via `qv_checksum` (unflagged: constants given, return shape
scalar); clamp-seal returned the seal pair instead of the sealed
list (unflagged: the pack lacked the pair-return fact and carried
the pellucid distractor "returns only the sealed bytes and no
tag"); dedup-fold-read used `lane=1` and `state & 0xFFFF`
(constant-flagged; notes fixed the lane, the mask persisted —
the stage-2 pack never contained `qv_read`, the one gold miss,
so no note could supply it); merge-dedup-checksum used `keep=0`
(constant-flagged; both notes fixed keep='last' but the stage-3
repack had dropped every `qv_merge` fact, the reader invented
`quorvex.merge`, unflagged, and repeated it verbatim under the
escalated note at stage 4 — a note cannot supply a name the pack
lost). Verdict on the §12.10 question: the flags generalise, the
note ladder's pass gain on fresh tasks is +1/14 over no-check
and +0 over retry-matched no-note at fewer calls (26 vs 32);
escalated-first is not better than generic-first on any task
here (equal pass, +1 call, one worsening) — the generic stage
of the ladder stays.

**Check extension from the failure shapes** (general rules,
`harness_checks.py`): pair as a distinct return shape ("returns
a pair" facts; expected-pair guard), unknown function name
(module-qualified call to a name no pack/spec identifier token
names), discarded library result (bare call to a named library
function), and non-string literal for a string-enum parameter.
Audit before connecting (`audit_cycle11.py`): prior 142 unique
attempts against the full-spec superset **0/70 passing flagged,
36/72 failing** (was 15/71 at cycle 10; unknown-fn is most of
the gain); cycle-11 attempts against real packs 1/18 passing
flagged (a dead `qv_prime` call inside passing code — no
consequence, the ladder stops on pass), 9/22 failing. The pair
rule still escapes clamp-seal: its pack has no pair fact.

**Remeasurement with the extended check** (5 new reader calls;
every other prompt identical and reused, so (a)/(d) are unchanged
by construction):

| condition | multi | fix | all | logical calls |
|---|---|---|---|---|
| (a) err+fresh, no checks | 3/7 | 6/7 | 9/14 | 22 |
| (b) + ladder, extended check | **4/7** | 7/7 | **11/14** | 29 |
| (c) + escalated-first, extended | 3/7 | 7/7 | 10/14 | 30 |
| (d) no notes, retries to stage 4 | 3/7 | 7/7 | 10/14 | 32 |

Window-seal is the movement: discarded-result flag -> generic
call note (per-element tags, return-shape flag) -> escalated
note -> single packet, one seal, tag returned, at stage 4 —
the multi-seal two-step shape on a fresh task. Escalated-first
on the same task invented rounds=5 at stage 3 and fell back to
per-element tags at stage 4: anchoring risk realised, second
task where escalated-first underperforms generic. Merge-dedup
gained the unknown-fn flag and a stage-4 retry in both note
conditions and still repeated `quorvex.merge` verbatim — pack
gold loss, not note wording, is its binding constraint.
Residual failures, all conditions: dedup-fold-read (`qv_read`
never packed), clamp-seal (pair fact never packed, distractor
present), merge-dedup (`qv_merge` dropped at stage 3). All three
are pack-side, none is a composition the reader had the
evidence for. This remeasurement is in-set for the new flags
(fitted to these shapes, audited general, not yet fresh-set
verified); the fresh-set verdict above is the generalisation
measurement.

**Invariants**: main 15/15 and fix-extension 10/10 reproduced
with 0 new reader calls (every prompt identical under the
extended check; stage-1 prompts 25/25 identical to recorded);
test suite 104/104; probe direct 1.000, paraphrased
0.833/1.000/1.000, bridge 1.000 at every budget; cycle-7 sweep
adopted row reproduced exactly (production gold 15/16, related
precision 0.992, 16.1 facts / 185 tok; Japanese gold 30/30,
predicate-less 22/22, leaks 0/24; English predicate-less 6/6,
leaks 0/10; two-hop 20/20); patch replacement batch 2 -> 3
`patched_equals_fresh=true`, 20,866 facts; repack demo
unchanged. No library (Rust) rule changed; the extension is
harness-side.

Next candidates, in order: (1) pack gold retention across
retries — all three residual failures are evidence the pack
dropped or never admitted (`qv_read` under the stage-boundary
reserve, `qv_merge` at stage 3, the seal pair fact against a
distractor); spec-source retention for multi retries (stage-1
attempt as spec text, as fix already gets its broken code) and
reserve floors on retry stages are the two general routes,
neither measured; (2) a second fresh set to verify the extended
check out-of-set, since its +1 here is in-set; (3)
person-subject band volume (§9.7, still open).

### 12.12 Cycle 12: pack gold retention — anchor bands survive retries, extended check measured out-of-set (2026-12-11)

The two §12.11 candidates, measured together: pack gold
retention across retries (all three cycle-11 residual failures
were evidence the pack dropped or never admitted) and a second
fresh set for the extended check. Same reader/settings/scoring,
err-repack-fresh (`bench/coding/run_cycle12.py`). Conditions:
(a) no checks, before packs, stops after stage 2; (b) extended
check ladder, before packs — the cycle-11 protocol, reproduced
on the cycle-11 set at 11/14 with 0 new calls by prompt-identity
reuse; (c) ladder + retention design below. Before packs are
the same binary with the new rules env-disabled
(`BABELEA_RESERVE_AT_RISK=0`, `BABELEA_RETENTION_FLOOR=0`).
Sets: cycle-11 14 (in-set for retention), cycle-12 fresh 10
(`bench/coding/cycle12_tasks.py`: 5 multi aggregation — ranked
second elements -> seal returning only the sealed list, window
last elements -> checksum, encode -> dedup characters, merge ->
fold -> bit reading, clamp -> windows; 5 fix — seal pair
returned as tag, unknown rank keyword, discarded checksum,
encode alphabet/shift swap, window size as a list), and main 15
+ fix-extension 10 as invariant (condition c only).

**Diagnosis first** (recorded cycle-11 jobs, pack level, no
reader calls; `bench/coding/sweep_cycle12.py`, 25 stage>=2 jobs
deduplicated across conditions, 17 of them retries): gold
function presence 57/72, retry gold 35/49. Spec-source
retention alone (stage-1 attempt as spec text, the fix route)
recovers only 59/72 — the anchor returns but the relative floor
still drops the band (merge-dedup stage 3: qv_merge
argument-order fact at 0.543x top against the 0.55 floor,
signature 0.403x; window-seal qv_window band likewise). Lowering
the reserve floor (0.45/0.40/0.35) or widening the reserve
(0.35/0.50) buys no gold except at 0.50/0.35 (63/72) with
distractor facts 10 -> 30: the reserve race is lost to
generic-word matches, and named-band facts are reserve-ineligible
by construction (they match a state/spec anchor). The binding
constraint is the global relative floor against a top score the
loud bands inflate on retries — qv_read's signature is 0.485x
top at stage 2 and 0.379x on retry at the same absolute score.

**Design adopted** (three general rules; library defaults,
`pack` itself unchanged so every non-repack surface is identical
by construction):

1. **Spec-name retention** (harness): the structured call names
   of the stage-1 attempt — its named function group, extracted
   by AST, no comments/docstrings/variables — are passed as spec
   text on every later multi repack, as fix already gets its
   broken code. Alone it changes no recorded pack (25/25
   byte-identical on cycle-11 jobs with names only; verbatim
   stage-1 text changes 2/25 through docstring keys and was
   rejected for that pollution). Its value is as the anchor
   source rule 2 retains for, when a retry attempt has dropped
   or invented the name (`quorvex.merge`).
2. **Anchor-band retention** (`PackConfig::
   anchor_retention_floor_ratio`, default 0.35): in `repack`,
   every anchor the artefact names — structured identifiers
   from state+spec texts, then next-task content words — keeps
   at least one packed fact matching it. An anchor with none
   retains its best candidate at or above 0.35x top, exempt
   from the relative/marginal floors; budget room is made by
   evicting lowest gain-per-token band duplicates, never the
   top fact, never a sole anchor representative. A pack needing
   no retention is byte-identical. Swept: gold full on the
   plateau 0.31-0.37, distractors rise below it (23 at 0.30,
   14 at 0.35 before rule 4), the qv_read retry band (0.379x)
   falls out at 0.38; named-only retention reaches 67/72
   (prose-named qv_read needs the next-task words).
3. **At-risk reserve** (`PackConfig::
   next_task_reserve_at_risk_only`, default on): the cycle-9
   stage-boundary reserve is spent only on candidates below the
   ordinary relative floor — the ones the ordinary pack would
   drop. Safe new-spec facts are packed by the rest phase
   anyway; letting them pre-spend the reserve starved the seal
   pair fact (0.523x top, reserve-eligible, budget spent on
   signature facts above the floor). This is also the retry
   stage's reserve application: retries keep the stage-boundary
   checkpoint, and the at-risk restriction is what makes the
   reserve reach shape facts once the state band is loud.
4. **Rival-identifier exclusion** (measured necessity, below):
   retention additions and at-risk reserve candidates must not
   introduce a structured name sharing a name part with a
   different established name (`sunder_dedup` against packed
   `qv_dedup`); a name already established is not a rival
   (`qv_window` beside `nexal_window`), and a genuinely new
   name colliding with nothing (`qv_read`) is admitted.

Pack level on the recorded cycle-11 jobs, spec + at-risk +
retention 0.35 with the rival exclusion: **gold 72/72** (retry
49/49), signature presence 61/72, seal pair fact 2/9 jobs,
distractor facts 8 (before 10), 206 facts / 4,859 tok over 25
jobs (before 191 / 4,453). Retention is not free: packs grow
~9% in tokens on these jobs.

**First reader measurement, and the rival failure**: without
rule 4, condition c measured cycle-11 14/14 and cycle-12 9/10
but main multi-window regressed (main 14/15): the
occurrence-word retention admitted the `sunder_dedup` fact and
the reader called `quorvex.sunder_dedup` — a name the pack
itself supplied, so the unknown-name check cannot flag it, and
no retry was earned. Encode-dedup on the fresh set shows the
same shape in the before packs (sunder fact ordinary-packed,
reader picks it, unflagged). Rule 4 removes exactly the
introduced rivals; pack gold stays 72/72 and distractors fall
to 8.

**Reader before/after** (logical calls count every stage run;
81 reader calls were spent across the cycle including the
superseded pre-rival packs and cache resubmissions, the final
design's trajectories reuse recorded attempts wherever prompts
are identical):

| set | (a) nocheck | (b) ladder, before packs | (c) ladder + retention |
|---|---|---|---|
| cycle-11 multi | 3/7 (14c) | 4/7 (20c) | **7/7 (14c)** |
| cycle-11 fix | 6/7 (8c) | 7/7 (9c) | 7/7 (9c) |
| cycle-11 all | 9/14 (22c) | 11/14 (29c) | **14/14 (23c)** |
| cycle-12 multi | 1/5 (10c) | 1/5 (15c) | **4/5 (13c)** |
| cycle-12 fix | 5/5 (5c) | 5/5 (5c) | 5/5 (5c) |
| cycle-12 all | 6/10 (15c) | 6/10 (20c) | **9/10 (18c)** |
| main all | — | 15/15 recorded (§12.10) | **15/15 (single 5, multi 5/11c, fix 5)** |
| fix-extension | — | 10/10 recorded | **10/10** |

Per-task movement, cycle-11: all three §12.11 residual failures
pass at stage 2 under c (dedup-fold-read with qv_read retained,
clamp-seal with the pair fact reserve-admitted, merge-dedup with
the qv_merge band retained) and window-seal passes at stage 2
instead of stage 4 — retention removes the retries the ladder
was spending. Stage>=2 gold presence in the actual trajectories:
cycle-11 c 24/24, cycle-12 c 22/22, main c 21/21 (b: 37/44 and
22/28). Average stage>=2 pack grows (cycle-11 8.1f/186t ->
9.0f/208t, cycle-12 7.3f/168t -> 9.4f/215t) and still passes
more, at fewer logical calls.

**Extended check out-of-set, honestly**: on the fresh set the
ladder alone gains nothing (b = a = 6/10 at +5 logical calls).
The flags fire correctly (shape on rank-seal-list, return-shape
on window-checksum, discarded on merge-fold-read under c), but
under before packs the notes cannot repair what the pack lost
(window-checksum stage 3/4 packs drop qv_window, merge-fold-read
drops qv_merge then invents a name), encode-dedup's
sunder_dedup call is unflagged by construction, and all five
fresh fix tasks solve at stage 1 so the check is never exercised
there. Under retention the same generic notes repair
window-checksum and merge-fold-read at stage 3 — the ladder's
measured value is joint with evidence presence, not standalone.
The one residual failure in any set under c is rank-seal-list:
generic note converts per-element seal of a scalar into
per-element seal of a singleton list returning a list of pairs,
which no current flag catches (return shape is a collection, as
asked; the element shape is wrong), so no escalated retry is
earned. That is a composition ceiling of the same shape as
multi-seal's stage 3 in §12.10, one level down.

**Invariants**: main 15/15 and fix-extension 10/10 under c
(above; multi-seal now passes at stage 3, one call earlier than
§12.10); test suite 105/105 (104 + anchor-retention test); probe
direct 1.000, paraphrased 0.833/1.000/1.000, bridge 1.000 at
every budget; cycle-7 sweep adopted row reproduced exactly
(production gold 15/16, related precision 0.992, 16.1 facts /
185 tok; Japanese gold 30/30, predicate-less 22/22, leaks 0/24;
English predicate-less 6/6, leaks 0/10; two-hop 20/20); patch
replacement batch 2 -> 3 `patched_equals_fresh=true`, 20,866
facts; repack demo unchanged. Non-repack surfaces are unchanged
by construction (retention and the reserve live in `repack`;
`pack` ignores the new fields).

**Saturation, honestly**: cycle-11 is now saturated (14/14) and
main/fix-extension remain saturated; the fresh set sits at 9/10
with the one failure a flag-coverage gap, not evidence loss —
gold presence in c trajectories is 22/22 there. Pack-side gold
retention on this bench is measured closed; further pack tuning
would trade pack size against reader volatility (the sunder
episode) with no failure left to measure. Next candidates, in
order: (1) return-element shape check (a returned collection
whose elements are pair-shaped where the task asks for one
element type — the rank-seal-list residual; audit false-flag
rate on recorded attempts before connecting, as cycles 10-11);
(2) rival-name flag in the harness as defence in depth for
ordinary-packed distractor names (encode-dedup before-pack
shape: a module-qualified call to a minority-prefix name the
pack supplied); (3) person-subject band volume (§9.7, still
open).

### 12.13 Cycle 13: element/component and rival flags, predicate-class saturation (2026-12-11)

The three §12.12 candidates, measured together: return-element
shape check, harness rival-name flag, and person-subject band
volume (§9.7). Two adopted with measured effect, one adopted
as defence whose target task still fails for a different,
now-measured reason.

**Return-element shape + component selection** (harness,
`harness_checks.literal_shape_flags`). Expected element shape
is derived mechanically from the return clause ("list of X",
"<scalar noun> list", a plural head noun) through a small
noun-shape table; unmapped nouns are unknown and never flag.
Actual element shape is a dataflow over the returned
expression: comprehension/list element shapes, append/extend
accumulation, tuple-unpacking and constant indexing of a
pair-returning call whose components the pack describes
("returns a pair of the sealed byte list and an integer tag"
-> (collection of scalars, scalar)), and collection-returning
calls whose pack fact describes their elements. A pair element
satisfies a collection expectation (a window may be a tuple);
only scalar against non-scalar mismatches. Diagnosis during
the audit changed the design: rank-seal-list's packs carry no
seal-pair fact in any condition/stage, so pack-derived return
types alone cannot see the residual. The spec text can:
"return only the sealed byte list" selects one component of a
multi-part result — "only" is meaningless otherwise — so a
returned collection accumulated from whole library-call
results flags as a collection of unselected results, and
returning one whole call result where only a component is
named flags as return-shape, whatever the result type is.
The escalated note gained a component sentence (unpack/index
the single result, return the named component) after the
first escalated retry fixed the aggregation and returned the
whole pair under a footer that said "return the single
result".

**Rival-name flag** (harness). A module-qualified call to a
name the pack supplied for a different library
(`quorvex.sunder_dedup`) is known, so unknown-fn cannot catch
it. Established naming is derived mechanically: a
naming-convention fact in pack/spec ("Every quorvex function
name starts with the prefix qv_") when present, else the
dominant name prefix among distinct structured names in
pack+spec (at least 3 distinct names, at least 3x the
runner-up). A known name with a non-established prefix whose
suffix is shared with an established name is a rival; calling
it on the target module in a single-library-import context
(or importing it from the target module) flags with its own
generic note. A deliberate second-library import is not
flagged by the dominant route.

**False-flag audit before connecting** (`audit_cycle13.py`,
both new kinds): all 226 unique recorded attempts across the
four task sets against the full spec corpus as pack (a
superset of any real pack): passing attempts flagged 0/114
by either new kind; failing flagged 3/112 element-shape and
1/112 rival, and the sole-flag failures are exactly the two
§12.12 residuals (rank-seal-list stage 3, encode-dedup stage
2). Against real packs extracted from recorded prompts
(205 attempts): passing 0/125, same sole-flag failures.
Pre-existing kinds flag 1/114 passing on the superset and
2/125 on real packs (a discarded useless `qv_prime` call in
an otherwise correct fix, and a cycle-2 `qv_read` call whose
pack lacked the name) — recorded, not changed this cycle;
the ladder only retries flagged failures.

**Coding before/after** (err-repack-fresh, same reader/
settings; before = recorded cycle-12 trajectories, after =
`run_cycle13.py`, 6 actual new reader calls across two runs):

| set | before (cycle 12) | after (cycle 13) |
|---|---|---|
| main 15 + fix-extension 10, c | 25/25 (36c) | **25/25 (36c)** |
| cycle-11 14, c | 14/14 (23c) | **14/14 (23c)** |
| cycle-12 10, c | 9/10 (18c) | 9/10 (19c) |
| cycle-12 10, b (before packs) | 6/10 (20c) | 6/10 (23c) |

Rank-seal-list is the honest centre: the element flag fires
at stages 2-3, the escalated retry earns stage 4 and fixes
the aggregation (one seal of the whole packet), then returns
the whole pair `sealed` — flagged by the new component rule,
but the stage cap is 4 and the pack still contains no
seal-pair fact, so the reader believes `sealed` is the byte
list (its comment says so). Flag coverage is closed; the
residual is now an evidence-fact gap inside the retained
band — gold *name* presence (22/22 in cycle 12) does not
imply gold *shape-fact* presence. Encode-dedup under before
packs: the rival flag fires, the retry drops `sunder_dedup`
for `qv_dedup`, and the task still fails because the stage-3
before pack has collapsed to two dedup facts with no
`qv_encode` signature, so the reader invents `velvet_encode`
then `encode_velvet` (both unknown-fn flagged). The defence
works mechanically; before-pack evidence loss is the binding
constraint there, as in cycle 12. Under retention packs
encode-dedup already passed and is unchanged.

**Person-subject band volume** (§9.7 open item, closed for
non-asked relations). Diagnosis first: Einstein-born's
21-fact / 253-tok pack is 10 occupation facts whose predicate
signatures each embed the untyped value ("s occupation is
inventor / physicist / philosopher …"), so per-signature
saturation (0.7) never discounts the band — strengthening it
to 0.15 moves the person average only 216 -> 208 tok. The
band facts are not predicate-evidence exempt; they simply
score as subject evidence under anchor parity and pass the
relative/marginal floors. Candidates swept on the cycle-7
measurement sets plus a person column (8 person-subject
production queries; `examples/cycle13_sweep.rs`, base row
reproduces cycle 7 exactly):

| candidate | prod avg | person avg/max | 2-hop | JA avg | verdict |
|---|---|---|---|---|---|
| base (cycle 7 adopted) | 16.1/185 | 19.4/216/253 | 20/20 | 116 | — |
| predicate saturation 0.15 | 15.6/179 | 18.6/208/242 | 20/20 | 114 | rejected: signatures distinct |
| entity saturation 0.97 | 14.6/159 | 17.5/180/243 | 20/20 | 101 | not adopted: coding/probe surface |
| entity saturation 0.96 | 13.1/140 | 15.5/154/243 | 19/20 | 94 | rejected |
| relative floor 0.60 | 14.6/165 | 18.1/194/243 | 20/20 | 88 | rejected: EN predicate-less 5/6 |
| marginal floor 0.65 | 13.5/147 | 16.5/169/243 | 19/20 | 73 | rejected |
| class saturation, derived merged | 11.8/133 | 12.2/134/199 | 19/20 | 77 | rejected form |
| **class saturation, direct only** | **11.8/133** | **12.2/134/199** | **20/20** | **77** | **adopted** |

**Rule adopted**: predicate-class saturation keying
(`PackConfig::predicate_class_saturation`, default on):
saturation counts group by predicate class — registered
predicate ids when present, else the signature truncated
after its first non-initial copula ("s occupation is"), else
its first three words ("is a citizen") — for direct facts
only. Derived conclusions keep the full-signature key: their
signature embeds the composed relation, and merging them
into the premise band cost two-hop reach 20/20 -> 19/20.
Saturation strength stays 0.7 (0.5-0.6 also hold every gold
set and cut slightly more; the keying, not the strength, is
the repair, so the global knob is untouched). Coding packs
are unchanged by construction (bench saturation is 1.0, so
the key cannot matter) and the probe likewise.

**Before/after, same measurements**:

| measurement | before | after |
|---|---|---|
| Production gold / related precision | 15/16, 0.992 | 15/16, 0.989 |
| Production average pack | 16.1 facts / 185 tok | **11.8 / 133** |
| Person-subject average / max | 19.4 / 216 / 253 tok | **12.2 / 134 / 199** |
| Einstein-born pack | 21 / 253 | **10 / 114** |
| Capital-4 average | 187 tok | 180 |
| Two-hop reach / average | 20/20, 142 tok | 20/20, **108** |
| JA gold / average; predicate-less; leaks | 30/30, 116; 22/22; 0/24 | 30/30, **77**; 22/22; 0/24 |
| EN predicate-less / leaks | 6/6, 0/10 | 6/6, 0/10 |
| Reader set relevant / average pack | 16/16, 12.1 / 143 | **16/16, 8.2 / 102**, answers identical 17/17 |
| Probe direct / paraphrased / bridge | 1.000 / 0.833·1.000·1.000 / 1.000 | identical |
| Coding all sets (c) | 25/25, 14/14, 9/10 | 25/25, 14/14, 9/10 |
| Patch replacement batch 2 -> 3 | exact, 20,866 facts | exact, 20,866 facts |
| Test suite | 105 | 106, all passing |

The remaining large person packs are occupation queries
(Einstein 18/194, Newton 19/199 unchanged): the asked
relation's facts are predicate-evidence exempt by design, so
every occupation value packs. That is the exemption working
as intended, recorded as the residual rather than cut.

**Saturation, honestly**: main/fix-extension have been
saturated four cycles (25/25, cycles 10-13), cycle-11 two
(14/14, cycles 12-13), and the cycle-12 set has not moved in
two cycles (9/10) despite flag coverage closing — its one
failure migrated from unflagged shape to flagged shape with
missing evidence. Production gold has sat at 15/16 since
cycle 7 while pack volume fell 246 -> 185 -> 133 tok;
related precision is flat at ~0.99. Further pack-volume cuts
now trade against reader volatility with no gold failure to
measure, and further flag kinds have no unflagged failure
left in any recorded trajectory. Next candidates, in order:
(1) shape-fact retention — anchor retention extended from
"at least one fact per named anchor" to "the anchor's
return-shape fact when one exists" (the rank-seal-list pair
fact), measured pack-level first because it changes every
repack pack; (2) a third fresh task set to measure the
cycle-13 flags out-of-set (they were fitted on the residuals
they now catch, audit notwithstanding); (3) occupation-query
exempt volume, only if a reader cost is measured — none is
at 8.2-fact average packs.

### 12.14 Cycle 14: shape-fact retention, third fresh set (2026-12-11)

The two §12.13 candidates, measured together: shape-fact
retention (anchor retention extended from "at least one fact
per named anchor" to "the anchor's return-shape fact when one
exists") and a third fresh task set for the cycle-13 flags
out-of-set. Shape retention adopted on a pack-level sweep and
closes the last recorded coding failure; the fresh set passes
in every condition and therefore measures the flags only
weakly — its one hard finding is a false flag, fixed below.

**Rule adopted** (`PackConfig::anchor_shape_retention`,
default on, floor `anchor_shape_retention_floor_ratio`
default 0.20; repack-only, `pack` ignores the fields, so
every non-repack surface is identical by construction). In
`retain_anchor_bands`, each named structured anchor (state +
spec texts) gains a second requirement beside the cycle-12
band requirement: when a candidate fact matching the anchor
states its return shape — text carrying a return verb from
the closed list {`returns`, `yields`}; `returned` is excluded
("keep the returned state" names no shape) — at or above
0.20x top, one such fact is packed, exempt from the
relative/marginal floors, rival-guarded exactly like a band
retention. Budget room is made by the same eviction (lowest
gain-per-token band duplicates, never the top fact, never a
sole anchor representative), and shape facts already packed
or retained are protected from eviction by later retentions.
A pack needing no retention is byte-identical.

**Pack-level sweep first** (`bench/coding/sweep_cycle14.py`,
no reader calls): all 70 recorded repack jobs from the
cycle-12/13 trajectories (27 fix stage-1 repack-error, 21
stage-2, 22 retry stage>=3), deduplicated and rebuilt under
the cycle-13 c protocol. Shape presence counts gold functions
that have a `returns` fact in the spec (7 of the bench
functions); pair is the seal pair fact over seal-gold jobs.

| variant | gold | sig | shape | pair | facts/tok | distr | ident | retry shape/pair |
|---|---|---|---|---|---|---|---|---|
| base (cycle 13) | 149/149 | 134/149 | 45/98 | 7/17 | 536/12,557 | 32 | 70/70 | 14/40, 0/7 |
| shape floor 0.35 | 149/149 | 135/149 | 64/98 | 14/17 | 547/12,783 | 31 | 51/70 | 27/40, 7/7 |
| shape floor 0.28 | 149/149 | 135/149 | 71/98 | 14/17 | 554/12,879 | 31 | 51/70 | — |
| **shape floor 0.20 (adopted)** | **149/149** | **135/149** | **73/98** | **14/17** | **554/12,895** | **31** | **51/70** | **36/40, 7/7** |
| shape floor 0.15 / 0 | 149/149 | 135/149 | 73/98 | 14/17 | 554/12,895 | 31 | 51/70 | 36/40, 7/7 |
| shape 0.25 + next-task anchors | 148/149 | 135/149 | 80/98 | 14/17 | 567/13,157 | 37 | 34/70 | 36/40, 7/7 |
| shape 0.25, band retention off | 137/149 | 129/149 | 77/98 | 14/17 | 529/12,285 | 27 | 35/70 | 36/40, 7/7 |

Floor 0.20 sits inside the plateau (byte-identical packs to
0.25/0.15/0 on this population) with margin from the cliff
above 0.25 and from zero. Cost is +338 tok over 70 packs
(+2.7%, +4.8 tok/pack) and distractor facts fall 32 -> 31
(evictions remove band duplicates). Next-task shape anchors
are rejected: shape presence rises to 80/98 but a gold name
is evicted (148/149), distractors rise to 37, and packs grow
most — a next-task word has not named a function yet, and
the reserve is its evidence route, as designed. The 25
remaining shape misses at the adopted floor are all gold
functions the artefact had not named yet (21 at stage 2,
where the new function is prose-named only; 4 retry misses
are `qv_read` in attempts that dropped the name) — named-
anchor shape coverage is 73/73, and rank-seal-list's pair
fact is present in every stage>=3 job (7/7, before 0/7;
its stage-2 pack still lacks it, `qv_seal` unnamed there).

**Third fresh set** (`bench/coding/cycle14_tasks.py`, 10
tasks, compositions and broken-code shapes all new: dedup ->
window last elements, clamp -> dedup -> checksum, merge ->
seal returning only the tag, seal -> windows over the sealed
list, quantize -> fold -> bit reading; window stride as a
list, seal pair's wrong component as the tag, dedup keep
given the rival library's `"tail"`, discarded fold state,
unseal tag/key swap). Conditions (`run_cycle14.py`, same
reader/settings/scoring, 28 actual new reader calls across
the cycle, prompt-identity reuse elsewhere): (a) nocheck +
shape packs, stops after stage 2; (b) ladder + cycle-13
packs (shape env-disabled); (c) ladder + shape packs.

| set | before (cycle 13 c) | (a) nocheck-shape | (b) ladder-noshape | (c) ladder-shape |
|---|---|---|---|---|
| main 15 + fix-extension 10 | 25/25 (36c) | — | — | **25/25 (36c)** |
| cycle-11 14 | 14/14 (23c) | — | — | **14/14 (23c)** |
| cycle-12 10 | 9/10 (19c) | — | — | **10/10 (19c)** |
| cycle-14 fresh 10 | — | 10/10 (15c) | 10/10 (15c) | 10/10 (15c) |

Rank-seal-list, the residual through cycles 12-13, passes at
stage 3: the element flag fires at stage 2 as in cycle 13,
and the stage-3 pack now carries the seal pair fact, so the
escalated retry returns the sealed list component. Every
recorded coding set is now saturated. Trajectory pack volume
did not grow: stage>=2 average packs are main 7.2f/169t ->
7.3f/170t, cycle-11 9.0f/208t -> 8.9f/204t, cycle-12
9.4f/217t -> 9.3f/213t (shape facts enter, band duplicates
leave, and one fewer retry pack is spent on rank-seal-list).
Two trajectories moved the other way in calls and still pass
(window-checksum now needs stage 4, fix3-unseal-order now
passes at stage 1 with the unseal shape fact retained);
total logical calls are unchanged on every old set.

**Fresh set, honestly**: 10/10 in all three conditions at
identical call counts means the set does not discriminate —
every multi passes at stage 2 and every fix at stage 1, so
neither the ladder nor shape retention earns or saves a call
out-of-set, and the rival flag never fires (the `"tail"` keep
is repaired from the spec fact at stage 1 in both pack
conditions; fresh stage-1 packs grow 1,785 -> 1,821 tok
under shape retention, stage-2 packs are identical). The
cycle-13 flags' out-of-set verdict is therefore not "they
gain" but "they do not hurt, plus one false flag": the
return-element flag fired on the passing dedup-window-last
stage-2 attempt in all conditions, because the expected-
element derivation scanned past the second "of" in "return
the list of the last element of every window" and took
`window` (collection) as the element noun. Fixed generally —
the element phrase ends at the next "of", and no mapped noun
inside it is unknown, never a flag — and re-audited
(`audit_cycle14.py`, all five sets, fresh attempts included):
return-element pass-flagged 0/140 (full-spec superset) and
0/151 (real packs), rival 0/140 and 0/151, sole-flag
failures still exactly the two cycle-12 residuals. The
coding rerun after the fix spends 0 new calls and reproduces
every trajectory. The fresh set is now in-set for that one
parse rule; a fourth set would be needed to re-measure it,
and at 10/10 everywhere a harder set (deeper compositions,
stage-2 functions whose shape fact is the only discriminator)
is the precondition for any further flag/shape measurement.

**Before/after, same measurements**:

| measurement | before | after |
|---|---|---|
| Coding main+fixext / cycle-11 / cycle-12 (c) | 25/25, 14/14, 9/10 | **25/25, 14/14, 10/10** |
| Coding cycle-14 fresh (a/b/c) | — | 10/10 / 10/10 / 10/10 |
| Repack-job shape / pair presence (70 jobs) | 45/98, 7/17 | **73/98, 14/17** |
| Production gold / related precision / avg pack | 15/16, 0.989, 11.8/133 | identical |
| Person-subject avg/max; Einstein-born | 12.2/134/199; 10/114 | identical |
| Two-hop reach / average | 20/20, 108 tok | identical |
| JA gold/avg, predicate-less, leaks | 30/30, 77; 22/22; 0/24 | identical |
| EN predicate-less / leaks | 6/6, 0/10 | identical |
| Reader set relevant / average pack | 16/16, 8.2/102 | identical (prompts byte-identical 17/17, 0 new calls) |
| Probe direct / paraphrased / bridge | 1.000 / 0.833·1.000·1.000 / 1.000 | identical |
| Patch replacement batch 2 -> 3 | exact, 20,866 facts | exact, 20,866 facts |
| Test suite | 106 | 107, all passing |

**Saturation, honestly**: the coding bench is saturated on
every set (59/59 tasks under the ladder + shape packs) and
the fresh set does not discriminate conditions, so coding
pack/flag tuning has no failure left to measure — further
work there needs a harder bench first, not another rule.
Production gold has sat at 15/16 since cycle 7 (eight
cycles) while average pack fell 246 -> 185 -> 133 tok;
related precision is flat at ~0.99 (0.989 for two cycles);
Japanese/English gates and two-hop have been at ceiling
since cycles 7-8; the reader set is 16/16 at 102 tok. The
measurements that still move are pack volume and call counts,
both now trading against reader volatility with no gold
failure to price them. Next candidates, in order: (1) a
harder coding bench (three-function compositions, shape
facts as sole discriminator, distractor names in the initial
pack) before any further pack/flag rule; (2) the one
production gold miss (15/16 since cycle 7) diagnosed at pack
level — the only non-ceiling gold measurement left; (3)
occupation-query exempt volume, still only if a reader cost
is measured — none is.

### 12.15 Cycle 15: external bench A/B — HotpotQA (2026-12-11)

First external measurement, per the roadmap queue: same frozen
reader, same token budget, none / raw RAG / Babelea, with ablation.
The result is negative against raw RAG at equal budget, and the
pack-level diagnosis localizes why. No library rule changed this
cycle; the bench is `bench/external/` (recipe and deviations in its
README), export via `examples/hotpot_export.rs`.

**Bench and corpus.** HotpotQA over LongMemEval: official scoring
is deterministic EM/F1, while LongMemEval's official judge is
GPT-4o (unavailable here; a substitute judge breaks the
official-metric requirement) — LongMemEval stays the
supersession/knowledge-update test for a later cycle. Data is the
official org's HF mirror of the dev distractor release
(`hotpotqa/hotpot_qa`, distractor/validation, 7,405 questions, all
hard; the CMU host returned empty replies from this VM), sampled
`random.Random(15)` n=100 (87 bridge / 13 comparison). The corpus
is the union of the sampled questions' distractor paragraphs,
deduplicated: 996 paragraphs, shared by both retrievers — a closed
corpus, not the per-question 10-paragraph setting.

**Conditions.** Evidence budgets 250/500 o200k tokens, identical
prompt template. Raw is BM25 (k1=1.5, b=0.75) over 4,345
title-prefixed sentence units, greedily packed to budget —
sentence units so the baseline is not a chunking strawman
(paragraph-level BM25 both-supporting-covered 27/100 @250 vs
sentence 35/100). Babelea is the production pipeline with
`PackConfig` defaults, only `budget_tokens` set; paragraph titles
are registered as alias surfaces (index only, not serialized —
raw's units carry the title in evidence, an asymmetry against
Babelea on the reader side). Ingest yields 4,812 facts, 0
superseded, 0 derived: supersession and derivation do not fire on
Wikipedia sentences, so this measures atomize + typing +
anchor/bridge retrieval + gate/floors/saturation packing, not the
full structure. Ablation: bridge expansion off (reader), plus
pack-level gate-off / floors-off / k=256 seeds / saturation-off.

**Reader deviation.** gpt-oss-20b's Groq tokens-per-day quota was
exhausted before the run (limit 200,000, used 199,987; the design
needs ~270k reader tokens, more than a full day's quota). The main
A/B ran on allam-2-7b (temperature 0; the roadmap's few-B slot),
plus gpt-oss-120b `none` as the larger-model-alone reference
(reasoning_effort=low, temperature 0). `max_tokens=512`.
`prompts.jsonl` is frozen; the gpt-oss-20b rerun is one resumable
command when quota allows. Pilot was 8 questions × 6 conditions,
reused in the main run. 700 reader calls total, 0 errors.

**Results** (official EM/F1, n=100; avg evidence tokens):

| condition | EM | F1 | avg tok | bridge EM | comparison EM |
|---|---|---|---|---|---|
| none (allam-2-7b) | 0.140 | 0.237 | 0 | 10/87 | 4/13 |
| raw250 | **0.230** | **0.386** | 247 | 22/87 | 1/13 |
| raw500 | 0.220 | 0.367 | 497 | 20/87 | 2/13 |
| babelea250 | 0.170 | 0.329 | 166 | 15/87 | 2/13 |
| babelea500 | 0.180 | 0.335 | 226 | 16/87 | 2/13 |
| babelea250-nobridge | 0.170 | 0.320 | 158 | 15/87 | 2/13 |
| none (gpt-oss-120b) | 0.310 | 0.429 | 0 | 25/87 | 6/13 |

Paired EM: babelea250 vs raw250 win 4 / loss 10 / tie 86;
babelea500 vs raw500 win 6 / loss 10; babelea250 vs none win 9 /
loss 6; bridge ablation win 1 / loss 1 (F1 0.329 vs 0.320).
Babelea beats no-evidence and loses to raw BM25 at both budgets;
few-B + Babelea (0.170) does not reach the larger model alone
(0.310) on this bench. No claim beyond these numbers.

**Pack diagnosis** (supporting sentence covered = ≥80% of its
tokens in pack; 241 supporting sentences):

| condition | facts/tok | sup. coverage | both covered |
|---|---|---|---|
| raw250 | 7.5 / 247 | 0.822 | 35/100 |
| raw500 | 14.0 / 497 | 0.896 | 59/100 |
| babelea250 | 5.4 / 166 | 0.696 | 18/100 |
| babelea500 | 6.6 / 226 | 0.720 | 24/100 |
| babelea250-nobridge | 5.0 / 158 | 0.681 | 15/100 |
| babelea250-nofloor | 18.8 / 249 | 0.716 | 16/100 |
| babelea250-k256 / -nosat | 5.3/164, 5.6/169 | 0.694 / 0.691 | 16 / 17 |
| babelea250-nogate | identical to babelea250 | — | 18/100 |

Mechanism, measured: supporting facts are usually retrieved
(197/241 in the 64 seeds, median best rank 4; 14 more via bridge
only, 30 not candidates), but pack selection drops them. The
relative/marginal floors under-fill the budget (166/250 tok), yet
floors-off fills it with short fragments (18.8 facts, 13 tok/fact)
and both-covered does not improve (16/100): gain-per-token,
calibrated on short typed statements, prefers short band facts
over 20-word supporting sentences. A naive top-5-seeds pack scores
both-covered 17/100, top-10 36/100 — the pack is worth about its
top five seeds, while BM25's 7.5 sentences reach 35/100. Bridge
expansion is real but small (+3 both-covered, gain 3 / loss 0;
+0.009 F1). The gate never binds on this corpus. Reader-side loss
is also large: EM given both supporting covered is 4/18
(babelea250) and 13/35 (raw250), and 15–16/100 answers per
condition have F1 ≥ 0.5 but EM 0 (format), so allam-2-7b caps what
any pack can show; comparison questions degrade with evidence
under every condition (none 4/13, raw250 1/13).

**Invariants.** No library code changed (new example + bench
only); test suite 107/107; internal bench numbers unchanged by
construction.

**Next candidates, in order**: (1) pack gain length exponent —
score/tokens^α with α<1 swept pack-level on this corpus plus the
internal sets (equivalence required where α must not move typed
packs), since gain-per-token is the measured failure mechanism;
(2) seed scoring against BM25 on long sentences (anchor/surprisal
ranking is worth ~top-5 where BM25 reaches both-covered 35/100 at
the same budget); (3) gpt-oss-20b rerun of the frozen prompts when
TPD allows, and a stronger few-B reasoning reader, because
reader-side loss (EM 4/18 with both supporting present) currently
masks pack differences; (4) LongMemEval for the
supersession/knowledge-update axis this bench cannot see.

### 12.16 Cycle 16: pack gain length exponent, seed scoring, prose-regime floor (2026-12-11)

The cycle-15 failure mechanism, attacked directly: pack gain
length exponent swept pack-level on HotpotQA and the internal
sets, seed scoring diagnosed against BM25, and the floor
interaction the sweep exposed. Four rules adopted, each with a
same-binary env off-switch; no claim beyond the numbers below.
Bench: same corpus/questions/budgets as §12.15
(`bench/external/babelea_packs_cycle16.jsonl`,
`examples/cycle16_diag.rs` for the variant sweep).

**Diagnosis.** Supporting facts are retrieved but floor-cut:
of 241 supporting sentences, the 123 not packed at 250 have
median best-candidate rank 12 and median score 0.32 of the
top score; only a median 7 candidates per question clear the
0.55 relative floor. Seed-scoring variants (both-covered
@250, floors at 0.55, alpha=1): base 18, content-only 15,
length-normalised surprisal (b=0.5) 14, block-only (title
surface removed) 12, PRF anchors from top-5 seeds 9,
anchor-half 26, no-anchor 26, word-level surprisal 30,
word BM25-idf distinct 30, word tf-saturation 31, word
length-norm 24, full word BM25 31. The BM25 gap decomposes
to word-level matching itself (+12 over base; tf, length
norm and idf form each move it by ~1): exact BPE-token
matching loses on case and boundary forms. Anchor weighting
at 3x is the second term: it inflates every fact mentioning
a query entity and the floor then cuts the second hop, which
mentions the bridge entity instead. But lowering the anchor
weight globally is rejected on internal evidence (weight 2:
production related precision 0.989 -> 0.978, coding pack
tokens +8%; weight 1.5: precision 0.917, Japanese gold
58 -> 56).

**Adopted rules.**
1. *Gain length exponent* alpha=0.25 (`gain / cost^alpha`):
   floors-off both-covered 16 (alpha=1) / 22 (0.75) / 28
   (0.5) / 29 (0.25) / 23 (0) @250; with floors on, 18 -> 20
   at alpha=0.5. Internal-equivalent at 0.25: every headline
   unchanged, coding pack fact sets identical 70/70.
2. *Surface folding*: case-folded word-form tokens
   (`" word"` lowercased, ASCII words split on
   non-alphanumeric) added to the index surface at write
   time and to the query token set at read time, entity
   words excluded from statement folding (entity evidence
   keeps its anchor route; folding entity names compresses
   the gold band: production precision 0.987 with, 0.991
   without, HotpotQA both 31 -> 33). Folded tokens are
   excluded from gate evidence (`Fact::folded_tokens`):
   counting them leaked 2/10 unrelated English queries
   through the gate; with the exclusion, 0/10. Non-ASCII
   words are not folded; Japanese surfaces are untouched.
3. *Bridge-max*: a seed also reachable in one entity hop
   from another seed keeps the better of its seed score and
   its bridge-path score. Previously a second-hop fact that
   shared a stray query token entered as a weak seed and was
   floor-cut, while the same fact reached only through the
   bridge scored higher.
4. *Prose-regime floor*: when the median fact length among
   the top-64 candidates is at least 22 tokens, both floor
   ratios drop 0.55 -> 0.35 for that pack. The typed floor
   separates a gold band from a template band; prose scores
   continuously. Measured median top-64 lengths: HotpotQA
   31, coding spec 20, production 10, Japanese 10, two-hop
   11.5, probe 5.5. A per-fact long floor was measured and
   rejected (production precision 0.990 -> 0.883, coding
   pack tokens +39%: derived and spec facts are long too),
   as was a global floor cut (0.35: precision 0.719).

**Pack results** (both-covered / supporting coverage / avg
tok; raw250 35 / 0.822 / 247, raw500 59 / 0.896 / 497):

| condition | @250 | @500 |
|---|---|---|
| cycle 15 base | 18 / 0.696 / 166 | 24 / 0.720 / 226 |
| cycle 16 default | **42 / 0.813 / 233** | **54 / 0.878 / 424** |
| minus alpha (alpha=1) | 33 / 0.787 / 230 | 49 / 0.858 / 423 |
| minus folding | 30 / 0.766 / 228 | 46 / 0.830 / 418 |
| minus bridge-max | 34 / 0.793 / 228 | 44 / 0.848 / 405 |
| minus prose floor | 34 / 0.751 / 170 | 37 / 0.769 / 230 |
| minus bridge (nobridge) | 22 / 0.736 / 192 | — |
| nofloor | 44 / 0.819 / 249 | 58 / 0.891 / 499 |

At 250 the pack now covers both supporting sentences more
often than raw BM25 (42 vs 35) at fewer tokens; at 500 it
still trails raw (54 vs 59). Supporting coverage remains
below raw at both budgets (0.813 vs 0.822; 0.878 vs 0.896):
the remaining gap is candidate ranking, not packing.

**Reader** (allam-2-7b, frozen template, temperature 0,
500 calls, 0 errors; cycle-15 conditions rerun only where
packs changed):

| condition | EM | F1 | avg tok | bridge EM | comparison EM |
|---|---|---|---|---|---|
| none (cycle 15) | 0.140 | 0.237 | 0 | 10/87 | 4/13 |
| raw250 (cycle 15) | 0.230 | 0.386 | 247 | 22/87 | 1/13 |
| raw500 (cycle 15) | 0.220 | 0.367 | 497 | 20/87 | 2/13 |
| babelea250 cycle 15 | 0.170 | 0.329 | 166 | 15/87 | 2/13 |
| babelea250 cycle 16 | 0.170 | 0.366 | 233 | 16/87 | 1/13 |
| babelea500 cycle 15 | 0.180 | 0.335 | 226 | 16/87 | 2/13 |
| babelea500 cycle 16 | 0.170 | 0.338 | 424 | 16/87 | 1/13 |
| babelea250-title (uncharged) | **0.210** | **0.400** | 233+title | 20/87 | 1/13 |
| babelea250-nobridge | 0.170 | 0.333 | 192 | 15/87 | 2/13 |

Pack coverage more than doubled (both-covered 18 -> 42)
and EM did not move (paired win 6 / loss 6 @250; F1
0.329 -> 0.366). EM given both supporting covered is
9/42: allam-2-7b is now the binding constraint, not the
pack, and no pack claim beyond F1 is supported at this
reader. The title asymmetry is real reader-side: the same
pack with paragraph titles prefixed (title tokens
uncharged, ~+210 chars/pack) gains EM +0.040 / F1 +0.034
(paired win 7 / loss 3), above raw250 on F1. Charged to
the 250 budget, titles displace facts (both-covered
42 -> 29, 9.1 -> 6.9 facts) and still wins reader-side:
EM 0.210, F1 0.402, paired win 8 / loss 4 against the
untitled pack. Title serialization is therefore adopted as
an opt-in pack rule (`PackConfig::serialize_source_titles`,
budget-charged; default off because source pack names are
batch ids on typed surfaces, not titles). Bridge
expansion at pack level is now large (both-covered
42 vs 22 nobridge, through bridge-max) but reader EM is
flat against it (win 6 / loss 6).

**Internal invariants** (before -> after): test suite
107 -> 110 (3 new: prose floor, surface fold, bridge-max);
probe recall 1.000 direct/paraphrased/bridge at 250/500
unchanged; production gold 15/16, related precision
0.989 -> 0.990, avg pack 133 -> 153 tok (folding admits
more related facts; gold precision 0.206 -> 0.187);
Japanese gold lines 58/58 (relevant+nopred sets), unrelated leak 0/24
and English unrelated 0/10; two-hop reach 20/20 (avg pack
108 tok unchanged); coding packs: named-identifier
presence 118/118 and shape-fact presence 73/118 unchanged,
fact sets move on 65/70 packs, total tokens
14,438 -> 14,176; patch replacement metrics identical,
`patched_equals_fresh=true`. One repack test's premise
expired: surface folding alone keeps its synthetic band, so
the retention drop it reproduced no longer occurs there
(the shape-retention test still isolates its rule).

**Next candidates**: (1) a fact-level title field so prose
ingest can enable title serialization by construction
instead of by surface config, and a reader check that
titled packs do not hurt typed surfaces. (2) Candidate ranking
against word BM25 (supporting coverage still trails raw):
a word channel or hybrid max measured 32-37 both-covered
in diagnosis but needs an index design that preserves the
Japanese/coding surfaces. (3) gpt-oss-20b rerun and a
stronger few-B reader (reader-side loss still masks pack
differences). (4) LongMemEval for supersession.

### 12.17 Cycle 17: fact-level title field, prose anchor weight, word-channel hybrid (2026-12-11)

The cycle-16 next candidates, in order: title serialization by
construction instead of by surface config, candidate ranking
against word BM25, and the gpt-oss-20b reader rerun. Four rules
adopted, each with a same-binary env off-switch; internal
outputs byte-identical to cycle 16 (below). Bench: same
corpus/questions/budgets/template as §12.15
(`bench/external/babelea_packs_cycle17.jsonl`,
`prompts_cycle17*.jsonl`, `examples/cycle17_diag.rs`).

**Adopted rules.**
1. *Fact-level title field*: `SourceRef::title`, set only by
   prose ingest (`ingest::ingest_with_title`, which also
   registers the title as an alias surface as before).
   `PackConfig::serialize_fact_titles` defaults on: a titled
   fact serializes as `"<title>: <statement>"` with the prefix
   charged to the budget; a fact without the field (every
   typed surface — production, coding, probe, Japanese,
   two-hop) serializes exactly as before by construction, so
   the cycle-16 opt-in's typed-surface risk is removed by the
   representation, not by config discipline. Before the other
   rules below, the default pack reproduced the cycle-16
   title-budget pack exactly (both-covered 29/100, coverage
   0.778 @250) and the opt-out reproduced the cycle-16 default
   (42/100, 0.813).
2. *Redundant-title skip*: the prefix is omitted (and not
   charged) when every title word already occurs as a word of
   the statement — the reader already sees the name. Title
   charging had cost both-covered 42 -> 29; the skip alone
   recovers to 35/100, coverage 0.792 @250 (1,099 of 4,812
   fact titles redundant by this rule).
3. *Prose-regime anchor weight* 1.25: when the median fact
   length among the top-64 seeds is at least 22 tokens (the
   cycle-16 prose-floor discriminator), seeds are re-retrieved
   at anchor weight 1.25 instead of 3. Cycle 16 diagnosed the
   3x weight inflating query-entity facts until the floor cut
   the second hop, and rejected lowering it globally on
   internal evidence; regime-gating keeps typed surfaces at
   3x. Sweep @250 titled: weight 3 both 35 / coverage 0.792,
   1.75 39/0.824, 1.5 41/0.830, 1.25 42/0.827, 1.0 41/0.834
   (plateau 1.0–1.5; 1.25 adopted).
4. *Word-channel hybrid*: in the same prose regime, seed
   ranking is the max of the top-normalised BPE/anchor channel
   and 0.75 × the top-normalised word channel (distinct-word
   surprisal over statement + title + alias words, hashed at
   write time into `Fact::word_hashes` with a word df/posting
   index). Pack-level sweep (`cycle17_diag`): hybrid max/sum/
   RRF over word-surprisal, statement-only words and word BM25
   at weights 0.5–1.25; RRF and sum were worse, statement-only
   words worse than title+statement. Exact-pipeline weight
   sweep @250 titled: 0 (anchor+skip only) 42/0.827, 0.5
   43/0.829, 0.75 43/0.835, 1.0 43/0.832, 1.25 40/0.823.
   Rejected in the same sweep: larger seed k (128/256, no
   change), bridge-discount scaling (coverage falls), prose
   floor ratios 0–0.40 (0.35 stays), gain alpha 0/0.5/1
   (0.25 stays), saturation off (both 45 @250 but the rule is
   load-bearing on typed surfaces and the gain is within
   pack noise).

**Pack results** (both-covered / supporting coverage / avg
tok; raw250 35 / 0.822 / 247, raw500 59 / 0.896 / 497):

| condition | @250 | @500 |
|---|---|---|
| cycle 16 default (untitled) | 42 / 0.813 / 233 | 54 / 0.878 / 424 |
| cycle 16 title-budget | 29 / 0.778 / 235 | — |
| cycle 17 default (titled) | **43 / 0.835 / 242** | **66 / 0.914 / 482** |
| cycle 17 notitle (ablation) | 51 / 0.863 / 242 | 68 / 0.922 / 476 |
| minus prose anchor (weight 3) | 35 / 0.792 / 233 | 52 / 0.870 / 441 |
| minus title skip | 36 / 0.816 / 239 | 61 / 0.899 / 465 |
| minus word hybrid | 42 / 0.827 / 239 | 64 / 0.910 / 465 |
| minus bridge (nobridge) | 20 / 0.712 / 196 | — |

Supporting coverage now exceeds raw BM25 at both budgets,
titled (0.835 vs 0.822; 0.914 vs 0.896) and untitled. The
title prefix still costs coverage against the untitled pack
(both 43 vs 51 @250): it is kept because the reader measured
it as a gain at equal pack and charged (cycle 16), and the
notitle reader ablation below is incomplete.

**Reader.** gpt-oss-20b's TPD quota had not recovered: a
probe call succeeded, but the run hit the 200,000 TPD limit
(199,214 used) after 49/100 babelea250 answers (EM 0.347,
F1 0.534 on that partial set; paired vs allam on the same 49:
win 10 / loss 1). The full frozen design still exceeds one
day's quota at `max_tokens=512`. Substitutes with fresh quota
ran the same frozen template: gpt-oss-120b (the cycle-15
larger-model reference) and qwen/qwen3.8-27b (27B reasoning,
the nearer few-10B slot), plus allam-2-7b rerun on the new
packs. Temperature 0, reasoning_effort=low where applicable.

| reader / condition | EM | F1 | bridge EM | comp EM | EM given both covered |
|---|---|---|---|---|---|
| allam-2-7b none (c15) | 0.140 | 0.237 | 10/87 | 4/13 | — |
| allam-2-7b raw250 (c15) | 0.230 | 0.386 | 22/87 | 1/13 | — |
| allam-2-7b babelea250 c16 title-budget | 0.210 | 0.402 | 19/87 | 2/13 | 9/29 |
| allam-2-7b babelea250 c17 | 0.190 | 0.370 | 18/87 | 1/13 | 13/43 |
| allam-2-7b babelea500 c17 | 0.210 | 0.405 | 20/87 | 1/13 | 17/66 |
| gpt-oss-120b none (c15) | 0.310 | 0.429 | 25/87 | 6/13 | — |
| gpt-oss-120b raw250 | 0.390 | 0.530 | 33/87 | 6/13 | — |
| gpt-oss-120b babelea250 c17 | 0.380 | 0.562 | 32/87 | 6/13 | 26/43 |
| gpt-oss-120b babelea500 c17 | **0.470** | **0.669** | 41/87 | 6/13 | 36/66 |
| qwen3.8-27b babelea250 c17 | 0.420 | 0.604 | 36/87 | 6/13 | 26/43 |

Reader-side loss is confirmed as the binding constraint at
allam-2-7b: pack both-covered rose 29 -> 43 and EM moved
0.210 -> 0.190 (paired win 3 / loss 5), while the same packs
at stronger readers convert coverage at roughly double
allam's rate (EM given both covered 13/43 allam, 26/43
qwen-27b and gpt-oss-120b). At gpt-oss-120b, babelea250
matches raw250 on EM (0.380 vs 0.390, paired win 11 / loss
12) and exceeds it on F1 (0.562 vs 0.530) at equal budget;
babelea500 (0.470/0.669) is the strongest condition measured
on this bench, above the larger model alone (none 0.310).
No claim beyond n=100: EM differences of ±0.02 are within
paired noise here. Incomplete at writing (Groq TPM/TPD
pacing, resumable): allam notitle/nobridge and qwen raw250/
none; their partial rows are in the results files and are
not used above.

**Internal invariants.** Test suite 110 -> 112 (title-field
serialization/budget, redundant-title skip + word-index
removal). Every internal harness output is byte-identical to
cycle 16 apart from timing lines: probe recall 1.000
direct/paraphrased/bridge at 250/500; production gold 15/16,
related precision 0.990, avg pack 153 tok; Japanese gold
30/30 relevant, 22/22 nopred, unrelated leak 0/24 and English
unrelated 0/10; two-hop reach 20/20 (avg pack 108 tok);
coding sweep adopted row unchanged (gold 148/149, shape
75/98, pair 14/17, 545 facts / 12,670 tok); patch
replacement `patched_equals_fresh=true` with identical
counts. The prose regime does not trigger on these surfaces,
and typed facts carry no title field.

**Next candidates**: (1) finish the incomplete reader
ablations (allam notitle/nobridge, qwen raw/none) and the
gpt-oss-20b frozen rerun when TPD allows — the title
prefix's reader gain at the new ranking is still unmeasured
at n=100. (2) LongMemEval for the supersession/
knowledge-update axis. (3) Emergence set (2–4 premise facts,
answer not verbatim) with premise-presence measured
separately from reader derivation, per the roadmap. (4) SWE
AST-fact localization recall vs raw BM25 at equal budget.

### 12.18 Cycle 18: emergence coverage — held-out compositional set, derivation algebra (2026-12-11)

Roadmap item 2: answers that require combining facts where no
single stored fact states the conclusion, with premise presence
in the pack measured separately from reader derivation. The
result is a measurement instrument plus a relation algebra; the
claim is bounded to this synthetic set (below), not external
emergence.

**Bench** (`bench/emergence/`, recipe in its README). 96 tasks,
8 families x 12, 2-4 premises each, fictional two-word entity
names (parametric knowledge cannot answer; `none` below),
distractors sharing entities/predicates but never changing the
answer, one shared corpus of 1,098 statements. Families:
transitive closure (subclass/part-of/depends-on/requires
chains), inheritance (subclass chain + superclass requirement),
dependency closure (branching, shared leaf, set answer),
constraint propagation (requires chain + available/unavailable,
yes/no), set operations (intersection/difference/union count),
comparison synthesis (comparative chain), arithmetic
composition (sum/difference, answer number in no premise),
syllogism (every/no class inclusion + instance). Entity
answers occur inside a premise (the chain endpoint); what is
held out is the conclusion statement, which no premise or
distractor states (checked in the generator). Families come
from the roadmap categories; entities and values are held out,
and the derivation rules are a relation algebra, not per-task
patterns. A second seed (19) is the pack-level validation set.

**Diagnosis before derivation.** Pack reach (all premises in
pack, or a conclusion fact in pack) at budget 250 was 17/96,
mean premise recall 0.493, average pack 72 tok: the pack stops
far under budget and chain premises past the first hop are
floor/saturation-cut. Two entity-extraction defects were part
of it and are fixed generally: comma-separated name lists
merged into one entity surface that matched no fact
("Caslith Drafield, Solfield Varcrest, and Yorford Gormore"
anchored only the last name), sentence terminators did not end
a capitalized run ("...Mirridge? Answer"), and question
openers (Can/Who/How/...) opened entity runs. Entity fixes
alone: reach 17 -> 29/96 (`BABELEA_EMERGE=0` on the final
binary), arithmetic all-premises 0 -> 12/12.

**Derivation algebra adopted** (`src/derive.rs::algebra_pair`,
typing in `ingest::parse_relation`, `BABELEA_EMERGE=0`
restores cycle-17 typing and stores):

- Transitive closure for subclass-of, part-of, depends-on,
  requires, happened-before, comparative (same adjective only;
  the adjective rides in `RelationEdge::label`), and
  every-is-a.
- Inheritance: subclass-of composed with requires/depends-on
  of the superclass.
- Constraint propagation: requires/depends-on composed with
  "is unavailable" mints the terminal "A cannot be satisfied
  because C is unavailable." The positive direction is
  deliberately not derived: all-known-requirements-available
  does not prove satisfiability.
- Syllogism: every-is-a composed with no-is-a (either order)
  mints no-is-a.
- Set operations and arithmetic aggregation are not
  materialized: their conclusions are not pairwise relation
  compositions and subset minting is combinatorial; the reader
  computes them from packed premises.

Closure bound: conclusions carry their edge and compose to
`MAX_DERIVATION_DEPTH` 3 like located-in propagation, with
provenance/retract/patch semantics unchanged (tested,
including patch removal of an intermediate premise). A shorter
derivation path now lowers a conclusion's stored depth and
requeues it, so the cap bounds the best path, not the first
minted. Both premises must be active with validity covering
the ingest day. Algebra kinds are multi-valued for
supersession. Kinds without a Wikidata property mapping never
type a statement carrying predicate ids; subclass-of (P279)
and part-of (P361) cross-check as before. None of the algebra
frames occurs in the batch-3 production statements (counted:
0 each), and the algebra is inert on the HotpotQA corpus
(packs identical with `BABELEA_EMERGE=0`).

**Pack exemptions for algebra conclusions.** Materialized
conclusions were then cut by the pack floors behind their own
premises (transitive conclusion in pack 3/12 at 0.52x top
score: derived discount plus an object the query does not
name, because the object is the answer). Two narrow
exemptions, algebra-derived facts only, subject named in the
query: the relative score floor, and predicate-evidence
status for the marginal/entity-saturation rules (comparative
"taller than" against query "tallest" has no predicate-word
match). Exempting all derived facts instead was measured and
rejected: production person packs grew (average 195 -> 207
tok in the cycle-13 harness) with no gold change; the algebra
restriction returns production packs to cycle-17 numbers
exactly (below).

**Pack results** (budget 250; 500 identical on this set):

| condition | all-premises | premise recall | conclusion in pack | reach | avg tok |
|---|---|---|---|---|---|
| cycle 17 code | 17/96 | 0.493 | 0/66 | 17/96 | 72 |
| + entity fixes (EMERGE=0) | 29/96 | 0.613 | 0/66 | 29/96 | 54 |
| + algebra (seed 18) | 31/96 | 0.599 | 66/66 | **90/96** | 72 |
| + algebra (seed 19) | 29/96 | 0.588 | 64/66 | **88/96** | 69 |
| raw BM25 250 (seed 18) | 45/96 | 0.701 | — | 45/96 | ~241 proxy |

Conclusion materialization is 66/66 defined conclusions on
both seeds. Per family reach (seed 18): transitive,
inheritance, dependency, comparison, syllogism, setops,
arithmetic 12/12 each; constraint 6/12 — exactly the
unavailable half, whose terminal conclusion packs; the
available half has no sound conclusion and its status premise
does not pack (premise recall 0.333). Raw BM25 packs more raw
premises than Babelea (45 vs 31 all-premises) at ~3.3x the
tokens, but reaches fewer tasks because it has no conclusions
to quote. Store bloat on this corpus: 1,098 -> 1,254 facts
(+156 derived, +14.2%; depth 1: 114, depth 2: 42). Stress
bounds: a 50-node depends-on chain mints 315 conclusions from
49 premises (8-hop window at depth 3), a 6x6 layered DAG 360
from 180 — materialization cost is the algebra's real price
on dense graphs, and an algebra-specific depth cap or
deterministic per-subject conclusion budget is the open
control if a dense real graph is loaded.

**Reader** (via Groq on the Pi, temperature 0, max_tokens=256,
reasoning_effort=low for qwen; gpt-oss-20b quota probe
succeeded but the frozen design's token volume at TPM 8,000
made it impractical):

| condition | qwen3.8-27b | allam-2-7b |
|---|---|---|
| oracle (premises only) | **96/96** | 72/96 |
| babelea250 (avg 72 tok) | **85/96** | **64/96** |
| raw250 (avg ~241 proxy tok) | 12/24 partial* | 25/96 |
| none | 9/96 | 10/96 |

\* qwen raw250 stopped at 24 rows when the model's 200k
tokens/day quota was exhausted (12 of the 24 rows are
429/empty errors); the 12 completed rows are transitive
12/12 and inheritance 0/12, matching raw reach 45/96's
family profile, and are not used for any claim. `none`
correct answers are yes/no guessing (syllogism 6/12 at both
readers); every entity-answer family is 0/12 at both.

The separation is the result. At 27B, derivation from
guaranteed premises is saturated (96/96, including set and
arithmetic computation), so pack reach is the binding
constraint: babelea 85/90 given reach, 0/6 without, and every
failure is accounted for — 6 constraint-available (no reach),
3 comparison empty answers (reasoning exhausted max_tokens
despite the conclusion in pack), 2 syllogism-positive
answered No with the every-is-a conclusion and instance
premise in pack. At 7B the reader binds instead: oracle
72/96 (arithmetic 5/12, setops 4/12, dependency 9/12 given
exact premises), yet babelea250 still reaches 64/96 —
2.6x raw250's 25/96 at ~0.3x the tokens — because
materialized conclusions convert derivation into quotation
(transitive and inheritance 12/12, at oracle level; raw
5/12 and 0/12). Where the conclusion is a set the reader
must still enumerate (dependency 2/12 vs oracle 9/12) or
the task is reader-computed (arithmetic 5/12 = oracle,
setops 6/12), the small reader's computation, not pack
presence, is the ceiling. Babelea constraint 11/12 at 7B
includes 5/6 no-reach yes-guesses and overstates that
family; the 27B row (6/12) is the honest constraint number.

**Invariants.** Test suite 112 -> 116 (algebra rules,
patch-removal retract, depth cap, comma-list entities), all
passing; probe recall 1.000 direct/bridge and paraphrased
0.833/1.000/1.000 at 100/250/500; production gold 15/16,
related precision 0.990, average pack 153 tok (cycle-17
identical); Japanese gold 30/30, predicate-less 22/22, leaks
0/24 and English 0/10, English predicate-less 6/6; two-hop
reach 20/20, average pack 108 tok; coding sweep adopted row
unchanged (gold 148/149, shape 75/98, pair 14/17, 545 facts /
12,670 tok); patch replacement batch 2 -> 3 exact
(`patched_equals_fresh=true`, 20,866 facts). HotpotQA pack
coverage moved with the entity fixes only (algebra inert
there): both-covered 43 -> 46/100 at 250 (paired win 3 /
loss 0, coverage 0.835 -> 0.839) and 66 -> 64/100 at 500
(win 0 / loss 2, coverage 0.914 -> 0.913) — mixed, recorded
as measured; the entity fix is kept on correctness and the
emergence result, not on this delta.

**Claim scope.** This is a synthetic held-out set with
roadmap-named families, not an external emergence benchmark:
it shows the structure can materialize and pack conclusions
for transitive/inheritance/dependency/constraint/syllogism
composition and pack premises for reader-computed set and
arithmetic tasks, at ~72-token packs, with reader derivation
saturated at 27B and a non-reasoning 7B lifted from raw
25/96 to 64/96 (oracle ceiling 72/96). It does not show a
few-B reasoning reader, external-benchmark emergence, nor
coverage of composition types outside the
algebra (multi-entity attribute chains, negation beyond
no-is-a, temporal arithmetic).

**Next candidates**: (1) qwen raw250 completion after the
daily quota resets, and a few-B reasoning reader (the 7B
above is non-reasoning; oracle 72/96 is its ceiling, not
few-B reasoning's). (2) Constraint-available pack presence:
the status premise is
a bridge fact the floors cut; a sound positive conclusion
does not exist, so this is a pack problem. (3) Algebra bloat
control (depth cap / conclusion budget) measured on a dense
real dependency graph before loading one. (4) SWE AST-fact
localization recall vs raw BM25 at equal budget (roadmap
item 3). (5) LongMemEval for supersession.

### 12.19 Cycle 19: budget sweep and corpus scale — was the cycle-15 loss setting or structure? (2026-12-11)

The user-queued decomposition of the cycle-15 loss (raw250 EM
0.230 vs babelea250 0.170, allam-2-7b): sweep the evidence budget
(100/250/500) and the corpus scale (the 996-paragraph shared
closed corpus vs a 66,635-paragraph candidate flood), same 100
sampled questions, same template, raw sentence BM25 vs the
current pipeline vs the cycle-15 configuration reproduced on the
current binary. No library rule changed; the bench is
`bench/external/cycle19_*` plus budget conditions in
`examples/hotpot_export.rs` (recipe and quota notes in
`bench/external/README.md`).

**Design.** Large corpus = union of all 7,405 validation
questions' distractor paragraphs deduplicated by (title, text):
66,635 paragraphs (67x), 269,558 sentence units (62x), 291,731
ingested facts (248 superseded, 0 derived). It is not the
official fullwiki setting — same paragraph distribution, every
supporting paragraph present — but the candidate set is two
orders of magnitude larger. Cycle-15 configuration = env
off-switches (gain alpha 1, no surface fold, no bridge-max, no
prose floor/anchor/hybrid, untitled serialization; cycle-18
entity fixes retained, no switch): reproduced packs are
identical to cycle 15 on 82/100 @250 and 80/100 @500, avg tokens
167 vs 166 and 226 vs 226, both-covered 18/100 and 23/100 vs
cycle-15 18 and 24. Raw packs reproduce cycle 15 exactly
(100/100 at 250 and 500). Pack metric as before: supporting
sentence covered at >=80% token overlap, 241 sentences.

**Pack results** (both-covered / supporting coverage / avg tok):

| condition | small 100 | small 250 | small 500 | large 100 | large 250 | large 500 |
|---|---|---|---|---|---|---|
| raw BM25 | 15 / 0.678 / 97 | 35 / 0.822 / 247 | 59 / 0.896 / 497 | 14 / 0.658 / 98 | 33 / 0.802 / 248 | 46 / 0.856 / 498 |
| babelea current | **20 / 0.681 / 94** | **46 / 0.839 / 243** | **64 / 0.913 / 485** | 14 / 0.635 / 95 | 31 / 0.781 / 245 | **47 / 0.861 / 493** |
| babelea cycle-15 config | 5 / 0.568 / 78 | 18 / 0.694 / 167 | 23 / 0.719 / 226 | 4 / 0.531 / 82 | 12 / 0.655 / 195 | 19 / 0.708 / 331 |

Budget axis (small corpus): the current pack beats raw on
both-covered at every budget (+5/+11/+5) and on coverage at
250/500 (tie at 100). Squeezing 500 -> 100, raw retains 15/59
both-covered, current 20/64, cycle-15 config 5/23 — the cycle-15
pack collapses fastest, and its budget under-fill is worst where
the budget is tightest (78/100, 167/250, 226/500 tok; the current
pack fills 94/243/485). On the budget axis the cycle-15 loss was
therefore mostly setting: the same structure with the cycle-16/17
rules (budget fill, length exponent, folding, prose anchor and
word hybrid, titles) leads raw at the budget where it lost by 17
both-covered, and leads more, not less, as the budget tightens
to 100.

Scale axis: the advantage does not survive the flood. From small
to large, raw both-covered falls 15->14 / 35->33 / 59->46; the
current pack falls 20->14 / 46->31 / 64->47, landing at tie /
-2 / +1 against raw, coverage below raw at 100/250. Untitled
packs keep a small edge at large 250/500 (both 34/49, coverage
0.803/0.880), so the title prefix's coverage cost grows with
scale. Bridge expansion is still load-bearing at scale
(nobridge both 14/100 @250 large vs 31 with bridge; small 22 vs
46) and seed k is not the bottleneck (k256: both 31, coverage
0.778 vs 0.781, candidates 121,325/query), so the loss is not
bridge poisoning or seed count: candidate volume per query rises
1,305 -> 64,192 (seeds fixed at 64) and seed/pack selection
degrades inside it, bridge-type questions most (both-covered
@250: babelea 38/87 -> 26/87, raw 25/87 -> 23/87; comparison
8/13 -> 5/13 vs raw 10/13 -> 10/13). The cycle-15 configuration
degrades least in absolute terms only because it starts lowest
(18 -> 12 @250); it trails raw at every budget and scale. So:
setting on the budget axis, structure at scale — the current
selection rules are calibrated on a closed corpus and lose their
edge under candidate flood, which is the regime a loaded
knowledge library actually operates in.

**Reader (incomplete, quota-bound).** Groq tokens-per-day was
exhausted for every chat model by prior cycles the same day
(allam-2-7b 500k, gpt-oss-20b and qwen3.8-27b 200k each;
gpt-oss-120b trickling), and a DeepAI free-model factorial
(qwen-3.8-flash from the Pi, same template) hit its request
limit after 469 ok rows. Complete cells: gpt-oss-120b small
raw100 EM 0.340/F1 0.489 vs babelea100 0.340/0.515 (paired win
8 / loss 8), against cycle-17 raw250 0.390/0.530, babelea250
0.380/0.562, babelea500 0.470/0.669 and cycle-15 none
0.310/0.429 — EM tie at 100 and 250, F1 ahead, as at cycle 17.
Partial cells (ok rows only, paired on common ids):
gpt-oss-120b babelea-c15250 EM 0.412/F1 0.542 at n=85;
qwen-3.8-flash babelea100 vs raw100 paired win 5 / loss 2
(n=51), babelea250 vs raw250 win 6 / loss 9 (n=92),
babelea-c15250 vs raw250 win 6 / loss 5 (n=78) — reader EM does
not track the pack gap (both-covered 46 vs 18) at n=100, the
same reader-side masking as cycles 15-17; gpt-oss-20b
raw250-large EM 0.300/F1 0.456 (n=100) vs babelea250-large
0.207/0.428 at n=29 (paired win 1 / loss 2), consistent with
the pack-level scale tie but far from decisive. No reader claim
beyond these cells; prompt/result files are resumable
(`prompts_cycle19_*.jsonl`, error rows stripped before resume).

**Invariants.** No library code changed (export conditions and
bench scripts only); test suite 116/116; probe recall 1.000
direct/bridge, paraphrased 0.833/1.000/1.000 at 100/250/500;
production gold 15/16, related precision 0.990, avg pack 153
tok; Japanese gold 30/30, predicate-less 22/22, leaks 0/24 and
English 0/10, English predicate-less 6/6; two-hop reach 20/20;
coding sweep adopted row unchanged (gold 148/149, shape 75/98,
pair 14/17, 545 facts / 12,670 tok); patch replacement
`patched_equals_fresh=true` (20,866 facts).

**Next candidates**: (1) seed/pack selection under candidate
flood — bridge candidate cap or specificity threshold that
scales with store size, comparison-question entity saturation
(two named entities), measured pack-level on the large corpus
before any reader spend; this is now the binding structural
gap. (2) Title serialization at scale: coverage cost grows,
reader gain unmeasured at large. (3) Finish the reader
factorial when Groq TPD resets (resumable files above).
(4) LongMemEval for supersession. (5) SWE AST localization.

### 12.20 Cycle 20: candidate-flood selection — store-scale ramp (2026-12-11)

The cycle-19 next candidate (1): seed/pack selection under
candidate flood, measured pack-level on the large corpus
before any reader spend. Same 100 questions, budgets
100/250/500, small (996 paragraphs, 4,812 facts) and large
(66,635 paragraphs, 291,731 facts) corpora as §12.19.
Harness: `examples/cycle20_sweep.rs` (ingest once, recompute
bridge variants from raw seeds, pack ~80 variants x 3
budgets; `bench/external/cycle20_score.py`), verified by
`hotpot_export` env ablations on the shipped defaults
(`babelea_packs_cycle20.jsonl`, `..._cycle20_large.jsonl`).
One harness bug was caught and fixed mid-cycle: the first
sweep recomputed bridge variants from bridge-max-raised
seed scores, double-counting the raise, so its
gamma/discount/threshold numbers did not reproduce in the
library (sweep gamma-2 small 20/47/67 vs library
17/45/65); the fixed harness takes raw seeds
(`BABELEA_BRIDGE_MAX=0` internally) and its base/recomp
rows reproduce cycle 19 exactly on both corpora. Only
fixed-harness numbers are recorded below. Sweep packs use
a candidate pre-filter (>=0.12x top, cap 1,536) for speed,
so sweep rows are selection evidence; adopted combos are
the export rows.

**Adopted: one store-scale ramp, three rules.**
`retrieve::store_scale_ramp(store_len)` is 0 at <=8,192
stored facts, 1 at >=262,144, linear in log2 between.
Each rule below measured as a large-corpus gain and a
small-corpus tight-budget loss when applied flat, so each
scales with store size instead of switching on the prose
regime alone. Ramp endpoints are the measured points
(small corpus ramp 0, large ramp 1); the middle is
unmeasured interpolation.

1. *Bridge specificity exponent*: prose-regime bridge
   score `seed * 0.65 * specificity^gamma`, gamma ramping
   1 -> 2. Gamma 2 alone: large both-covered
   14/31/47 -> 14/32/51, small 20/46/64 -> 17/45/65
   (sweep; library env ablation identical at small).
   Gamma 1.5/2.5/3/4 were worse at large 250 (31/32/32/32
   with lower coverage or 100-budget loss).
2. *Prose saturation floor*: prose-regime effective
   predicate saturation at least 0.7 + 0.15*ramp (0.85 at
   large). Saturation 0.85 alone: large 14/31/47 ->
   13/32/48, small 20/46/64 -> 18/46/66. Combined with
   gamma 2 in the sweep: large 13/33/51, coverage
   0.789/0.864 @250/500 vs base 0.781/0.861.
3. *Title dedupe at scale*: at ramp >= 0.5 (~46k facts) a
   repeated title prefix is serialized and charged once
   per pack. Dedupe alone at small: 20/46/64 -> 18/48/64
   (export ablation); on top of rules 1-2 at large
   (export): titled 13/32/50 -> 14/32/52. Per-fact titles
   remain the small-store form, which is also the form the
   cycle-16/17 reader measured.

**Pack results, shipped defaults** (both-covered /
supporting coverage / avg tok; raw BM25 from §12.19):

| condition | small 100 | small 250 | small 500 | large 100 | large 250 | large 500 |
|---|---|---|---|---|---|---|
| raw BM25 | 15 / 0.678 / 97 | 35 / 0.822 / 247 | 59 / 0.896 / 497 | 14 / 0.658 / 98 | 33 / 0.802 / 248 | 46 / 0.856 / 498 |
| cycle 19 | 20 / 0.681 / 94 | 46 / 0.839 / 243 | 64 / 0.913 / 485 | 14 / 0.635 / 95 | 31 / 0.781 / 245 | 47 / 0.861 / 493 |
| cycle 20 titled | 20 / 0.681 / 94 | 46 / 0.839 / 243 | 64 / 0.913 / 485 | **14 / 0.650 / 94** | **32 / 0.785 / 244** | **52 / 0.871 / 485** |
| cycle 20 notitle | 19 / 0.703 / 96 | 54 / 0.869 / 244 | 69 / 0.925 / 478 | 12 / 0.653 / 96 | 36 / 0.805 / 245 | 52 / 0.880 / 484 |

Small packs are byte-identical to cycle 19 by construction
(ramp 0) and verified identical in the export. Large
titled improves 0/+1/+5 both-covered (paired win/loss
1/1, 2/1, 6/1) and coverage at every budget; against raw
it now ties at 100, trails by 1 at 250, leads by 6 at 500
(cycle 19: tie / -2 / +1). The scale degradation
small -> large narrows from -6/-15/-17 to -6/-14/-12
(raw: -1/-2/-13); the 250-budget flood gap is narrowed,
not closed. Bridge remains load-bearing at large
(nobridge both 12 @250 vs 32; seed k256: 33, +1 over k64,
the first k256 gain recorded, still not adopted — it
doubles candidate volume for one question). Comparison
questions at large 250: 6/13 both-covered (cycle 19: 5,
raw: 10); bridge-type 26/87 (cycle 19: 26, raw: 23).

**Rejected in the fixed sweep** (large/small both @250
against base 31/46 unless noted): bridge candidate caps
64-512 (30-31/46), per-entity caps 2-8 (31-32/46; cap 4
on top of gamma+sat85 reached 34 @250 large in the sweep,
+1 over the adopted combo, unexported — next candidate,
not adopted on sweep evidence alone), per-title caps
(31/46), bridge from top-8/16/32 seeds only (30-31/46),
specificity threshold 0.3/0.5 (31/46-45) and min-specificity
0.5/0.6 (31/46), bridge discount x0.6/x0.8/x1.2
(31/32/32 large, 41/45/47 small — x0.8 helps large,
hurts small, and gamma prices the same flood more
selectively), prose floor 0.15-0.30 (31/46), gain alpha
0/0.5 (29/28 large), entity saturation 0.55-0.85 flat or
multi-anchor only (29-30/39-42; comparison both @250
rises 5 -> 7 at large but bridge-type falls 26 -> 22 —
the two-entity saturation trades the majority type for
the minority and is rejected as a general rule), seed
k16/k32 (32/31 large, 46/46 small). Untitled packs still
lead titled on pack coverage at both scales (large 250:
36 vs 32); titles are kept on the cycle-16/17 reader
evidence, with dedupe as the scale-dependent partial
form, and the reader question at large remains open.

**Reader.** Not re-measured: Groq tokens-per-day was
exhausted for every chat model earlier the same day
(§12.19) and no complete raw-large reader cell exists to
pair against, so a partial cell would not decide the
title or selection questions. Pack files above are the
resumable input for a reader run after quota reset.

**Invariants.** Test suite 116 -> 117 (scale-ramp
endpoints), all passing; probe recall 1.000 direct/bridge,
paraphrased 0.833/1.000/1.000 at 100/250/500; production
gold 15/16, related precision 0.990, avg pack 153 tok;
Japanese gold 30/30, predicate-less 22/22, leaks 0/24 and
English 0/10, English predicate-less 6/6; two-hop reach
20/20, avg pack 108 tok; coding sweep adopted row
unchanged (gold 148/149, shape 75/98, pair 14/17, 545
facts / 12,670 tok); patch replacement
`patched_equals_fresh=true` (20,866 facts); small-corpus
HotpotQA packs byte-identical to cycle 19. Typed surfaces
are untouched by construction (prose-regime gate plus
ramp 0 at their store sizes; title dedupe needs a title
field and ramp >= 0.5).

**Next candidates**: (1) per-entity bridge cap 4 on top
of the adopted combo (sweep large 13/34/51 vs adopted
export 14/32/52 — export-verify before adopting; the
sweep/export gap at 100 is the caution). (2) Reader A/B
at large after Groq TPD reset: raw vs cycle-20 titled vs
notitle at 250/500, which also decides the title form at
scale. (3) Ramp middle: a mid-scale corpus (~30-60k
facts) to measure the interpolation instead of assuming
it. (4) Comparison-question selection that does not tax
bridge questions (entity saturation as measured does).
(5) LongMemEval for supersession. (6) SWE AST
localization.

### 12.21 Cycle 21: SWE AST facts and localization recall (2026-12-11)

Roadmap item 3, first half: code atomized into AST relation
facts, localization recall against raw BM25 at equal budget, no
reader calls. Localization wins against raw code units by a
large margin and against BM25 over the facts themselves by a
small one; the mechanism decomposition below is the result.
No SWE-bench material of any kind (gold patch, test patch, or
issue text) was read. Bench: `bench/swe/` (recipe, task
provenance, and biases in its README), export via
`examples/swe_export.rs`.

**AST fact route** (`src/code.rs::atomize_rust`). A deterministic
brace-tracking scanner over comment/string-stripped Rust source
finds items (`fn`/method, `struct`, `enum`, `trait`, `type`,
`const`, `static`, `mod`, `impl`) and mints relation facts:
defined-in (file, line, kind), signature, purpose (first doc
sentence), calls and called-by (both directions materialized),
test-covers (call edges from test functions), imports,
implements, extends, has-field, has-variant, module-doc. Call
resolution is conservative — qualified-path suffix match, bare
name unique among functions, method name unique among methods,
`Self::name` in its own impl; ambiguous bare names (`new`,
`len`) mint no edge. Symbols are named by qualified path
(`pack::pack`, `Store::insert`), which entity typing now
recognizes as an entity (`entities::path_candidates`; a bare
snake_case identifier is deliberately not an entity, so prose
and coding-spec surfaces are untouched — counted: zero `::` in
the production statements, coding spec facts, HotpotQA corpus,
and emergence corpus). The unqualified and spaced names are
aliases (index surface only); the file path is the fact title,
serialized as a budget-charged prefix, the position the raw
baseline's file-prefixed chunks put it in. `calls` is not
rendered as `depends on`: transitive call closure is not
materialized in this version (measured as a variant below).

**Corpora and tasks.** Main: this repository, `src/*.rs` +
`tests/*.rs` excluding `src/code.rs` itself (its doc comments
describe this bench) and `examples/` — 19 files, 11,685 lines,
377 symbols, 3,140 facts (defined-in 377, signature 377,
purpose 184, calls 751, called-by 751, test-covers 436,
imports 104, has-field 104, has-variant 30, implements 7,
module-doc 19, extends 0 (no trait supertraits in this corpus); 751 resolved edges from 4,015 call sites, the
rest ambiguous, external, or macro/keyword sites). Tasks: 48
authored issue descriptions, gold file + qualified symbol —
symptom 24 (names neither gold symbol nor file, checked
mechanically), named 12, caller-named 12 (gold is the callee).
Issues paraphrase behavior documented in §12.5–§12.20; author
and fact-writer are the same agent, so vocabulary overlap with
purpose facts is a bias the nodoc ablation bounds. Validation:
fatrag (second repository, same owner, MIT; 128 symbols, 843
facts, purpose facts only 7), 29 graph-generated tasks
(caller 16 / named 8 / symptom 5) — configuration validation
on an untuned corpus, not issue realism; a caller task's gold
edge exists in the fact set by construction, so absolute
recall there is inflated for the representation.

**Results, main corpus** (gold file / gold symbol in packed
evidence, n=48; avg evidence tokens):

| condition | @250 | @500 | @1000 |
|---|---|---|---|
| bm25-units (raw code) | 35 / 10 | 39 / 14 | 45 / 19 |
| bm25-facts | 44 / 28 | 47 / 34 | 48 / 39 |
| babelea (default config) | 44 / 27 (235 tok) | 44 / 32 (443) | 45 / 33 (772) |
| babelea code config | **43 / 31** (246) | **44 / 37** (496) | **47 / 41** (996) |
| babelea-nobridge (default) | 45 / 29 | 47 / 33 | 47 / 33 |
| babelea-nodoc | 39 / 23 | 43 / 27 | 44 / 27 |
| babelea-nocalls | 46 / 28 | 48 / 30 | 48 / 32 |
| babelea-notitle | 23 / 30 | 25 / 32 | 27 / 35 |
| babelea-depends | 42 / 26 | 44 / 29 | 45 / 34 |

Paired symbol recall, default config vs bm25-units: win/loss
19/2 @250, 20/2 @500, 16/2 @1000. Per category at code config
@500, symbol: symptom 14/24, named 12/12, caller 11/12
(bm25-units 9/24, 4/12, 1/12; bm25-facts 15/24, 12/12, 7/12).

**Mechanism.** The win over raw units is mostly representation,
not packing: BM25 over the same fact statements already
reaches 28/34/39 symbol, because a fact is a short,
symbol-named, file-titled unit where a code chunk spends most
of its budget on body text that names nothing qualified.
Purpose facts carry symptom localization (nodoc: symptom
symbol 12 -> 7 @250); the title prefix carries file recall
(notitle file 44 -> 23 @250, symbol slightly up); call edges
carry caller-named localization (nocalls caller symbol
4/12 -> 4/12 @250 but file 10 -> 12, and on fatrag caller
11/16 -> 0/16 — on the main corpus the caller's own facts
often name the callee in signature/purpose text, on fatrag
they do not). The default pack config then *loses* to
BM25-over-facts (27/32/33 vs 28/34/39): predicate and entity
saturation discount exactly the symbol band localization must
surface (every `calls` fact shares a predicate signature;
facts about one symbol share its entity), and the floors
under-fill (772/1000 tokens; 141 at any budget on fatrag).
Bridge expansion looks harmful under default saturation
(nobridge 29/33/33 vs 27/32/33) and helpful once saturation
is off (code config vs its nobridge variant 31/37/41 vs
28/33/37; caller 7/11/11 vs 5/7/10) — saturation was
discounting what the bridge brought in. Seed k256 changed
nothing at any budget. The depends-on rendering materializes
8,400 derived conclusions from 751 edges (store 2,389 ->
10,789 facts; fatrag 401 derived) and localization does not
improve (26/29/34): transitive call closure is bloat without
recall at this scale, rejected as the default rendering.

**Adopted**: `code::code_pack_config` — saturation and entity
saturation 1.0, both score floors 0, everything else default —
as a surface configuration (the coding bench's pack builder
already disables saturation; library defaults unchanged). It
beats BM25-over-facts on symbol recall at every budget
(31/37/41 vs 28/34/39) and trails it slightly on file recall
(43/44/47 vs 44/47/48). On fatrag it reaches symbol 29/29 at
every budget (bm25-units 9/10/13, bm25-facts 28/29/29;
default config 24/29 at 135–141 tokens), with saturation-off
alone at 177–278 tokens — the floors-off half fills the
budget for +0–2 file recall and is reader-side noise a
generation A/B must price. Claim scope: authored and
graph-generated tasks on two small Rust repositories by the
same owner, one of them the system under test. This does not
show localization on external issues, other languages, or
repository scale, and the symptom category is bounded by doc
coverage (purpose facts 184/377 symbols here, 7/128 on
fatrag).

**Next stage design (patch-generation A/B), and its gate.**
Localization won against raw BM25, so the roadmap's condition
for designing the patch A/B is met; running it is gated on a
Python atomizer, because SWE-bench repositories are Python
and this cycle's scanner is Rust-only. Design: (1) Python AST
atomization with the same fact schema (stdlib `ast` gives an
exact tree, better than the Rust scanner; defined-in / calls /
imports / inherits / test-covers map directly), validated
pack-level on a Python repository's authored/graph tasks
before any SWE-bench spend. (2) SWE-bench subset: 30–50
instances, deterministic stratified sample, corpus = the
repository at `base_commit` only, `tests/` excluded from the
AST corpus, gold and test patches never ingested, issue text
is the query. (3) Conditions at equal evidence budget and
same frozen reader: none / raw BM25 units / BM25-facts /
Babelea code config / Babelea saturation-off-floors-on, plus
test-feedback repack (run FAIL_TO_PASS after first patch,
repack with the error as state, one retry) as a separate
factor. (4) Metrics: localization recall@budget first
(gate: if Babelea does not beat raw on the subset's gold
files, stop), then resolved rate with the official test
harness. Blockers to price before running: dataset and
per-repo test environments, reader quota (the §12.19/§12.20
reader cells are still quota-bound), and Python call
resolution quality (dynamic dispatch will resolve worse than
Rust's 751/4,015 sites).

**Invariants.** Test suite 117 -> 120 (qualified-path entity,
code atomization, ambiguous-name no-edge), all passing; probe
recall 1.000 direct/bridge, paraphrased 0.833/1.000/1.000 at
100/250/500; production gold 15/16, related precision 0.990,
avg pack 153 tok; Japanese gold 30/30, predicate-less 22/22,
leaks 0/24 and English 0/10, English predicate-less 6/6;
two-hop reach 20/20, avg pack 108 tok; coding sweep adopted
row unchanged (gold 148/149, shape 75/98, pair 14/17, 545
facts / 12,670 tok); patch replacement
`patched_equals_fresh=true` (20,866 facts); emergence reach
90/96 (seed 18) and 88/96 (seed 19); small-corpus HotpotQA
packs byte-identical to cycle 20 (both-covered 20/46/64 at
100/250/500). The only library changes are the additive
`code` module and qualified-path entity typing, which no
existing surface's text triggers (counted above).

**Next candidates**: (1) Python AST atomizer + localization
validation on a Python repository (the SWE-bench gate above).
(2) Doc-coverage fallback for symptom localization: symbols
without purpose facts (193/377 here) are reachable only by
name/signature words; body-identifier facts (distinctive
identifiers a function body mentions) are the candidate
surface, measured against the nodoc gap. (3) Call-resolution
rate: 751 edges from 4,015 sites; method resolution by receiver
type inference from signatures is the largest recoverable
class. (4) Reader A/B at large on HotpotQA after quota reset
(§12.20). (5) LongMemEval for supersession.

### 12.22 Cycle 22: Python AST atomizer and localization recall (2026-12-11)

Roadmap item 3, second half and the §12.21 gate: the same AST
fact schema for Python, localization recall against raw BM25 at
equal budget, no reader calls. Localization wins against raw
code units by a large margin and against BM25 over the facts
themselves at every budget on symbol recall; the Python
atomizer is therefore sufficient to design and gate the
SWE-bench patch A/B (design below, not run). No SWE-bench
material of any kind (gold patch, test patch, or issue text)
was read, and neither corpus is a SWE-bench repository. Bench:
`bench/swe_py/` (recipe, task provenance, and biases in its
README), export via `examples/swe_py_export.rs`. The library
itself is unchanged this cycle; the atomizer is a tool
(`tools/py_atomize.py`, 10 unit tests in
`tools/test_py_atomize.py`) emitting facts the existing ingest
path consumes.

**Python atomizer** (`tools/py_atomize.py`, stdlib `ast` only —
an exact tree, no execution of target code). Same schema as
§12.21: defined-in (file, line, kind), signature (decorators,
annotations, defaults), purpose (first docstring sentence),
calls and called-by (both directions materialized), test-covers
(call edges from test files / `test_*` functions / `Test*`
classes), imports (relative imports resolved), inherits (base
resolved through the import map when known, written form
otherwise), has-field (`self.x` assignments and annotated class
attributes), has-variant (Enum members), module-doc. Symbols
are named by `::` qualified path (`email::message::Message::get_payload`)
so qualified-path entity typing applies unchanged; the bare
name, its spaced form, and the dotted Python forms
(`Message.get_payload`, `email.message.Message.get_payload`)
are aliases, because Python issues write dotted names, never
`::` paths. Nested functions are not symbols (their calls
attribute to the enclosing function); nested classes are.
Class raw units are header + docstring, the analogue of a Rust
struct item (methods are separate units). Output is
deterministic (re-run byte-identical).

**Call resolution, measured.** Every call site is accounted by
the rule that resolved it or the reason it did not. Rules:
bare name same-module / imported (import map incl. relative
imports and module-level assignment aliases) / corpus-unique;
`self.m()` / `cls.m()` on own class then resolved ancestors;
`super().m()` on ancestors; `ClassName.m()` / `module.func()`
through the import map; receiver inference (`x = SomeClass()`
then `x.m()`, parameter annotations, `self.attr = SomeClass()`
then `self.attr.m()`; single consistent type only); and a
corpus-unique method-name fallback for unknown receivers,
guarded by a builtin-method stoplist derived from stdlib types
(list/dict/str/io/regex method names never fire it). The guard
is the measured part: unguarded, the fallback added 389 sites
on the email corpus and most sampled edges were builtin-method
calls (`items.append` resolving to the one corpus `append`);
guarded it adds 93 sites whose sampled edges were 30/30
correct (`msg.get_payload` and kin), so guarded is the
default. On email: 718/2,439 sites resolved (29.4%), 565
edges — bare-same-module 347, self-method 169,
unique-method-fallback 93, self-attr-inferred 30,
receiver-inferred 23, bare-import 22, qualified-attr 13,
bare-unique 11, super-method 10. Without the fallback:
625/2,439 (25.6%), 490 edges. Without receiver inference:
695/2,439 with the fallback, 572/2,439 (23.5%) without either.
The dynamic-dispatch limit is the unresolved breakdown:
unknown receiver 804 (33.0% of sites), builtin 387,
external-attribute 241, receiver-inferred-but-method-not-in-
corpus 146 (142 of them `.append` on list subclasses — the
inference is right, the method is `list.append`),
ambiguous-method 37, self/super-method-unresolved 40. For
comparison the Rust scanner resolved 751 edges from 4,015
sites (§12.21); Python resolves a similar share of sites to
edges, with unknown-receiver dispatch as the named ceiling
instead of ambiguous bare names.

**Corpora and tasks.** Main: Python 3.12 stdlib `email`
package (PSF license, structure only) — 29 files, 10,333
lines, 723 symbols (130 class, 360 method, 168 function, 65
constant), 3,334 facts (defined-in 723, signature 723,
purpose 289, calls 565, called-by 565, has-field 213, imports
120, inherits 110, module-doc 26, test-covers 0 — the stdlib
test suite is not installed here, so that family is unit-test
covered only). Purpose coverage 289/723 (40%, vs 184/377 on
the Rust corpus). Tasks: 48 authored issue descriptions, gold
file + qualified symbol — symptom 24 (names neither gold
symbol nor file, checked mechanically), named 12 (dotted or
bare), caller 12 (gold is the callee; every caller edge exists
in the conservative no-fallback edge set, so caller recall is
not inflated by the fallback). Author and fact-writer are the
same agent, so vocabulary overlap with purpose facts is a
bias the nodoc ablation bounds. Validation: stdlib `http`
(5 files, 5,851 lines, 313 symbols, 1,611 facts, resolved
371/1,206 sites = 30.8%), 32 graph-generated tasks (caller 16
/ named 8 / symptom 8) — configuration validation, not issue
realism; absolute recall there is inflated for the
representation by construction.

**Results, main corpus** (gold file / gold symbol in packed
evidence, n=48; avg evidence tokens):

| condition | @250 | @500 | @1000 |
|---|---|---|---|
| bm25-units (raw code) | 34 / 14 | 38 / 21 | 41 / 31 |
| bm25-facts | 40 / 30 | 43 / 34 | 45 / 36 |
| babelea (default config) | 41 / 30 (238 tok) | 44 / 35 (465) | 45 / 39 (896) |
| babelea code config | **40 / 33** (247) | 41 / **35** (496) | 45 / **39** (996) |
| babelea code, no bridge | 40 / 33 | 44 / 33 | 44 / 37 |
| babelea-nodoc (code) | 36 / 26 | 42 / 32 | 42 / 34 |
| babelea-nocalls (code) | 39 / 26 | 42 / 29 | 46 / 36 |
| babelea-notitle (default) | 18 / 31 | 26 / 36 | 30 / 40 |

Paired symbol recall, code config vs bm25-units: win/loss
22/3 @250, 18/4 @500, 11/3 @1000. Per category at code config
@500, symbol: symptom 13/24, named 11/12, caller 11/12
(bm25-units 11/24, 6/12, 4/12; bm25-facts 15/24, 10/12,
9/12; default config 15/24, 12/12, 8/12).

**Mechanism.** As in §12.21 the win over raw units is mostly
representation (bm25-facts already 30/34/36 symbol), and
purpose facts carry symptom localization (nodoc symptom
symbol 13 -> 4 @250 at code config), the title prefix carries
file recall (notitle file 41 -> 18 @250, symbol slightly up),
and call edges carry caller-named localization (nocalls
caller symbol 10/11/12 -> 3/5/7). Two differences from the
Rust corpus: the default pack config does not lose to
BM25-over-facts here (30/35/39 vs 30/34/36 symbol, file
41/44/45 vs 40/43/45) — saturation discounts less when the
corpus has 723 symbols over 29 files than 377 over 19 — and
the code config's edge over default is concentrated in the
caller category (10/11/12 vs 7/8/10) at a small symptom cost
@500/@1000 (13/15 vs 15/17), netting symbol 33/35/39 vs
30/35/39 and trailing on file @500 (41 vs 44). Bridge
expansion helps at code config (33/35/39 vs no-bridge
33/33/37; caller 10/11/12 vs 8/8/10). Saturation-off
floors-on matches code config on symbol at every budget
(33/35/39) with fewer tokens (242/480/928) — the floors-off
half again buys budget fill, not recall, and remains a
reader-side noise question for the patch A/B. On http, code
config reaches symbol 29/32/32 (bm25-units 11/14/12,
bm25-facts 25/29/31; default 25/29/31), file 32/32 at every
budget. Claim scope: authored and graph-generated tasks on
two stdlib packages; this does not show localization on
external issues or repository scale, and symptom recall is
bounded by docstring coverage (289/723 here).

**SWE-bench patch A/B: gate passed, design concretized, not
run.** The §12.21 condition — Python atomizer validated
pack-level, localization beating raw BM25 — is met on both
corpora (symbol win/loss 22/3, 18/4, 11/3 against raw;
code config also beats BM25-over-facts 33/35/39 vs 30/34/36).
Running design: (1) Subset: 30–50 instances, deterministic
stratified sample by repository, from SWE-bench Verified or
Lite. Corpus per instance is the repository at `base_commit`
only, atomized with `tools/py_atomize.py`; `tests/` and test
files are excluded from the AST corpus; the gold patch, test
patch, and FAIL_TO_PASS/PASS_TO_PASS lists are never ingested
or shown to any condition; the issue text is the query.
(2) Gate before any reader spend: localization recall on the
subset's gold files at 250/500/1000 for raw BM25 units vs
BM25-facts vs Babelea code config vs saturation-off floors-on;
if Babelea does not beat raw on gold-file recall, stop and
report instead of generating patches. (3) Patch conditions at
equal evidence budget and same frozen reader: none / raw BM25
units / BM25-facts / Babelea code config / Babelea
saturation-off floors-on; the reader receives issue + pack
and emits a unified diff; one test-feedback repack retry
(run the instance's FAIL_TO_PASS tests after the first patch,
repack with the failure output as state) as a separate factor,
never mixed into the first-attempt comparison. (4) Metrics:
localization recall@budget first, then resolved rate under
the official SWE-bench harness, with per-instance paired
win/loss against raw. Blockers to price before running:
dataset acquisition (SWE-bench is on Hugging Face; this
machine's network route and the license of the dataset
itself need checking — the underlying repos are permissive,
the issue text is the query, not corpus), per-repository test
environments (the official harness is Docker-based; whether
Docker is available here or a per-repo venv fallback is
acceptable decides feasibility and wall-clock), reader quota
(the §12.19/§12.20 reader cells are still quota-bound; 30–50
instances x 5 conditions x 1–2 attempts is 150–500 reader
calls plus repack retries), and atomization cost at repo
scale (email's 3,334 facts ingest in <1s and pack export is
~1s/task; a Django-scale repo is 10–50x the symbols, so
per-instance store build and bridge cost need a timing probe
on one large repo before committing the subset size).

**Invariants.** Library source unchanged this cycle (new
tool, new example, new bench only), verified anyway: test
suite 120/120 (108+6+6) plus 10 atomizer unit tests; probe
recall 1.000 direct/bridge, paraphrased 0.833/1.000/1.000 at
100/250/500; production gold 15/16, related precision 0.990,
avg pack 153 tok; Japanese relevant 30/30, predicate-less
22/22, leaks 0/24 and English 0/10, English predicate-less
6/6; two-hop reach 20/20, avg pack 108 tok; coding sweep
adopted row unchanged (gold 148/149, shape 75/98, pair 14/17,
545 facts / 12,670 tok); patch replacement
`patched_equals_fresh=true` (20,866 facts); emergence reach
90/96 (seed 18) and 88/96 (seed 19); small-corpus HotpotQA
packs identical to cycle 20 on all 800 common rows;
Rust localization packs byte-identical on re-export
(md5 1f5be3353db697b5677cd8ac01f5657f), numbers unchanged.

**Next candidates**: (1) SWE-bench subset patch A/B per the
design above, blockers priced first (dataset route, Docker
harness, reader quota, repo-scale timing probe). (2) Symptom
recall without docstrings: 434/723 email symbols have no
purpose fact and nodoc symptom symbol falls 13 -> 4 @250;
body-identifier facts (distinctive identifiers a function
body mentions) remain the candidate surface, now measurable
on two languages. (3) Unknown-receiver resolution: 804/2,439
sites; return-type inference (`x = f()` where `f` is annotated
`-> SomeClass`) and container-element typing are the largest
recoverable classes. (4) Reader A/B at large on HotpotQA
after quota reset (§12.20). (5) LongMemEval for supersession.

### 12.23 Cycle 23: SWE-bench subset localization gate; patch A/B priced, quota-blocked (2026-12-11)

Roadmap item 3, third stage: the §12.22 design run up to the
reader. Blockers priced first, then the localization gate on a
real SWE-bench subset. The gate passes by a wide margin; the
patch-generation A/B did not run because reader quota was
exhausted the same day, and is left frozen and resumable.
Bench: `bench/swe_bench/` (recipe, leakage discipline, and
biases in its README). Library source unchanged; new example
(`examples/swe_bench_export.rs`) and bench only.

**Blockers, priced.** (1) Dataset: `princeton-nlp/SWE-bench_Verified`
on Hugging Face is reachable from this machine; the parquet
(500 instances, 2,096,679 bytes, sha256
`a45b1fe4…e9e6dcd`) downloaded in ~3s. The HF dataset card
declares no license; underlying repos are permissive
(MIT/BSD/Apache); internal measurement only. Leakage discipline:
gold patch / test patch / FAIL_TO_PASS / PASS_TO_PASS are never
ingested or shown to any condition; the only gold-derived
artifact is `gold.json` (diff-header file paths, scoring side).
`eval_resolved.py` is the sole test-patch reader, after
generation, in official order. (2) Test environments: no
Docker/podman here, so the official harness cannot run.
Venv fallback on Python 3.12 probed per (repo, version):
import-ok 13/25 groups, covering 26/40 subset instances
(django 18/18 all versions with setuptools' distutils shim,
sphinx 3/3, sympy 1.8/1.9 only, seaborn/flask/pylint 1 each;
astropy/matplotlib/scikit-learn compiled extensions, old
sympy/xarray/requests/pytest era incompatibilities fail).
Resolved rate is therefore measurable only on that 26/40
slice, as FAIL_TO_PASS-pass with PASS_TO_PASS unchecked — a
stated deviation from the official harness, not a substitute
claim. (3) Reader quota: main reader is gpt-oss-20b by user
direction (weak reader, so structure's contribution separates;
qwen3.8-27b is strong raw and auxiliary only). On 2026-12-11
Groq TPD (200k) was exhausted same-day for gpt-oss-20b (used
199,775/200,000), gpt-oss-120b (200,000/200,000), and
qwen3.8-27b; DeepAI qwen-3.8-flash was request-limited (429
probe); allam-2-7b probe diffs were malformed and
max-token-rambling. (4) Repo-scale timing: per instance
median 809 files / 48,643 facts, atomize median 9.1s (max
97.9s, sympy), ingest median 8.0s (max 26.1s), export median
12.8s; django-scale (820 files, ~50k facts) is ~20s end to
end, sympy (~96k facts) ~70s. Atomization, not ingest, is
the cost at scale, and sympy is the outlier. Call resolution
on real repos: per-repo resolved-site rate 0.18–0.36
(sklearn 0.184 to sympy 0.362; django 0.312), in line with
the email corpus's 0.294 (§12.22).

**Subset and gate.** n=40 from Verified, stratified by
repository proportional to counts (largest remainder, min
1/repo; django 18, sympy 6, sphinx 3, four repos ×2, five
×1), `Random(23)` within repo. Corpus per instance is the
repo at `base_commit`, `*.py` only, tests excluded; query is
the issue text only (`hints_text` excluded). Gold files: 32
single-file, 8 multi-file, none in tests. Metric: any/all
gold files in packed evidence, equal o200k budgets, no reader
calls.

| condition | any @250 | @500 | @1000 | @2000 | all @1000 |
|---|---|---|---|---|---|
| bm25-units (raw code) | 14/40 | 19/40 | 24/40 | 27/40 | 18/40 |
| bm25-facts | 19/40 | 26/40 | 31/40 | 32/40 | 24/40 |
| babelea (default) | 22/40 | 28/40 | 32/40 | 34/40 | 27/40 |
| babelea code config | **24/40** | **28/40** | **32/40** | **35/40** | **27/40** |
| babelea saturation-off floors-on | 24/40 | 28/40 | 32/40 | 35/40 | 27/40 |

Paired any-file, code config vs raw: win/loss 13/3 @250,
13/4 @500, 9/1 @1000, 9/1 @2000; vs BM25-over-facts: 8/3,
5/3, 3/2, 4/1. Per repo @1000 code vs raw: django 16/18 vs
12/18, sympy 3/6 vs 2/6, sphinx 1/3 both (the weak repo),
all other repos at ceiling or single-instance. Misses @1000
code config: 8 instances (django 2, sphinx 2, sympy 3,
pylint 1). The §12.21/§12.22 mechanism holds on external
issues: representation (bm25-facts) carries most of the win
over raw units, packing adds a smaller, consistent margin,
and code config vs saturation-off floors-on is identical at
every budget here — the floors-off half again buys fill, not
recall. Claim scope: 40 Verified instances, gold-file
presence in evidence; this is localization, not patch
correctness, and django is 18/40 of the subset.

**Patch A/B: prepared, not run.** Prompts frozen
(`patch_prompts.jsonl`, 160 rows): none / raw1000 /
bm25-facts1000 / babelea1000-code at equal 1000-token
evidence, same template, instance blocks shuffled
`Random(23)` so a quota-truncated run still yields a
paired-complete random subset. Estimated cost ~350k reader
tokens at measured ~2.2k/call — more than one day's 200k
TPD, so the run needs two days or a reduced instance count;
TPM 8,000 paces at ~2 calls/min. Auxiliary smoke only:
5 gpt-oss-120b rows (1 paired-complete instance) before its
TPD died; no patch applied cleanly and diffs lacked hunk
headers, so the template now carries an explicit hunk-format
example and prompts were regenerated. One structural finding
from the smoke: a fact pack localizes but contains no source
text, so exact context lines for a diff must come from
elsewhere — raw units carry source, fact packs do not. A
hybrid pack (facts plus source units of anchored symbols,
same budget) is the candidate condition to add before the
reader spend, measured pack-level first. Test-feedback
repack remains a separate factor, unrun.

**Invariants.** Library source unchanged this cycle; verified
anyway: test suite 120/120 (108+6+6) plus 10 atomizer unit
tests; probe recall 1.000 direct/bridge, paraphrased
0.833/1.000/1.000 at 100/250/500; production gold 15/16,
related precision 0.990, avg pack 153 tok; Japanese relevant
30/30, predicate-less 22/22, leaks 0/24 and English 0/10,
English predicate-less 6/6; two-hop reach 20/20, avg pack
108 tok; coding sweep adopted row unchanged (gold 148/149,
shape 75/98, pair 14/17, 545 facts / 12,670 tok); patch
replacement `patched_equals_fresh=true` (20,866 facts);
emergence reach 90/96 (seed 18) and 88/96 (seed 19);
small-corpus HotpotQA packs byte-identical to cycle 20;
Rust localization packs byte-identical on re-export (md5
`1f5be3353db697b5677cd8ac01f5657f`), Python localization
packs byte-identical.

**Next candidates**: (1) Patch A/B on gpt-oss-20b after TPD
reset, frozen prompts, resolved on the 26/40 env-feasible
slice (FAIL_TO_PASS, PASS_TO_PASS unchecked, stated);
consider adding the hybrid facts+source condition first,
pack-level. (2) Sphinx/sympy localization misses: 2/3 and
3/6 missed @1000 — diagnose whether purpose coverage or
call-graph reach binds there. (3) Atomizer cost on sympy
(47.8s median, 97.9s max): profile the quadratic term
before any larger subset. (4) Reader A/B at large on
HotpotQA after quota reset (§12.20). (5) LongMemEval for
supersession.

### 12.24 Cycle 24: hybrid facts+source pack; sphinx/sympy miss diagnosis; patch A/B still quota-bound (2026-12-11)

Roadmap item 3, fourth stage: the §12.23 structural finding —
a fact pack localizes but carries no source text for diff
context lines — turned into a measured hybrid condition, plus
diagnosis of the two weak repositories, while reader quota
recovers. Library source unchanged (one example gains a
`SEED_K` diagnostic override, default the frozen 64); new
bench code only (`bench/swe_bench/hybrid.py`). Leakage
discipline unchanged: gold/test patches and FAIL_TO_PASS lists
were not ingested or shown to any condition; `gold.json`
(file paths) remains scoring-side only.

**Hybrid design** (`hybrid1000`, equal 1000-token evidence).
Facts part: the native `babelea250-code` pack. Anchor beam:
symbols named in the wider `babelea2000-code` pack, ranked by
mention count then first appearance — internal selection
width only; the reader sees the rendered 1000 tokens. Source
part: anchored symbols' source units in anchor order, each
head-truncated to at most 150 tokens (exact lines, contiguous
prefix), then 1-hop call neighbors of anchors (by
neighbor-anchor count), then BM25 units from anchored files,
until the budget fills. Variants measured and not adopted:
facts500+source500 (any 30/40, gold-source 25/40 with the
2000 beam), anchor beams 500/1000 (gold-source 20–23/40 at
facts250), no unit cap (any 29, gold-source 23, complete
23), cap 80–100 (any 32–33 but complete gold unit 15/40),
class-to-method expansion and query-window truncation
(no gain over head truncation), named-symbol pinning on top
of hybrid (any 31–32, gold-source 25–26 — worse; pinning
helps the fact pack, below, not the hybrid).

**Hybrid pack-level results** (n=40, 1000-token evidence;
srcAny/srcAll = a source unit from any/all gold files is in
the evidence; complete = an untruncated gold-file unit):

| condition | any | all | srcAny | srcAll | complete | avg tok | gold-src tok med/mean |
|---|---|---|---|---|---|---|---|
| raw1000 | 24/40 | 18/40 | 24/40 | 18/40 | 24/40 | 997 | 110 / 276 |
| bm25-facts1000 | 31/40 | 24/40 | 0/40 | 0/40 | 0/40 | 997 | 0 / 0 |
| babelea1000-code | 32/40 | 27/40 | 0/40 | 0/40 | 0/40 | 997 | 0 / 0 |
| **hybrid1000** | **33/40** | **29/40** | **30/40** | **26/40** | 20/40 | 996 | 142 / 237 |

Paired vs raw: any win/loss 10/1, srcAny 9/3. Vs code pack:
any 1/0 — the hybrid does not trade localization for source
at this budget on this subset; it is the first condition
that both localizes at fact-pack level and carries gold-file
source in 30/40 instances. The cost is completeness: only
20/40 carry a complete gold-file unit (raw 24/40), because
the 150-token cap truncates a median 3 units per pack.
Claim scope: pack-level presence on 40 instances, tuned
split/cap/beam on the same 40 (variant table above bounds
the tuning); whether the reader converts source presence
into applied patches is the A/B below, not shown here.
Adopted as a fifth patch condition: prompts regenerated and
re-frozen at 200 rows (5 conditions × 40, instance blocks
shuffled `Random(23)`; the 160 pre-existing prompts are
byte-identical to the cycle-23 freeze).

**Sphinx/sympy miss diagnosis** (@1000 code config: sphinx
1/3, sympy 3/6; misses sphinx-7757/9258, sympy-13852/20801/
21596, all also missed @2000 except sphinx-9258). Not one
cause. (1) Vocabulary gap on short symptom/feature issues:
sphinx misses are 516–652 chars, name neither gold file nor
any gold symbol, first gold-file fact at BM25 rank 55/222
(token depth 2,446/7,847); gold-file purpose coverage is
not the bind there (32/36 and 32/84 symbols), repo purpose
coverage is low overall (1,116–1,181/4,769–5,017 ≈ 23%,
vs sympy ≈ 44–47%, django ≈ 33%) so generic purpose facts
flood the pack (pack1000 already spans 8–12 files, top file
≤4 facts — not a per-file flood). (2) Purpose coverage binds
on sympy: gold-file purpose 0/25 (21596), 5/22 (13852),
56/348 (20801); first gold fact rank 1,749/340/162 while
first gold *unit* rank is 37/2/9 — body text matches the
issue where facts do not. (3) Exact named symbols do not
surface: `polylog` is named repeatedly in 13852 and is
defined in the gold file, yet no pack at any budget contains
it; `is_subset`/`intersect` seeds in 21596 sit 1 call-hop
from the gold handler file and also never enter the pack
(call-reach from pack symbols to gold-file symbols: 0
boundary edges in 4 of 5 misses). Seed width is not the
bind: `SEED_K=256` re-export on the 8 @1000 misses changes
no hit at any budget (one @2000 gain, django-13344).
Hits contrast: basename or gold symbol named in the issue
(sphinx-7590, sympy-12481/13877/14711).

Two general rules measured pack-level on all 40, neither
adopted this cycle. (a) Named-symbol pin: facts
(defined-in/signature/purpose, ≤250 tok) of symbols whose
bare name (≥5 chars, corpus-unique) appears as an identifier
in the issue, prepended to the native facts500 pack:
any 33/40, all 28/40 at 688 avg tokens (facts1000 alone
32/27 at 997); sympy 4/6, sphinx still 1/3, django 16/18.
(b) Body-identifier facts: one `mentions` fact per symbol
(top-16 distinctive body identifiers by idf), added to the
fact corpus under BM25: any 31/40 @500 and 35/40 @1000
(bm25-facts 26/31), all 24/28; django 18/18 @1000, sympy
3/6, sphinx 1/3. Both rules leave sphinx untouched — its
misses name no symbol and share little body vocabulary —
and both need a Babelea-pack (not BM25/pin-simulation)
measurement before adoption; (b) also changes the atomizer
fact schema, so Rust/Python localization invariants would
need re-measurement under it.

**Patch A/B: still quota-bound.** Probe 2026-12-11 evening
JST, first frozen row, gpt-oss-20b: HTTP 429, TPD used
199,410/200,000, retry-after ≈16 min for that request —
quota frees as a rolling window, not a daily reset at a
usable hour. A second probe 13 minutes later still returned 429 (used 199,583/200,000, retry-after ≈17 min): other same-day usage is refilling the window as fast as it frees, so the A/B did not start this cycle. Prompts (200 rows) and the
resumable runner are staged on the Pi
(`~/babelea-bench/swe24/`); estimated full run ≈440k reader
tokens at ~2.2k/call, i.e. over two TPD windows, TPM-paced
at ~2 calls/min. Resolved remains measurable only on the
26/40 venv-feasible slice as FAIL_TO_PASS-pass with
PASS_TO_PASS unchecked (§12.23 deviation, unchanged).

**Invariants.** Library source unchanged; verified anyway:
test suite 120/120 (108+6+6) plus 10 atomizer unit tests;
probe recall 1.000 direct/bridge, paraphrased
0.833/1.000/1.000 at 100/250/500; production gold 15/16,
related precision 0.990, avg pack 153 tok; Japanese gold
30/30, predicate-less 22/22, leaks 0/24 and English 0/10,
English predicate-less 6/6; two-hop reach 20/20, avg pack
108 tok; coding sweep adopted row unchanged (gold 148/149,
shape 75/98, pair 14/17, 545 facts / 12,670 tok); patch
replacement `patched_equals_fresh=true` (20,866 facts);
emergence reach 90/96 (seed 18) and 88/96 (seed 19);
small-corpus HotpotQA packs identical to cycle 20 on all
800 common rows; Rust localization packs byte-identical on
re-export (md5 `1f5be3353db697b5677cd8ac01f5657f`), Python
localization packs byte-identical.

**Next candidates**: (1) Patch A/B on gpt-oss-20b as TPD
window frees, frozen 200-row prompts, resolved on the 26/40
slice with the §12.23 deviation stated; hybrid vs code pack
is the headline pair. (2) Body-identifier `mentions` facts
in the Python atomizer + Babelea-pack measurement on the
subset and the §12.22 corpora (BM25 simulation: +4 any
@1000); named-symbol pin as a pack-config surface, measured
in-pack. (3) Sphinx-type misses: issue-to-implementation
vocabulary gap with no named symbol — candidate surfaces
are module-doc/title weighting and handler/registration
edges (domain → util), unmeasured. (4) Reader A/B at large
on HotpotQA after quota reset (§12.20). (5) LongMemEval
for supersession.

### 12.25 Cycle 25: mentions facts and named-symbol pin in-pack; both adopted; patch A/B started (2026-12-11)

Roadmap item 3, fifth stage: the two §12.24 pack-level rules
measured inside the Babelea pack (not BM25, not
prepend-and-truncate) on the §12.23 subset, plus the §12.21/
§12.22 corpora under the changed fact schema. Both rules are
adopted; the pin is the larger effect. Leakage discipline
unchanged: gold/test patches and FAIL_TO_PASS lists were not
ingested or shown to any condition. Bench:
`bench/swe_bench/cycle25.py` + `examples/cycle25_export.rs`;
outputs under `bench/swe_bench/cycle25/<instance_id>/`.

**Mentions facts, definition and implementation.** One
`{qualified} mentions {top-16}.` fact per symbol: distinctive
identifier parts of the symbol's unit text (snake_case/
CamelCase splits, lowercased, length >= 3, keyword/builtin
stoplist), ranked by idf over symbol units, deterministic
(-idf, name) tie-break — exactly the §12.24 simulation's
definition, whose set-order tie-break was unspecified.
Implemented in both atomizers: `tools/py_atomize.py`
(`--no-mentions` disables; 12 unit tests) and `src/code.rs`
(`CodeFactOptions.mentions`, default on, Rust keyword
stoplist; 1 new test). Appended last in both, so the
pre-cycle-25 fact list is an exact prefix (verified on
email/http and in unit tests): a pure addition, existing fact
order unchanged. On the subset the mentions lines were
generated from the frozen `units.jsonl` with the atomizer's
own `mentions_top` (verified byte-identical to a full
re-atomization's mentions lines on email/http) and appended
to the frozen `facts.tsv`; median +10,108 facts on a median
48,643 base (+21%). Base packs re-exported in the same run
are byte-identical to the frozen cycle-23 packs on all
40 x 4 budget rows.

**Mentions in-pack, subset** (code config, any/all gold file,
n=40): any 25/29/32/36 at 250/500/1000/2000 vs base
24/28/32/35 — paired win/loss 1/0, 1/0, 0/0, 1/0 (wins:
django-11087 @250, xarray-4094 @500, django-13344 @2000);
all 20/24/27/30 vs 19/23/27/30. The BM25 simulation's +4 any
@1000 (§12.24: 35/40) does not transfer to the pack: at the
headline 1000 budget the gain is 0, and mentions facts are
only 2.42 of the ~31 facts in a 1000-token pack (0.50 @250,
0.97 @500, 4.97 @2000) — seed retrieval plus bridge already
surface most of what body vocabulary would add, and what
remains is the small-budget and wide-budget margin. Per repo
@1000 unchanged (django 16/18, sympy 3/6, sphinx 1/3): the
sympy purpose-coverage bind (§12.24) is not relieved at 1000
on this subset.

**Mentions on the §12.21/§12.22 corpora** (code config,
file/symbol): email 41/33, 42/36, 46/40 at 250/500/1000 vs
40/33, 41/35, 45/39 (facts 3,334 -> 4,049, mentions 715);
http unchanged (file 32/32, symbol 29/32/32; facts
1,611 -> 1,924); Rust main 44/32, 45/37, 48/42 vs 43/31,
44/37, 47/41 (facts 3,140 -> 3,517, mentions 377; symptom
symbol 15/15/19 vs 13/14/18); fatrag code config unchanged
(symbol 29/29, file 27/29/29; facts 843 -> 971). No
code-config cell on any corpus worsens. The nodoc ablation
shows what mentions are for: without purpose facts, symptom
symbol recovers from 4/10/11 to 9/11/14 on email, 2/2/3 to
7/7/7 on http, 7/11/11 to 14/16/16 on Rust — mentions
partially substitute for missing docstrings, which is the
doc-poor-repository case. Costs, stated: +21% facts at repo
scale (ingest time rises with it), and the default (saturated)
config loses on email symbol @250 (30 -> 27) and fatrag
(24 -> 23) — mentions are a code-config surface, like the
rest of the AST schema. One interaction is negative and
binds how the hybrid is built: hybrid rebuilt on mentions
packs (facts part mentions250, anchor beam mentions2000)
falls to any 31/40, srcAny 27/40 from the frozen hybrid's
33/40, 30/40 (paired any win/loss 0/2) — mentions lines in
the beam distort anchor mention-counts and spend the facts
part on identifier lists. Hybrid construction therefore
keeps base packs; mentions serve the fact pack.

**Adopted (mentions)**: default-on in both atomizers, on the
aggregate: no code-config cell worse across four corpora and
the subset, +1 any at three of four subset budgets, and the
nodoc robustness above. Claim scope is that aggregate; the
@1000 subset gain is 0 and the hybrid interaction is
negative, both stated. Bench corpora updated to the adopted
schema (new pack md5s: Rust `d02301d9…`, fatrag
`95321153…`, email `738bfb30…`, http `22b968b7…`; units,
symbols, edges, tasks byte-identical).

**Named-symbol pin in-pack.** §12.24's rule as a pack surface:
defined-in/signature/purpose facts of symbols whose bare name
(>= 5 chars, corpus-unique) appears as an identifier in the
issue, purpose first, cap budget/4 tokens (125 @500, 250
@1000; mean pin 199 tokens @1000, median named-unique symbols
3.5 per issue, max 26, 2 issues name none), injected as
dominating candidates (`code::pin_candidates`) so the greedy
pack takes them first and fills the rest by score; selection
is `code::named_symbol_pin` (works over either atomizer's
facts; 1 new test). Results (code config): @500 any 32/40,
all 27/40 vs base 28/23 — paired win/loss 4/0 (astropy-14995,
xarray-4094, pytest-7324, sympy-14711); @1000 any 33/40, all
28/40 vs 32/27 — win/loss 1/0 (sympy-13852, the `polylog`
case of §12.24). Pin at 500 tokens equals the unpinned pack
at 1000 on both metrics (32/27). On the mentions corpus the
pin numbers are identical (32/27, 33/28): pin and mentions
do not stack on this subset. Per repo @1000: sympy 3/6 ->
4/6, django 16/18 and sphinx 1/3 unchanged — sphinx's misses
name no symbol, as diagnosed. Hybrid with pin facts as its
facts part (anchor beam and source fill unchanged, same 1000
total) is the best pack-level condition measured so far:
any 34/40, all 29/40, srcAny 31/40, srcAll 26/40, complete
20/40 vs frozen hybrid 33/29/30/26/20 — where §12.24's
prepend-and-truncate pin-on-hybrid simulation was worse
(31-32 any), trading the facts part for pin instead of
truncating source is not.

**Adopted (pin)**: `named_symbol_pin` + `pin_candidates` in
`src/code.rs` as the code pack's pin surface, cap budget/4.
The frozen 200 patch prompts are not retrofitted; a
pin/hybrid-pin patch condition belongs to the next prompt
freeze, after the current A/B reads out, so the running
comparison stays clean.

**Patch A/B: started, quota-paced.** Probes on 2026-12-11
17:46/18:07/18:35 JST still returned 429 (gpt-oss-20b TPD
used 199,818 / 199,914 / 197,666 of 200,000 — the rolling
window refilling from other same-day usage, retry-after
4-20 min). The first frozen row succeeded at 18:40 JST
(django-11087/none, 3,374 tokens) and the runner is running
on the Pi (`~/babelea-bench/swe24/`, resumable by
(id, condition)); the next row immediately hit 429 again
(used 199,948, retry-after ~27 min), so the runner's 429
handling was made patient this cycle — sleep the server's
retry-after and retry without an attempt limit, instead of
recording empty rows after 4 tries. At cycle close: 1/200
rows done, runner waiting out the window. Recovery check
20:32 JST: 4/200 rows done (django-11087 none/raw1000/
bm25-facts1000/babelea1000-code; hybrid1000 still
quota-blocked), runner alive and patient-sleeping between
429s; no paired-complete instance yet, so no readout. Full run remains
~440k reader tokens over more than two TPD windows at this
refill rate; resolved remains measurable only on the 26/40
venv-feasible slice as FAIL_TO_PASS-pass with PASS_TO_PASS
unchecked (§12.23 deviation, unchanged). No patch result is
claimed this cycle.

**Invariants.** Test suite 120 -> 122 (110+6+6; mentions and
pin tests), all passing, plus 12 atomizer unit tests; probe
recall 1.000 direct/bridge, paraphrased 0.833/1.000/1.000 at
100/250/500; production gold 15/16, related precision 0.990,
avg pack 153 tok; Japanese gold 30/30, predicate-less 22/22,
leaks 0/24 and English 0/10, English predicate-less 6/6;
two-hop reach 20/20, avg pack 108 tok; coding sweep adopted
row unchanged (gold 148/149, shape 75/98, pair 14/17, 545
facts / 12,670 tok); patch replacement
`patched_equals_fresh=true` (20,866 facts); emergence reach
90/96 (seed 18) and 88/96 (seed 19); small-corpus HotpotQA
packs identical to cycle 20 on all 800 common rows. Library
changes are confined to `src/code.rs` (mentions minting, pin
selection/injection) plus the new export example and the
Python tool; no pack/retrieve/ingest path changed, which the
byte-identical base packs and HotpotQA rows corroborate.
Localization numbers that changed are the mentions rows
above; all other §12.21-§12.24 numbers stand as measured
under the schema of their cycle.

**Next candidates**: (1) Patch A/B readout as the patient
runner accumulates paired-complete instances, resolved on
the 26/40 slice with the §12.23 deviation stated; hybrid vs
code pack is the headline pair, and the next prompt freeze
adds hybrid-pin (any 34/40 pack-level) as a condition.
(2) Sphinx-type misses: issue-to-implementation vocabulary
gap with no named symbol and little body-vocabulary overlap —
module-doc/title weighting and handler/registration edges
(domain -> util), still unmeasured. (3) Pin cap and kind
order tuning is bounded by the same-40 tuning caveat; a
second subset would price it. (4) Reader A/B at large on
HotpotQA after quota reset (§12.20). (5) LongMemEval for
supersession.

### 12.26 Cycle 26: sphinx-type countermeasures measured, none adopted; patch A/B first paired rows (2026-12-11)

Roadmap item 3, sixth stage: the §12.24/§12.25 sphinx-type
miss (short symptom/feature issue, no named symbol, little
body-vocabulary overlap; sphinx 1/3 at every budget and rule
so far) attacked with the two named candidate surfaces —
module-doc/title weighting and handler/registration edges —
plus the surfaces the diagnosis suggested. All measured
pack-level on the §12.23 subset (n=40) on top of the adopted
stack (mentions corpus + named-symbol pin, code config;
baseline any/all 32/27 @500, 33/28 @1000, sphinx 1/3, sympy
4/6, django 16/18 @1000). Nothing is adopted: every candidate
is neutral or negative, and the sphinx misses survive all of
them. The bind is located more precisely instead. Leakage
discipline unchanged: gold/test patches and FAIL_TO_PASS
lists were not ingested or shown to any condition. Bench:
`bench/swe_bench/cycle26.py` + `examples/cycle26_export.rs`.

**Candidates and results** (any @500/@1000, paired vs
baseline; all @1000 in parentheses):

| candidate | @500 | @1000 | paired win/loss @500, @1000 |
|---|---|---|---|
| baseline mentions+pin | 32/40 | 33/40 (28) | — |
| covers: per-file top-24 distinctive purpose/mentions/symbol words, one fact/file (median +633 facts) | 32/40 | 33/40 (28) | 0/0, 0/0 |
| reg: handler/registration edges (dict string->symbol tables, add_*/register* calls, decorator strings; median +268 facts) | 32/40 | 33/40 (28) | 0/0, 0/0 |
| module-doc score x3 (candidate rescore) | 26/40 | 32/40 (27) | 0/6, 0/1 |
| module-doc score x0.5 | 31/40 | 32/40 (27) | 0/1, 0/1 |
| title-path component match x2 | 31/40 | 33/40 (29) | 0/1, 0/0 |
| candidate length norm /sqrt(len) | 29/40 | 33/40 (28) | 0/3, 0/0 |
| candidate length norm /len | 26/40 | 30/40 (24) | 0/6, 0/3 |
| word-channel seed fusion (below) | 29/40 | **34/40 (29)** | 0/3, 1/0 |

Two further surfaces were prepared and screened out before
export on prep counts: string-literal vocabulary facts
(median +3,104 facts/instance, the largest flood risk of the
set, for a surface mentions already partially covers) and
module-doc/purpose boilerplate stripping (median 2 statements
changed per instance on this subset; sympy 111–187 — the RST
title/copyright flood is a sphinx-local shape, not a subset
bind). Registration extraction itself works as designed
(sphinx: `PyFunction handles function`, `PyAttribute handles
attribute`, …; 366 facts on sphinx-9258) and covers facts
carry the right vocabulary (`sphinx/util/inspect.py covers
… positional … stringify`); neither reaches the pack: covers
facts occupy 6 pack slots across 40 packs @1000, handles
facts 4 slots in 2 packs. New vocabulary surfaces do not
fail for lack of the right words; they fail at seed
surfacing — BPE-surprisal seed scoring (sum over shared
tokens, no length or word-idf term in the typed regime)
ranks long generic purpose/module-doc facts sharing many
common tokens above short distinctive facts sharing one or
two rare ones, and pack-level rescoring cannot recover a
fact the seed set never contained (every rescore variant
above has zero paired wins at both budgets).

**Word-channel seed fusion.** The cycle-17 prose-regime
hybrid (distinct-word surprisal channel fused by
top-normalised max, weight 0.75) forced on for the code
corpus via the library's env gates, with anchor weight and
bridge gamma pinned to typed-regime values so only the word
channel differs. Screened on the 7 baseline misses + 7 hits
(@1000: 8/14 vs 7/14, no losses), then all 40: @1000 any
34/40, all 29/40 (win django-13449, loss 0) — matching
hybrid-pin's any/all at fact-pack level, with no source —
but @500 any 29/40 (0 wins, 3 losses, the same django trio
length-norm loses). On the §12.21/§12.22 corpora (code
config, file/symbol): email 42/34, 45/36, 46/39 at
250/500/1000 vs 41/33, 42/36, 46/40; http unchanged
(32/32 file, 29/32/32 symbol); Rust 45/32, 45/38, 48/42 vs
44/32, 45/37, 48/42. Aggregate @1000 across subset + email
+ http + Rust is approximately net-zero (+1 any subset,
-1 symbol email), the @500 subset loss is real, and sphinx
is untouched (1/3; covers+word screening also 0 covers
facts in the sphinx packs). Not adopted as a code-config
surface on this evidence. The budget interaction (dilution
at 500, recall at 1000) is the measured shape a future
budget-gated seed rule would have to price, ideally on a
second subset; the same-40 tuning caveat applies to the
+1. Sphinx-type misses therefore remain open, with the bind
now stated as seed surfacing under vocabulary gap, not
vocabulary absence: the gold file's distinctive words exist
in mentions/covers facts and still do not seed.

**Patch A/B: first paired rows, format failure dominant.**
The patient runner on the Pi reached 12/200 rows by cycle
close (2 paired-complete instances: django-11087,
pytest-7324; third instance 2/5), still 429-paced by the
rolling TPD window (sleeps of ~13–28 min between rows).
Measured cost: evidence conditions mean 3,204 tokens/call
(range 1,858–4,451; none 814–3,374), mean 2,844 over 12
rows — the frozen 200 projects to ~583k tokens at this mix,
not the ~440k estimated in §12.24, and at the observed pace
is days, not hours.
Environment-free scoring (`score_patches.py`, hybrid
condition and a hunk-header repair metric added this cycle):
diff present 11/12 (raw1000 refused once), applies 0/12,
touches gold file: bm25-facts 1/2, code 1/2, hybrid 1/2,
none/raw 0. The dominant failure is format, not
localization: 11 of 11 diffs use bare `@@` hunk headers,
which git apply rejects regardless of content. The repair
metric (hunk ranges recomputed mechanically, context
located by exact match, identical for every condition)
recovers exactly one patch to applies+gold: hybrid1000 on
pytest-7324 (1/2; every other condition 0/2 repaired).
n=2 paired instances support no condition ranking; the
only claims are the format failure rate and that repaired
hybrid produced the sole applicable gold-touching patch so
far. Resolved remains measurable only on the 26/40
venv-feasible slice as FAIL_TO_PASS-pass with PASS_TO_PASS
unchecked (§12.23 deviation, unchanged), and is not yet
run — no patch has applied unrepaired.

**Quota decision material and next freeze, prepared.**
At ~3.2k tokens/evidence row, condition priority by
information per quota token: hybrid vs code is the headline
pair (§12.24/§12.25), raw is the external anchor, none and
bm25-facts are the droppable pair (none is the weakest
information per token; bm25-facts is pack-level dominated
by code/hybrid). The successor freeze is prepared, not
started (`make_prompts_next.py` -> `patch_prompts_next.jsonl`,
160 rows): hybrid-pin1000 / hybrid1000 /
babelea1000-code-pin / raw1000 in priority order per
instance, instance blocks in the frozen Random(23) order,
hybrid-pin evidence regenerated and re-verified at pack
level (any 34/40, all 29/40, avg 996 tok, matching
§12.25). One stated template change: an explicit
hunk-header requirement line, because the format example
alone did not carry for gpt-oss-20b (11/11 bare `@@`); this
breaks strict template comparability with the frozen run,
which is why it is a new freeze rather than an append. The
frozen 200-row run is untouched and still running; whether
to let it finish, truncate it at a paired-complete boundary
and switch, or run the successor after it is a quota
decision left open with the numbers above.

**Invariants.** Library source unchanged this cycle (bench
examples/scripts only); verified anyway: test suite 122/122
(110+6+6) plus 12 atomizer unit tests; probe recall 1.000
direct/bridge, paraphrased 0.833/1.000/1.000 at 100/250/500;
production gold 15/16, related precision 0.990, avg pack
153 tok; Japanese relevant 30/30, predicate-less 22/22,
leaks 0/24 and English 0/10, English predicate-less 6/6;
two-hop reach 20/20, avg pack 108 tok; coding sweep adopted
row unchanged (gold 148/149, shape 75/98, pair 14/17, 545
facts / 12,670 tok); patch replacement
`patched_equals_fresh=true` (20,866 facts); emergence reach
90/96 (seed 18) and 88/96 (seed 19); small-corpus HotpotQA
packs identical to cycle 20 on all 800 common rows. Baseline
mentions+pin packs re-exported this cycle reproduce the
§12.25 numbers exactly (32/27 @500, 33/28 @1000).

**Next candidates**: (1) Patch A/B: decide frozen-run
truncation vs completion on the quota numbers above; the
prepared successor freeze (hybrid-pin headline, hunk-header
template fix) is ready to stage. Resolved on the 26/40
slice once applicable patches accumulate, repair metric
reported alongside raw applies. (2) Seed surfacing under
vocabulary gap: budget-gated word-channel fusion and/or
seed-stage length/idf normalisation, priced on a second
subset before any adoption — the same-40 +1 is not enough.
(3) Sphinx-type feature issues may need issue-side
expansion (directive/role vocabulary -> domain handler ->
util callee is a two-hop path the one-round bridge cannot
walk); a second bridge round for code config is unmeasured.
(4) Reader A/B at large on HotpotQA after quota reset
(§12.20). (5) LongMemEval for supersession.

### 12.27 Cycle 27: seed surfacing and second bridge round priced out-of-set, none adopted; patch A/B switched to tiered successor freeze (2026-12-11)

Roadmap item 3, seventh stage: the two §12.26 next candidates
that needed out-of-set pricing — budget-gated word-channel
fusion / seed-stage length-idf normalisation, and a second
bridge round for sphinx-type two-hop paths — measured
pack-level on a second subset, plus the patch A/B quota
decision. Nothing is adopted. The bind is located one level
deeper: on code corpora the prose regime already triggers
(seed median length 36–67 tokens against the 22-token
threshold), and it, not the typed pipeline, is what the
adopted stack runs; every candidate below was priced against
both. Leakage discipline unchanged: gold/test patches and
FAIL_TO_PASS lists were not ingested or shown to any
condition; gold2.json (diff-header paths) is scoring-side
only. Bench: `bench/swe_bench/cycle27.py` +
`examples/cycle27_export.rs`; outputs under
`bench/swe_bench/cycle27/<sub>/<instance_id>/`, subset-2
corpora under `bench/swe_bench/instances2/`.

**Second subset.** Same stratified allocation as §12.23
(n=40, proportional, min 1/repo), same Random(23) within-repo
shuffle, taking the next allocation after the cycle-23 picks:
disjoint from subset 1 by construction (verified), same repo
mix (django 18, sympy 6, sphinx 3, matplotlib 3, astropy/
xarray/scikit-learn 2, four singletons; flask's allocation is
exhausted and falls to matplotlib). Corpus per instance as
adopted: repo at base_commit, `*.py`, tests excluded,
mentions on, named-symbol pin, code config, budgets 500/1000.
Subset 1 was re-run through the same export as a replication
check: base reproduces §12.25/§12.26 exactly (any/all 32/27
@500, 33/28 @1000) and word reproduces §12.26 (29 @500,
34 @1000).

**Conditions.** `base` is `candidates_for_query` exactly.
`typed` is the manual typed pipeline (folded tokens, anchors,
top-64 seeds from a 256 pool, one bridge round at gamma 1) —
the counterfactual with the prose regime removed; seed
re-ranks and bridge2 are built on it, `bridge2base` on base.
Seed re-ranks re-order seed *selection* over the 256 pool
(`score/len^0.25`, `score/sqrt(len)`,
`score/sqrt(shared distinct query tokens)`), keeping original
scores. `bridge2` seeds a second entity hop from all round-1
bridge facts at the same discount/specificity price;
`bridge2t64` from the top 64 only. `word` is the §12.26
env-forced fusion (anchor weight 3, gamma 1, hybrid 0.75) in
a separate process; budget-gating is priced by combining
base@500 with word@1000 at scoring time. Two predecessor
defects were found and fixed before measurement: an
in-process word replica used the default anchor weight for
its BPE pool instead of cycle 26's 3.0 (removed; env-forced
process only), and the per-seed bridge scan was replaced by
an exact entity-max form (top-two seed scores per entity),
verified byte-identical packs on the first subset-1
instances.

**Results** (any @500/@1000; all @1000 in parentheses):

| condition | sub1 @500 | sub1 @1000 | sub2 @500 | sub2 @1000 | combined @500/@1000 |
|---|---|---|---|---|---|
| base (adopted) | 32/40 | 33/40 (28) | 27/40 | 31/40 (29) | 59/80, 64/80 |
| typed (no prose regime) | 29/40 | 34/40 (29) | 25/40 | 28/40 (26) | 54/80, 62/80 |
| seedlen025 / seedlen05 | 29/40 | 34/40 (29) | 25/40 | 28/40 (26) | = typed |
| seedmean05 | 29/40 | 33/40 (28) | 25/40 | 27/40 (25) | 54/80, 60/80 |
| bridge2 / bridge2t64 | 29/40 | 34/40 (29) | 25/40 | 28/40 (26) | = typed |
| bridge2base / bridge2baset64 | 32/40 | 33/40 (28) | 27/40 | 31/40 (29) | = base |
| word | 29/40 | 34/40 (29) | 25/40 | 28/40 (27) | 54/80, 62/80 |

Paired any win/loss is 0/0 for every seed re-rank and every
bridge2 variant at both budgets on both subsets (seedmean05
0/1 @1000 on each subset), despite the re-ranks changing a
median 12–24 of 64 seeds: seed-set composition at this width
does not bind — bridge plus pack absorb it. Bridge2 is a
candidate flood with no gold effect: median candidates
18,882 (sub1) / 21,309 (sub2) against base 2,788 / 3,055,
round-2 facts do enter packs (74 facts over 32/40 packs sub1
@1000, 59 over 28/40 sub2; t64: 7–8 over 5–7 packs) and
displace round-1 facts one-for-one in gold terms. Sphinx is
untouched everywhere (sub1 1/3, sub2 2/3 in all conditions).
Budget-gated word (base@500 + word@1000) is 59/80 @500 and
62/80 @1000 against base-both 59/80 and 64/80: the §12.26
same-40 +1 @1000 does not replicate out-of-set (sub2 word
28/40 vs base 31/40, paired win 1 / loss 4), so the gated
rule is rejected, not merely unadopted. The one positive
measurement is the regime itself: base vs typed paired is
win 6 / loss 1 @500 and win 4 / loss 2 @1000 combined — the
prose-regime trigger on code corpora (anchor weight 1.25,
word hybrid 0.75, bridge gamma ramp) is load-bearing at
small budgets, and `typed`/`word` coincide in paired pattern
against base on both subsets (packs identical on 97/160
rows), i.e. cycle 26's word condition was mostly measuring
regime removal, not word-channel addition. Seed surfacing
under vocabulary gap therefore remains open, with the bind
restated: neither seed re-pricing, a second bridge round,
nor word fusion moves gold-file presence on 80 instances;
what moves it is the regime-level anchor/word/gamma bundle
already adopted, plus pin and hybrid source (§12.25).

**Patch A/B: quota decision executed, tiered successor
running.** The frozen 200-row run was truncated at 13/200
(2 paired-complete instances, applies 0/13, repaired+gold
hybrid 1/2; §12.26 numbers stand for those rows) and the
successor freeze staged on the Pi in tiered order
(`patch_prompts_next_tiered.jsonl`, 160 rows): headline pair
hybrid-pin1000 vs babelea1000-code-pin across all 40
instances first (80 rows), then hybrid1000 and raw1000.
Rationale by information per quota token: at the measured
~3.2k tokens/evidence row the frozen run's remaining 187
rows (~580k tokens, ~3 TPD windows) would mostly buy
none/bm25-facts/raw rows that cannot change the headline
comparison, while the tiered order buys 40 paired headline
instances for ~256k tokens and degrades gracefully at any
quota cutoff. At cycle close: 7/160 rows done (3
paired-complete headline instances), still 429-paced by the
rolling TPD window; diff present 7/7, applies 0/7 — the
explicit hunk-header template line did not fix bare `@@`
headers — touches gold hybrid-pin 2/4, code-pin 1/3,
repaired+gold hybrid-pin 1/4, code-pin 0/3. n=3 paired
instances support no ranking; resolved remains unrun (no
unrepaired patch has applied) and measurable only on the
26/40 venv-feasible slice as FAIL_TO_PASS-pass with
PASS_TO_PASS unchecked (§12.23 deviation, unchanged).

**Invariants.** Library source unchanged this cycle (bench
example/scripts only); verified: test suite 122/122
(110+6+6) plus 12 atomizer unit tests; probe recall 1.000
direct/bridge, paraphrased 0.833/1.000/1.000 at 100/250/500;
Japanese gold 30/30, predicate-less 22/22, leaks 0/24,
English predicate-less 6/6; two-hop reach 20/20, avg pack
108 tok; subset-1 base/word packs reproduce §12.25/§12.26
numbers exactly (above). Production gold/precision, coding
sweep, patch replacement, emergence, and HotpotQA rows were
not re-run this cycle; no library path they exercise
changed, which the byte-identical replication and test
suite corroborate, but they are claimed only as of §12.26.

**Next candidates**: (1) Patch A/B readout as the tiered
runner accumulates paired headline instances; format repair
is now the measured bottleneck (applies 0/20 across both
freezes) — a reader-side format fix or harness repair
adoption decision outranks further localization work for
resolved rate. (2) Sphinx-type misses: seed/bridge/word
surfaces are exhausted at pack level on 80 instances; the
remaining surfaces are issue-side expansion and hybrid
source fill, which already carries the best pack number
(34/40 sub1). (3) Regime pricing for code: the prose bundle
is load-bearing @500; its components (anchor weight, gamma
ramp, word weight) have never been priced separately on
code corpora — subset 2 now exists to price them without
tuning on subset 1. (4) Reader A/B at large on HotpotQA
after quota reset (§12.20). (5) LongMemEval for
supersession.

### 12.28 Cycle 28: strict format repair adopted as harness stage; regime components priced on subset 2; patch A/B 12/160 (2026-12-12)

Roadmap item 3, eighth stage: the §12.27 bottleneck decision —
adopt mechanical hunk-header repair as a formal harness stage
or not — plus individual pricing of the prose-regime
components on code corpora (subset 2 only; subset 1 is the
earlier tuning set and was not re-priced), while the tiered
patch A/B accumulates. Strict repair is adopted; the anchor
weight is the regime component that carries code
localization, word and gamma price at ~0 there. Leakage
discipline unchanged: gold/test patches and FAIL_TO_PASS
lists were not ingested or shown to any condition;
`eval_resolved.py` remains their sole reader, after
generation. Bench: `bench/swe_bench/cycle28.py`,
`cycle28_repair.py`, `examples/cycle28_export.rs`.

**Harness defect found and fixed first.** Extract/temp dirs
live inside this repository, so `git apply` discovered the
enclosing repo, treated patch paths as outside the cwd
prefix, printed "Skipped patch" and exited 0 — a spurious
applies=True. This invalidated the cycle-26/27
repaired-applies *verification* (the loose repair only
produced a diff when its context matched exactly, so the
patches were rechecked here under a corrected check:
`GIT_CEILING_DIRECTORIES` at the extract parent, a skip
scored as harness error, never an apply; fixed in
`score_patches.py`, `eval_resolved.py`, and the audit). The
§12.26/§12.27 repaired numbers stand in value under the
corrected check (below); their verification did not.

**Strict repair, adopted** (`score_patches.strict_repair`,
identical for every condition, after generation, reader
never sees it; raw and repaired applies reported side by
side, rejection scored not-applies, never dropped). Only
`@@` header lines, trailing sentinels (`*** End of File ***`
/ `*** End of File` / `*** End Patch`, the reader's patch
dialect, 14/19 diffs at first audit, always final), and
exact copied context lines may change. A parsable header is
left untouched when counts match the body and the old-side
sequence matches the target at the claimed start; wrong
counts at a verified position are recomputed; a claimed
position that does not verify is rejected, not relocated. A
bare header is repaired only when the old-side sequence
occurs exactly once in the target file (zero = hallucinated
context, multiple = ambiguous location; both reject, where
the cycle-26 loose metric took the first match). A hunk edge
with no context line away from the file boundary gets up to
3 exact context lines copied from the target at the verified
location (git apply anchors a context-free edge to BOF/EOF);
pure-addition hunks with no anchor, malformed body prefixes,
and create/delete files reject. Semantic preservation is
verified per applying patch, not assumed: only
header/sentinel/added-context lines differ from the original
diff, the applied +/- multisets equal the reader's up to
delete/re-add cancellation, and reverse-apply restores the
originals byte-identically — 4/4 on real patches, plus 16
synthetic cases (`cycle28_repair.py test`: ambiguous context
rejects where loose applies at the first duplicate, wrong
position rejects where loose relocates, valid header
untouched, counts, multi-hunk delta, no-newline marker,
edge-context completion, sentinel, empty context).

**Repair measured** (frozen 13 + tiered-next 12 rows at cycle
close, gpt-oss-20b): diff present 22/25, applies raw 0/25,
loose-repaired 2/25, strict-repaired **4/25**,
strict+gold 3/25. Every diff whose target file exists and
whose context is exact now applies (4/4); the remaining
21 are content failures, not format: context not found
11/25 (hallucinated/drifted context), target file missing
7/25 (hallucinated path), no diff 3/25. Format repair's
ceiling on this population is therefore reached; the next
applies gains must come from exact-context generation
(source in pack), not more repair. Resolved, strict-repaired
(`REPAIR=strict`, FAIL_TO_PASS on the venv-feasible slice,
PASS_TO_PASS unchecked, §12.23 deviation): the one
strict-applied patch on a feasible environment
(django-13344/raw1000, wrong file) fails FAIL_TO_PASS, so
resolved strict 0/1 feasible-applied; the other three
strict-applied patches are on infeasible environments
(pytest, scikit-learn) and raw resolved remains unmeasurable
(no raw patch applies). No resolved claim beyond that.

**Regime components priced, subset 2** (n=40, adopted stack,
code config; leave-one-out from base and leave-one-in from
typed-all, via new `retrieve::RegimeParams` /
`candidates_for_query_params`, `candidates_for_query`
delegating with env params; replication pack-identical:
base/typedall/wordonly vs cycle-27 base/typed/word 80/80
rows each, pilot vs env-gated processes 16/16; pack-side
prose regime is inert under code config, saturation 1.0 /
floors 0; seed median length 28/42/90 min/med/max, gamma
ramp 1.00/1.57/1.89):

| condition | any @500 | any @1000 | all @1000 |
|---|---|---|---|
| base (adopted bundle) | 27/40 | 31/40 | 29/40 |
| noanchor (anchor 3.0) | 25/40 | 28/40 | 27/40 |
| noword (word 0) | 28/40 | 30/40 | 27/40 |
| nogamma (gamma 1) | 27/40 | 31/40 | 29/40 |
| typedall (regime off) | 25/40 | 28/40 | 26/40 |
| anchoronly | 28/40 | 30/40 | 27/40 |
| wordonly | 25/40 | 28/40 | 27/40 |
| gammaonly | 25/40 | 28/40 | 26/40 |

The anchor weight carries the bundle: removal −2 @500 /
−3 @1000 (paired win/loss vs base 1/3, 1/4), addition alone
+3/+2 vs typedall (3/0, 3/1) — anchoronly alone recovers
the bundle within noise (28/30 vs base 27/31). Word prices
at ~0 on code (addition 0/0 both budgets; removal +1 @500,
−1 @1000 — its only measured effect is one sphinx instance
@1000 in the full bundle), gamma at exactly 0 paired both
ways at both budgets (packs differ on 11/80 nogamma rows,
gold presence never moves). No component is dropped: word's
@1000 removal loss and the mixed budget signs make
anchor-only a subset-2-tuned change on n=40, and the bundle
is the prose-measured configuration; the pricing result is
that code localization's regime gain is an anchor-weight
effect, not word/gamma. Sphinx subset 2 stays 2/3 in base
(1/3 noword/anchoronly).

**Patch A/B progress.** Tiered successor at 12/160 rows, 6
paired-complete headline instances, still 429-paced by the
rolling TPD window (mean 2,853 tokens/row over the first 11;
headline pair completion projects to ~194k further reader
tokens, i.e. about one TPD window if uncontended, which it
is not). Headline pair, paired n=6: applies raw hybrid-pin
0/6 vs code-pin 0/6; strict-repaired **2/6 vs 0/6** (win 2,
loss 0); touches gold 3/6 both. The strict-applies gap at
equal gold-touch is the hybrid mechanism in miniature —
source in pack yields exact context lines, fact-only packs
yield gold-file patches whose context does not verify
(code-pin strict rejections: context-not-found / no-diff) —
but n=6 supports no ranking claim; it is the direction the
remaining 68 headline rows price. Runner remains live on
the Pi, resumable by (id, condition).

**Invariants.** Test suite 122/122 (110+6+6) plus 12
atomizer unit tests and 16 repair synthetic cases; probe
recall 1.000 direct/bridge, paraphrased 0.833/1.000/1.000 at
100/250/500; production gold 15/16, related precision 0.990,
avg pack 153 tok; Japanese relevant 30/30, predicate-less
22/22, leaks 0/24 and English 0/10, English predicate-less
6/6; two-hop reach 20/20, avg pack 108 tok; coding sweep
adopted row unchanged (gold 148/149, shape 75/98, pair
14/17, 545 facts / 12,670 tok); patch replacement
`patched_equals_fresh=true` (20,866 facts); emergence reach
90/96 (seed 18) and 88/96 (seed 19); small-corpus HotpotQA
packs identical to cycle 20 on all 800 common rows. Library
change is the `RegimeParams` parameterization only
(delegation verified by the pack replications above and
HotpotQA identity); harness changes are bench-side.

**Next candidates**: (1) Patch A/B headline completion
(68 rows) with strict-repair applies as a co-primary metric
beside raw, resolved raw/strict separately on the feasible
slice; the format question is closed, exact-context rate is
the measured separator so far. (2) Context-not-found is now
the largest patch failure (11/25): source-window completeness
in hybrid fill (complete gold unit 20/40, §12.24) is the
pack-side lever, priced pack-level before any prompt change.
(3) Anchor-weight value for code (1.25 is prose-calibrated;
a sweep would need a third subset to avoid tuning on
subset 2). (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.29 Cycle 29: hybrid fill priced on both subsets, complete-first with reserve adopted for next freeze; patch A/B 14/160 (2026-12-12)

Roadmap item 3, ninth stage: the §12.28 largest patch failure
(context_not_found, 11/25 then) attacked pack-side before any
prompt change — hybrid fill shape priced on hybrid-pin
construction (the headline condition) on subset 1 (tuning set)
and subset 2 (out-of-set), while the tiered patch A/B
accumulates. Library source unchanged; bench only
(`bench/swe_bench/cycle29.py`, subset-2 anchor-beam packs under
`cycle29/sub2/`). Leakage discipline unchanged: gold/test
patches and FAIL_TO_PASS lists were not ingested or shown to
any condition; gold file paths are scoring-side only.
Replication gate: parameterized base fill reproduces the frozen
hybrid-pin evidence byte-identically on 40/40 subset-1
instances (any/all 34/29, srcAny/srcAll 31/26, complete 20/40,
avg 996 tok, as §12.25).

**Diagnosis (subset 1 base).** Categories: complete gold unit
20/40, gold source present but every gold unit truncated
11/40, no gold source 9/40 (gold anchor absent from the beam
in 5, ranked 29–39 in 3). Stage token means: anchors 788 of
the ~798 source tokens, call neighbors 7, BM25 anchored-file
units 3 — the anchor stage alone exhausts the budget at cap
150 (~5–6 units), so post-anchor fill order is nearly inert:
dropping the BM25 stage changes no hit (avg 993 tok), BM25
over all units instead of anchored files changes nothing at
all, but neighbors before BM25 is worth +2 srcAny on subset 1
(order_ab 29 vs base 31; subset 2 equal). Contained-unit
duplication is 1 pack of 40 (78 contained pairs, all in
django-11292). Anchor ranking by mention count beats
first-appearance (srcAny paired 4/1 subset 1; subset 2
reverses, 0/2) and BM25 unit score (complete 14/40 subset 1).

**Fill variants priced** (any/all/srcAny/srcAll/complete,
combined n=80 unless noted; base 60/51/56/47/37). Cap is a
frontier, not a lever: cap100 59/52/55/48/27, cap250
59/50/52/44/45, cap300/nocap (subset 1) complete 23–24 with
srcAny 24–26 — smaller caps buy presence, larger caps buy
completeness, neither dominates. Anchor-count limits (top
3/5 then neighbors/BM25) lose srcAny on subset 1 (24–28 vs
31). Pin facts-part halved (pin500): complete +1 subset 1,
−1 subset 2, any −1/0 — not adopted. Beam 1000 instead of
2000: 62/53/58/49/38, paired srcAny 1/1 subset 1 and 2/0
subset 2 — positive aggregate, but its interaction with the
adopted fill below flips sign by subset (below), so it is
recorded, not adopted. Dedupe of contained units: +1 complete
on subset 1, identical subset 2 — principled, near-inert.
Complete-first two-pass fill (pass 1: only units that fit
whole under the cap, all stages; pass 2: normal fill) without
reserve buys completeness at presence cost: 60/49/50/39/50,
gold-source tokens roughly halved (mean 236→153 subset 1,
210→99 subset 2). With a reserve — pass 1 stops at
1000−450 tokens, guaranteeing 450 for the normal pass — the
tradeoff collapses: **cf_r450 62/55/57/50/43** (completeAll
33 vs base 30), paired vs base complete 6/0 (2/0 subset 1,
4/0 subset 2), srcAny 2/1, any 2/0; no combined cell worse
than base, gold-source mean 225/196 tok vs base 236/210.
Reserve 375 is the completeness extreme (63/53/57/47/46,
paired complete 9/0) and 525 decays toward base
(60/50/55/45/39); 450 is adopted over 375 because srcAll
(50 vs 47) and gold-source tokens hold up better, at a
complete cost of 3/80. The best combined row,
cf_r450+beam1000+dedupe (64/57/57/50/45), is not adopted:
it was selected among combos on both subsets, and the beam
term's srcAny sign flips between subsets (1/3 vs 3/0 paired
against cf_r450), so adopting it would be tuning on the
validation set; it stands as a measured candidate arm for a
future freeze. Subset-2 hybrid-pin base is itself a first
measurement (26/22/25/21/17): hybrid any trails the
mentions+pin fact pack there (31/40, §12.27) because the
facts part is pin-only — the hybrid's claim remains source
presence at near-fact-pack localization on subset 1, not
localization dominance everywhere.

**Adopted (fill)**: complete-first with reserve 450/1000 as
the hybrid source fill for the next prompt freeze, cap 150,
anchor beam 2000, neighbors before BM25 unchanged. The
running tiered freeze is not retrofitted; subset-1 evidence
packs are prepared (`hybrid_cf_packs.jsonl`, 40 packs, avg
997 tok, condition name hybrid-cf_r4501000) so the next
freeze can price cf fill against current hybrid-pin
head-to-head. Claim scope: pack-level presence/completeness
on 80 instances; whether complete-unit presence converts to
strict-applies is exactly what that freeze would measure —
the two strict-applied hybrid patches so far split on it
(pytest-7324 complete, scikit-learn-14710 truncated-only),
so completeness is a priced proxy, not a proven mechanism.

**Patch A/B progress.** Tiered successor at 14/160 rows, 7
paired-complete headline instances, runner live on the Pi
and 429-paced by the rolling TPD window (mean 2,733
tokens/row; headline completion projects to ~180k further
reader tokens). Headline pair, paired n=7: applies raw
hybrid-pin 0/7 vs code-pin 0/7; strict-repaired **2/7 vs
0/7**; touches gold 4/7 both; diff present 6/7 both. Across
both freezes (27 rows): strict applies 4/27, failures
context_not_found 13, target_file_missing 7, no_diff 3.
Resolved: strict-applied patches remain on infeasible
environments (pytest, scikit-learn import-fail) plus the one
feasible wrong-file patch of §12.28, so resolved strict
0/1 feasible-applied, raw resolved unmeasurable (no raw
patch applies), FAIL_TO_PASS only with PASS_TO_PASS
unchecked (§12.23 deviation, unchanged). n=7 supports no
ranking claim.

**Invariants.** Library source unchanged this cycle (bench
Python only); verified: test suite 122/122 (110+6+6) plus 12
atomizer unit tests; probe recall 1.000 direct/bridge,
paraphrased 0.833/1.000/1.000 at 100/250/500; production
(batch-3 store) gold 15/16, related precision 0.990;
Japanese gold 30/30, predicate-less 22/22, leaks 0/24 and
English 0/10, English predicate-less 6/6; two-hop reach
20/20, avg pack 108 tok; patch replacement
`patched_equals_fresh=true` (20,866 facts). Coding sweep,
emergence, and HotpotQA rows were not re-run this cycle; no
library path they exercise changed, but they are claimed
only as of §12.28.

**Next candidates**: (1) Patch A/B headline completion (66
rows) with strict-repair applies as co-primary beside raw,
resolved raw/strict separately on the feasible slice; the
next freeze then prices hybrid-cf_r450 (prepared) against
hybrid-pin, with cf_r450+beam1000+dedupe as an optional
third arm. (2) Context_not_found remains the largest
failure (13/27): if cf fill does not convert, the remaining
pack-side surface is truncation shape (query-window instead
of head), which pack-level presence metrics cannot price —
it needs the reader A/B or a context-line oracle metric
under the leakage discipline. (3) Coding corpus first wave
(HTML/CSS/JS/TS/Rust, official docs, signature/constraint/
error-cause atoms with pack precision measured jointly) or
mid-scale store ramp, whichever the quota stall makes
cheaper. (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.30 Cycle 30: coding corpus first wave — TypeScript lib patch; patch A/B still 14/160 (2026-12-12)

Roadmap item: coding corpus first wave (HTML/CSS/JS/TS/Rust),
first language landed, while the tiered patch A/B remains
quota-bound. Library source unchanged; bench only
(`bench/coding_corpus/`, `examples/coding_corpus_bench.rs`).

**Patch A/B progress.** No movement since §12.29: 14/160 rows,
7 paired-complete headline instances, runner live on the Pi
(not restarted). The Groq TPD window (200k tokens/day) stays
saturated — the current row (matplotlib-25122 hybrid-pin)
alternates 429 patient sleeps (~11 min) with a deterministic
400 `tool_use_failed` (temperature 0, the model emits a tool
call); the runner's non-429 error counter will record that row
EMPTY after the fourth such failure and move on, so it is
slow, not wedged, and the frozen reader config was not touched
mid-freeze. Headline numbers unchanged: paired n=7, applies
raw 0/7 vs 0/7, strict-repaired 2/7 vs 0/7, gold contact 4/7
both; resolved strict 0/1 feasible-applied, FAIL_TO_PASS only,
PASS_TO_PASS unchecked (§12.23 deviation). No ranking claim.

**Language and source choice.** TypeScript first, because one
structured source covers two first-wave languages (the
JavaScript runtime API and the TypeScript type surface) with
signatures and JSDoc in the same file. Source:
`microsoft/TypeScript` `src/lib/*.d.ts` at pinned tag v7.0.2,
ECMAScript core only — es5 + es2015..es2025 leaf files, 63
files, 507,859 bytes. License Apache-2.0 (repo `LICENSE.txt`
fetched alongside); no license-held material in this patch.
MDN prose (CC-BY-SA) was not used and remains a separate held
decision. Excluded, as separate future patches: DOM (2.3 MB
generated), WebWorker, scripthost, decorators; `esnext` is
excluded as unstable.

**Atomization** (`ts_atomize.py`, deterministic, same
facts.tsv schema as the Python atomizer §12.22): symbols named
`Promise::all` / `Array::map` / `Intl::NumberFormat::format`
so qualified-path entity typing applies unchanged; dotted JS
forms (`Promise.all`, `Array.prototype.map`) and spaced forms
are index-surface aliases. Static members file under the base
type (from the `XConstructor` interface), instance members
under the instance interface; the kind fact states which, plus
the ECMAScript version read off the lib file name — a
declaration-file approximation of introduction version, exact
for most members, off for some Intl options. Fact kinds:
kind 1,767, signature 1,937 (overloads separate), purpose
1,120 (first JSDoc sentence), parameter 1,132, returns 74,
deprecated 40, throws 7, extends 47, index-signature 21 —
**6,145 facts, 140,102 statement tokens** (o200k, titles
excluded), unparsed declarations 0, ingest 1.09 s, superseded
0. Interface-merging kind duplicates keep only the earliest
version (369 dropped); identical statements dedupe (421).

**Measurement** (24 authored gold queries — named 8, symptom
8, constraint/version/deprecated 8 — plus 4 unrelated;
default PackConfig, budget 500; gold = a packed fact about the
gold subject, precision = gold-subject facts / packed facts,
owner precision = same-owner facts / packed facts):

- TS-only store (6,145 facts): reach **22/24** (named 8/8,
  symptom 6/8, constraint 8/8), mean precision 0.578, owner
  precision 0.660, mean pack 348 tok, unrelated leaked 0/4.
  The two symptom misses are vocabulary gaps, not ranking
  failures: Promise::race ("first promise to settle") and
  Date::now ("current timestamp") share almost no content
  words with their purpose facts, and the full JSDoc does not
  add the missing words either.
- Mixed store (production 20,866 + coding 6,145 = 27,011
  facts): TS reach **21/24**, precision 0.525, owner 0.684,
  mean pack 375 tok, foreign (Wikidata) facts 45/321 packed.
  The one lost query ("Is the escape function deprecated in
  JavaScript?") is displaced by the Wikidata JavaScript entity
  band anchoring on the query word "JavaScript"; the
  "capital of France" unrelated query packs production facts,
  which is correct behaviour in the mixed store, not leakage.
- Production side in the mixed store is unchanged: gold
  15/16, precision 0.991, foreign (coding) facts 0/205, mean
  pack 151 vs 153 tok alone. The noise price of mixing is
  paid by the smaller, newer patch, not by production.
- Patch removal is exact: `remove_patch(coding-ts-es-v7.0.2)`
  on the mixed store returns counts identical to prod-only
  (20,866 facts, 20,701 active) and production gold 15/16
  with identical pack sizes.

**Variants priced, none adopted.** Budget 250: TS-only reach
20/24 (mixed 21/24, precision 0.576) — reach loss alone
outweighs the precision gain. Dropping parameter facts
(5,013 facts): reach 22/24 alone but 20/24 mixed, precision
down both ways — parameter text carries query vocabulary.
Dropping kind facts (4,378 facts): mixed reach 22/24 (the
escape query returns) but precision collapses to 0.457/0.412
and packs grow to 386/414 tok — kind facts are cheap anchors.
The full fact set at budget 500 stands.

**Adopted (corpus design).** Patch unit = language × surface
× source version (`coding-ts-es-v7.0.2`); a version bump
replaces the patch, deprecated APIs remain in-patch as
deprecated facts. The language-independent common core
(algorithms, patterns, generic error causes) will be a
separate `coding-core-*` patch, never mixed into a language
patch. Every future patch ships with a gold query set and is
measured alone and mixed before adoption. Claim scope: pack
gold reach/precision on 24 self-authored queries; no reader
answer-quality claim, and symptom reach (6/8) is the weak
surface — synonym/alias surface for symptom vocabulary is
the priced-next lever, not more facts of the same kind.

**Invariants.** Library source unchanged this cycle (bench
Python + one example); verified: test suite 122/122
(110+6+6) plus 12 atomizer unit tests; probe recall 1.000
direct/bridge, paraphrased 0.833/1.000/1.000 at 100/250/500;
production gold 15/16, precision 0.991 (prod-only, mixed, and
after coding-patch removal); Japanese relevant 30/30, leaks
0/24, English leaks 0/10. Coding sweep, emergence, two-hop,
and HotpotQA rows were not re-run; no library path they
exercise changed, claimed only as of §12.29.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (66 rows); if the tool-call 400 row records
EMPTY, it stays a recorded failure, not a dropped row.
(2) Coding corpus: DOM patch (`coding-ts-dom-v7.0.2`, same
atomizer, generated file — measure alone/mixed), then Rust
std (source tarball through the existing Rust scanner, or
rustdoc JSON if a nightly is acceptable), then symptom
vocabulary aliases priced on the 24-query set. (3) Mid-scale
store ramp interpolation (30–60k facts; the mixed store at
27,011 facts is now a natural substrate). (4) Reader A/B at
large on HotpotQA after quota reset (§12.20).
(5) LongMemEval for supersession.

### 12.31 Cycle 31: DOM patch and symptom-vocabulary aliases adopted; ramp interpolation priced at 36–57k; patch A/B 16/160 (2026-12-12)

Roadmap: coding corpus second surface plus the §12.30
priced-next lever (symptom vocabulary), while the tiered patch
A/B remains quota-bound. Library source unchanged; bench only
(`bench/coding_corpus/`, multi-patch
`examples/coding_corpus_bench.rs`, regression-verified against
the §12.30 numbers byte-for-byte in counts before use).

**Patch A/B progress.** 16/160 rows, runner live on the Pi
(not restarted), TPD window still saturated (429 patient
sleeps). The matplotlib-25122 hybrid-pin row recorded EMPTY
after the fourth deterministic 400 `tool_use_failed`, as
predicted in §12.30; it is kept as a recorded failure, and
the code-pin row for the same instance completed (diff
present, touches gold, strict context_not_found). Headline
paired n=8 with the EMPTY row counted as a failure (the
scorer's paired-complete n=7 excludes it): applies raw
hybrid-pin 0/8 vs code-pin 0/8, strict-repaired 2/8 vs 0/8,
gold contact 4/8 vs 5/8, diff present 6/8 vs 7/8. Resolved
unchanged (no new strict applies; FAIL_TO_PASS only,
PASS_TO_PASS unchecked, §12.23 deviation). No ranking claim
at n=8.

**DOM patch** (`coding-ts-dom-v7.0.2`): `dom.generated.d.ts`
at the same pinned tag (2,348,669 bytes, Apache-2.0; the
iterable/asynciterable files are comment-only stubs).
Atomizer extensions, ES output verified byte-identical after
each: constructor-object vars (`declare var X: { prototype:
X; new(): X; readonly CONST: 1; ... }`, 696 of them) file as
statics of X via the same split-owner rule (member JSDoc
inside the object type is stripped with the header comments,
so those facts are kind/signature only); kind facts state
"in the DOM API" instead of an invented version; a `new()`
construct signature is no longer misfiled as a `::new` method
(689 facts). Result: **30,229 facts, 633,501 statement
tokens** (kind 12,657, signature 11,643, purpose 4,654,
extends 832, deprecated 400, index-signature 43; no
parameter/returns facts — DOM JSDoc carries almost no
@param), unparsed 0, ingest ~5.1 s, superseded 0. Members
file under the defining interface (querySelector under
ParentNode, addEventListener under EventTarget); inheritance
is extends facts, not refiling, and gold subjects follow the
defining owner.

**DOM measurement** (24 authored gold queries, same
named/symptom/constraint split + 4 unrelated, budget 500;
then 8 fresh symptom queries sealed before the alias table
below was written). Raw atomizer output, DOM-only store:
reach 17/24 (named 7/8, symptom 3/8, constraint 7/8),
precision 0.198, unrelated leaked 1/4 ("capital of France"
packs DOM facts on an incidental "used in France" purpose
mention — a gate cost of this patch, recorded, not fixed
here). Variants priced: stripping MDN `**` bold (v1) 18/24,
precision 0.203; plus stripping MDN purpose boilerplate
("The x() method of the Y interface ...", 2,235 purpose
facts, only when the named token is the fact's own member)
(v2) 18/24 with symptom 4/8 alone and 19/24, symptom 5/8,
in prod+DOM, and it also removes the production tax the raw
patch imposed in the full mix (prod precision 0.938 with
13/216 foreign facts raw, 0.985 with 0/200 at v2). Dropping
extends facts is near-inert (precision +0.002, information
loss — rejected); dropping kind facts collapses precision
to 0.102 (rejected, as in §12.30). **v2 adopted** into the
atomizer; regenerated DOM facts equal the priced variant
exactly and ES facts are unchanged.

**Symptom-vocabulary aliases** (`alias_expand.py`, applied to
both coding patches; statements and pack text unchanged,
index surface only). Deterministic rule: trigger words are
the spaced words of the subject's last `::` part plus owner
words whose fact-frequency is at most max(30, 0.5% of patch
facts) — frequent owners (Array, Element) would flood the
surface, rare owners (Storage, Geolocation) are themselves
symptom vocabulary. Each trigger word in a curated general
API-English gloss table (~120 entries: race→first/settle,
now→current/timestamp, abort→cancel, storage→save/persist/
survives, intersection→visible/viewport, ...) adds one alias
registration per gloss word. Surface added: ES 7,375
registrations on 2,214/6,145 facts; DOM 40,420 on
11,327/30,229. The table was written with knowledge of the
§12.30/31 symptom misses, so the two 24-query sets are
in-set for this variant; the fresh 8+8 symptom sets were
authored and sealed before the table and are the held-out
read. Before/after (v2 base → alias):

- ES-only: TS 24 reach 22→**24/24**, precision
  0.578→0.570, owner 0.660→0.686, unrelated 0/4 both.
  Held-out fresh symptom 7→**8/8**, precision
  0.153→0.360 (prod+ES mix 7→8/8, 0.121→0.282).
- DOM-only: DOM 24 reach 18→**21/24** (named 7/8, symptom
  7/8, constraint 7/8), precision 0.202→0.248, unrelated
  leak still 1/4. Held-out fresh symptom 2→**4/8**,
  precision 0.020→0.083 (prod+DOM mix 3→4/8).
- Full mix (prod 20,866 + ES + DOM = 57,240 facts): TS
  22→23/24, precision 0.415→0.427; DOM 19→21/24,
  0.199→0.230; production unchanged (gold 15/16, precision
  0.985, foreign 0/200). Coding-mix (36,374 facts): TS
  22→23/24, DOM 17→21/24. Patch removal exact in both
  orders (counts and production gold return to prod-only
  values; final counts_equal_prod_only=true).

**Adopted**: DOM patch at v2+alias as the second coding
patch, and alias expansion as a standing step of the coding
patch pipeline (fetch → atomize → alias_expand; the
`out-ts-*-alias/facts.tsv` are the patch facts as adopted).
Claim scope: pack gold reach/precision on self-authored
queries; no reader answer-quality claim. The weak surface
is now fresh symptom queries at DOM scale (4/8 held-out,
precision 0.083): alias vocabulary fixes named-concept gaps
but not candidate flood among near-duplicate interface
families, and three in-set misses remain instructive —
addEventListener "once option" packs 3 facts/69 tok (bare
camelCase name, gate near-empty), setTimeout symptom (the
global has kind+signature only, no purpose fact to anchor),
textContent read-only constraint.

**Mid-scale ramp interpolation** (§12.20 endpoints measured
at 4,812 and 291,731 facts; middle unmeasured until now).
Ramp values here: coding-mix 36,374 facts → 0.43, full mix
57,240 → 0.56 (title dedupe, threshold ramp ≥ 0.5, active
only in the full mix). Env ablations on the alias config:
title dedupe off costs TS full-mix reach 23→22/24 (DOM
21/24 both, precision +0.005/+0.027 without) — dedupe is
not harmful at mid-scale. Bridge-gamma/saturation rules
forced off (gamma 1, saturation 0.7) vs shipped ramp vs
forced full (gamma 2, saturation 0.85): reach identical
everywhere (TS 23/24, DOM 21/24, prod 15/16); precision is
monotone in ramp strength on these stores (full-mix TS
0.420/0.427/0.440, DOM 0.229/0.230/0.231; coding-mix TS
0.455/0.450/0.465, DOM 0.243/0.246/0.247). The interpolation
does not hurt at 36–57k and full-strength rules would be
marginally better here, but n=48 self-authored queries on
coding stores is not evidence to move endpoints measured on
HotpotQA prose; endpoints unchanged.

**Invariants.** Library source unchanged this cycle (bench
Python + one example); verified: test suite 122/122
(110+6+6) plus 12 atomizer unit tests; probe recall 1.000
direct/bridge, paraphrased 0.833/1.000/1.000 at 100/250/500;
production gold 15/16 (prod-only precision 0.991, full-mix
0.985, after each patch removal 0.991); Japanese relevant
30/30, predicate-less 22/22, leaks 0/24; English leaks
0/10, predicate-less 6/6; ES patch regeneration
byte-identical; DOM/ES patch removal exact. Coding sweep,
emergence, two-hop, and HotpotQA rows were not re-run; no
library path they exercise changed, claimed only as of
§12.29.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (64 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) Coding corpus: Rust std patch (source tarball through
the existing Rust scanner, or rustdoc JSON), then HTML/CSS
surface decision (no structured official source of lib.d.ts
quality — MDN CC-BY-SA remains the held license decision);
WebWorker patch is a same-atomizer rerun when wanted.
(3) Symptom flood at DOM scale: per-owner/per-interface
candidate caps or owner-band anchoring priced on the fresh
held-out sets (now the discriminating surface), not on the
in-set 24s. (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.32 Cycle 32: Rust std patch and WebWorker patch adopted; alias/gloss/cap variants rejected on held-out reads; patch A/B still 16/160 (2026-12-12)

Roadmap: coding corpus third language (Rust, the last of the
first-wave HTML/CSS/JS/TS/Rust set with a structured official
source) plus the §12.31 priced-next symptom-flood lever, while
the tiered patch A/B remains quota-bound. Library source
unchanged; bench only (`bench/coding_corpus/`, OWNER_CAP/CAND_K
pricing knobs in `examples/coding_corpus_bench.rs`, defaults
off/64 so prior numbers reproduce).

**Patch A/B progress.** Still 16/160 rows. The Pi runner is
alive (not restarted) and patient-sleeping on Groq TPD 429s
(limit 200,000 tokens/day, saturated; last log line a 1,727 s
sleep on the next headline row). Paired n=8 unchanged from
§12.31 (EMPTY matplotlib-25122 hybrid-pin row kept as a
recorded failure; applies raw 0/8 vs 0/8, strict 2/8 vs 0/8,
gold contact 4/8 vs 5/8). No ranking claim.

**Rust std patch** (`coding-rust-std-v1.100.1`): rustup
`rust-src` component for the pinned toolchain 1.100.1,
library/{core,alloc,std}/src (1,027 files, 14,074,565 bytes,
MIT OR Apache-2.0; per-file sha256 manifest recorded, source
not copied into the bench). Neither suggested route fit: the
existing Rust scanner (`src/code.rs`) mints repo-localization
facts (defined-in with line numbers, calls, mentions, private
items), the wrong families for an API patch, and rustdoc JSON
needs a nightly toolchain that is not installed. Instead a
bench atomizer (`rust_atomize.py`, ts_atomize schema:
kind/signature/purpose/panics/safety/deprecated/extends/
implements) mints only #[stable] or #[deprecated] items (or
items inheriting stability from their impl/trait/struct/enum
frame); #[unstable] always excludes; negative impls mint
does-not-implement facts. Subjects are Owner::method ([T]
files as slice::method), bare type names, and
<file-module>::name for free items; re-export paths are not
chased, so same-named types share a subject (recorded limit),
and macro-generated items (most primitive methods) are not
expanded (1,425 macro invocations counted, not minted).
Result: **17,585 facts, 338,663 statement tokens**, 5,593
subjects (kind 5,667, signature 6,256, purpose 3,482,
implements 1,726, panics 220, safety 139, deprecated 68,
extends 27), ingest ~2.8 s, superseded 0.

Gold queries (24 named/symptom/constraint + 4 unrelated, plus
8 fresh symptom) were sealed before atomizer/alias work; one
pre-measurement correction: mem::uninitialized is removed
from current source, replaced by the once::ONCE_INIT
deprecated query. Note the Rust symptom set names no type
("sort a list of numbers in Rust"), unlike the TS/DOM sets
whose symptom queries mostly name the type or surface, so
cross-patch symptom numbers are not like-for-like. Base
measurement (budget 500): alone reach **17/24** (named 8/8,
symptom 2/8, constraint 7/8), precision 0.313, owner 0.502,
unrelated leaked 0/4; fresh symptom 6/8, precision 0.104.
Variants priced, all rejected on the held-out read: the
cycle-31 alias table (17/24, precision 0.313, fresh 6/8 at
0.097 — neutral reach, precision down; alias expansion is
therefore not applied to this patch, a measured exception to
the standing pipeline step); an extended gloss table (+32
systems-API entries written knowing the 24 misses: in-set
19/24 but fresh 6/8 at precision 0.075 — in-set gain only,
table reverted); bare-member alias registrations (17/24 at
0.304); purpose from the first two doc paragraphs (18/24 but
+29% statement tokens, precision 0.250, production tax in
prod+rust 0.988→0.971 — rejected). Three atomizer correctness
fixes landed during pricing and are part of the patch: kind
facts say "since version X", not "since Rust X" (the language
token in every kind fact is a candidate flood for symptom
queries naming the language); `pub const unsafe fn` parsing
(561 facts previously had ::unsafe subjects); blanket-impl
generic owners (I::fold) excluded.

**Full mix with Rust** (prod 20,866 + ES + DOM + Rust =
74,825 facts): TS 24/24 precision 0.462, DOM 21/24 0.225,
Rust 17/24 0.291, coding-mix Rust 17/24 0.332; production
gold unchanged 15/16 but precision 0.985→**0.938** with
13/217 foreign facts (prod+rust alone is 0.988 with 0/205,
so the tax is a three-patch/scale interaction at ramp ~0.65,
recorded, not chased this cycle). Patch removal exact in
reverse order, final counts equal prod-only. **Adopted**:
Rust std patch at base (no alias), with the production
precision tax and the weak pure-symptom surface (2/8 in-set,
6/8 fresh) as recorded costs. Claim scope: pack gold
reach/precision on self-authored queries; no reader claim.

**DOM symptom flood: owner cap priced and rejected.** A
second fresh symptom set (8 queries) was sealed before cap
design; pricing surface is fresh+fresh2 = 16 held-out symptom
queries, DOM alias facts. Base: DOM-only reach 6/16,
precision 0.051; full-mix 6/16, 0.042. Per-owner candidate
caps 2/3/4 (bench-side filter on the scored list before
packing): DOM-only 5/16, 6/16, 6/16 — no gain at any cap —
and production gold in the same runs drops to 11/16, 13/16,
14/16, since the cap also binds entity owners (Einstein).
Candidate list 64→256: DOM-only unchanged 6/16, full-mix
7/16 with foreign facts up (73→94/340); not adopted (library
default unpriced on other corpora). The flood is not an
owner-concentration problem at candidate stage; the next
lever is elsewhere (purpose-surface quality or owner-band
anchoring), not caps.

**WebWorker patch** (`coding-ts-webworker-v7.0.2`, same
atomizer, `webworker.generated.d.ts` 786,262 bytes):
**11,890 facts, 262,912 statement tokens**. Twelve authored
gold queries (4/4/4 + 2 unrelated; authored after the alias
table existed, so not a held-out read for alias): alone
10/12, precision 0.247, unrelated 0/2; with DOM co-ingested
8/12 (the surfaces duplicate many APIs) while DOM stays
21/24 and production stays 15/16 at 0.985 with 0/200
foreign; full-mix (prod+DOM+WebWorker) 9/12. **Adopted** as
an available patch; co-ingesting it with DOM is a measured
tax, not a default.

**Invariants.** Library source unchanged this cycle;
verified: test suite 122/122 (110+6+6) plus 12 atomizer unit
tests; probe recall 1.000 direct/bridge, paraphrased
0.833/1.000/1.000 at 100/250/500; production gold 15/16
(prod-only precision 0.991, after each patch removal 0.991);
Japanese relevant 30/30, predicate-less 22/22, leaks 0/24;
English leaks 0/10, predicate-less 6/6; ES/DOM alone numbers
reproduce §12.31 exactly; Rust/WebWorker patch removal exact.
Coding sweep, emergence, two-hop, and HotpotQA rows were not
re-run; no library path they exercise changed, claimed only
as of §12.29.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (64 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) Coding corpus: HTML/CSS surface decision (MDN CC-BY-SA
remains the held license decision, not taken here);
common-core patch (`coding-core-*`) design; Rust symptom
surface via purpose-quality or doc-alias mining rather than
gloss growth. (3) Production precision tax at 74,825 facts
(ramp interaction) priced before any further patch co-ingest
by default. (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.33 Cycle 33: production precision tax priced to bridge gamma and fixed by decoupling its ramp; common-core patch adopted; patch A/B 17/160 (2026-12-12)

Roadmap: §12.32 next candidates (3) production precision tax
at 74,825 facts, then (2) common-core patch, while the tiered
patch A/B remains quota-bound. One library change
(`retrieve::prose_bridge_gamma_ramp` endpoints + unit test);
bench additions in `bench/coding_corpus/` (cycle33 logs,
`core_atomize.py`, core query sets) and
`examples/cycle33_diag.rs`.

**Patch A/B progress.** 17/160 rows (was 16/160): the Pi
runner (alive, not restarted) completed the
scikit-learn-13124 hybrid-pin row after the recorded
`tool_use_failed` 400s; its code-pin row is now
patient-sleeping on Groq TPD 429s (200,000 tokens/day,
saturated). New row scored: diff present, touches only the
gold file, raw applies false, strict repair rejected
`context_ambiguous`. Headline paired n=8 unchanged (EMPTY
matplotlib-25122 hybrid-pin row kept as a recorded failure;
applies raw 0/8 vs 0/8, strict 2/8 vs 0/8 hybrid-pin vs
code-pin, gold contact 4/8 vs 5/8). No ranking claim.
Resolved unchanged (FAIL_TO_PASS only, PASS_TO_PASS
unchecked, §12.23 deviation).

**Production precision tax: source is bridge gamma alone.**
Full-mix base reproduced §12.32 exactly (74,825 facts; TS
24/24, DOM 21/24, Rust 17/24; production gold 15/16 at
precision 0.938, 13/217 foreign). Env ablation of the ramp
components, one at a time: gamma fixed 1.0 removes the tax
entirely (production 0.985, 0/202 foreign; coding reach
unchanged 24/21/17, precision ES 0.462→0.454, DOM
0.225→0.227, Rust 0.291→0.294); saturation floor fixed 0.7
leaves it (0.938, 14/217); title dedupe off leaves it
(0.939, 12/216) and costs TS reach 24→22/24, as in §12.31;
all three off equals gamma-only on production (0.985) with
the dedupe reach cost. Gamma 1.15 already reproduces the
full tax (0.937, 13/218), so the harm is not proportional
to the ramp value ~1.64 at this scale. Diagnosis
(`cycle33_diag`): the entire tax is one query, "What is
the capital of Odisha?" — the only production query whose
seeds cross the prose-regime trigger in the full mix (the
other 15 have median seed length 10–17, zero foreign
facts); its pack carries 13 DOM purpose facts bridged
through "what"-mentioning seeds. Raising the prose trigger
instead was priced and rejected: anchor-length 24/26 leaves
the tax (13 foreign both) and costs TS reach 24→22/21;
prose regime fully off also removes the tax and lifts Rust
precision (0.291→0.388) but costs TS 24→21. The regime
earns its keep on coding surfaces; gamma does not at this
scale — its benefit is measured only at the 291,731-fact
HotpotQA large corpus (§12.20), and at 74,825 facts on a
mixed typed/prose store it transfers pack slots from
hub-bridged typed facts to specific-bridged foreign facts.

**Adopted fix: decouple the gamma ramp from
`store_scale_ramp`.** Saturation floor and title dedupe
keep the shared ramp; gamma now ramps 1→2 over the last
doubling below the measured-benefit scale (gamma 1 at
≤131,072 stored facts, 2 at ≥262,144; interpolation
between remains unmeasured, recorded). Both HotpotQA
endpoints keep their measured gamma exactly (small 4,812
facts gamma 1, large 291,731 gamma 2), so large-corpus
packs are unchanged by construction (not re-run; endpoint
values unit-tested) and the small-corpus export is
byte-identical to cycle 20 (both-covered 20/46/64 at
100/250/500). Adopted full-mix numbers equal the gamma=1
ablation exactly: production 15/16 at 0.985 with 0/202
foreign (prod-only 0.991; after Rust removal 0.985, after
DOM/ES removal 0.991 — the residual 0.985 is the §12.31
three-patch level, not gamma), TS 24/24, DOM 21/24, Rust
17/24, patch removal exact. Claim scope: pack-level
reach/precision on self-authored queries plus HotpotQA
small byte-identity; no reader claim, no large-corpus
re-measurement this cycle.

**Common-core patch** (`coding-core-v1`): the
language-independent core (algorithms, data structures,
design patterns, generic error causes, systems concepts)
as a separate patch, never mixed into a language patch.
No license-safe structured source of lib.d.ts quality was
available, so it is a self-authored deterministic fact set
with explicit scope: 68 topics × ~4 aspects (kind /
purpose / complexity / constraint / pitfall / cause / fix
families), **272 facts / 4,559 statement tokens**, generated
by `core_atomize.py` with a sha256 manifest; no external
text, no third-party license surface. Gold queries (24
named/symptom/constraint + 4 unrelated, plus 8 fresh
symptom) were sealed before the facts were written. Base:
alone reach 20/24 (named 5/8, symptom 7/8, constraint 8/8),
precision 0.644, unrelated leaked 0/4; fresh symptom 8/8
at 0.546. A deterministic alias rule (spaced form of every
hyphenated subject, plus canonical acronym/capitalized
names; no symptom phrases) was then priced: alone 21/24,
prod+core 22/24 (precision 0.628), fresh unchanged 8/8 at
identical precision — adopted as part of the patch. In the
full mix with all coding patches (75,097 facts) core reach
is 22/24 but precision falls to 0.298 (254/391 foreign;
the 272-fact patch is drowned by the language patches at
budget 500), while TS/DOM/Rust reach and production
(15/16, 0.985, 0 foreign) are unchanged and patch removal
is exact. **Adopted** as an available patch; co-ingesting
it with the full language set is a measured precision tax
on core queries, not a default. Recorded design flaw: the
4 unrelated queries are production-answerable, so they
"leak" 3/4 in any mix containing production — that is the
production store answering, not core contamination; the
core-only leak read is 0/4. Claim scope: self-authored
facts and self-authored queries (sealed in that order);
reach numbers are an upper bound on usefulness, not
evidence about reader answers.

**Invariants.** Test suite 123/123 (111+6+6; +1 gamma-ramp
endpoint test) plus 12 atomizer unit tests; probe recall
1.000 direct/bridge, paraphrased 0.833/1.000/1.000 at
100/250/500; production gold 15/16 (prod-only 0.991,
full-mix 0.985, after each patch removal exact); Japanese
relevant 30/30, predicate-less 22/22, leaks 0/24; English
leaks 0/10, predicate-less 6/6; HotpotQA small export
byte-identical to cycle 20. Coding sweep, emergence,
two-hop, and HotpotQA large were not re-run; the gamma
change is inert below 131,072 facts except where the old
ramp exceeded 1 (8,192–131,072), which is exactly the
full-mix surface re-measured above, and inert at the
large-corpus endpoint by construction.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (63 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) Coding corpus: HTML/CSS surface decision (MDN CC-BY-SA
remains the held license decision, not taken here); Rust
symptom surface via purpose-quality or doc-alias mining
rather than gloss growth; core patch growth only with
fresh-query pricing per topic batch, and a small-patch
pack-precision lever if core co-ingest is ever wanted by
default. (3) Reader A/B at large on HotpotQA after quota
reset (§12.20). (4) LongMemEval for supersession.

### 12.34 Cycle 34: Python stdlib patch adopted as available (not default co-ingest); Rust purpose-verb mining rejected; patch A/B 19/160 (2026-12-12)

Roadmap: coding-corpus next language (Python) after the
HTML/CSS license decision stayed held; Rust symptom surface
carry-over; tiered patch A/B quota-bound. No library source
edited this cycle; bench additions in `bench/coding_corpus/`
(`python_atomize.py`, `fetch_python_typeshed.py`, Python query
sets sealed before atomizer work, `cycle34_*` logs/variants)
and two scored patch A/B rows.

**Patch A/B progress.** 19/160 rows (was 17/160): the Pi
runner (alive, not restarted) completed
scikit-learn-13124 code-pin and django-14493 hybrid-pin
between TPD patient sleeps (200,000 tokens/day saturated;
django code-pin sleeping at cycle end). Both new rows: diff
present, touches only the gold file, raw applies false,
strict repair rejected (`context_ambiguous` /
`context_not_found`). Headline paired n=9 (EMPTY
matplotlib-25122 hybrid-pin row kept as a recorded failure):
applies raw 0/9 vs 0/9, strict 2/9 vs 0/9, gold contact
5/9 vs 6/9 (hybrid-pin vs code-pin). No ranking claim.
Resolved unchanged (FAIL_TO_PASS only, PASS_TO_PASS
unchecked, §12.23 deviation).

**Python patch** (`coding-python-stdlib-v3.12`): structure,
signatures, kinds, and deprecations from typeshed stdlib
stubs (Apache-2.0, pinned commit `6bdc5e9f`); typeshed
carries no docstrings, so purpose facts come from CPython
3.12.3 docstrings (PSF) via runtime introspection of the
pinned interpreter, first paragraph capped at 400 chars.
Version/platform guards and typeshed VERSIONS ranges are
evaluated for CPython 3.12/linux (distutils, asynchat,
asyncore, and post-3.12 modules such as `compression.*`
excluded); private modules are not their own surface but
public re-exports are followed (`os.path::*` from posixpath,
`hashlib::sha256` from `_hashlib`; 2,760 re-exports, 60
unresolved). Subject convention fixed before the gold sets
were sealed (sha256 in `cycle34_python_seal.log`):
`module::name` for top-level names, `module.Class::method`
for members, builtins bare. **49,156 facts / 1,041,415
statement tokens**, 22,811 subjects, purpose coverage
12,082/22,811 subjects (53%), 160 deprecated facts. The
VERSIONS prune itself was worth +1 reach: pre-prune
52,348 facts measured alone 15/24 at precision 0.091.
Base (budget 500): alone **16/24** (named 7/8, symptom
2/8, constraint 7/8), precision 0.108, owner 0.233,
unrelated leaked 0/4; fresh symptom 4/8 at 0.050;
coding-mix (ES+DOM+Rust+Python, 103,115 facts) 15/24 at
0.090; full mix (prod + all four, 123,981 facts) 15/24 at
0.088 with 171/435 foreign, TS reach 24→23/24, and
production gold 15/16 but precision 0.985→**0.932** with
12/225 foreign — a co-ingest tax at this scale (gamma is
1 here by the §12.33 ramp, so this is not the gamma tax;
source not isolated this cycle). Patch removal exact in
reverse order; production precision returns to 0.985
after Python removal, final counts equal prod-only.
Variants priced, all rejected: symptom gloss alias
expansion (alone 16/24 at 0.105, fresh 4/8 at 0.047 —
neutral, not applied, same measured exception as Rust);
purpose first-sentence only (16/24 at 0.112 but fresh
3/8); signature type-annotation stripping (16/24 at
precision 0.143, fresh 4/8 — pack precision up, reach
unchanged, but it deletes return/parameter type knowledge
the patch exists to carry; rejected as patch design);
candidate list 64→256 (alone 16/24 at 0.110, no gain).
**Adopted** as an available patch; co-ingesting it with
the full language set by default is a measured tax, not a
default. Recorded costs: symptom surface weak (2/8
in-set, 4/8 fresh — the 49k-fact flood profile, worse
precision than DOM at 30k), purpose coverage 53% of
subjects, docstring source pinned to CPython 3.12.3 (a
version bump is a patch replacement). Claim scope: pack
gold reach/precision on self-authored queries sealed
before atomizer work; no reader claim.

**Rust symptom surface: purpose-verb mining rejected.**
Doc-alias mining turned out to already be in the adopted
patch (`rust_atomize.py` captures `#[doc(alias=...)]`; 275
facts carry doc aliases). The priced lever was
purpose-verb lemmatization (purpose "Sorts the slice…"
→ alias `sort` on every fact of the subject; 2,257
subjects, 239 verbs): variant A all verbs, variant B
verbs with subject frequency ≤87. A new held-out symptom
set (`queries_rust_fresh2.tsv`, sealed before pricing;
one query replaced pre-pricing because its gold subject
does not exist in the patch) reads base 4/8 at precision
0.053. Reach is unchanged under both variants on every
set (in-set 17/24, fresh 6/8, fresh2 4/8); A lifts
in-set precision 0.317→0.352 but drops fresh2 to 0.044,
B is in-set identical and also drops fresh2 to 0.044.
Rejected; the symptom misses are not a verb-form problem.
The Rust patch is unchanged.

**Small-patch lever priced: candidate list size for core
co-ingest.** With core added to the 124k full mix, core
reach is 22/24 at precision 0.256 (candidate list 64;
0.298 in the 75k mix of §12.33). Candidate list 256:
22/24 at 0.252, production unchanged 0.932. Rejected;
core co-ingest remains not a default.

**Invariants.** Library source unchanged this cycle;
verified: test suite 123/123 (111+6+6) plus 12 atomizer
unit tests; probe recall 1.000 direct/bridge, paraphrased
0.833/1.000/1.000 at 100/250/500; production gold 15/16
(prod-only precision 0.991; full-mix-with-Python 0.932 as
recorded above; after each patch removal exact, final
counts equal prod-only); Japanese relevant 30/30,
predicate-less 22/22, leaks 0/24; English leaks 0/10,
predicate-less 6/6; ES/DOM/Rust alone numbers reproduce
§12.33 exactly. Coding sweep, emergence, two-hop, and
HotpotQA rows were not re-run; no library path they
exercise changed, claimed only as of §12.29/§12.33.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (61 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) Coding corpus: HTML/CSS surface decision (MDN CC-BY-SA
remains the held license decision, not taken here); Go as
next language; Python surface split or purpose-coverage
growth priced with fresh sets; production precision tax
at 124k facts source isolation before any default
co-ingest change. (3) Reader A/B at large on HotpotQA
after quota reset (§12.20). (4) LongMemEval for
supersession.

### 12.35 Cycle 35: 124k production tax source-isolated (prose-regime trigger on one query; all fixes priced and rejected); Go stdlib patch adopted as available after dotted-surface alias fix; patch A/B 22/160 (2026-12-12)

Roadmap: production precision tax source isolation (§12.34
next-candidate 2); Go as next coding-corpus language;
tiered patch A/B quota-bound. No library source edited this
cycle; bench additions in `bench/coding_corpus/`
(`fetch_go_std.py`, `go_atomize.py`, `cycle35_go_variants.py`,
Go query sets sealed before atomizer work, `cycle35_*` logs),
`examples/cycle35_diag.rs`, and three scored patch A/B rows.
The cycle was resumed after the first assignee terminated
mid-run; its completed measurements (tax diag + four variant
logs, Go seal/fetch/atomize) were reused after verification
(the anchor3 log reproduced byte-identically under
`BABELEA_PROSE_ANCHOR_WEIGHT=3`; the flooroff log was
incomplete and was re-run to completion).

**Patch A/B progress.** 22/160 rows (was 19/160): the Pi
runner (alive, not restarted) completed django-14493
code-pin and both sympy-13877 rows between TPD patient
sleeps (200,000 tokens/day still saturated; runner sleeping
at cycle end). All three new rows: diff present, raw applies
false, strict repair rejected (`context_not_found` ×3);
django code-pin and sympy code-pin touch only the gold
file, sympy hybrid-pin does not touch gold. Headline paired
n=11 (EMPTY matplotlib-25122 hybrid-pin row kept as a
recorded failure): applies raw 0/11 vs 0/11, strict 2/11
vs 0/11, gold contact 6/11 vs 8/11 (hybrid-pin vs
code-pin). No ranking claim. Resolved unchanged
(FAIL_TO_PASS only, PASS_TO_PASS unchecked, §12.23
deviation).

**Production precision tax at 124k: source isolated.**
The 12 foreign facts (precision 0.985→0.932, §12.34) are
all in one production query, "What is the capital of
Odisha?" (pack 25 facts: 13 wikidata + 7 DOM + 5 Python;
`cycle35_diag_fullmix.log`). It is the only production
query whose top-64 seed-length median (28) crosses the
prose-regime trigger (22) in the full mix — long coding
purpose facts matching "capital" pollute the seed set, so
the typed production query is re-retrieved at the prose
anchor weight (1.25 vs 3) with the word-channel hybrid and
lowered pack floors. Component ablation on the 124k full
mix (production precision / foreign; coding full-mix reach
ES/DOM/Rust/Python, base 23/21/17/15): prose anchor weight
3 (`BABELEA_PROSE_ANCHOR_WEIGHT=3`) → 0.982, foreign 0/204,
coding reach unchanged 23/21/17/15 — the anchor weight is
the main mechanism; word hybrid off → 0.972, foreign 1/206,
coding reach 22/21/17/14; prose floor regime off
(`BABELEA_FLOOR_REGIME_LEN=0`) → 0.972, foreign 1/206,
coding reach 23/21/17/13; prose saturation floor 0.7 →
0.932 unchanged (not a component). No fix adopted: anchor
weight 3 reverts the cycle-17 prose mechanism and costs
HotpotQA small both-covered 20→15 @100, 46→43 @250,
64→62 @500 (100q, `cycle35_hotpot_anchor3.log`); word-off
and floor-off each leave one foreign fact and cost coding
reach. The tax is one query's regime mis-trigger in a
mixed store, priced: default co-ingest of the full
language set remains not a default, and the precondition
for revisiting it is a regime discriminator that reads the
query's evidence type rather than the polluted seed-length
median — not a threshold tuned to this single query
(HotpotQA prose median 31 vs Odisha 28 leaves no honest
margin). Library unchanged.

**Go patch** (`coding-go-std-v1.27.5`): exported
declarations, struct fields, and interface methods parsed
deterministically from golang/go `src/` at pinned tag
go1.27.5 (BSD-3-Clause), build constraints evaluated for
linux/amd64, internal/vendored/test code excluded; doc
comments supply purpose (first paragraph, 400-char cap)
and deprecated facts. Subject convention fixed before the
gold sets were sealed (sha256 in `cycle35_go_seal.log`):
`package/path::Name`, `package/path.Type::Member`.
**23,017 facts / 522,980 statement tokens**, 8,495
subjects, purpose coverage 5,786/8,495 (68%), 128
deprecated facts. As first atomized (spaced alias only)
the patch measured alone 11/24 (named 4/8, symptom 1/8,
constraint 6/8) at precision 0.096 — diagnosis
(`cycle35_go_diag.log`): named queries in Go's written
form (`strings.Contains`, `strconv.Atoi`) share only one
content token with the gold fact, because o200k tokenizes
`.Contains` as one token distinct from `::Contains` in the
statement and ` Contains` in the spaced alias, so the
relevance gate emptied the pack (best gate evidence 0.0)
even with the gold fact at candidate rank 0. Registering
the dotted surface users write (`package.Name`, plus
`Type.Member` for members) as an alias — index surface
only, statements unchanged — moved alone reach to
**17/24** (named 8/8, symptom 1/8, constraint 8/8) at
precision 0.150, fresh symptom unchanged 3/8 at 0.049;
the rule is folded into `go_atomize.py` and regeneration
reproduces the measured facts byte-identically. Symptom
gloss alias expansion on top: 17/24 at 0.154, fresh 3/8
at 0.056 — neutral, not applied (same measured exception
as Rust/Python). Coding-mix (ES+DOM+Rust+Python+Go,
126,132 facts) Go 17/24 at 0.155; full mix (prod + all
five, 146,998 facts) Go 17/24 at 0.147 with 92/458
foreign, other languages' reach unchanged (23/21/17/15),
production gold 15/16 at precision 0.933 with 13/223
foreign (the §12.34 tax plus one Go fact in the same
Odisha pack), unrelated leaked 2/4 in both mixes (was
1/4 without Go). Patch removal exact in reverse order;
final counts equal prod-only. **Adopted** as an available
patch; default co-ingest remains a measured tax, not a
default. Recorded costs: symptom surface is the weakest
yet (1/8 in-set, 3/8 fresh — purpose facts name the
mechanism, not the task), purpose coverage 68%, source
pinned to go1.27.5 (a version bump is a patch
replacement). The dotted-alias finding generalizes as a
patch-design rule: register the surface form the language
actually writes, or the gate cannot see the name. Claim
scope: pack gold reach/precision on self-authored queries
sealed before atomizer work; no reader claim.

**Invariants.** Library source unchanged this cycle;
verified: test suite 123/123 (111+6+6) plus 12 atomizer
unit tests; probe recall 1.000 direct/bridge, paraphrased
0.833/1.000/1.000 at 100/250/500; production gold 15/16
(prod-only precision 0.991; full-mix-with-Go 0.933 as
recorded above; after each patch removal exact, final
counts equal prod-only); Japanese relevant 30/30,
predicate-less 22/22, leaks 0/24; English leaks 0/10,
predicate-less 6/6; ES/DOM/Rust/Python alone numbers
reproduce §12.34. Coding sweep, emergence, two-hop, and
HotpotQA-large rows were not re-run; no library path they
exercise changed, claimed only as of §12.29/§12.33
(HotpotQA small was run for the anchor-weight pricing
above: base both-covered 20/46/64 at 100/250/500).

**Next candidates**: (1) Patch A/B headline completion when
quota frees (58 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) Coding corpus: HTML/CSS surface decision (MDN CC-BY-SA
remains the held license decision, not taken here); Java
or C/C++ as next language (dotted/qualified-surface alias
rule from this cycle applied at atomize time); symptom
surface as the shared weak axis (Go 1/8, Python 2/8,
Rust 2/8 in-set) — a purpose-fact task-vocabulary surface
priced with fresh sets; regime discriminator redesign
before any default co-ingest change. (3) Reader A/B at
large on HotpotQA after quota reset (§12.20).
(4) LongMemEval for supersession.

### 12.36 Cycle 36: typed-evidence veto adopted — regime reads best evidence, full-mix production tax removed; symptom gloss/owner variants priced and rejected; patch A/B 24/160 (2026-12-12)

Roadmap: regime discriminator redesign (§12.35
precondition for any default co-ingest change); symptom
surface as the shared weak axis; tiered patch A/B
quota-bound. Library change in `src/retrieve.rs` (veto +
one unit test) and a comment in `src/pack.rs`; bench
additions `examples/cycle36_diag.rs`,
`bench/coding_corpus/cycle36_symptom.py`, sealed fresh
symptom sets, and two scored patch A/B rows. No push.

**Patch A/B progress.** 24/160 rows (was 22/160): the Pi
runner (alive, not restarted) completed both
matplotlib-21568 rows between TPD patient sleeps
(200,000 tokens/day still saturated; runner sleeping at
cycle end). Both new rows: diff present, raw applies
false, strict repair rejected (`context_not_found` ×2),
neither touches gold. Headline paired n=12 (EMPTY
matplotlib-25122 hybrid-pin row kept as a recorded
failure): applies raw 0/12 vs 0/12, strict 2/12 vs 0/12,
gold contact 6/12 vs 8/12 (hybrid-pin vs code-pin). No
ranking claim. Resolved unchanged (FAIL_TO_PASS only,
PASS_TO_PASS unchecked, §12.23 deviation).

**Regime discriminator: typed-evidence veto adopted.**
Diagnosis first (`examples/cycle36_diag.rs`, features of
the initial typed retrieval's top-64 seeds, the set whose
length median triggers the prose regime): on triggered
queries (median ≥ 22) the candidate rule "a relation-typed
fact in the top-16 seeds matches the query on an entity
and ≥2 shared content tokens (the gate's strong-evidence
shape) AND the top-8 seed median length is below the same
trigger 22" separates the surfaces exactly — production
full-mix 2/2 vetoed (the Odisha query, seed median 31 in
typed retrieval, top-8 median 13; plus the already-clean
Karl Marx query at median 22), coding full-mix 0/103,
HotpotQA small 0/98, SWE code sample (6 instances) 0/6.
The rule reads the query's best evidence (typed relation
+ anchor/entity match + short top seeds) instead of the
polluted seed tail, and reuses the existing trigger
constant rather than a threshold tuned to one query.
Implemented as `retrieve::typed_evidence_veto`, wired
into `candidates_for_query_params` (new
`RegimeParams::typed_evidence_veto`, default on,
`BABELEA_TYPED_VETO=0` disables for same-binary
before/after). Applying the same veto pack-side, over the
score-sorted seed+bridge candidate list, was priced and
rejected: it fired on one HotpotQA small query (bridge
candidates put short typed evidence at the pack list's
top) and cost both-covered 20/46/64 → 19/45/63 at
100/250/500, while the retrieval-side veto alone removes
the tax; the regime decision is made once, on the seed
set it was measured on (`src/pack.rs` comment records
this).

Before/after, same binary, full mix 146,998 facts
(`cycle36_fullmix_noveto.log` reproduces §12.35 exactly:
production gold 15/16, precision 0.933, foreign 13/223):
with the veto, production precision **0.982, foreign
0/204**, gold 15/16, mean pack 149 tok (prod-only 0.991,
153 tok; the residual gap is pack composition, no
foreign facts). Every coding line is identical
before/after (full-mix reach ES 23/24, DOM 21/24, Rust
17/24, Python 15/24, Go 17/24; alone numbers unchanged);
the only changed lines are the production full-mix and
two patch-removal rows. HotpotQA small packs are
byte-identical with/without the veto (both-covered
20/46/64 maintained, `cycle36_hotpot_veto.log`).
Japanese/English gate logs byte-identical to §12.35
(relevant 30/30, predicate-less 22/22, leaks 0/24;
English leaks 0/10, predicate-less 6/6); probe identical
(1.000 direct/bridge, paraphrased 0.833/1.000/1.000).
Claim scope: the veto is measured on the surfaces above;
a typed query whose gold fact falls outside the top-16
typed seeds still mis-triggers (status quo), and
HotpotQA large was not re-run. The §12.35 precondition
for revisiting default co-ingest — a discriminator that
reads evidence type, not seed-tail length — is now met
on these measurements; flipping the co-ingest default
itself (coding full-mix reach is 1 below alone for
ES/Python, unrelated leaked 2/4 per patch in the full
mix) remains a separate decision, not taken here.

**Symptom surface: two variants priced, both rejected.**
New sealed held-out symptom sets, authored and sha256
sealed before variant design (`cycle36_fresh_seal.log`):
`queries_go_fresh2.tsv`, `queries_python_fresh2.tsv`,
`queries_rust_fresh3.tsv`, 8 each. (The cycle-34
`queries_rust_fresh2.tsv` was overwritten while authoring
the Rust set and could not be restored — only its sha256
in `cycle34_rust_seal.log` and the four MISS queries in
the cycle-34 logs survive; the new set is named fresh3
to keep that visible.) The fresh2/3 paraphrases avoid
mechanism vocabulary harder than fresh1, and base reach
shows it: alone Go 0/8, Python 0/8, Rust 1/8 (fresh1
base was 3/8, 4/8, 6/8). Variants
(`cycle36_symptom.py`, deterministic facts.tsv transforms,
statements unchanged, alias surface only): (a) purpose
gloss — trigger words are frequency-capped content words
of purpose-fact text found in a general API-English
task-gloss table (the cycle-31 mechanism with the trigger
side moved from subject name to purpose text); alias regs
added Go 6,556 / Python 11,615 / Rust 3,607. (b)
owner-purpose inheritance — member subjects inherit
frequency-capped content words of the owner subject's
purpose fact; regs Go 0 (no package purpose facts in the
patch), Python 4,529, Rust 48,667. Held-out read
(fresh2/3 alone): gloss Go 0/8→0/8, Python 0/8→2/8,
Rust 1/8→2/8; owner Python 0/8, Rust 1/8 at lower
precision. But gloss on fresh1 (in-set for the table,
which was written after the fresh1 vocabulary analysis)
reads Go 3/8→2/8, Python 4/8→2/8, Rust 6/8→6/8, so
over fresh1+fresh2/3 gloss is exactly neutral
(14/48 → 14/48) and in-set is Go 17→18/24, Python
16→16, Rust 17→17. Both variants rejected; patches
unchanged. The symptom misses are not a gloss-vocabulary
problem at this table scale either. Recorded next lever:
package/module purpose facts in the Go/Python atomizers
(the owner rule is inert there by data — Go 0 regs),
which would also give the owner surface something to
inherit; priced only with a new sealed set, since
fresh2/3 are now read.

**Invariants.** Test suite 124/124 (112+6+6; +1 veto
unit test) plus 12 atomizer unit tests; probe, Japanese
and English gates byte-identical to §12.35 (above);
production gold 15/16 prod-only (precision 0.991) and
full-mix (0.982, foreign 0/204); patch removal exact in
reverse order, final counts equal prod-only; coding
alone/mix reach unchanged. Coding sweep, emergence,
two-hop, and HotpotQA-large rows were not re-run; the
only library path changed is the prose-regime trigger,
which the diag shows does not fire differently on the
coding/HotpotQA-small/SWE-sample surfaces measured.
Java patch not started this cycle (time went to the
regime and symptom pricing).

**Next candidates**: (1) Patch A/B headline completion
when quota frees (56 headline rows remain of 80; EMPTY
rows stay recorded failures); then the cf_r450 freeze
(§12.29). (2) Coding corpus: HTML/CSS surface decision
(MDN CC-BY-SA remains the held license decision, not
taken here); Java or C/C++ as next language
(dotted/qualified-surface alias rule applied at atomize
time); package/module purpose facts for Go/Python plus
owner inheritance re-priced on a new sealed symptom set;
default co-ingest decision now that the regime
precondition is met. (3) Reader A/B at large on HotpotQA
after quota reset (§12.20). (4) LongMemEval for
supersession.

### 12.37 Cycle 37: package/module purpose + owner inheritance rejected on new sealed set; Java patch adopted as available (structure-only, purpose prose held); patch A/B still 24/160 (2026-12-12)

Roadmap: symptom surface next lever from §12.36
(package/module purpose facts + owner inheritance, new
sealed set); Java as next language; default co-ingest
decision materials; tiered patch A/B quota-bound. No
library change; bench additions `fetch_java_std.py`,
`java_atomize.py`, sealed fresh3 symptom sets, sealed Java
gold sets, and pricing artifacts under `out-*-pkgpurpose/`,
`out-*-pkgowner/`, `out-java-std-alias/`. The Go/Python
atomizer changes priced below were reverted after
rejection (regeneration reproduces the adopted
`out-go-std/facts.tsv` / `out-python-stdlib/facts.tsv`
byte-identically). No push.

**Patch A/B progress.** Unchanged at 24/160 rows, paired
n=12 (EMPTY matplotlib-25122 hybrid-pin row kept as a
recorded failure): applies raw 0/12 vs 0/12, strict 2/12
vs 0/12, gold contact 6/12 vs 8/12 (hybrid-pin vs
code-pin). The Pi runner is alive (not restarted) and in
TPD patient sleep (200,000 tokens/day saturated; next row
django-13449 hybrid-pin waiting on retry-after). No new
rows completed this cycle, so no headline update and no
ranking claim. Resolved unchanged (FAIL_TO_PASS only,
PASS_TO_PASS unchecked, §12.23 deviation).

**Package/module purpose + owner inheritance: rejected.**
New sealed held-out symptom sets authored and sha256
sealed before variant design (`cycle37_fresh_seal.log`):
`queries_go_fresh3.tsv`, `queries_python_fresh3.tsv`,
8 each, gold subjects disjoint from all earlier Go/Python
sets. Base alone reach: Go 0/8, Python 1/8 (prod+patch
mix the same). Variant construction: Go atomizer emitted
147 package purpose facts (`pkg purpose: Package …` from
the doc block above the package clause; subject = package
path, the owner of `pkg::Name`), Python atomizer 366
module purpose facts (runtime module `__doc__`, subject =
module); both are pure additions (removed 0 lines vs the
adopted patches). Owner inheritance is the §12.36 rule
unchanged (frequency-capped owner-purpose content words as
alias registrations on member facts): Go 65,097 regs /
7,403 facts touched, Python 114,834 regs / 16,197 facts.
Held-out read (fresh3 alone): purpose-only Go 0/8,
Python 1/8; purpose+owner Go 0/8, Python 1/8 (prod+Python
mix 1/8 → 2/8 is the only positive cell). Secondary reads
are exactly neutral: fresh1+fresh2+fresh3 alone Go
3/24 → 3/24, Python 5/24 → 5/24; in-set Go 17/24,
Python 16/24 unchanged (Go unrelated leak 1/4
pre-existing); full language mix (146,998 → 147,511
facts) reach ES 23, DOM 21, Rust 17, Go 17 unchanged,
Python 15 → 16, production precision 0.982 → 0.981,
foreign 0/203. A single +1 cell at n=8–24 against exact
neutrality on the sealed set does not pay for ~180k alias
registrations; both the purpose facts and the inheritance
are rejected as a symptom lever and the atomizers are
reverted. Claim scope: this prices purpose text at
package/module granularity with word-level inheritance;
it does not price member-level purpose (already in the
patches) or embedding/reader-side bridging. The symptom
misses have now survived gloss, purpose-gloss, owner, and
package-owner surfaces — the binding constraint is
paraphrase distance at seed surfacing, not vocabulary
absence in the index.

**Java patch adopted as available (not default
co-ingest).** Source split by license, recorded
separately: structure/signatures from OpenJDK
`src/java.base` at pinned tag `jdk-21-ga` (commit
890adb64; GPL-2.0 WITH Classpath-exception-2.0) are
atomized as factual API surface; javadoc prose (purpose
facts) is not extracted — whether GPL+CE prose may enter
the corpus is a held license decision, same status as MDN
CC-BY-SA for HTML/CSS, not taken here. Gold sets sealed
before atomizer work (`cycle37_java_seal.log`):
`queries_java.tsv` (24+4), `queries_java_fresh.tsv` (8
symptom). `java_atomize.py` is a deterministic
brace-tracking parser over public types/members of
`java.*`/`javax.*` (1,395 files, 1,347 types, 12,904
subjects; dotted-surface aliases registered at atomize
time per the cycle-35 rule) → `coding-java-std-v21-ga`:
27,934 facts / 598,024 statement tokens (kind 12,904,
signature 14,951, deprecated 79). Alone reach 14/24
(named 8/8, symptom 1/8, constraint 5/8), fresh symptom
1/8, unrelated leaked 0/4, production precision with
Java co-ingested 0.982, foreign 0/201. Gloss alias
expansion priced neutral (fresh 1/8, in-set 14/24;
23,533 regs) and not applied — Java joins Rust/Python/Go
as a measured gloss exception. In the six-patch full mix
(174,932 facts) Java reach is 13/24, production
precision 0.981, foreign 0/203; other patches ES 24/24,
DOM 21/24, Rust 17/24, Go 17/24, Python 13/24 (was
15/24 in the five-patch mix — the Python tax grows with
each added patch). Symptom/constraint weakness is the
expected price of the structure-only split; it is not
evidence about a purpose-bearing Java patch, which stays
behind the license decision.

**Default co-ingest: decision materials (decision not
taken).** Five-patch full mix (§12.36, 146,998 facts):
alone → full-mix reach ES 24→23, DOM 21→21, Rust 17→17,
Python 16→15, Go 17→17; production gold 15/16,
precision 0.991 → 0.982, foreign 0/204. The ES −1 is one
symptom query (current timestamp in milliseconds) lost
only when production joins (coding-mix alone is 24/24);
the Python −1 is churn (lost re.sub named + email-regex
symptom, gained defaultdict named). Unrelated leak 2/4
in the mix is the same two queries for every patch
(capital of France — answered from production facts,
pack 258 tok — and Pride and Prejudice), so one of the
two is production answering, not coding contamination.
With Java as a sixth patch the picture worsens on the
margin (Python 15→13, Java unrelated 3/4, production
0.981). Flipping the default therefore buys zero-config
coding coverage at a measured cost of ~1–3 reach points
concentrated in Python, ~0.01 production precision, and
174,932-fact ingest; whether that trade is worth it
remains the user's decision, with these numbers.

**Invariants.** Test suite 124/124 (112+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.36; production gold
15/16 prod-only (0.991) and in every mix measured;
patch removal exact in reverse order in all runs (final
counts equal prod-only). No library code changed this
cycle. Coding sweep, emergence, two-hop, and HotpotQA
rows were not re-run.

**Next candidates**: (1) Patch A/B headline completion
when quota frees (56 headline rows remain of 80; EMPTY
rows stay recorded failures); then the cf_r450 freeze
(§12.29). (2) Coding corpus: HTML/CSS (MDN CC-BY-SA) and
Java purpose prose (GPL+CE) license decisions — both
held, neither taken here; C/C++ as next language
(structure sources: libstdc++/libc++ headers, license
split to record first); default co-ingest decision with
the materials above. (3) Symptom surface: seed-surfacing
mechanisms (candidate-pool widening priced against
precision) rather than further vocabulary surfaces.
(4) Reader A/B at large on HotpotQA after quota reset
(§12.20). (5) LongMemEval for supersession.

### 12.38 Cycle 38: candidate-pool widening and pack-floor lowering priced and rejected on sealed fresh symptom sets; C++ patch adopted as available (libc++ structure-only in practice); patch A/B 26/160 (2026-12-12)

Roadmap: symptom seed-surfacing mechanism pricing (§12.37
next lever: candidate-pool widening priced against
precision); C/C++ as next language with the license split
recorded first; Python reach-tax source separation; tiered
patch A/B quota-bound. No library change; bench additions
`examples/cycle38_diag.rs`, sealed fresh symptom sets
(`queries_go_fresh4.tsv`, `queries_python_fresh4.tsv`,
`queries_rust_fresh4.tsv`, `queries_java_fresh2.tsv`, 8 each,
sha256 in `cycle38_fresh_seal.log`, gold subjects disjoint
from all earlier sets), `fetch_cpp_std.py` /
`cpp_atomize.py`, sealed C++ gold sets, and two scored patch
A/B rows. No push.

**Patch A/B progress.** 26/160 rows (was 24/160): the Pi
runner (alive, not restarted, still in TPD patient sleep at
200,000 tokens/day) completed both django-13449 rows during
this cycle; the local results file was updated from the Pi
copy after verifying the first 24 rows byte-identical, and
the new pair was scored (both diffs present, raw applies
false, strict repair rejected `target_file_missing` ×2,
neither touches gold). Headline paired n=13 (EMPTY
matplotlib-25122 hybrid-pin row kept as a recorded failure):
applies raw 0/13 vs 0/13, strict 2/13 vs 0/13, gold contact
6/13 vs 8/13 (hybrid-pin vs code-pin). No ranking claim.
Resolved unchanged (FAIL_TO_PASS only, PASS_TO_PASS
unchecked, §12.23 deviation).

**Candidate-pool widening: priced, rejected.** Seed k in
{64, 128, 256, 512} priced in-process (`cycle38_diag.rs`,
`cycle38_candk.log`) on the sealed fresh sets and in-set
queries, alone and in a four-patch full mix, plus the
six-patch full mix at k=64 vs k=128 via `CAND_K`
(`cycle38_fullmix_k64.log` reproduces §12.37 exactly;
`cycle38_fullmix_k128.log`). Fresh symptom reach alone is
exactly flat at every k (Go 1/8, Python 0/8, Rust 1/8, Java
0/8; 2/32 total) and in-set alone reach is flat (17/16/17/14
of 24); precision is flat-to-down and latency rises roughly
25–100% from k=64 to k=512 (e.g. Go fresh 113→232 ms/q,
Python fresh 150→248 ms/q). In the six-patch full mix k=128
gains two in-set named queries (DOM 21→22, Python 13→14)
with production gold 15/16, precision 0.981, foreign 0/206
unchanged, but Java full-mix precision falls 0.090→0.070
(foreign 304/459→385/543) — mix-churn gain at precision and
latency cost, zero gain on the symptom surface it was meant
to fix. Gold-rank diagnostic at k=512 (first gold fact in
the scored candidate list, fresh alone): rank ≤64 for 7/32,
65–512 for 9/32, >512 for 12/32, absent from candidates for
4/32 — and even the ≤64 group mostly misses the pack, so
neither seed surfacing nor pool size is the binding
constraint. The follow-up pack-floor sweep (relative +
marginal floor 0.55/0.45/0.35/0.25/0.15, k=64, alone,
`cycle38_floor.log`) is likewise flat on fresh (2/32 at
every floor) with in-set precision falling (Python +1 reach
at 0.45, precision 0.108→0.091; Rust precision
0.317→0.169 at 0.15). Both mechanisms rejected; the symptom
constraint is score-ranking quality under paraphrase
distance — the 500-token budget fills with higher-gain wrong
facts before the gold fact — not pool size or floors. Claim
scope: this prices k and floors on the coding surfaces
above; HotpotQA small was not re-run (its k=256 condition
already read identical to k=64 in §12.36's log).

**C++ patch adopted as available (not default co-ingest).**
License split recorded before atomizer work: libc++
(Apache-2.0 WITH LLVM-exception) is the source, so structure
and header doc prose may both be atomized; libstdc++
(GPL-3.0 WITH GCC-exception-3.1) is not used, and the C
library surface remains a separate future patch (glibc LGPL
/ musl MIT split to record first). In practice the public
headers carry almost no purpose prose — the API surface is
the synopsis comment blocks — so the patch is
structure/signature/deprecated only by data, not by license
hold. Gold sets sealed before atomizer work
(`queries_cpp.tsv` 24+4, `queries_cpp_fresh.tsv` 8 symptom;
`cycle38_cpp_seal.log`, with two gold subjects corrected to
the canonical subject convention before any measurement —
`std::filesystem::exists`, `std.basic_string::size` —
`cycle38_cpp_seal2.log`). `cpp_atomize.py` is a deterministic
brace-tracking parser over the synopsis blocks of the 124
public headers of llvm/llvm-project `libcxx/include` at
pinned tag `llvmorg-20.1.0` (commit 24a30daa; per-file
sha256 manifest in `out-cpp-stdlib/manifest.json`, source
not copied), public members only, qualified-surface aliases
registered at atomize time including alias-owner forms
(`std::string::size` on `std.basic_string::size` facts,
34,293 registrations) → `coding-cpp-stdlib-v20.1.0`: 12,915
facts / 268,476 statement tokens, 4,864 subjects (types 670,
members 4,046, functions 2,121, variables 362, aliases 978,
deprecated 45). Alone reach 11/24 (named 6/8, symptom 0/8,
constraint 5/8), fresh symptom 0/8, unrelated leaked 0/4;
production precision with C++ co-ingested 0.991, foreign
0/205, removal exact. In the seven-patch full mix (187,847
facts) C++ reach is 12/24, production gold 15/16, precision
0.981, foreign 0/203 (unchanged from six patches); other
patches ES 23/24 (was 24), DOM 21, Rust 17, Python 13, Go
17, Java 13. Symptom 0/8+0/8 is the structure-only price at
template-heavy signature scale — worse than Java's 1/8 —
and is not evidence about a purpose-bearing C++ patch,
which would need a prose source this license split does not
provide. Available patch, not a default co-ingest; the
default decision remains the user's, now with seven-patch
numbers.

**Python reach tax: source separation.** Alone 16/24 →
five-patch mix 15/24 → six-patch mix 13/24. Against alone,
the six-patch misses lose json.loads (named), re.sub
(named), email-regex (symptom) and math.floor (constraint)
and gain collections.defaultdict (named): the tax is
named-query seed crowding by foreign patches sharing dotted
names (json/re/math across languages) plus symptom churn,
not a production-regime effect (production precision is
0.981 with foreign 0/203 throughout). k=128 recovers
json.loads (13→14) but was rejected above on the full
price; the tax therefore stands as measured for the
co-ingest decision.

**Invariants.** Test suite 124/124 (112+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.37; production gold 15/16 prod-only
(0.991) and in every mix measured; patch removal exact in
reverse order in all runs (final counts equal prod-only).
No library code changed this cycle. Coding sweep,
emergence, two-hop, and HotpotQA rows were not re-run.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (54 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) Coding corpus: HTML/CSS (MDN CC-BY-SA) and Java purpose
prose (GPL+CE) license decisions — both held, neither taken
here; C library patch (musl MIT vs glibc LGPL split first);
default co-ingest decision with the seven-patch materials
above. (3) Symptom surface: score-ranking quality under
paraphrase distance (gain/budget allocation against
template bands), since pool widening, floors, and every
vocabulary surface are now priced flat. (4) Reader A/B at
large on HotpotQA after quota reset (§12.20).
(5) LongMemEval for supersession.

### 12.39 Cycle 39: pack gain/budget allocation priced and rejected on sealed fresh symptom sets; C patch gold sealed, musl fetch blocked; patch A/B 27/160 (2026-12-12)

Roadmap: symptom score-ranking quality via gain/budget
allocation against template bands (§12.38 next lever); C
library patch with the musl MIT split recorded first; tiered
patch A/B quota-bound. No library change; bench additions
`examples/cycle39_diag.rs`, sealed C gold sets, musl
fetch/atomizer scripts, and one scored patch A/B row. No push.

**Patch A/B progress.** 27/160 rows (was 26/160): the Pi
runner (alive, not restarted, still TPD-bound) completed the
django-13670 hybrid-pin row during this cycle; the local
results file was updated from the Pi copy after verifying the
first 26 rows byte-identical, and the new row was scored
(diff present, raw applies false, strict repair rejected
`context_not_found`, touches gold). It is unpaired until its
code-pin row lands, so the headline paired n=13 is unchanged
(EMPTY matplotlib-25122 hybrid-pin row kept as a recorded
failure): applies raw 0/13 vs 0/13, strict 2/13 vs 0/13, gold
contact 6/13 vs 8/13 (hybrid-pin vs code-pin). No ranking
claim. Resolved unchanged (FAIL_TO_PASS only, PASS_TO_PASS
unchecked, §12.23 deviation).

**Gain/budget allocation: priced, rejected.** PackConfig-only
variants — predicate/template saturation 0.7→{0.50, 0.85,
1.00}, per-entity saturation (owner diversity) 0.98→{0.90,
0.85}, gain length exponent 0.25→{0, 0.5, 1.0}, and
sat0.50+ent0.90 — priced in-process (`cycle39_diag.rs`,
`cycle39_gain.log`; candidates computed once per query,
re-packed per variant) on the seven adopted patches alone and
in the seven-patch full mix (187,847 facts), fresh symptom
sets (sealed five: Go/Python/Rust fresh4, Java fresh2, C++
fresh, 40 queries; plus TS/DOM fresh, 56 total), in-set
queries, and production gold; HotpotQA small both-covered at
100/250/500 (`cycle39_hotpot.log`). Base reproduces §12.38
exactly (fresh sealed-five alone 2/40, full-mix production
15/16, precision 0.981, foreign 0/203; HotpotQA small
20/46/64). No variant wins the set: saturation moves are
flat on fresh sealed-five alone (2/40 at 0.50/0.85; 3/40 at
1.00 with in-set precision 0.234→0.214 and full-mix
production precision 0.981→0.968); entity saturation 0.90
gains one fresh sealed-five query alone (2→3/40) and
production precision (0.981→0.990 full mix, 0.991→0.994
prod-only) but loses in-set alone reach (120→118/168),
fresh full-mix reach (9→8/56), and HotpotQA small at
100/250 (20→18, 46→42; 500 gains 64→67); length exponent 0
gains fresh full-mix (9→10/56) at in-set cost (120→111/168
alone, 116→108 full mix), and 0.5/1.0 trade precision for
nothing on fresh. All variants rejected; defaults unchanged.
With pool size, floors, vocabulary surfaces, and now gain
allocation all priced flat, the symptom constraint sits in
the candidate score itself under paraphrase distance — the
gold fact is out-scored before packing begins — not in how
the pack spends its budget. A fact-kind gain weight was not
priced: kind is not carried into the store (the bench harness
discards the facts.tsv kind column), so it needs a library
change and is the remaining allocation lever. Claim scope:
these prices are on the coding surfaces and HotpotQA small
above; coding sweep, emergence, and two-hop were not re-run
(no library change).

**C library patch: gold sealed, fetch blocked.** License
split recorded before any atomizer work
(`cycle39_c_seal.log`): musl (MIT) is the source, so
structure and any header comments may be atomized; glibc
(LGPL) is not used, and the held MDN CC-BY-SA / OpenJDK
GPL+CE prose decisions are unchanged. Gold sets sealed
before fetch/atomizer work (`queries_c.tsv` 24+4,
`queries_c_fresh.tsv` 8 symptom, sha256 in the seal log,
gold subjects disjoint between in-set symptom and fresh).
`fetch_c_musl.py` (pinned musl v1.2.5, sparse include/ +
arch/generic) and `c_atomize.py` (deterministic declaration
parser: prototypes, typedefs, tags, extern variables,
macros; internal underscore names skipped) are written; the
atomizer is verified only on a synthetic header (12 facts
from 1 header, return-pointer signature correct after fix).
The musl fetch itself did not complete — the clone attempt
timed out awaiting approval and was not retried — so no C
patch exists yet, nothing was ingested, and no reach numbers
are claimed. Local system headers are glibc and were not
used as a substitute. Next cycle: re-run the fetch with
approval, then alone/mixed measurement against the sealed
gold before any adoption.

**Invariants.** Test suite 124/124 (112+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.38; production gold 15/16 prod-only
(0.991) and in the seven-patch full mix (0.981, foreign
0/203); C++ patch removal exact (final counts equal
prod-only, `cycle39_removal.log`). No library code changed
this cycle.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (53 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) C library patch: musl fetch (approval needed), then
sealed-gold alone/mixed measurement. (3) Coding corpus:
HTML/CSS (MDN CC-BY-SA) and Java purpose prose (GPL+CE)
license decisions — both held; default co-ingest decision
with the seven-patch materials. (4) Symptom surface:
candidate-score quality under paraphrase distance (the
score, not the pack), or fact-kind gain weight behind a
library change carrying kind into the store. (5) Reader A/B
at large on HotpotQA after quota reset (§12.20).
(6) LongMemEval for supersession.

### 12.40 Cycle 40: code-shaped word-channel weight adopted; kind weight and forced regime rejected; C fetch blocked again; patch A/B 34/160 (2026-12-12)

Roadmap: symptom candidate-score quality (§12.39 next lever:
the score, not the pack, or fact-kind gain behind a library
change); C library patch fetch; tiered patch A/B quota-bound.
One library change adopted (code-shaped word weight, below);
bench additions `examples/cycle40_diag.rs`,
`examples/cycle40_shape.rs`, a new sealed fresh set, and seven
scored patch A/B rows. No push.

**Patch A/B progress.** 34/160 rows (was 27/160): the Pi
runner (alive, not restarted, still TPD-bound) completed
seven rows during this cycle; the local results file was
updated from the Pi copy after verifying the earlier rows
byte-identical at each sync (28, then 34), and all rows were
scored (`score_patches.py`, 32 scored + 2 EMPTY recorded
failures, one per condition: matplotlib-25122 hybrid-pin and
django-13670 code-pin). Headline paired n=17 (was 13):
applies raw 0/17 vs 0/17, strict 2/17 vs 0/17, gold contact
9/17 vs 10/17 (hybrid-pin vs code-pin). No ranking claim.
Resolved unchanged (FAIL_TO_PASS only, PASS_TO_PASS
unchecked, §12.23 deviation). 46 headline rows remain of 80.

**C library patch: fetch blocked again.** `fetch_c_musl.py`
(musl v1.2.5, MIT split recorded §12.39) was run once; the
clone timed out awaiting approval and was not retried, per
instruction. No C patch exists yet, nothing was ingested, no
reach numbers are claimed, and local glibc headers were not
used as a substitute. The fetch still needs user approval;
the sealed gold (`queries_c.tsv` 24+4, `queries_c_fresh.tsv`
8) is unchanged.

**New sealed fresh set.** Before any variant pricing, eight
new symptom queries per language were sealed for the seven
adopted patches (56 total; `queries_ts_fresh2`,
`queries_dom_fresh3`, `queries_rust_fresh5`,
`queries_python_fresh5`, `queries_go_fresh5`,
`queries_java_fresh3`, `queries_cpp_fresh2`; sha256 in
`cycle40_fresh_seal.log`; gold subjects disjoint from every
earlier query set per language, existence in-patch verified).
Base alone reach on the new set is 16/56; on the old fresh
sets (cycle-39 sets, DOM = `queries_dom_fresh2`) 12/56.
Gold-rank diagnosis at base (112 fresh, alone): gold in pack
28, gold in seeds 43, bridge-only 38, absent from candidates
entirely 31 — the constraint is candidate scoring and, for
31/112, candidate absence, not pack allocation.

**Fact-kind candidate weight: priced, rejected.** Base
candidates rescaled in the harness by the facts.tsv kind
column (purpose x{1.5, 2, 3}, purpose x2 + signature/kind
x0.7; `cycle40_coding.log` alone sections — that run's DOM
old-fresh was `queries_dom_fresh`, and its prod/full-mix
sections used the wrong statements file and are not cited).
Alone fresh 30/112 at base and at purpose x1.5, 28/112 at
every stronger setting; in-set alone 120/168 -> 116/114/
113/110 with precision falling throughout. Java and C++
carry no purpose facts, so the lever is inert there by
construction. Rejected; kind was not carried into the store.

**Word-channel weight: global raise priced, rejected;
code-shaped raise adopted.** Raising `WORD_HYBRID_WEIGHT`
inside the adopted prose regime (phase 2 alone, phase 3
full-mix; `cycle40_phase2_alone.log`,
`cycle40_phase3_fullmix.log`): fresh alone 28/112 at 0.75 ->
32 (1.0) / 35 (1.25) / 37 (1.5) / 37 (2.0), in-set alone
120/168 -> 122/121/121/119; fresh full-mix (187,847 facts)
19/112 -> 30 (1.25) / 31 (1.5), in-set full-mix 116/168 ->
115 (1.25) / 109 (1.5); production gold identical at every
weight (15/16, precision 0.991 prod-only, 0.981 full-mix,
foreign 0/203). But HotpotQA small both-covered falls at
every raised weight (20/46/64 at 0.75 -> 16/46/63 at 1.0,
12/43/62 at 1.25, 12/36/58 at 1.5), so the global raise is
rejected. Forcing the prose regime on typed surfaces
(trigger 1, word 1.25-2.0) gains more fresh alone (39-42/
112) but collapses in-set precision (0.234 -> 0.186) and
production precision (0.991 -> 0.832/0.795 prod-only,
0.981 -> 0.669/0.612 full-mix); rejected. The discriminator
that separates the surfaces is seed shape
(`cycle40_shape.rs`): the fraction of typed seeds carrying
the qualified-name `::` convention in subject/entity surface
is >= 0.5 for every coding query measured (in-set and fresh,
all seven patches; medians 0.75-1.00) and 0.000 for every
production and HotpotQA-small query. Adopted, as a library
change in `retrieve`: inside the existing prose regime only,
code-shaped seed surfaces (`code_shaped_seeds`, at least half
of the top-64 typed seeds) fuse the word channel at
`CODE_WORD_HYBRID_WEIGHT = 1.25` instead of 0.75
(`RegimeParams::code_word_hybrid_weight`, env override
`BABELEA_CODE_WORD_HYBRID_WEIGHT`). Verification with the
adopted library: base alone reproduces the priced
adoptW1.25 numbers exactly (fresh 35/112, in-set 121/168,
`cycle40_adopted_alone.log`); Go full-mix base reproduces
adoptW1.25 exactly and production full-mix is unchanged
(15/16, 0.981, foreign 0/203,
`cycle40_adopted_fullmix_go.log`); HotpotQA small base is
unchanged (20/46/64). The fresh gain is concentrated where
purpose prose exists (Go fresh alone 2/16 -> 7/16, DOM
8/16 -> 9/16, Python 1/16 -> 2/16; TS/Rust/Java/C++ flat —
Java/C++ rarely trigger the prose regime at all). Claim
scope: the weight was selected reading old and new fresh
sets together (the new set was sealed before pricing, but
selection bias is not eliminated — the next sealed set is
the confirmation read); reader impact of the changed packs
is unmeasured; coding sweep, emergence, two-hop, and SWE
localization were not re-run; adopted full-mix was verified
directly on the Go patch and production, other patches by
the discriminator measurement plus alone identity.

**Invariants.** Test suite 125/125 (113+6+6; +1 new
`code_shaped_seeds` test) plus 12 atomizer unit tests;
probe, Japanese gate (relevant 30/30, leaks 0/24) and
English production gate (leaks 0/10) logs byte-identical to
§12.39; production gold 15/16 prod-only (0.991) and in the
seven-patch full mix (0.981, foreign 0/203); C++ patch
removal exact (final counts equal prod-only,
`cycle40_removal.log`).

**Next candidates**: (1) Patch A/B headline completion when
quota frees (46 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) C library patch: musl fetch (approval needed), then
sealed-gold alone/mixed measurement. (3) Confirm the
code-shaped word weight on the next sealed fresh set and
price reader impact on symptom packs; the remaining symptom
mass is gold absent from candidates (31/112), concentrated
in the purpose-less Java/C++ patches. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) and Java purpose prose (GPL+CE)
license decisions — both held; default co-ingest decision
with the seven-patch materials. (5) Reader A/B at large on
HotpotQA after quota reset (§12.20). (6) LongMemEval for
supersession.

### 12.41 Cycle 41: code-shaped weight confirmed on newly sealed fresh; Java name-split aliases adopted, C++ split rejected; C fetch blocked again; patch A/B 36/160 (2026-12-12)

Roadmap: §12.40 next candidates (3) confirmation read of the
code-shaped word weight and the candidate-absence mass in the
purpose-less Java/C++ patches, (2) C patch fetch, (1) patch
A/B quota. One patch change adopted (Java name-split aliases,
below); no library change. Bench additions
`examples/cycle41_diag.rs`, a new sealed fresh set, and two
scored patch A/B rows. No push.

**Patch A/B progress.** 36/160 rows (was 34/160): the Pi
runner (alive, not restarted, still TPD-bound) completed one
more paired instance (sphinx-7757, both conditions) during
this cycle; the local results file was updated from the Pi
copy after verifying the first 34 rows byte-identical, and
all rows were scored (`score_patches.py`, 34 scored + 2 EMPTY
recorded failures, one per condition, unchanged). Headline
paired n=18 (was 17): applies raw 0/18 vs 0/18, strict 2/18
vs 0/18, gold contact 9/18 vs 10/18 (hybrid-pin vs code-pin;
the new pair touches no gold file in either condition). No
ranking claim. Resolved unchanged (FAIL_TO_PASS only,
PASS_TO_PASS unchecked, §12.23 deviation). 44 headline rows
remain of 80.

**C library patch: fetch blocked again.** `fetch_c_musl.py`
(musl v1.2.5, MIT split recorded §12.39) was run once; the
clone timed out awaiting approval and was not retried, per
instruction. No C patch exists yet, nothing was ingested, and
local glibc headers were not used as a substitute. The fetch
still needs user approval; the sealed gold (`queries_c.tsv`
24+4, `queries_c_fresh.tsv` 8) is unchanged.

**New sealed fresh set.** Before any measurement, eight new
symptom queries per language were sealed for the seven
adopted patches (56 total; `queries_ts_fresh3`,
`queries_dom_fresh4`, `queries_rust_fresh6`,
`queries_python_fresh6`, `queries_go_fresh6`,
`queries_java_fresh4`, `queries_cpp_fresh3`; sha256 in
`cycle41_fresh_seal.log`; gold subjects disjoint from every
earlier query set per language, existence in-patch verified).
This set was not read during cycle-40 weight selection, so it
is the confirmation read for that adoption.

**Code-shaped word weight: confirmed, kept at 1.25.** Same
binary, `code_word_hybrid_weight` 1.25 (adopted) vs 0.75
(pre-cycle-40) on the newly sealed set (`cycle41_base.log`):
fresh alone 11/56 vs 8/56, fresh full-mix (187,847 facts)
8/56 vs 7/56; per language alone the gain is TS 4 vs 3,
Python 1 vs 0, Go 2 vs 1, DOM/Rust/Java/C++ flat. On the
cycle-40 sets read again in the same run, fresh alone 19/56
vs 16/56 and full-mix 17/56 vs 10/56, reproducing the
selection-set direction. In-set alone 121/168 vs 120/168,
in-set full-mix 115/168 vs 116/168; production gold
identical at both weights (15/16, precision 0.991 prod-only,
0.981 full-mix, foreign 0/203). The confirmation gain (+3
alone on 56) is smaller than the selection-set gain, as
expected under selection bias, but it is positive in both
contexts with no production cost, so the weight stays.
Claim scope: reader impact of the changed packs is still
unmeasured (quota); HotpotQA small was not re-run (the
discriminator is inert there by the §12.40 measurement, and
no library code changed this cycle).

**Candidate absence and name-split aliases: Java adopted,
C++ rejected.** Gold-rank diagnosis on the new set at the
adopted weight (56 fresh, alone): gold in pack 11, gold in
seeds 18, bridge-only 25, absent from candidates entirely
13 — absence is concentrated in Java (6/8) and C++ (3/8),
the purpose-less patches. Priced variant
(`cycle41_split_alias.py`, license-safe: derived from the
subject name only, no purpose prose): one extra alias
registration per fact whose subject has a camelCase or
snake_case component, the subject components split into
plain lowercased words (Java 25,328/27,934 facts gained a
registration, C++ 9,396/12,915; statements unchanged, index
surface only). Java (`cycle41_split.log`,
`cycle41_split_java_fullmix.log`): new fresh alone 0/8 ->
1/8 and full-mix 0/8 -> 1/8, cycle-40 fresh alone 1/8 ->
1/8 and full-mix 1/8 -> 1/8, candidate absence on the new
set 6/8 -> 4/8, in-set alone 14/24 -> 15/24 (symptom 1/8 ->
3/8, constraint 5/8 -> 4/8), in-set full-mix 13/24 -> 13/24
(named 8/8 -> 7/8, symptom 0/8 -> 1/8). Seven-patch full-mix
aggregate is flat (fresh 25/112 -> 25/112 with +-1 churn in
Python/TS/C++ full-mix lines, in-set 115/168 -> 115/168) and
production is unchanged (15/16, 0.981, foreign 0/203).
Adopted for the Java patch only: `out-java-std/facts.tsv`
now carries the split aliases (statement columns
byte-identical to before; pipeline is `java_atomize.py` then
`cycle41_split_alias.py`). Java alone reach is now 15/24.
C++: alone lines identical in every set, fresh full-mix
0/8 -> 0/8, in-set full-mix 12/24 -> 11/24; rejected, the
C++ patch is unchanged and `out-cpp-stdlib-split/` is a
pricing artifact. Claim scope: the Java gain is +1 query on
the sealed set in each context; the mechanism (name words
becoming word-channel surface) is the same surface the
existing spaced alias registers, split at camelCase
boundaries the spaced form keeps fused.

**Invariants.** Test suite 125/125 (113+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.40; production gold 15/16 prod-only
(0.991) and in the seven-patch full mix (0.981, foreign
0/203); Java patch removal exact (final counts equal
prod-only, `cycle41_removal.log`).

**Next candidates**: (1) Patch A/B headline completion when
quota frees (44 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) C library patch: musl fetch (approval needed), then
sealed-gold alone/mixed measurement. (3) Reader impact of
symptom packs (code-shaped weight and Java split aliases)
when quota allows; the remaining symptom mass is
bridge-only gold (25/56 on the cycle-41 set) and candidate
absence in C++ (3/8), where name-splitting was inert —
purpose prose remains the held license decision there.
(4) Coding corpus: HTML/CSS (MDN CC-BY-SA) and Java purpose
prose (GPL+CE) license decisions — both held; default
co-ingest decision with the seven-patch materials.
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.42 Cycle 42: bridge tail is noise, not gold — prose/code bridge discount 0.50 adopted; raising/sharpening rejected; C fetch blocked again; patch A/B 39/160 (2026-12-12)

Roadmap: §12.41 next candidates (3) the bridge-only symptom
mass (25/56 at diagnosis time), (2) C patch fetch, (1) patch
A/B quota. One library change adopted (prose/code bridge-tail
discount, below). Bench additions `examples/cycle42_diag.rs`
(+ `cycle42_run.sh`), a new sealed fresh set, and three scored
patch A/B rows. No push.

**Patch A/B progress.** 39/160 rows (was 36/160): the Pi
runner (alive, not restarted, still TPD-bound at 200,000,
patient-sleeping on 429) completed one more paired instance
(django-16899, both conditions) plus one unpaired hybrid-pin
row (django-16527) during this cycle; the local results file
was updated from the Pi copy after verifying the first 37
rows byte-identical, and all rows were scored
(`score_patches.py`, 37 scored + 2 EMPTY recorded failures,
one per condition, unchanged). Headline paired n=19 (was
18): applies raw 0/19 vs 0/19, strict 2/19 vs 0/19, gold
contact 10/19 vs 11/19 (hybrid-pin vs code-pin). No ranking
claim. Resolved unchanged (FAIL_TO_PASS only, PASS_TO_PASS
unchecked, §12.23 deviation). 42 headline rows remain of 80.
Quota never freed, so the symptom-pack reader measurement
(code-shaped weight + Java split) remains deferred rather
than competing with the headline run for TPD.

**C library patch: fetch blocked again.** `fetch_c_musl.py`
(musl v1.2.5, MIT split recorded §12.39) was run once; it
produced no `musl-src` (the attempt was interrupted and the
clone did not complete; approval state unverified) and was
not retried, per instruction. No C patch exists yet, nothing
was ingested, local glibc headers were not used as a
substitute, and the sealed gold (`queries_c.tsv` 24+4,
`queries_c_fresh.tsv` 8) is unchanged. The fetch still needs
user approval.

**New sealed fresh set.** Before any measurement, eight new
symptom queries per language were sealed for the seven
adopted patches (56 total; `queries_ts_fresh4`,
`queries_dom_fresh5`, `queries_rust_fresh7`,
`queries_python_fresh7`, `queries_go_fresh7`,
`queries_java_fresh5`, `queries_cpp_fresh4`; sha256 in
`cycle42_fresh_seal.log`; gold subjects disjoint from every
earlier query set per language, existence in-patch verified).
Variant selection below used only the cycle-41 set; this set
is the confirmation read for the one chosen variant.

**Bridge diagnosis (cycle-41 set, alone, adopted defaults
incl. Java split).** Gold in pack 12/56, in seeds 18/56,
bridge-only 27/56, absent 11/56. Of the 27 bridge-only,
0 packed: 25 sat below the 0.35 prose floor (median best-gold
score ratio to top 0.06-0.30 by language; median candidate
rank in the hundreds to thousands, candidate lists of
~1k-15k), 2 above floor but unpacked. The bridge tail above
the floor is therefore sibling-API noise, not gold: the gold
sibling is deep in an entity-hop flood whose score carries
no query relevance of its own.

**Bridge variants priced on the cycle-41 set (alone).**
Raising the bridge discount (harness rescale of bridge-tail
scores to 0.75/0.85/1.0/1.3) lowered fresh reach
12 -> 11/11/10/9 of 56 and in-set 122 -> 120/118/108/91 of
168 monotonically (flood). Specificity sharpening (gamma
1.5/2/3 with renormalised discount 0.85/1.0/1.3) likewise:
fresh 12/10/8/10, in-set 119/110/103/106. Suppressing the
discount to 0.50/0.35/off left fresh reach exactly flat
(12/56) and in-set flat (122/168), with in-set mean
precision 0.228 -> 0.231 and mean pack tokens 378 -> 365 at
0.50. Chosen variant: discount 0.50 (mildest suppression
with the token/precision gain; 0.35/off bought nothing more).

**Confirmation on the cycle-42 sealed set + set price.**
Harness form (bridge-tail rescale 0.50/0.65, everywhere):
fresh alone 19/56 -> 19/56, fresh full-mix (187,847 facts)
10/56 -> 10/56, in-set alone 122/168 -> 122/168, in-set
full-mix 115/168 -> 116/168; mean pack tokens fresh
437 -> 408 alone, 484 -> 452 full-mix; mean precision fresh
0.036 -> 0.032 alone / 0.016 -> 0.015 full-mix (smaller
packs, same gold), in-set 0.228 -> 0.231 alone /
0.159 -> 0.164 full-mix. Production gold 15/16 at both,
precision 0.991 -> 1.000 prod-only and 0.981 -> 1.000
full-mix in harness form. HotpotQA small both-covered
20/46/64 -> 20/48/67 at 100/250/500, coverage
0.681/0.839/0.913 -> 0.683/0.844/0.918 (base reproduces
§12.40 exactly).

**Adopted form.** `retrieve::PROSE_CODE_BRIDGE_DISCOUNT =
0.50`: the bridge tail is rescaled by 0.50/0.65 when the
prose regime triggers or the seed surface is code-shaped
(`code_shaped_seeds`); typed non-code surfaces keep 0.65,
where the bridge fact is the designed second hop and must
clear the 0.55 typed floor (probe bridge recall, §12.5).
Bridge-max seed raising keeps the 0.65 path score:
suppressing it too (first adoption form) cost HotpotQA
small 20/46/64 -> 17/44/65, while tail-only suppression
measured 20/48/67. Verified adopted form reproduces the
harness bd050 lines exactly on coding alone/full-mix and
HotpotQA small; production packs return to the pre-cycle
values (15/16, 0.991 prod-only, 0.981 full-mix, foreign
0/203) because neither discriminator fires there — the
harness production precision gain is foregone, not claimed.
`BABELEA_BRIDGE_DISCOUNT=0.65` reproduces the pre-cycle-42
rule. Claim scope: reach is unchanged everywhere measured;
the gain is pack size/precision and HotpotQA both-covered.
Reader impact of the smaller packs is unmeasured (quota).
The bridge-only gold mass itself (27/56 on cycle-41,
21/56 on cycle-42 fresh alone) is not recovered by any
bridge-score variant priced; it needs query-relevant
rescoring of bridge candidates or purpose surface, not a
discount/gamma move.

**Invariants.** Test suite 125/125 (113+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.41; production gold 15/16 prod-only
(0.991) and in the seven-patch full mix (0.981, foreign
0/203); Java patch removal exact (final counts equal
prod-only, `cycle42_removal.log`).

**Next candidates**: (1) Patch A/B headline completion when
quota frees (42 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29).
(2) C library patch: musl fetch (approval needed), then
sealed-gold alone/mixed measurement. (3) Reader impact of
symptom packs (code-shaped weight, Java split aliases,
bridge-tail suppression) when quota allows; bridge-only
gold needs query-relevant bridge rescoring (own-content /
word-channel score for bridge candidates) — the next
bridge lever to price. (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) and Java/C++ purpose prose license decisions —
both held; default co-ingest decision with the seven-patch
materials. (5) Reader A/B at large on HotpotQA after quota
reset (§12.20). (6) LongMemEval for supersession.

### 12.43 Cycle 43: bridge subject-name rescoring adopted (alpha 0.65, top-16, code-scoped); own-content/path variants rejected; C fetch timed out again; patch A/B 45/160 (2026-12-12)

Roadmap: §12.42 next candidates (3) query-relevant rescoring
of bridge candidates, (2) C patch fetch, (1) patch A/B quota.
One library change adopted (bridge subject-name rescoring,
below). Bench additions `examples/cycle43_diag.rs`
(+ `cycle43_run.sh`) and six scored patch A/B rows. No push.

**Patch A/B progress.** 45/160 rows (was 39/160): the Pi
runner (alive, not restarted, still TPD-bound at 200,000,
patient-sleeping on 429) completed three more paired
instances plus one unpaired hybrid-pin row during this cycle;
the local results file was updated from the Pi copy after
verifying the first 39, then 42, rows byte-identical, and all
rows were scored (`score_patches.py`, 42 scored + 3 EMPTY
recorded failures — one hybrid-pin, two code-pin; the third
EMPTY is django-16527 code-pin). Headline paired n=22 (was
19): applies raw 0/22 vs 0/22, strict 3/22 vs 0/22, gold
contact 12/22 vs 12/22 (hybrid-pin vs code-pin). No ranking
claim at this n. Resolved was not re-run this cycle (the new
strict-applied rows are unmeasured for FAIL_TO_PASS;
PASS_TO_PASS remains unchecked, §12.23 deviation). 35
headline rows remain of 80. Quota never freed, so the
symptom-pack reader measurement remains deferred rather than
competing with the headline run for TPD.

**C library patch: fetch timed out again.**
`fetch_c_musl.py` (musl v1.2.5, MIT split recorded §12.39)
was run once; approval was granted but the clone did not
complete within 120 s and produced no `musl-src`, and it was
not retried, per instruction. No C patch exists yet, nothing
was ingested, local glibc headers were not used as a
substitute, and the sealed gold (`queries_c.tsv` 24+4,
`queries_c_fresh.tsv` 8) is unchanged.

**Bridge rescoring diagnosis (cycle-41 sealed set, alone,
adopted defaults).** Base reproduces §12.42 exactly (fresh
12/56, in-set 122/168). Bridge-only gold 27/56; its own
word/BPE content does not separate it from the sibling-API
flood: median own-word ratio to the best seed 0.00-0.60 by
language, with a median 93-1,172 tail facts scoring above
the gold on own word content alone (Python 1,172, C++ 344
at ratio ~0). Candidate generation is not the binding
constraint; discrimination inside the tail is, and generic
purpose-word overlap is shared by the whole sibling class.

**Variants priced on the cycle-41 set (alone; fresh/in-set
reach of 56/168, base 12/122, in-set precision 0.231).**
Own-content max-raise (bridge' = max(bridge,
alpha * own_ratio * top)): word alpha 0.35-0.65 flat
(12/122), alpha 0.80 13/123, alpha 1.0 15/122 with in-set
precision 0.188, alpha 1.3 14/120; BPE alpha 0.50/0.65 flat;
fused alpha 0.65 13/123 at precision 0.209; length-norm and
idf-squared word channels flat (12/122); replace and
geometric forms flat; multiplicative boost beta 1/2/4
12/122, 12/119, 13/110 (flood). Bridge path aggregation
(sum/max over distinct seed-entity paths, capped
1.5/2/3) lowered fresh reach 11/11/10 and in-set
122/120/107 — rejected; multi-path connectivity prices
hub siblings, not gold. Subject-name channel (distinct
subject-name words the query names, word surprisal,
normalised by the best seed's subject score): alpha 0.50
12/122, 0.65 14/125, 0.80 16/127, 1.0 16/126, in-set
precision 0.229/0.227/0.217/0.207. Symptom words matching
the API's own name components discriminate where purpose
prose does not.

**Confirmation on the cycle-42 sealed set + set price
(harness form, applied on every surface).** Alpha 0.65
ungated: fresh alone 19 -> 21/56, fresh full-mix
(187,847 facts) 10 -> 9/56, in-set alone 122 -> 125/168,
in-set full-mix 116 -> 119/168, in-set precision
0.231 -> 0.227 alone / 0.164 -> 0.160 full-mix, full-mix
foreign 1,287 -> 1,545 in-set; production gold 15/16 but
precision 0.991 -> 0.970 prod-only; HotpotQA small
both-covered 20/48/67 -> 19/49/67. Alpha 0.80 lost the
confirmation gain (fresh alone 19/56, full-mix 8/56,
production full-mix foreign 6/237) and own-word alpha 1.0
gained fresh (21/56 alone, 13/56 full-mix) at in-set
precision 0.188 alone / 0.123 full-mix — both rejected.
Top-16 gating of the alpha-0.65 raise (only the 16 tail
facts with the highest subject ratio are raised; chosen on
the cycle-41 set, where it read 13/125 against ungated
14/125): confirmation fresh alone 19 -> 20/56, fresh
full-mix 10 -> 10/56, in-set alone 122 -> 125/168, in-set
full-mix 116 -> 117/168, precision 0.228 alone / 0.162
full-mix in-set, foreign 1,472 in-set full-mix. The gate
trades two confirmation reach points for a bounded flood;
it is the adopted shape.

**Adopted form.** `retrieve::BRIDGE_SUBJECT_ALPHA = 0.65`,
`BRIDGE_SUBJECT_TOPK = 16`, scoped to code-shaped seed
surfaces (`code_shaped_seeds`): the top-16 bridge-tail facts
by subject-name ratio are raised to at least
`0.65 * ratio * top_seed_score`. Verified adopted form
reproduces the harness top-16 lines exactly on coding alone
(cycle-41 fresh 13/56, cycle-42 fresh 20/56, in-set
125/168) and full-mix fresh (10/56); in-set full-mix reach
117/168 matches with foreign 1,416 (harness 1,472 — the
code-shape scope also excludes some full-mix queries).
Production returns to the pre-cycle values (15/16, 0.991
prod-only, 0.981 full-mix, foreign 0/203) and HotpotQA
small both-covered is unchanged (20/48/67), because the
discriminator does not fire there. `BABELEA_BRIDGE_SUBJECT_ALPHA=0`
reproduces the pre-cycle-43 rule. Claim scope: the gain is
+1/+2 fresh alone on the two sealed sets and +3/+1 in-set;
full-mix fresh reach is unchanged, pack precision falls
~0.003, and reader impact of the changed packs is
unmeasured (quota). The remaining bridge-only mass
(21/56 on cycle-42 fresh alone at base) is mostly not
recovered: subject-name matching only reaches gold whose
name the symptom paraphrase happens to name.

**Invariants.** Test suite 126/126 (114+6+6; +1 new
bridge-subject test) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.42; production gold 15/16 prod-only (0.991) and in the
seven-patch full mix (0.981, foreign 0/203); Java patch
removal exact (final counts equal prod-only,
`cycle43_removal.log`).

**Next candidates**: (1) Patch A/B headline completion when
quota frees (35 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
resolved evaluation of the new strict-applied rows.
(2) C library patch: musl fetch (clone does not complete
in 120 s even when approved — needs a longer window or a
mirror), then sealed-gold alone/mixed measurement.
(3) Reader impact of symptom packs (code-shaped weight,
Java split aliases, bridge-tail suppression, subject-name
rescoring) when quota allows; the remaining symptom mass
needs purpose surface or name-component surface at write
time (camelCase-split subject words are not yet in the
word channel for most patches), not another bridge-score
move. (4) Coding corpus: HTML/CSS (MDN CC-BY-SA) and
Java/C++ purpose prose license decisions — both held;
default co-ingest decision with the seven-patch materials.
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.44 Cycle 44: name-split aliases priced per language and rejected everywhere except Java (already adopted); musl fetched, C patch measured 1/24 and not adopted; patch A/B still 45/160, strict resolved 1 F2P pass (2026-12-12)

Roadmap: §12.43 next candidates (3) camelCase-split subject
words in the word channel for the non-Java patches, (2) C
patch fetch in a longer window, (1) patch A/B quota and
resolved evaluation of the strict-applied rows. No library
change and no patch adoption this cycle; every priced variant
was rejected and the adopted patches are byte-unchanged. Bench
additions: a new sealed fresh set, `cycle44_run.sh` /
`cycle44_agg.py`, the musl source + C pricing artifacts, and
`bench/swe_bench/cycle44_resolved.py`. No push.

**Patch A/B progress.** Still 45/160 rows: the Pi runner is
alive, was not restarted, and remains TPD-bound at 200,000,
patient-sleeping on 429 (the xarray-6992 code-pin row is the
current row; EMPTY rows stay recorded failures). Headline
paired n=22 is unchanged: applies raw 0/22 vs 0/22, strict
3/22 vs 0/22, gold contact 12/22 vs 12/22 (hybrid-pin vs
code-pin). No ranking claim at this n, and the symptom-pack
reader measurement remains deferred rather than competing
with the headline run for TPD. Resolved evaluation of the
four strict-applied hybrid-pin rows was run
(`cycle44_resolved.py`, strict repair, model patch then test
patch, FAIL_TO_PASS only; PASS_TO_PASS unchecked, §12.23
deviation): django-12155 passes FAIL_TO_PASS; xarray-6992,
pytest-7324, and scikit-learn-14710 are environment-infeasible
in the venv harness (pandas frequency-alias error, no pytest
module under the src layout, missing distutils), recorded as
such in `resolved_strict_next.jsonl`, not as patch failures.
So resolved is 1 pass / 1 measured / 3 env-infeasible of the
4 strict rows; no resolved-rate claim.

**New sealed fresh set.** Before any split-variant generation
or measurement, eight new symptom queries per language were
sealed for the seven adopted patches (56 total;
`queries_ts_fresh5`, `queries_dom_fresh6`,
`queries_rust_fresh8`, `queries_python_fresh8`,
`queries_go_fresh8`, `queries_java_fresh6`,
`queries_cpp_fresh5`; sha256 in `cycle44_fresh_seal.log`;
gold subjects disjoint from every earlier query set per
language, existence in-patch verified). Base on this set
(adopted defaults, `cycle44_base.log`): fresh alone 27/56,
fresh full-mix (187,847 facts) 20/56, against 20/56 and
10/56 on the cycle-42 set read in the same run — this set is
easier, so only within-set before/after deltas are claimed.
In-set base reproduces §12.43 exactly (alone 125/168,
full-mix 117/168, production 15/16 at 0.991 prod-only /
0.981 full-mix, foreign 0/203).

**Name-split aliases: rejected for TS/DOM/Rust/Python/Go/C++.**
Variant form is exactly the cycle-41 form
(`cycle41_split_alias.py`: one extra alias registration per
fact whose subject has a camelCase/snake_case component, the
components split into plain lowercased words; statements
byte-identical, index surface only), priced one language at a
time (only that patch swapped; alone + full-mix + in-set +
production, `cycle44_run.sh`, aggregates in
`cycle44_agg.log`). Registrations added: TS 4,022/6,145,
DOM 24,915/30,229, Rust 7,507/17,585, Python 8,099/49,156,
Go 15,204/23,017, C++ 9,396/12,915. No language gained fresh
reach in either context on either sealed set. Costs: DOM
in-set alone 21 -> 20/24, Rust in-set full-mix 18 -> 17/24,
Python in-set alone 17 -> 16/24, Go old-fresh alone 4 -> 3/8
and full-mix 1 -> 0/8 with in-set alone 17 -> 16/24 (in-set
full-mix 14 -> 15/24 does not offset), TS reach flat with
in-set precision 0.541 -> 0.528 alone / 0.305 -> 0.291
full-mix. Production was unchanged in every single-language
swap (15/16, 0.981, foreign 0/203). C++ condition difference
from cycle 41: the split file is byte-identical to the
cycle-41 pricing artifact, but the retrieval defaults have
since gained bridge-tail suppression 0.50 (§12.42) and
bridge subject-name rescoring (§12.43); under those defaults
the C++ single-swap lines are now exactly identical to base
in every set (cycle 41: in-set full-mix 12 -> 11/24) —
neutral, and neutral is rejected. The all-language swap
confirms the sum: old-fresh alone 20 -> 19/56, old-fresh
full-mix 10 -> 9/56, new-fresh flat (27/56 alone, 20/56
full-mix), in-set alone 125 -> 122/168, in-set full-mix flat
117/168 with precision 0.162 -> 0.153, production unchanged.
Claim scope: Java keeps its adopted split aliases (the gain
there was candidate-absence recovery in a purpose-less patch,
§12.41); for patches that already carry purpose prose or
spaced aliases, split name words add sibling-API flood, not
gold. The `out-*-split44/` directories are pricing artifacts,
not adopted patches. Reader impact remains unmeasured
(quota), as before.

**C library patch: musl fetched, measured, not adopted.**
The background fetch completed in about 80 s (musl v1.2.5,
commit 0784374d; the earlier failures were the 120 s window,
not approval). First atomize exposed an atomizer bug:
`extern "C" {` put every prototype at brace depth 1 and the
declaration splitter dropped them (7,074 facts, 20 signature
facts, gold subjects absent). `c_atomize.py` now skips the
wrapper pair (opening line; lone closing brace immediately
after `#ifdef __cplusplus`, 131/131 headers), giving 10,326
facts / 8,605 subjects / 183 headers, 146,973 statement
tokens, all sealed gold subjects present. Measured on the
sealed gold (`queries_c.tsv` 24+4, `queries_c_fresh.tsv` 8):
alone 1/24 (named 0/8, symptom 0/8, constraint 1/8), fresh
symptom 0/8, prod+C full-mix 1/24 with production unchanged
(15/16, 0.991, foreign 0/210), removal exact
(`cycle44_c_bench.log`, `cycle44_c_diag.log`). Diagnosis:
bare lowercase subjects (`malloc`, no `::` owner) extract no
entity, so the gate's entity route never fires and most packs
are empty (mean pack tokens 17 alone); candidate absence is
7/8 on fresh symptom. A descriptor-alias variant
(`function malloc in C` surface on 8,820 kind facts) was
priced and rejected: alone identical 1/24 and fresh 0/8,
full-mix worse (0/24). The C patch is therefore not adopted
as available — unlike the other patches it does not yet
reach its own gold — and `out-c-musl/` /
`out-c-musl-desc44/` are pricing artifacts. The next C lever
is a subject-convention or entity-attach decision (qualified
owner subject like every other patch, or alias registrations
attaching as entities for bare identifiers), priced as its
own change; it was not folded into this cycle. No gold/test
material was ingested; glibc headers were not used.

**Invariants.** Test suite 126/126 (114+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.43; production gold 15/16 prod-only
(0.991) and in the seven-patch full mix (0.981, foreign
0/203); Java patch removal exact (final counts equal
prod-only, `cycle44_removal.log`, identical to §12.43 modulo
timing) and C patch removal exact in its bench. Corpus
totals are unchanged: seven-patch full mix 187,847 facts,
in-set alone 125/168, full-mix 117/168.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (35 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) C patch subject
convention / bare-identifier entity attach, priced alone and
mixed on the sealed C gold before any adoption; purpose
surface for C remains structure-only in practice (musl
headers carry almost no purpose prose). (3) The remaining
symptom mass needs purpose surface, not name surface:
name-split is now priced and rejected on every non-Java
patch, and bridge rescoring (§12.43) only reaches gold whose
name the paraphrase names. (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) and Java/C++ purpose prose license decisions —
both held; default co-ingest decision with the seven-patch
materials. (5) Reader A/B at large on HotpotQA after quota
reset (§12.20). (6) LongMemEval for supersession.

### 12.45 Cycle 45: C patch adopted as available with header-derived qualified subjects (alone 1/24 -> 17/24); uniform-owner and bare-identifier entity attach rejected; patch A/B 46/160, paired n=23 (2026-12-12)

Roadmap: §12.44 next candidates (2) C subject convention /
bare-identifier entity attach priced alone and mixed, (1)
patch A/B quota, (3) purpose surface for the remaining
symptom mass. One patch adoption, no library change (the
priced library variant was reverted). Bench additions:
`cycle45_c_variants.py`, `cycle45_run.sh`, the C pricing
artifacts, and one scored patch A/B row. No push.

**Patch A/B progress.** 46/160 rows (was 45/160): the Pi
runner is alive, was not restarted, and remains TPD-bound at
200,000, patient-sleeping on 429; it completed the
xarray-6992 code-pin row as a recorded EMPTY failure (empty
answer after repeated tool-use errors between 429 sleeps,
attempts 8; EMPTY rows stay recorded failures, now four) and
moved to the next instance. The local results file was
extended by that one row after verifying the first 45 rows
byte-identical to the Pi copy (sha256), and all rows were
re-scored (`score_patches.py`, 42 scored + 4 EMPTY). Headline
paired n=23 (was 22): applies raw 0/23 vs 0/23, strict 4/23
vs 0/23, gold contact 13/23 vs 12/23 (hybrid-pin vs
code-pin). The fourth strict row is xarray-6992 hybrid-pin,
already resolved-measured in cycle 44 (environment-infeasible;
django-12155 remains the one FAIL_TO_PASS pass of four strict
rows, PASS_TO_PASS unchecked, §12.23 deviation). No ranking
claim at this n. 34 headline rows remain of 80. Quota never
freed, so the symptom-pack reader measurement remains
deferred rather than competing with the headline run.

**Harness gold identity.** `coding_corpus_bench` now matches
gold by statement subject identity (subject equals gold, ends
with `::{gold}`, or is a `{gold}::` member) instead of the
prefix rule alone, so a bare sealed gold (`malloc`) matches
its qualified subject (`stdlib::malloc`) without rewriting
the sealed query files. Verified inert on the base: C base
reproduces §12.44 exactly (alone 1/24, fresh 0/8, prod+C
1/24, production 15/16 at 0.991, removal exact) and the
seven-patch base reproduces in-set alone 125/168, full-mix
117/168, production 15/16 at 0.981 with foreign 0/203
(`cycle45_base7.log`).

**C subject convention: header-derived qualified owner
adopted.** Variant form (`cycle45_c_variants.py` on the
cycle-44 bare artifact, kept as `out-c-musl-bare44/`): subject
becomes `{header-stem}::{name}` with header path segments
joined by `::` (`stdlib::malloc`, `sys::types::...`), the
bare name stays inside signatures, and aliases register the
bare, spaced-owner, and qualified forms (the Go/C++
convention). 10,326 facts, 8,791 qualified subjects (bare
8,605; duplicate declarations across headers fragment by
+186), 179,817 statement tokens (bare 146,973). Sealed gold:
alone 1/24 -> 17/24 (named 0/8 -> 8/8, symptom 0/8 -> 1/8,
constraint 1/8 -> 8/8; precision 0.288, mean pack 110
tokens, unrelated leaked 0/4), fresh symptom 0/8 unchanged,
prod+C mix 14/24 with production unchanged (15/16, 0.991,
foreign 0/210), removal exact. Eight-patch full mix
(198,173 facts, `cycle45_qual45_8mix.log`): C 11/24, the
other seven patches' full-mix reach unchanged at 117/168
(alone 125/168; eight-patch totals alone 142/192, full-mix
128/192), production 15/16 at 0.981 with foreign 0/203,
identical to the seven-patch mix, and patch removal returns
to prod-only counts exactly. Adopted as an available patch,
not a default co-ingest (the standing decision): the form is
folded into `c_atomize.py`, regeneration from musl-src is
byte-identical to the priced artifact (facts and manifest),
and `out-c-musl/facts.tsv` is the adopted patch. Claim scope:
named/constraint reach is now in the adopted-patch band
(Go 17/24, Python 17/24, Java 15/24, C++ 12/24 alone at the
same defaults); symptom reach is not — fresh 0/8 and in-set
symptom 1/8, because musl headers carry no purpose prose and
most symptom packs still gate empty. Reader impact of the
changed packs is unmeasured (quota).

**Rejected variants.** Uniform language owner (`c::malloc`,
same alias forms; no header fragmentation): alone 16/24
(symptom 0/8), prod mix 15/24, fresh 0/8, 167,625 statement
tokens — one alone point below the header form with a
fabricated owner where the header is real provenance, so not
adopted; `out-c-musl-cowner45/` is a pricing artifact.
Bare-identifier entity attach (library, env-gated pricing
only: an alias registration whose surface is a bare ASCII
identifier in subject position synthesizes an `Other`
entity): alone 16/24 at precision 0.373 and 75 mean pack
tokens on the bare patch, but prod mix 15/24 with foreign
183/288 (qualified form 107/242), eight-patch C 10/24
(qualified 11/24), the other seven patches' alone and
full-mix reach unchanged (125/168, 117/168) with small
precision shifts (DOM full-mix 0.216 -> 0.195), production
unchanged, fresh 0/8. A library-wide change that buys
nothing over the patch-local convention is rejected and the
code was reverted; the eight-patch bare-attach run was
interrupted by a runtime restart during the removal tail,
after C removal had already returned the store to the
seven-patch counts exactly, so its final counts line is
unrecorded (`cycle45_bareattach_8mix.log`). Existing gloss
alias expansion (`alias_expand.py`, unchanged table) on the
qualified form: alone flat 17/24, prod mix 14/24 -> 15/24
(symptom 0/8 -> 1/8), fresh 0/8 — not adopted on a single
prod-mix point with fresh flat, the same bar that rejected
gloss on Rust/Python/Go/Java; `out-c-musl-qual45-alias/` is
a pricing artifact.

**Invariants.** Test suite 126/126 (114+6+6) plus 12
atomizer unit tests (`tools.test_py_atomize`); probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.44;
production gold 15/16 prod-only (0.991), in the seven-patch
full mix (0.981, foreign 0/203), and in the eight-patch full
mix with C adopted (0.981, foreign 0/203); C patch removal
exact in both mixes. Corpus totals: eight available coding
patches, eight-patch full mix 198,173 facts, in-set alone
142/192, full-mix 128/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (34 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) C purpose surface:
symptom/fresh reach is 1/8 and 0/8 with structure only; a
purpose source needs a license-safe route (man-page/POSIX
prose is not cleared) or a self-authored gloss priced
against a newly sealed fresh set, since the current fresh
set has now been read. (3) The remaining symptom mass on
the other patches likewise needs purpose surface, not name
surface (§12.44). (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) and Java/C++ purpose prose license decisions —
both held; default co-ingest decision with the eight-patch
materials. (5) Reader A/B at large on HotpotQA after quota
reset (§12.20). (6) LongMemEval for supersession.

### 12.46 Cycle 46: C purpose surface adopted — self-authored gloss for 326 common functions (fresh2 0/8 -> 8/8, alone 17/24 -> 23/24, eight-patch full-mix 128 -> 136/192); WebWorker DOM tax gone on re-evaluation; patch A/B still 46/160 (2026-12-12)

Roadmap: §12.45 next candidates (2) C purpose surface priced
against a newly sealed fresh set, (1) patch A/B quota, plus a
WebWorker re-evaluation under current defaults. One patch
adoption, no library change. Bench additions:
`queries_c_fresh2.tsv` + `cycle46_fresh_seal.log`,
`cycle46_c_purpose.py`, `cycle46_run.sh`, the purpose46
pricing artifact, and cycle-46 logs. No push.

**Patch A/B progress.** Still 46/160 rows: the Pi runner is
alive, was not restarted, and remains TPD-bound at 200,000
(used 199,861 at last check), patient-sleeping on 429 between
attempts on sympy-21596 hybrid-pin (tool-use errors between
sleeps; no row recorded yet). The Pi results file is
byte-identical to the local copy (sha256). Headline paired
n=23 including EMPTY rows as recorded failures (four EMPTY):
applies raw 0/23 vs 0/23, strict 4/23 vs 0/23, gold contact
13/23 vs 12/23 (hybrid-pin vs code-pin); scored
paired-complete instances 19. No ranking claim at this n.
Quota never freed, so the symptom-pack reader measurement
remains deferred rather than competing with the headline run.

**Sealed fresh set.** `queries_c_fresh2.tsv`: 8 symptom
queries, gold subjects disjoint from `queries_c.tsv` and
`queries_c_fresh.tsv`, existence in-patch verified, sha256
sealed in `cycle46_fresh_seal.log` before any gloss authoring
or measurement. The cycle-39 fresh set has been read and is
reported below only as a non-decision read.

**C purpose gloss: adopted.** `cycle46_c_purpose.py` appends
one `purpose` fact per name in a self-authored gloss table
written for this patch from general C library knowledge; no
external text (man pages, POSIX prose, glibc docs) was copied
or consulted, so there is no third-party license surface.
Scope is explicit and bounded: 326 names — ISO C library
functions from stdio/stdlib/string/math/ctype/time/signal/
locale/setjmp/assert/inttypes/wchar/wctype plus POSIX
file/process/directory basics. Sockets, pthread, mmap, and
the long tail of the 8,791 patch subjects are out of scope;
coverage is 326/8,791 subjects (3.7%). Each purpose fact
attaches to a canonical qualified subject (ISO header owner
preferred over duplicate declarations), title/aliases mirroring
that subject; existing facts byte-unchanged. Patch grows
10,326 -> 10,652 facts, 179,817 -> 185,865 statement tokens.
Seven initially drafted names (_Exit, gmtime, localtime,
signal, localeconv, sigsetjmp, readdir) have no subject in
the patch at all and were dropped, not silently attached:
the atomizer's function branch excludes declarations starting
with struct/union/enum, so struct-pointer returns are missing
(43 such declarations / 43 distinct names absent, counted
mechanically over the musl headers), plus leading-underscore
skip, function-pointer returns, and trailing-attribute forms.
That is a quantified atomizer-coverage candidate for a later
cycle, not fixed here (single-change discipline).

**Measurements** (budget 500, current defaults; base alone
and the eight-patch base reproduce §12.45 exactly: alone
142/192, full-mix 128/192, production 15/16 at 0.981,
foreign 0/203, removal exact). Alone: C 17/24 -> 23/24
(named 8/8, symptom 1/8 -> 8/8, constraint 8/8 -> 7/8;
precision 0.288 -> 0.490, mean pack 110 -> 135 tokens,
unrelated leaked 0/4). The one regression is the rand
distribution constraint query, whose pack now gates empty.
Sealed fresh2: 0/8 -> 8/8 alone (precision 0.302) and
0/8 -> 8/8 in prod+C mix. Read fresh set (non-decision):
0/8 -> 7/8 alone and in prod+C mix (miss: strcmp equality).
Prod+C in-set: 14/24 -> 22/24 (named 7/8, symptom 8/8,
constraint 7/8), production unchanged (15/16, 0.991,
foreign 0/210). Eight-patch full mix (198,173 -> 198,499
facts): C 11/24 -> 18/24 full-mix and 12/24 -> 18/24
coding-mix; the other seven patches' full-mix reach is
identical except Python 16/24 -> 17/24; totals alone
142 -> 148/192, full-mix 128 -> 136/192; production
identical (15/16, 0.981, foreign 0/203); patch removal
exact in every mix. Adopted as an available patch, not a
default co-ingest (the standing decision): the gloss table
is folded into `c_atomize.py`, regeneration from musl-src is
byte-identical to the priced artifact (facts and manifest),
and `out-c-musl/facts.tsv` is the adopted patch;
`out-c-musl-purpose46/` is the pricing artifact and
`cycle46_c_purpose.py` now reads the pre-purpose
`out-c-musl-qual45/` form so it still reproduces it. Claim
scope: the fresh2 golds are common functions inside the
declared gloss scope, so this prices purpose surface for
covered names, not the subject long tail; C full-mix
precision is still low (0.137); reader impact of the changed
packs is unmeasured (quota). The same self-authored-gloss
route is in principle available for the Java/C++ purpose
surface whose source prose is license-held, priced the same
way; that is a candidate, not taken here.

**WebWorker re-evaluation.** At current defaults (code-shaped
word weight, bridge discount/rescoring, typed-evidence veto
all postdate §12.32): alone 11/12 (was 10/12, precision
0.297, unrelated 0/2); DOM+WebWorker coding-mix WebWorker
11/12 with DOM 21/24 unchanged (was WebWorker 8/12 — the
measured DOM co-ingest tax is gone on this set);
prod+DOM+WebWorker full-mix WebWorker 12/12, DOM 21/24,
production 15/16 at 0.985, foreign 0/200; removal exact.
Claim scope: 12 authored queries, not held-out, and not
measured inside the eight-patch mix; no default co-ingest
change (user decision), but the §12.32 tax figure should no
longer be cited as current.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.45;
production gold 15/16 prod-only (0.991), in prod+C mix
(0.991, foreign 0/210), and in the eight-patch full mix with
the adopted C patch (0.981, foreign 0/203); C patch removal
exact in both mixes. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch full mix 198,499 facts, in-set alone 148/192,
full-mix 136/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (34 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) C atomizer coverage:
struct-pointer-return and sibling declaration forms (43
counted) plus gloss for the recovered names, priced against
a newly sealed fresh set; C gloss scope expansion
(sockets/pthread/mmap) likewise. (3) Self-authored purpose
gloss for Java/C++ common APIs as the license-safe route
around held purpose prose, sealed-fresh priced per language.
(4) Coding corpus: HTML/CSS (MDN CC-BY-SA) license decision
held; default co-ingest decision with the updated materials
(eight-patch full-mix 136/192, WebWorker tax gone on its
small set). (5) Reader A/B at large on HotpotQA after quota
reset (§12.20). (6) LongMemEval for supersession.

### 12.47 Cycle 47: Java purpose surface adopted (self-authored gloss, 246 APIs; fresh7 1/8 -> 7/8, alone 15/24 -> 22/24, eight-patch full-mix 136 -> 145/192) and C atomizer coverage fixed (52 subjects recovered + glossed; fresh3 1/8 -> 7/8); patch A/B 47/160 (2026-12-12)

Roadmap: §12.46 next candidates (3) self-authored purpose
gloss for Java, (2) C atomizer coverage plus gloss for the
recovered names, (1) patch A/B quota — priced as two separate
single changes (Java gloss swap and C coverage+gloss swap
measured independently before the combined eight-patch run),
no library change. Bench additions: `queries_java_fresh7.tsv`,
`queries_c_fresh3.tsv` + `cycle47_fresh_seal.log`,
`cycle47_java_purpose.py`, `cycle47_run.sh`, the purpose47 /
cov47 / covgloss47 pricing artifacts, cycle-47 logs, and one
scored patch A/B row. No push.

**Patch A/B progress.** 47/160 rows (was 46/160): the Pi
runner is alive, was not restarted, and remains TPD-bound at
200,000, patient-sleeping on 429 between attempts (now on
sympy-21596 code-pin). It completed the sympy-21596
hybrid-pin row as a recorded EMPTY failure (empty answer,
attempts 10; EMPTY rows stay recorded failures, now five).
The local results file was extended by that one row after
verifying the first 46 rows byte-identical to the Pi copy,
and all rows were re-scored (`cycle47_score.log`: 42 scored
+ 5 EMPTY). Headline paired n=23 unchanged (the new row's
pair is not recorded yet): applies raw 0/23 vs 0/23, strict
4/23 vs 0/23, gold contact 13/23 vs 12/23 (hybrid-pin vs
code-pin); scored paired-complete instances 19. No ranking
claim at this n. 33 headline rows remain of 80. Quota never
freed, so the symptom-pack reader measurement remains
deferred rather than competing with the headline run.
Resolved remains FAIL_TO_PASS-only on the venv-feasible
slice with PASS_TO_PASS unchecked (§12.23 deviation;
django-12155 the one pass); no gold/test material ingested.

**Sealed fresh sets.** `queries_java_fresh7.tsv` (8 symptom
queries, gold subjects disjoint from every earlier Java set,
existence in-patch verified) and `queries_c_fresh3.tsv`
(8 symptom queries whose golds are the atomizer-missing
names, disjoint from the earlier C sets, absence from the
current patch verified), sha256 sealed in
`cycle47_fresh_seal.log` before any gloss authoring or
measurement. Base reads at budget 500, current defaults:
Java alone 15/24 (named 8/8, symptom 3/8, constraint 4/8,
precision 0.123), fresh7 1/8 alone and 0/8 in prod+Java
mix, prod+Java in-set 13/24, production 15/16 at 0.982 in
that mix; C alone 23/24 and prod+C 22/24 reproduce §12.46,
fresh3 1/8 alone and in prod+C mix (the one hit is the
harness owner-member match on `signal::` subjects, not the
missing function subject).

**Java purpose gloss: adopted.** `cycle47_java_purpose.py`
appends one `purpose` fact per subject in a self-authored
gloss table written for this patch from general Java library
knowledge; no external text (javadoc or other documentation
prose) was copied or consulted, so there is no third-party
license surface and the held GPL+CE purpose-prose decision
is not taken. Scope is explicit and bounded: 246 subjects —
common java.lang / java.util / java.io / java.nio.file /
java.time / java.util.stream / java.util.regex APIs.
Networking, reflection, concurrency machinery and the long
tail of the 12,904 patch subjects are out of scope; coverage
is 246/12,904 subjects (1.9%). Title/aliases mirror each
subject's existing registrations (name-split aliases
included); existing facts byte-unchanged (prefix verified).
Patch grows 27,934 -> 28,180 facts, 598,024 -> 602,908
statement tokens. Five initially drafted names
(String.repeat/format/valueOf/toCharArray,
StringBuilder.length) have no subject in the patch at all
and were dropped, not silently attached; Collections.reverse
is likewise absent — a quantified Java atomizer-coverage
candidate for a later cycle, not fixed here.
Measurements: alone 15/24 -> 22/24 (named 8/8, symptom
3/8 -> 8/8, constraint 4/8 -> 6/8; precision 0.123 ->
0.179, unrelated leaked 0/4); sealed fresh7 1/8 -> 7/8
alone (precision 0.108; miss: Files.createDirectories pack
gates empty alone, reached in mix) and 0/8 -> 7/8 in
prod+Java mix; prod+Java in-set 13/24 -> 21/24 (symptom
1/8 -> 7/8), production unchanged (15/16, 0.982, foreign
0/201). Java-swap eight-patch full mix (198,745 facts):
Java 13/24 -> 20/24 full-mix and 13/24 -> 21/24 coding-mix;
the other seven patches' full-mix reach is identical except
TS 23/24 -> 24/24 and Go 14/24 -> 15/24; production
identical (15/16, 0.981, foreign 0/203); patch removal
exact. Adopted as an available patch, not a default
co-ingest (the standing decision): `out-java-std/facts.tsv`
is the adopted patch (manifest updated), the pre-purpose
form is kept in `out-java-std-prepurpose47/` and is what
`cycle47_java_purpose.py` reads, regeneration byte-identical
to the priced artifact. Claim scope: the fresh7 golds are
common APIs inside the declared gloss scope, so this prices
purpose surface for covered names, not the subject long
tail; Java full-mix precision is still low (0.101); reader
impact of the changed packs is unmeasured (quota).

**C atomizer coverage + recovered gloss: adopted.** The
function branch of `c_atomize.py` excluded every declaration
starting with struct/union/enum, plus leading-underscore
names, function-pointer returns, and trailing attribute
macros. The fix admits the strict struct/union/enum-return
prototype form only (struct definitions with parentheses
inside braces stay excluded), function-pointer returns
(`void (*signal(int, void (*)(int)))(int)`), trailing
attribute macros (`__setjmp_attr`), and public _Capital
names (`_Exit`, `_Fork`). Result: +104 structure facts /
52 subjects recovered (the §12.46 count of 43 was the
struct-return subset; the sibling forms add setjmp,
sigsetjmp, signal, bsd_signal, sigset, _Exit, _Fork and
duplicates resolve), zero existing lines changed, qualified subjects
8,791 -> 8,841 as reported by the atomizer. Priced in two
steps for attribution: coverage structure alone
(`out-c-musl-cov47/`, 10,756 facts) leaves in-set alone
23/24, prod+C 22/24 and fresh3 1/8 exactly unchanged —
structure without purpose surface buys no symptom reach, as
in §12.45. Gloss for every recovered subject (51 new
self-authored entries; setjmp was already glossed on its
macro subject; 377 purpose facts total, same no-external-
text rule; scope now also covers the recovered
grp/pwd/shadow/netdb/utmp database-lookup names):
fresh3 1/8 -> 7/8 alone (precision 0.567) and 1/8 -> 7/8
in prod+C mix (miss both: sigsetjmp), in-set alone
unchanged 23/24 (precision 0.490 -> 0.486), prod+C 22/24,
production unchanged (15/16, 0.991, foreign 0/210),
removal exact. Patch grows 10,652 -> 10,807 facts,
185,865 -> 188,645 statement tokens. Adopted as an
available patch, not a default co-ingest: the fix and gloss
table live in `c_atomize.py`, regeneration from musl-src is
byte-identical to the priced artifact (facts and manifest),
and `out-c-musl/facts.tsv` is the adopted patch;
`out-c-musl-cov47/` and `out-c-musl-covgloss47/` are pricing
artifacts. Claim scope: fresh3 golds are recovered names by
construction, so this prices coverage+gloss jointly for
those names (base reach is bounded by subject absence);
in-set and production non-regression is the guard, and it
holds exactly.

**Combined eight-patch mix.** Both adopted patches together
(198,900 facts): in-set alone 148 -> 155/192, full-mix
136 -> 145/192 (Java 20/24, C 18/24, TS 24/24, DOM 21/24,
Rust 18/24, Python 17/24, Go 15/24, C++ 12/24); the C swap
adds no in-set full-mix point over the Java-only swap
(145/192 both), consistent with its fresh-set-only gain;
production identical (15/16, 0.981, foreign 0/203); patch
removal returns to prod-only counts exactly.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.46;
production gold 15/16 prod-only (0.991), in prod+Java mix
(0.982, foreign 0/201), in prod+C mix (0.991, foreign
0/210), and in the eight-patch full mix with both adopted
patches (0.981, foreign 0/203); patch removal exact in
every mix. Corpus totals: eight available coding patches
(plus WebWorker and common core, also available),
eight-patch full mix 198,900 facts, in-set alone 155/192,
full-mix 145/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (33 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) C++ purpose surface
by the same self-authored-gloss route (the last
purpose-less adopted patch, alone 12/24), sealed-fresh
priced; Java/C gloss scope expansion likewise. (3) Java
atomizer coverage (String.repeat/format/valueOf/toCharArray,
StringBuilder.length, Collections.reverse absent) plus gloss
for recovered names, sealed-fresh priced. (4) Coding
corpus: HTML/CSS (MDN CC-BY-SA) license decision held;
default co-ingest decision with the updated materials
(eight-patch full-mix 145/192, alone 155/192). (5) Reader
A/B at large on HotpotQA after quota reset (§12.20).
(6) LongMemEval for supersession.

### 12.48 Cycle 48: C++ purpose surface adopted (self-authored gloss, 351 APIs; fresh6 0/8 -> 6/8, alone 12/24 -> 19/24) and Java atomizer coverage fixed (120 subjects recovered + 31 glossed; fresh8 0/8 -> 7/8); eight-patch full-mix 145 -> 146/192, alone 155 -> 162/192; patch A/B 47/160 unchanged (2026-12-12)

Roadmap: §12.47 next candidates (2) C++ purpose surface by the
self-authored-gloss route, (3) Java atomizer coverage plus
gloss for recovered names, (1) patch A/B quota — priced as two
separate single changes (C++ gloss swap and Java
coverage+gloss swap measured independently before the combined
eight-patch run), no library change. Bench additions:
`queries_cpp_fresh6.tsv`, `queries_java_fresh8.tsv` +
`cycle48_fresh_seal.log`, `cycle48_cpp_purpose.py`,
`cycle48_java_gloss.py`, `cycle48_run.sh`, the purpose48 /
cov48 / cov48gloss47 / covgloss48 pricing artifacts, cycle-48
logs, and `java_atomize.py` fixes. No push.

**Patch A/B progress.** 47/160 rows, unchanged from §12.47:
the Pi runner is alive, was not restarted, and the Pi results
file still holds 47 rows (last row the sympy-21596 hybrid-pin
EMPTY recorded in §12.47); quota never freed during this
cycle, so no new row was scored and the symptom-pack reader
measurement remains deferred rather than competing with the
headline run. Headline paired n=23 unchanged: applies raw
0/23 vs 0/23, strict 4/23 vs 0/23, gold contact 13/23 vs
12/23 (hybrid-pin vs code-pin); EMPTY rows stay recorded
failures (five). No ranking claim at this n. 33 headline rows
remain of 80. Resolved remains FAIL_TO_PASS-only on the
venv-feasible slice with PASS_TO_PASS unchecked (§12.23
deviation; django-12155 the one pass); no gold/test material
ingested.

**Sealed fresh sets.** `queries_cpp_fresh6.tsv` (8 symptom
queries, gold subjects disjoint from every earlier C++ set,
existence in-patch verified) and `queries_java_fresh8.tsv`
(8 symptom queries whose golds are atomizer-missing names,
disjoint from the earlier Java sets, absence from the current
patch verified), sha256 sealed in `cycle48_fresh_seal.log`
before any gloss authoring or measurement. Base reads at
budget 500, current defaults: C++ alone 12/24 (named 6/8,
symptom 1/8, constraint 5/8, precision 0.148), fresh6 0/8
alone and in prod+C++ mix, prod+C++ in-set 13/24, production
15/16 at 0.991 in that mix; Java alone 22/24 and prod+Java
21/24 reproduce §12.47, fresh8 0/8 alone and in prod+Java
mix.

**C++ purpose gloss: adopted.** `cycle48_cpp_purpose.py`
appends one `purpose` fact per subject in a self-authored
gloss table written for this patch from general C++ library
knowledge; no external text (cppreference, libc++ comments,
or other documentation prose) was copied or consulted, so
there is no third-party license surface and the held
purpose-prose decision is not taken. Scope is explicit and
bounded: 351 subjects — common algorithms, containers,
string/string_view, smart pointers, optional/variant,
chrono, threading basics, filesystem, streams, regex,
random, numeric and C-library basics. Locale, valarray,
mdspan, type-traits machinery and the long tail of the 4,864
patch subjects are out of scope; coverage is 351/4,864
subjects (7.2%). Thirteen initially drafted names
(std::endl/flush, iterator helpers std::distance/advance/
next/prev/size/empty/data/back_inserter/inserter/
ostream_iterator/istream_iterator) have no subject in the
patch and were dropped, not silently attached — a quantified
C++ atomizer-coverage candidate. Title/aliases mirror each
subject's existing registrations; existing facts
byte-unchanged (prefix verified). Patch grows 12,915 ->
13,266 facts. Measurements: alone 12/24 -> 19/24 (named 6/8,
symptom 1/8 -> 6/8, constraint 5/8 -> 7/8; precision 0.148
-> 0.228, unrelated leaked 0/4); sealed fresh6 0/8 -> 6/8
alone (precision 0.123) and 0/8 -> 6/8 in prod+C++ mix;
prod+C++ in-set 13/24 -> 20/24, production unchanged (15/16,
0.991, foreign 0/205). C++-swap eight-patch full mix (199,251
facts): C++ 12/24 -> 15/24 full-mix and 12/24 -> 15/24
coding-mix; the other seven patches' full-mix reach is
identical except Go 15/24 -> 14/24 and C 18/24 -> 17/24;
production identical (15/16, 0.981, foreign 0/203); patch
removal exact. Adopted as an available patch, not a default
co-ingest (the standing decision): `out-cpp-stdlib/facts.tsv`
is the adopted patch (manifest updated), the pre-purpose form
is kept in `out-cpp-stdlib-prepurpose48/` and is what
`cycle48_cpp_purpose.py` reads, regeneration byte-identical
to the priced artifact. This was the last purpose-less
adopted patch; every adopted coding patch now carries a
purpose surface. Claim scope: the fresh6 golds are common
APIs inside the declared gloss scope, so this prices purpose
surface for covered names, not the subject long tail; C++
full-mix precision is still low (0.158); reader impact of the
changed packs is unmeasured (quota).

**Java atomizer coverage + recovered gloss: adopted.** Three
distinct causes, all in `java_atomize.py`. (1) `strip_source`
stripped text blocks before comments by regex, so a
triple-quote example inside javadoc (String.java) opened a
phantom text block that swallowed every later declaration
until the next triple quote and unbalanced brace depth —
String.repeat/format/valueOf/toCharArray/transform/chars and
79 subjects in total were absent for this reason. Replaced
with a single-pass lexer that tracks comment/string/char/
text-block state: +208 facts, zero removed. (2) Annotation
array braces (`@SuppressWarnings({"rawtypes","unchecked"})`)
split the annotated declaration into chunks —
Collections.reverse/swap absent for this reason. Braces
inside parentheses are now blanked in the lexer: +11
subjects, and two malformed signature facts
(`) default void sort...`, `) static <K, V> Map...`) are
replaced by their correct forms. An enum-constant keyword
guard prevents a spurious `AccessFlag::else`. (3)
StringBuilder.length is declared on the package-private
AbstractStringBuilder, whose members were dropped with the
non-public type. The atomizer now records public members of
non-public types and emits them as inherited members of a
public subtype (walk stops at a public supertype, whose
members already carry subjects): 31 inherited member facts
(StringBuilder/StringBuffer length/capacity/charAt/...).
Combined structure: 27,934 -> 28,229 facts, subjects 12,904
-> 13,024 (+120 recovered, none lost), exactly two facts
removed (the malformed signatures above). Priced in steps
for attribution: coverage structure plus the existing
cycle-47 gloss (`out-java-std-cov48gloss47/`, 28,475 facts)
takes in-set alone 22/24 -> 23/24 and prod+Java 21/24 ->
22/24, but fresh8 stays 0/8 — structure without purpose
surface buys no symptom reach for the recovered names, as in
§12.45/§12.47. Gloss for 31 recovered common names
(`cycle48_java_gloss.py`; String/Collections/StringBuilder/
StringBuffer/FileSystems; the Cipher/Signature/
DecimalFormat machinery among the 120 is out of scope; same
no-external-text rule): fresh8 0/8 -> 7/8 alone (precision
0.107; miss: String::chars) and 0/8 -> 7/8 in prod+Java mix,
in-set alone 22/24 (the structure-only 23rd point, the sort
symptom, is displaced again by the gloss facts), prod+Java
22/24, production unchanged (15/16, 0.982, foreign 0/201),
removal exact. Patch grows 28,180 -> 28,506 facts, purpose
facts 246 -> 277. Adopted as an available patch, not a
default co-ingest: the fixes live in `java_atomize.py`, the
pipeline atomize -> `cycle41_split_alias.py` ->
`cycle47_java_purpose.py` (on `out-java-std-cov48/`) ->
`cycle48_java_gloss.py` regenerates the adopted
`out-java-std/facts.tsv` byte-identically (manifest updated);
`out-java-std-cov48/` and `out-java-std-cov48gloss47/` are
pricing artifacts. Claim scope: fresh8 golds are recovered
names by construction, so this prices coverage+gloss jointly
for those names (base reach is bounded by subject absence);
in-set and production non-regression is the guard, and it
holds (alone flat, prod-mix +1).

**Combined eight-patch mix.** Both adopted patches together
(199,577 facts): in-set alone 155 -> 162/192 (C++ 19/24,
Java 22/24), full-mix 145 -> 146/192 (TS 24/24, DOM 21/24,
Rust 18/24, Python 17/24, C 17/24, Go 14/24, Java 20/24,
C++ 15/24); the Java swap adds no in-set full-mix point over
the C++-only swap (146/192 both), consistent with its
fresh-set-only gain, and the C point lost in the C++-only
swap returns; production identical (15/16, 0.981, foreign
0/203); patch removal returns to prod-only counts exactly.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6); probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.47; production gold 15/16 prod-only
(0.991), in prod+C++ mix (0.991, foreign 0/205), in prod+Java
mix (0.982, foreign 0/201), and in the eight-patch full mix
with both adopted patches (0.981, foreign 0/203); patch
removal exact in every mix; both adopted patches regenerate
byte-identically. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch full mix 199,577 facts, in-set alone 162/192,
full-mix 146/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (33 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) C++ atomizer
coverage (std::endl/flush and the iterator helpers absent)
plus gloss for recovered names, sealed-fresh priced; gloss
scope expansion for the long tail likewise per language.
(3) Coding corpus: HTML/CSS (MDN CC-BY-SA) license decision
held; default co-ingest decision with the updated materials
(eight-patch full-mix 146/192, alone 162/192; every adopted
patch now has a purpose surface). (4) Reader A/B at large on
HotpotQA after quota reset (§12.20). (5) LongMemEval for
supersession.

### 12.49 Cycle 49: C++ atomizer coverage fixed (implicit-std stream synopses, inline/unspecified namespace frames; 68 subjects recovered + 34 glossed; fresh7 0/8 -> 7/8) and cross-language atomizer audit recorded (inherited-member absence in DOM/Go/Rust/Python/TS); patch A/B 48/160, paired n=24 (2026-12-12)

Roadmap: §12.48 next candidates (2) C++ atomizer coverage
plus gloss for recovered names, sealed-fresh priced, (1)
patch A/B quota — plus a cross-language audit for analogues
of the three Java causes (§12.48) in the TS/DOM/Rust/Python/
Go/C atomizers, recorded only. No library change. Bench
additions: `queries_cpp_fresh7.tsv` + `cycle49_fresh_seal.log`,
`cycle49_cpp_gloss.py`, `cycle49_atomizer_audit.py` + log,
`cycle49_run.sh`, the cov49 / cov49gloss48 / covgloss49
pricing artifacts, cycle-49 logs, `cpp_atomize.py` fixes,
and the synced patch A/B results/score. No push.

**Patch A/B progress.** 48/160 rows (+1 from §12.48): the Pi
runner is alive, was not restarted, and produced the
sympy-21596 code-pin row as EMPTY (tool-choice failure after
429 patient sleeps; TPD still saturated at ~199.9k/200k), so
EMPTY rows are now six and stay recorded failures. Headline
paired n=24: applies raw 0/24 vs 0/24, strict 4/24 vs 0/24,
gold contact 13/24 vs 12/24 (hybrid-pin vs code-pin); scored
paired-complete instances 19 (EMPTY excluded by the scorer,
counted as failures in the headline). No ranking claim at
this n. 32 headline rows remain of 80; quota never freed, so
the symptom-pack reader measurement remains deferred rather
than competing with the headline run. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Sealed fresh set.** `queries_cpp_fresh7.tsv` (8 symptom
queries whose golds are the atomizer-missing names —
std::endl/flush/distance/advance/next/prev/back_inserter/
ostream_iterator — disjoint from every earlier C++ set,
absence from the current patch verified), sha256 sealed in
`cycle49_fresh_seal.log` before any atomizer fix, gloss
authoring or measurement. Base at budget 500, current
defaults: C++ alone 19/24 and prod+C++ 20/24 reproduce
§12.48, fresh7 0/8 alone and in prod+C++ mix, production
15/16 at 0.991 in that mix.

**C++ atomizer coverage + recovered gloss: adopted.** Two
scope-loss causes, both in `cpp_atomize.py`. (1) The stream
synopses (fstream/istream/ostream/sstream/strstream) omit
`namespace std` entirely: free functions (std::endl/flush/
ends/ws, stream inserters/extractors) fell out of scope and
were dropped, and class subjects were bare (`basic_ostream`
instead of `std::basic_ostream`). A namespace-less C++
synopsis with class/template declarations now seeds an
implicit std frame; C compatibility headers (.h, macro
lists, global names) stay scope-less. (2) The iterator
synopsis writes `namespace ranges::inline unspecified {
... }}` — the compressed nested inline namespace is closed
by two braces, but the old namespace regex did not match
the inline segment, the frame fell through to a block frame,
and the second `}` popped the enclosing std frame, dropping
every later free declaration in the synopsis (std::distance/
advance/next/prev/size/empty/data/back_inserter/inserter/
front_inserter, the iterator concepts, make_reverse/move_
iterator, counted_iterator) and leaving iterator classes
bare. Inline/unspecified segments are now empty-name
namespace frames (not part of the written name, so
std::ranges::begin/size/iter_move and std::strong_order
replace the old `unspecified`-path subjects), pushed
ungrouped when an inline segment is present. Combined
structure: 12,915 -> 13,125 facts, subjects 4,864 -> 4,925
(+61 net; 355 bare subjects renamed to their std forms with
zero unmatched losses, 68 truly new subjects including all
13 cycle-48 names; three residual `unspecified` subjects
remain — views::unspecified from a synopsis typo,
unordered_set/multiset::unspecified). Priced in steps for
attribution: coverage structure plus the existing cycle-48
gloss (`out-cpp-stdlib-cov49gloss48/`, 13,476 facts) leaves
in-set alone 19/24, prod+C++ 20/24 and fresh7 0/8 exactly
unchanged — structure without purpose surface buys no
symptom reach, as in §12.45/§12.47/§12.48. Gloss for 34
recovered common names (`cycle49_cpp_gloss.py`; stream
manipulators, iterator helpers, ranges access CPOs; same
no-external-text rule; the recovered concepts and renamed
class members are out of scope; std::ranges::empty/data/
distance/next/prev have no subject — the ranges synopsis
does not declare them — and were dropped, not silently
attached): fresh7 0/8 -> 7/8 alone (precision 0.083; miss:
std::ostream_iterator) and 0/8 -> 7/8 in prod+C++ mix,
in-set alone flat 19/24 (precision 0.228 -> 0.230),
prod+C++ 20/24, production 15/16 with precision 0.991 ->
0.988 in that mix (foreign 0/206), removal exact.
Eight-patch full mix with the adopted patch (199,821 facts):
in-set alone 162/192 and full-mix 146/192 both unchanged
(TS 24/24, DOM 21/24, Rust 18/24, Python 17/24, C 17/24,
Go 14/24, Java 20/24, C++ 15/24 full-mix); production
identical (15/16, 0.981, foreign 0/203); patch removal
exact. Adopted as an available patch, not a default
co-ingest: the fixes live in `cpp_atomize.py`, the pipeline
atomize (`out-cpp-stdlib-cov49/`) -> `cycle48_cpp_purpose.py`
-> `cycle49_cpp_gloss.py` regenerates the adopted
`out-cpp-stdlib/facts.tsv` (13,510 facts, 281,513 statement
tokens, purpose facts 351 -> 385) byte-identically, manifest
updated; cov49/cov49gloss48/covgloss49 are pricing
artifacts. Claim scope: fresh7 golds are recovered names by
construction, so this prices coverage+gloss jointly for
those names (base reach is bounded by subject absence);
in-set, full-mix and production non-regression is the guard,
and it holds exactly; reader impact of the changed packs is
unmeasured (quota).

**Cross-language atomizer audit (recorded, not fixed).**
`cycle49_atomizer_audit.py` mechanically checks the other
adopted patches for analogues of the three Java causes.
Cause 1/2 (lexer misrecognition, delimiter-in-annotation
splitting): no malformed-subject or bad-signature surface in
TS-ES/DOM/WebWorker/Python/Go/Java beyond legitimate member
names (type/from/match/template/...); two residues found —
Rust attribute residue (`#[stable(feature = , since = )]`)
inside 86 signature texts (subjects unaffected) and two C
signature leaks (arpa::nameser::ns_get16, sys::timex::
adjtimex, enum/macro continuation text in the signature).
Common-API probe lists (20-25 names per language) are fully
present for TS-ES 24/24, Rust 20/20, Python 25/25, Go 25/25,
C 23/23; DOM 16/20, the four misses all inheritance-shaped.
Cause 3 (inherited members absent under the written owner)
is present everywhere except Java: DOM 1/5 inheritance
probes present (Document/Element::querySelector declared on
ParentNode, CanvasRenderingContext2D::fillRect on the
CanvasRect mixin, HTMLDivElement::click on HTMLElement),
Go 0/2 (bufio.ReadWriter::Read/Write via embedding), Rust
0/3 (String::chars/contains and Vec::sort via Deref),
Python 0/5 (OrderedDict/Counter::get, bool::bit_length,
Path::match, BytesIO::read), TS-ES 0/3 (Map/Promise::
toString, Array::hasOwnProperty via Object); Java 2/2 after
the cycle-48 fix. Whether this costs reach depends on gold
subject convention (declaring owner) versus written-form
queries; any inherited-member emission is a separate
single change to price per language, not done here.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.48;
production gold 15/16 prod-only (0.991), in prod+C++ mix
(0.988, foreign 0/206), and in the eight-patch full mix
(0.981, foreign 0/203); patch removal exact in every mix;
the adopted C++ patch regenerates byte-identically. Corpus
totals: eight available coding patches (plus WebWorker and
common core, also available), eight-patch full mix 199,821
facts, in-set alone 162/192, full-mix 146/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (32 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Inherited-member
emission priced per language (DOM mixin/interface
inheritance first — largest probe gap; then Python, Rust
Deref, Go embedding, TS Object), sealed-fresh with
written-owner golds. (3) Gloss scope expansion for the long
tail per language; Rust attribute-residue and C signature
leak cleanup as small single changes. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 146/192, alone 162/192). (5) Reader A/B at large
on HotpotQA after quota reset (§12.20). (6) LongMemEval
for supersession.

### 12.50 Cycle 50: DOM inherited-member emission priced and rejected (pack flooding); direct-base child-owner alias registration adopted (written-owner fresh declaring reach 4/8 -> 6/8, in-set/full-mix unchanged); patch A/B 51/160, paired n=25 (2026-12-12)

Roadmap: §12.49 next candidates (2) inherited-member emission
priced per language, DOM first, sealed-fresh with written-owner
golds, plus (1) patch A/B quota. No library change. Bench
additions: `queries_dom_fresh7.tsv` (+ declaring-gold scoring
form `queries_dom_fresh7_decl.tsv`) and `cycle50_fresh_seal.log`,
`cycle50_dom_inherit.py`, the inh50mixin / inh50direct /
inh50alias / inh50aliasdirect pricing artifacts, cycle-50 logs,
`cycle50_run.sh`, the adopted DOM alias form, and the synced
patch A/B results/score. No push.

**Patch A/B progress.** 51/160 rows (+3 from §12.49): the Pi
runner is alive, was not restarted, and quota is still
saturated (TPD 200,000/200,000 at last check, patient sleeps
~12-15 min between rows), so the symptom-pack reader
measurement remains deferred rather than competing with the
headline run. EMPTY rows stay six and stay recorded failures.
Headline paired n=25: applies raw 0/25 vs 0/25, strict 4/25
vs 0/25, gold contact 14/25 vs 13/25 (hybrid-pin vs code-pin);
scored paired-complete instances 20. No ranking claim at this
n. 29 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with PASS_TO_PASS
unchecked (§12.23 deviation; django-12155 the one pass); no
gold/test material ingested.

**Sealed fresh set.** `queries_dom_fresh7.tsv`: 8 named
written-owner queries whose gold subjects are absent from the
adopted DOM patch by construction (HTMLDivElement::click,
CanvasRenderingContext2D::fillRect, Element::querySelector,
HTMLElement::classList, HTMLInputElement::focus,
AudioContext::createOscillator, HTMLElement::textContent,
HTMLElement::style; declaring owners HTMLElement, CanvasRect,
ParentNode, Element, HTMLOrSVGElement, BaseAudioContext, Node,
ElementCSSInlineStyle), disjoint from `queries_dom.tsv` and
fresh1-6, sha256 sealed before any variant was built or
measured. Base at budget 500, current defaults: in-set alone
21/24 (precision 0.207) and prod+DOM 22/24 reproduce the
adopted form; fresh7 written-owner reach 0/8 alone and in
prod+DOM mix. Scoring the same queries against the declaring
subjects (`queries_dom_fresh7_decl.tsv`, diagnostic form of
the sealed set) gives 4/8 alone and 4/8 in prod+DOM mix: half
the written-owner packs already contain the member's facts
under the declaring name, half do not — the inheritance gap
is real but half nominal.

**Emission variants: rejected.** Mechanically, transitive
emission is +53,693 subjects / ~141k facts (4.7x the patch)
and was not priced. Two bounded emissions copying all member
fact kinds under the child (`cycle50_dom_inherit.py`):
mixin-direct (direct bases with no global constructor
variable — ParentNode/CanvasRect/GlobalEventHandlers class,
the DOM analogue of Java's non-public supertype; +2,760
subjects / +5,878 facts, 36,107 total) reaches fresh7 3/8
alone and in prod mix but drops in-set 21/24 -> 19/24 alone
and 22/24 -> 20/24 in prod mix: duplicated querySelector /
fillRect copies flood the pack and crowd out the declaring
gold. Direct-all (every direct base; +8,744 subjects /
+24,545 facts, 54,774 total, +81%) reaches fresh7 7/8 (miss:
HTMLInputElement::focus, two hops via HTMLOrSVGElement) but
in-set still drops 21/24 -> 20/24 alone and 22/24 -> 20/24
in prod mix, precision 0.207 -> 0.189. Part of the in-set
loss is gold-convention nominal (packs hold copy facts with
the same signature/purpose), but the duplicate flooding and
precision loss are real, and neither emission form is a
clean win; both rejected, artifacts kept as pricing records.

**Child-owner alias registration: adopted (direct-base
form).** Registering written child-owner forms as aliases of
the declaring member facts (index surface only, zero new
facts — the written-form alias rule) prices better.
Transitive registration (53,693 child-member pairs, 107,386
dotted/spaced alias entries, facts.tsv 9.9MB -> 26.7MB):
fresh7 declaring reach 4/8 -> 6/8 alone and 4/8 -> 5/8 in
prod mix, in-set flat 21/24 alone / 22/24 prod mix,
production 15/16 at 0.985 in that mix, removal exact.
Direct-base registration (8,744 pairs, 17,488 entries,
12.7MB) matches it exactly on every measured surface —
declaring reach 6/8 alone / 5/8 prod mix, in-set 21/24
(precision 0.207) / 22/24 (0.226), production unchanged — at
one sixth the alias volume, so the bounded form is adopted
as the DOM patch form (`out-ts-dom-alias/facts.tsv`, 30,229
facts / 633,501 statement tokens unchanged; pipeline
ts_atomize -> alias_expand -> `cycle50_dom_inherit.py`,
idempotent on the adopted form, regeneration byte-identical).
Eight-patch full mix with the adopted form (199,821 facts):
in-set alone 162/192 and full-mix 146/192 both unchanged
(TS 24/24, DOM 21/24, Rust 18/24, Python 17/24, C 17/24,
Go 14/24, Java 20/24, C++ 15/24 full-mix); production
identical (15/16, 0.981, foreign 0/203); patch removal exact
in every mix. Claim scope: fresh7 members are inheritance
cases by construction and n=8; the gain is declaring-fact
presence in written-owner packs, not reader impact (quota);
two-hop written owners (HTMLInputElement::focus,
HTMLElement::textContent) remain the fresh misses, and
transitive aliasing bought nothing over direct on this set.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.49;
production gold 15/16 prod-only (0.991), in prod+DOM mix
(0.985), and in the eight-patch full mix (0.981, foreign
0/203); patch removal exact in every mix; the adopted DOM
patch regenerates byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch full mix 199,821 facts, in-set
alone 162/192, full-mix 146/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (29 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Inherited-member
alias registration priced per language with the cycle-50
mechanism (Python subclass bases, Go embedding, Rust Deref;
TS-ES is a different mechanism — 47 explicit extends edges,
Object.prototype inheritance is implicit and needs a
universal-base form, not priced here), sealed-fresh with
written-owner golds. (3) Gloss scope expansion for the long
tail per language; Rust attribute-residue and C signature
leak cleanup as small single changes. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 146/192, alone 162/192). (5) Reader A/B at large
on HotpotQA after quota reset (§12.20). (6) LongMemEval
for supersession.

### 12.51 Cycle 51: Python inherited-member alias registration adopted in module-base bounded form (fresh9 declaring reach 4/8 -> 6/8, in-set/full-mix unchanged; unbounded form rejected, pack flooding); patch A/B 52/160, paired n=26 (2026-12-12)

Roadmap: §12.50 next candidates (2) inherited-member alias
registration priced per language with the cycle-50 mechanism,
plus (1) patch A/B quota. Language choice is mechanical:
Python is the only one of Python/Go/Rust whose adopted patch
carries explicit inheritance edges (2,082 "inheriting from"
kind facts); Go embedding is not in the facts (struct
signatures are truncated to `type ReadWriter struct.`) and
Rust Deref facts name no target type, so both need atomizer
work before alias pricing. No library change. Bench additions:
`queries_python_fresh9.tsv` (+ declaring-gold scoring form
`queries_python_fresh9_decl.tsv`) and `cycle51_fresh_seal.log`,
`cycle51_python_inherit.py`, the inh51aliasdirect /
inh51aliasdotted / inh51aliasone / inh51aliasmod pricing
artifacts, cycle-51 logs, `cycle51_run.sh`, the adopted Python
alias form, and the synced patch A/B results/score. No push.

**Patch A/B progress.** 52/160 rows (+1 from §12.50): the Pi
runner is alive, was not restarted, and produced one
code-pin row during this cycle; quota is still saturated, so
the symptom-pack reader measurement remains deferred rather
than competing with the headline run. EMPTY rows stay six
and stay recorded failures. Headline paired n=26: applies
raw 0/26 vs 0/26, strict 4/26 vs 0/26, gold contact 14/26
vs 13/26 (hybrid-pin vs code-pin); scored paired-complete
instances 21. No ranking claim at this n. 28 headline rows
remain of 80. Resolved remains FAIL_TO_PASS-only on the
venv-feasible slice with PASS_TO_PASS unchecked (§12.23
deviation; django-12155 the one pass); no gold/test material
ingested.

**Sealed fresh set.** `queries_python_fresh9.tsv`: 8 named
written-owner queries whose gold subjects are absent from the
adopted Python patch by construction
(collections.OrderedDict::get, bool::bit_length,
pathlib.Path::match, datetime.datetime::weekday,
queue.LifoQueue::get, enum.StrEnum::upper,
pathlib.PosixPath::exists,
http.cookies.SimpleCookie::output; declaring owners dict,
int, pathlib.PurePath, datetime.date, queue.Queue, str,
pathlib.Path, http.cookies.BaseCookie — all direct bases),
disjoint from `queries_python.tsv` and fresh1-8, sha256
sealed before any variant was built or measured. Base at
budget 500, current defaults: in-set alone 17/24 (precision
0.120) and prod+Python 16/24; fresh9 written-owner reach
0/8 alone and in prod mix; declaring-gold scoring
(`queries_python_fresh9_decl.tsv`, diagnostic form) 4/8
alone and in prod mix — the same half-nominal pattern as
DOM (§12.50). One audit probe is not alias-fixable:
io.BytesIO::read has no declaring subject at all (read is
declared on the private _BufferedIOBase, whose members were
dropped) — a coverage candidate, not priced here.

**Unbounded alias registration: rejected.** Registering
every direct-base child-owner dotted/spaced form as an alias
of the declaring member fact (2,082 child classes, 1,652
bases resolved to a member owner, 972 unresolved — mostly
bases with no member subjects such as Exception; 13,280
child-member pairs, facts unchanged 49,156, facts.tsv
8.0MB -> 12.1MB) lifts fresh9 declaring reach 4/8 -> 8/8
alone and in prod mix, but drops in-set alone 17/24 ->
15/24 and Python full-mix 17/24 -> 15/24 (eight-patch
alone 162 -> 160/192, full-mix 146 -> 144/192). Both
in-set losses are nominal at pack level (the defaultdict
pack holds __missing__/default_factory purpose facts; the
list.pop pack holds typing.MutableSequence::pop stating the
exact answer), but the mechanism is real flooding: aliasing
builtin-base members (dict/int/str/list) under every
subclass makes class-name queries match the whole inherited
member surface. Two cheaper bounds do not help: dotted-only
aliases measure identically (the spaced form is inert), and
one-fact-per-subject aliasing keeps alone at 15/24 and
drops prod mix 16/24 -> 15/24.

**Module-base bounded alias registration: adopted.**
Skipping module-less builtin bases (dict/int/str/list/...)
and registering only module bases (pathlib.PurePath,
queue.Queue, datetime.date, ...) keeps 11,327 child-member
pairs / 50,950 alias entries (facts unchanged 49,156 /
1,041,415 statement tokens, facts.tsv 11.6MB): fresh9
declaring reach 4/8 -> 6/8 alone (precision 0.063 ->
0.137) and 4/8 -> 6/8 in prod mix; in-set flat 17/24 alone
(precision 0.120 -> 0.148) and 16/24 prod mix; production
unchanged (15/16, 0.982 in prod mix, foreign 0/205);
removal exact. The two fresh misses are the builtin-base
cases the bound excludes by construction
(collections.OrderedDict::get via dict, enum.StrEnum::upper
via str). Eight-patch full mix with the adopted form
(199,821 facts): in-set alone 162/192 and full-mix 146/192
both unchanged (TS 24/24, DOM 21/24, Rust 18/24, Python
17/24, C 17/24, Go 14/24, Java 20/24, C++ 15/24 full-mix);
production identical (15/16, 0.981, foreign 0/203); patch
removal exact in every mix. Adopted as an available patch,
not a default co-ingest: `out-python-stdlib/facts.tsv` is
the adopted patch (manifest updated), the pre-inheritance
form is kept in `out-python-stdlib-preinh51/` and is what
`cycle51_python_inherit.py` reads, regeneration
byte-identical to the priced artifact. Claim scope: fresh9
members are inheritance cases by construction and n=8; the
gain is declaring-fact presence in written-owner packs, not
reader impact (quota); builtin-base written owners
(OrderedDict.get, bool.bit_length, StrEnum.upper) remain
unfixed because the unbounded form floods — a per-base
fanout cap is the unpriced middle form.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.50;
production gold 15/16 prod-only (0.991), in prod+Python mix
(0.982, foreign 0/205), and in the eight-patch full mix
(0.981, foreign 0/203); patch removal exact in every mix;
the adopted Python patch regenerates byte-identically.
Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
full mix 199,821 facts, in-set alone 162/192, full-mix
146/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (28 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Inherited-member
alias registration for Go embedding / Rust Deref — both
need atomizer edge extraction first (embedding fields,
Deref target types), then sealed-fresh written-owner
pricing with the cycle-50/51 mechanism and its flooding
bound; Python builtin-base fanout cap likewise. (3) Gloss
scope expansion for the long tail per language; Rust
attribute-residue and C signature leak cleanup; Python
private-base member coverage (io.BytesIO::read). (4) Coding
corpus: HTML/CSS (MDN CC-BY-SA) license decision held;
default co-ingest decision with the updated materials
(eight-patch full-mix 146/192, alone 162/192). (5) Reader
A/B at large on HotpotQA after quota reset (§12.20).
(6) LongMemEval for supersession.

### 12.52 Cycle 52: Go embedding edge extraction + embedded-member alias adopted (fresh9 declaring reach 5/8 -> 8/8, in-set/full-mix unchanged; in-patch edge facts rejected, cost one C full-mix query); Rust Deref-target alias adopted (fresh9 precision 0.124 -> 0.512, reach already 8/8); patch A/B 54/160, paired n=27 (2026-12-12)

Roadmap: §12.51 next candidates (2) inherited-member alias
registration for Go embedding / Rust Deref, both needing
atomizer edge extraction first, plus (1) patch A/B quota.
Priced per language as separate single changes. No library
change. Bench additions: `queries_go_fresh9.tsv` (+ declaring
form), `queries_rust_fresh9.tsv` (+ declaring form),
`cycle52_fresh_seal.log`, embedding extraction in
`go_atomize.py`, `cycle52_go_embed.py`,
`cycle52_rust_deref.py`, the embed52/deref52 pricing
artifacts, cycle-52 logs, `cycle52_run.sh`, the adopted
Go/Rust alias forms, and the synced patch A/B results/score.
A user instruction during the cycle asked for a push once the
cycle reached a safe stopping point; the push and its
`.gitignore` exclusions (fetched sources, generated patch
artifacts, SWE-bench raw/gold material, venvs, model weights)
are recorded in the commit itself, not as a measurement.

**Patch A/B progress.** 54/160 rows (+2 from §12.51): the Pi
runner is alive, was not restarted, and produced two rows
during this cycle between 429 patient sleeps; quota is still
saturated (TPD), so the symptom-pack reader measurement
remains deferred rather than competing with the headline run.
EMPTY rows stay six and stay recorded failures. Headline
paired n=27: applies raw 0/27 vs 0/27, strict 4/27 vs 0/27,
gold contact 15/27 vs 13/27 (hybrid-pin vs code-pin); scored
paired-complete instances 22. No ranking claim at this n. 26
headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Go: embedding edge extraction.** `go_atomize.py` now
detects embedded fields / embedded interface lines (single
type token `Reader`, `*Writer`, `sort.Interface`,
`pkg.Type[T]`; unexported embedded types and interface
type-set elements skipped) and resolves them through the
file's imports to edge kind facts (`io::ReadWriter embeds
io::Reader.`): 174 edges, 123 child types, 62 bases, 171
edges to a base with members in the patch (3 without:
crypto/dsa::Parameters, debug/macho::SymtabCmd/DysymtabCmd,
the latter two not subjects at all). Regeneration adds
exactly the 174 edge facts and changes no existing line
(23,017 -> 23,191).

**Go: sealed fresh + alias pricing.** `queries_go_fresh9.tsv`:
8 named written-owner queries whose gold subjects are absent
from the adopted Go patch by construction
(io.ReadWriter::Read, io.ReadCloser::Close,
bufio.ReadWriter::Flush, io.ByteScanner::ReadByte,
container/heap.Interface::Len, hash.Hash32::Reset,
image/draw.Image::At, io/fs.ReadDirFile::Read; declaring
owners io.Reader, io.Closer, bufio.Writer, io.ByteReader,
sort.Interface, hash.Hash, image.Image, io/fs.File — all
direct embedded bases, same-package, cross-package, struct
pointer embedding and interface embedding represented),
disjoint from prior Go query sets, sha256 sealed before any
variant was built. Base at budget 500: in-set alone 17/24
(precision 0.161) and prod+Go 17/24; fresh9 declaring-gold
scoring 5/8 alone and in prod mix (precision 0.082).
Edge facts alone in the patch: fresh9 5/8 (precision 0.067),
in-set flat 17/24 — the edge statement does not itself pull
the declaring member into the pack. Alias registration
(`cycle52_go_embed.py`: 498 child-member pairs, 3,323 alias
entries, child-owner dotted forms `io.ReadWriter.Read` /
`ReadWriter.Read` / full-path `container/heap.Interface.Len`;
own members never aliased, first base wins) on top of the
edge facts: fresh9 8/8 alone and in prod mix (precision
0.172), in-set flat 17/24 alone and in prod mix, production
unchanged (15/16, 0.987 in prod mix, foreign 0/204),
removal exact. But the eight-patch full mix with edge facts
in the Go patch (199,995 facts) drops C 17/24 -> 16/24
(full-mix 146 -> 145/192; the extra miss is the C free-null
constraint query) — pack competition from 174 extra facts,
the same flooding family as §12.50/§12.51 at smaller scale.
**Adopted form is alias-only**: edge facts stay in the
pre-alias form (`out-go-std-preembed52/`, what the alias
script reads and what the atomizer regenerates
byte-identically) and are dropped from the adopted patch
(facts unchanged 23,017): fresh9 8/8 alone (precision 0.172)
and in prod mix (0.176), in-set identical to base alone
(17/24, 0.161) and 17/24 in prod mix (precision 0.147 ->
0.158), production unchanged, removal exact, regeneration
byte-identical. No flooding bound was needed: 498 pairs is
two orders below the Python surface that flooded.

**Rust: Deref edges already in the patch; alias adopted on
precision.** Audit finding against the §12.51 premise: Rust
Deref target types are not absent — `rust_atomize.py` already
mints associated-type signature facts from the Deref impl
blocks (`String::Target signature: type Target = str.`), so
no atomizer change is needed; what was missing is only the
child-owner alias surface. Of 21 Deref impls, 7 have a
concrete target with members in the patch (String->str,
Vec->[T], IoSlice/IoSliceMut->[u8] — slice targets filed
under the `slice` owner — CString->CStr, OsString->OsStr,
PathBuf->Path); the rest deref to a generic parameter
(Box/Rc/Arc/Ref/MutexGuard/... -> T) and cannot be aliased
to a concrete member surface. `queries_rust_fresh9.tsv`: 8
named written-owner queries absent as subjects by
construction (String::lines, PathBuf::is_dir,
OsString::to_str, CString::to_str, Vec::first, String::find,
Vec::last, CString::count_bytes), disjoint from prior Rust
sets, sealed before the variant was built. Base: in-set
alone 19/24 (0.301), prod+Rust 19/24; fresh9 declaring
reach already 8/8 alone and in prod mix (precision 0.124 /
0.110, mean pack 461 tokens) — member-name matching already
finds the declaring fact, unlike Go/Python/DOM. Alias
registration (`cycle52_rust_deref.py`: 652 child-member
pairs, 4,218 alias entries, `String::lines` + spaced forms;
own members never aliased; facts unchanged 17,585): fresh9
8/8 with precision 0.124 -> 0.512 alone and 0.110 -> 0.568
in prod mix, mean pack 461 -> 287 tokens; in-set flat 19/24
alone (precision 0.301 -> 0.295) and in prod mix;
production unchanged (15/16, 0.988, foreign 0/205);
removal exact; regeneration byte-identical from
`out-rust-std-prederef52/`. Adopted on precision/pack-size,
not reach — the claim scope is narrower than Go's and is
recorded as such.

**Eight-patch full mix, both adopted forms** (199,821 facts,
unchanged count): in-set alone 162/192 and full-mix 146/192
both unchanged from §12.51 (full-mix TS 24/24, DOM 21/24,
Rust 18/24, Python 17/24, Go 14/24, Java 20/24, C++ 15/24,
C 17/24; C restored by the alias-only Go form); production
identical (15/16, 0.981, foreign 0/203); patch removal exact
in every mix. Both patches remain available, not default
co-ingest. Claim scope: fresh sets are inheritance cases by
construction, n=8 per language; gains are declaring-fact
presence (Go) and pack precision (Rust) in written-owner
packs, not reader impact (quota); transitive embedding
(hash.Hash32::Write via hash.Hash embedding io.Writer) and
generic Deref targets remain uncovered by construction.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.51;
production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix; both adopted patches regenerate
byte-identically. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch full mix 199,821 facts, in-set alone 162/192,
full-mix 146/192. Inherited-member alias registration is now
priced and adopted in some form for DOM, Python, Go and
Rust; the remaining unpriced forms are the Python
builtin-base fanout cap and transitive edges.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (26 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Python builtin-base
fanout cap; transitive embedding/Deref alias pricing with
its flooding bound. (3) Gloss scope expansion for the long
tail per language; Rust attribute-residue and C signature
leak cleanup; Python private-base member coverage
(io.BytesIO::read). (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest decision
with the updated materials (eight-patch full-mix 146/192,
alone 162/192). (5) Reader A/B at large on HotpotQA after
quota reset (§12.20). (6) LongMemEval for supersession.

### 12.53 Cycle 53: transitive (depth-2) alias registration adopted for Python and Go; Python builtin-base fanout caps priced and rejected (fresh gain, in-set flooding persists); Rust signature attribute residue cleaned; patch A/B 55/160, paired n=27 (2026-12-12)

Roadmap: §12.52 next candidates (2) Python builtin-base
fanout cap and transitive embedding/Deref alias pricing,
plus (1) patch A/B quota. Priced as separate single changes
per language/form. No library change. Bench additions:
`queries_python_fresh10.tsv` (+ declaring form),
`queries_go_fresh10.tsv` (+ declaring form),
`queries_rust_fresh10.tsv`, `cycle53_fresh_seal.log`,
`cycle53_python_alias.py`, `cycle53_go_trans.py`, the
capfan53/cappairs53/trans53/clean53 pricing artifacts,
cycle-53 logs, `cycle53_run.sh`, the adopted Python/Go/Rust
forms, and the synced patch A/B results/score. No push.

**Patch A/B progress.** 55/160 rows (+1 from §12.52): the Pi
runner is alive, was not restarted, and produced one
hybrid-pin row during this cycle between 429 patient sleeps;
quota is still saturated (TPD), so the symptom-pack reader
measurement remains deferred rather than competing with the
headline run. EMPTY rows stay six and stay recorded
failures. Headline paired n=27 unchanged (the new row is
unpaired): applies raw 0/27 vs 0/27, strict 4/27 vs 0/27,
gold contact 15/27 vs 13/27 (hybrid-pin vs code-pin);
scored paired-complete instances 22. No ranking claim at
this n. 25 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Python builtin-base caps: rejected.** Enumeration of the
module-less resolved bases: OSError 27 subclasses/107 new
pairs, tuple 26/432, operator 13/715 (ast operator nodes),
BaseException 7/54, dict 6/89, SyntaxError 4/36, int 3/162,
str 3/196, list 3/82, and nine smaller bases; 1,953 pairs
total, matching the §12.51 unbounded delta. Sealed fresh10:
4 builtin-base written-owner queries (collections.Counter
.get via dict, bool.to_bytes via int, enum.StrEnum.title
via str, traceback.StackSummary.append via list) and 4
transitive module-grandbase queries (pathlib.PosixPath
.match via PurePath, asyncio.transports.Transport.close via
BaseTransport, socketserver.ThreadingTCPServer
.server_activate via BaseServer, email.message.EmailMessage
.get via Message), disjoint from prior Python sets, sha256
sealed before any variant was built. Base declaring-gold
scoring: 3/8 alone and in prod mix (builtin 0/4, transitive
3/4), precision 0.046. Two caps priced on top of the
adopted cycle-51 form: fanout cap (bases with <=6 resolved
subclasses; +645 pairs, drops OSError/tuple/operator/
BaseException) lifts fresh10 to 7/8 (precision 0.132) but
drops in-set alone 17/24 -> 15/24, prod mix flat 16/24;
pair-count cap (bases with <=100 new pairs; +342 pairs,
drops int/str as well) lifts fresh10 to 5/8 and also drops
in-set alone to 15/24. The in-set losses under the fanout
cap are the §12.51 flooding mechanism at capped scale:
the collections.defaultdict named pack fills to 26 facts /
500 tokens with the dict member surface, the email-regex
symptom and list.pop constraint queries drop, str.index is
gained. Damage scales with the per-child inherited surface
(dict 20 members), not with subclass fanout, so no fanout
or pair-count bound separates the fresh gain from the
in-set loss; a surface-size bound tight enough to protect
the defaultdict pack excludes dict/int/str/list themselves.
Builtin-base alias registration is therefore rejected in
every priced form (unbounded §12.51, fanout cap, pair cap);
the remaining middle form would need per-child member
selection, unpriced. Builtin-base written owners
(OrderedDict.get, bool.bit_length, StrEnum.upper,
Counter.get) stay unfixed by construction.

**Python transitive depth-2: adopted.** Registering
module-grandbase members (child -> module base -> module
grandbase; members neither declared nor directly inherited;
+2,524 pairs, 13,851 total, facts unchanged 49,156) lifts
fresh10 declaring reach 3/8 -> 4/8 alone and in prod mix
(the ThreadingTCPServer.server_activate case; the other
three transitive cases already reached), precision
0.046 -> 0.061, in-set flat 17/24 alone (precision 0.148)
and 16/24 in prod mix, production unchanged (15/16, 0.982
in prod mix, foreign 0/205), removal exact. Adopted:
`out-python-stdlib/facts.tsv` is the adopted patch,
regenerated byte-identically by
`cycle53_python_alias.py trans2` from
`out-python-stdlib-preinh51/`. Builtin grandbases
(1,454 further pairs, e.g. SimpleCookie.get via dict) are
excluded by the same flooding bound as above.

**Go transitive embedding: adopted on precision.** Depth-2
embedded-grandbase registration on top of the cycle-52
direct form is 59 pairs (hash.Hash32/Hash64/Cloner Write
via hash.Hash, ecdsa.PrivateKey curve methods, dwarf *Type
CommonType fields, macho.FatArch FileHeader fields,
draw.RGBA64Image image.Image methods, template/parse node
Type/Position; 557 total, facts unchanged 23,017). Sealed
fresh10 (hash.Hash32.Write, hash.Hash64.Write,
ecdsa.PrivateKey.IsOnCurve, dwarf.BoolType.Size): base
declaring reach already 4/4 (member-name matching, as with
Rust Deref §12.52) at precision 0.114, mean pack 492
tokens; transitive alias keeps 4/4 with precision
0.114 -> 0.165 alone and 0.113 -> 0.185 in prod mix, mean
pack 492 -> 420 tokens; in-set identical to the adopted
form (17/24 alone and in prod mix, precision 0.161/0.158);
production unchanged (15/16, 0.987, foreign 0/204);
removal exact; regeneration byte-identical from
`out-go-std-preembed52/` via `cycle53_go_trans.py`.
Adopted on precision/pack-size, not reach.

**Rust signature attribute residue: cleaned.** The
cycle-49 audit residue (86 signatures) is inline
field/parameter attributes surviving into headers with
string values blanked (`Reverse<T>(#[stable(feature = ,
since = )] pub T)`, BinaryHeap's `#[unstable(...)]`
allocator parameter; 38 stable / 43 unstable / 7
rustc_panics_when_zero). `rust_atomize.py` now strips
balanced `#[...]` spans from signature headers; regeneration
from the rustup 1.100.1 rust-src changes exactly those 86
signature lines, residue 0, facts unchanged 17,585.
Sealed fresh10 (BinaryHeap, Reverse, SeekFrom::Start,
IpAddr::V4): reach 4/4 before and after, precision
0.800 -> 0.875, mean pack 356 -> 278 tokens; in-set flat
19/24 (precision 0.295); production unchanged; removal
exact. Adopted: `out-rust-std-prederef52/` is the cleaned
atomizer output and `out-rust-std/facts.tsv` the cleaned
patch with the cycle-52 Deref alias reapplied
(byte-identical to the priced artifact). The 2 C signature
leaks from the same audit remain.

**Eight-patch full mix, adopted forms** (199,821 facts,
unchanged count; measured with the Python/Go transitive
forms, Rust cleanup priced separately above with in-set
identical): in-set alone 162/192 and full-mix 146/192 both
unchanged from §12.52 (full-mix TS 24/24, DOM 21/24, Rust
18/24, Python 17/24, Go 14/24, Java 20/24, C++ 15/24, C
17/24); production identical (15/16, 0.981, foreign
0/203); patch removal exact in every mix. All patches
remain available, not default co-ingest. Claim scope:
fresh sets are inheritance/residue cases by construction,
n=8/4/4; gains are declaring-fact presence (Python
transitive) and pack precision (Go transitive, Rust
cleanup) in written-owner packs, not reader impact
(quota); depth-3+ chains (tkinter.ttk.Button.winfo_width
via Misc) and generic Deref targets remain uncovered.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.52; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix; adopted Python/Go/Rust patches
regenerate byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch full mix 199,821 facts,
in-set alone 162/192, full-mix 146/192. Inherited-member
alias registration is now priced for direct and transitive
edges in DOM/Python/Go/Rust; the remaining unpriced forms
are Python builtin-base per-child member selection and
depth-3+ closure.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (25 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Gloss scope
expansion for the long tail per language; C signature leak
cleanup (2); Python private-base member coverage
(io.BytesIO::read). (3) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest decision
with the updated materials (eight-patch full-mix 146/192,
alone 162/192). (4) Reader A/B at large on HotpotQA after
quota reset (§12.20). (5) LongMemEval for supersession.

### 12.54 Cycle 54: Python private-base member coverage — public-module bounded form adopted (sealed fresh11 declaring reach 0/8 -> 4/8, in-set flat); full form rejected (fresh11 8/8, in-set alone 17/24 -> 16/24, _io text-surface displacement); patch A/B 59/160, paired n=29 (2026-12-12)

Roadmap: §12.53 next candidates (2) Python private-base
member coverage (io.BytesIO::read) and C signature leak
cleanup, plus (1) patch A/B quota. Private-base coverage
priced as the single change. No library change. Bench
additions: `queries_python_fresh11.tsv` (+ declaring form),
`cycle54_fresh_seal.log`, `cycle54_python_privbase.py`, the
priv54 pricing artifacts and cycle-54 logs, `cycle54_run.sh`,
the adopted Python patch, and the synced patch A/B
results/score. `cycle53_python_alias.py` gained a `SRC`
environment override (default unchanged; cycle-53
regeneration re-verified byte-identical). No push.

**Patch A/B progress.** 59/160 rows (+4 from §12.53): the Pi
runner is alive, was not restarted, and produced four rows
during this cycle between 429 patient sleeps; quota is still
saturated (TPD), so the symptom-pack reader measurement
remains deferred rather than competing with the headline
run. EMPTY rows stay six and stay recorded failures.
Headline paired n=29: applies raw 0/29 vs 0/29, strict
4/29 vs 0/29, gold contact 17/29 vs 15/29 (hybrid-pin vs
code-pin); scored paired-complete instances 24. No ranking
claim at this n. 21 headline rows remain of 80. Resolved
remains FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Python private-base coverage: bounded form adopted.**
The atomizer skips private classes entirely, so public
members declared only on a private base had no declaring
fact to alias: io.BytesIO.read (_io._BufferedIOBase),
argparse.ArgumentParser.add_argument
(argparse._ActionsContainer), ctypes.c_int.value
(_ctypes._SimpleCData), ipaddress.IPv4Network.hosts
(ipaddress._BaseNetwork). Enumeration: 55 private classes
are reachable as a base of an emitted public class (directly
or through another private class), 235 public non-dunder
member subjects. `cycle54_python_privbase.py` emits a class
kind fact (with bases, so the transitive alias walk can
traverse it) plus kind/signature member facts under
`module._Private::member`, no purpose facts, no spaced alias
for the never-written declaring subject; child-owner alias
registration is the adopted cycle-51/53 mechanism
(`cycle53_python_alias.py trans2` over the augmented
pre-inheritance patch). Sealed fresh11 (8 written-owner
queries: BytesIO.read, StringIO.read, BytesIO.close,
IPv4Network.hosts, ArgumentParser.add_argument, c_int.value,
mbox.get_message, Instruction.opname; declaring-gold
scoring, sha256 sealed before any variant was built): base
0/8 alone and in prod mix, precision 0.000 — the facts are
absent, not merely unaliased (facts-only without child
aliases reaches 1/8).

Full form (55 classes, +439 facts, 49,595 total, +768 alias
pairs): fresh11 0/8 -> 8/8 alone and in prod mix, precision
0.140/0.141, but in-set alone drops 17/24 -> 16/24
(precision 0.148 -> 0.146; prod mix flat 16/24, precision
0.131 -> 0.127). The lost query is the email-regex symptom
(re::findall), already missed in prod mix. Ablations isolate
the cause: the 72 _io facts alone reproduce the loss, the
367 non-_io facts alone are flat, blanking the declaring
spaced alias restores 17/24 in the facts-only form, and
dotted-only child aliases still drop it — the _io text
surface (TextIOWrapper/StringIO owner surface growth)
displaces the symptom pack. Rejected in full form, by the
same in-set-loss rule as §12.51/§12.53.

Bounded form (private classes defined in public modules
only; 43 classes, +308 facts, Python patch 49,464, +428
alias pairs; 12 private-module classes skipped: _io x4,
_ctypes x5, _ssl, _frozen_importlib_external,
email._policybase): fresh11 0/8 -> 4/8 alone and in prod mix
(hosts, add_argument, get_message, opname; the io/ctypes
cases stay absent), precision 0.101; in-set flat 17/24
alone (precision 0.148) and 16/24 in prod mix (precision
0.131, equal to base); production unchanged (15/16, 0.982
in prod mix, foreign 0/205); removal exact. Adopted:
`out-python-stdlib/facts.tsv` is the bounded patch,
regenerated byte-identically by `cycle54_python_privbase.py`
(from `out-python-stdlib-preinh51/`, writing
`out-python-stdlib-priv54pre/`) followed by
`cycle53_python_alias.py trans2` with `SRC` pointed at the
augmented patch. Claim scope: fresh11 is private-base cases
by construction, n=8; the gain is declaring-fact presence
for public-module private bases, not reader impact (quota);
io.BytesIO.read and the other private-module members remain
uncovered — the remaining middle form would need per-child
member selection or an owner-surface guard, unpriced, the
same open form as builtin-base registration (§12.53).

**Eight-patch full mix, adopted forms** (200,129 facts):
in-set alone 162/192 and full-mix 146/192, both unchanged
from §12.53 (full-mix TS 24/24, DOM 21/24, Rust 18/24,
Python 17/24, Go 15/24, Java 20/24, C++ 15/24, C 16/24 —
Go/C trade one query each against §12.53 at constant
total); production identical (15/16, 0.981, foreign
0/203); patch removal exact in every mix. All patches
remain available, not default co-ingest.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6); probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.53; production gold 15/16 prod-only
(0.991) and in the eight-patch full mix (0.981, foreign
0/203); patch removal exact in every mix; adopted Python
patch regenerates byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch full mix 200,129 facts,
in-set alone 162/192, full-mix 146/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (21 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Gloss scope
expansion for the long tail per language; C signature leak
cleanup (2); Python private-module member coverage
(io.BytesIO::read) via per-child member selection, and
depth-3+ alias closure — both unpriced. (3) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 146/192, alone 162/192). (4) Reader A/B at large
on HotpotQA after quota reset (§12.20). (5) LongMemEval
for supersession.

### 12.55 Cycle 55: per-child member selection adopted for Python private-module bases (sealed fresh12 declaring reach 0/8 -> 8/8, in-set flat; no-leaf ablation 16/24); patch A/B 60/160, paired n=30 (2026-12-12)

Roadmap: §12.54 next candidates (2) Python private-module
member coverage via per-child member selection, plus (1)
patch A/B quota. Per-child selection priced as the single
change. No library change. Bench additions:
`queries_python_fresh12.tsv` (+ declaring form),
`cycle55_fresh_seal.log`, `cycle55_python_childsel.py`, the
childsel55 pricing artifacts and cycle-55 logs,
`cycle55_run.sh`, the adopted Python patch, and the synced
patch A/B results/score. No push.

**Patch A/B progress.** 60/160 rows (+1 from §12.54): the Pi
runner is alive, was not restarted, and produced one row
during this cycle between 429 patient sleeps; quota is still
saturated (TPD 200,000 used), so the symptom-pack reader
measurement remains deferred rather than competing with the
headline run. EMPTY rows stay six and stay recorded
failures. Headline paired n=30: applies raw 0/30 vs 0/30,
strict 4/30 vs 0/30, gold contact 18/30 vs 16/30
(hybrid-pin vs code-pin); scored paired-complete instances
25. No ranking claim at this n. 20 headline rows remain of
80. Resolved remains FAIL_TO_PASS-only on the venv-feasible
slice with PASS_TO_PASS unchecked (§12.23 deviation;
django-12155 the one pass); no gold/test material ingested.

**Per-child member selection: leaf form adopted.** The open
form shared by private-module bases (§12.54), builtin bases
(§12.53) and depth-3+ closure is all-members x all-children
alias fanout: the cycle-54 full form added 596 dotted alias
pairs and displaced an in-set symptom pack, while its
noalias ablation was flat — the alias surface, not the
declaring facts, is the cost. Selection form, one rule set
for all three instances: register an inherited member for a
child only when (a) the child is a public written owner,
(b) the child is a leaf in the emitted class graph (concrete
written owners; an abstract base's members stay reachable
through its concrete descendants), and (c) the declaring
ancestor is the nearest one for that (child, member) — one
registration per pair, not one per declaring level. Priced
instance: the 12 private-module classes of §12.54.
`cycle55_python_childsel.py leaf` = cycle-54 bounded patch
+ 131 private-module declaring facts (byte-identical rows
from the cycle-54 full form, full-form alias fanout
stripped) + 262 selected pairs over 66 children (898 alias
entries; Python patch 49,595). Sealed fresh12 (8
private-module written-owner queries: BytesIO.write,
StringIO.write, TextIOWrapper.flush, BufferedRandom.read1,
c_float.value, SSLContext.load_cert_chain, Compat32.clone,
FileIO.write; declaring-gold scoring, sha256 sealed before
any variant was built): base 0/8 alone and in prod mix,
precision 0.000; leaf form 8/8 alone and in prod mix,
precision 0.109/0.114. Fresh11 (the §12.54 set) moves
4/8 -> 8/8 alone and in prod mix, precision 0.138: the
io/ctypes cases left uncovered by the bounded form are now
covered. In-set flat 17/24 alone (precision 0.148, equal to
base) and 16/24 in prod mix (precision 0.131 -> 0.127,
foreign 36/401 -> 27/412); production unchanged (15/16,
0.982 in prod mix, foreign 0/205); removal exact. Ablation
`public` (rules (a)+(c) only, 362 pairs): in-set alone
16/24, precision 0.146 — the leaf rule (b) is the active
ingredient, and dropping it reproduces the §12.54 full-form
loss at lower pair count. Adopted:
`out-python-stdlib/facts.tsv` is the leaf form, regenerated
byte-identically by `cycle55_python_childsel.py leaf` from
`out-python-stdlib-priv54pub/` (BASE override). Claim scope:
fresh12 is private-module cases by construction, n=8; the
gain is declaring-fact presence plus selected child-owner
registration for private-module bases, not reader impact
(quota); builtin-base and depth-3+ instances of the same
form are designed but unpriced — leaf/nearest selection may
behave differently where the child set is large and shallow
(builtin) rather than deep and narrow (io).

**Eight-patch full mix, adopted forms** (200,260 facts):
in-set alone 162/192 (unchanged from §12.54) and full-mix
147/192 (+1 from §12.54; full-mix TS 24/24, DOM 21/24,
Rust 18/24, Python 17/24, Go 15/24, Java 20/24, C++ 15/24,
C 17/24 — Python gains the one query); production
identical (15/16, 0.981, foreign 0/203); patch removal
exact in every mix. All patches remain available, not
default co-ingest.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6); probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.54; production gold 15/16 prod-only
(0.991) and in the eight-patch full mix (0.981, foreign
0/203); patch removal exact in every mix; adopted Python
patch regenerates byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch full mix 200,260 facts,
in-set alone 162/192, full-mix 147/192.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (20 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Per-child selection
priced on the builtin-base instance (leaf/nearest form vs
the §12.53 caps) and depth-3+ closure; gloss scope
expansion for the long tail per language; C signature leak
cleanup (2). (3) Coding corpus: HTML/CSS (MDN CC-BY-SA)
license decision held; default co-ingest decision with the
updated materials (eight-patch full-mix 147/192, alone
162/192). (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.56 Cycle 56: per-child selection priced on builtin-base (rejected, flooding persists) and depth-3+ closure (leaf form adopted); C signature residue cleaned (18 -> 0); patch A/B 64/160, paired n=32 (2026-12-12)

Roadmap: §12.55 next candidates (2) per-child selection on the
builtin-base instance and depth-3+ closure, C signature leak
cleanup, plus (1) patch A/B quota. Four forms predeclared in
`cycle56_python_childsel.py` before any variant was built, each
a single change on the adopted patch: builtin-leaf,
builtin-leafpub (public members only), depth3-leaf,
depth3-leafpub. Sealed fresh13 (8 builtin-base written owners:
Counter.keys, bool.bit_count, StackSummary.pop, ABCMeta.mro,
ZipImportError.name, ParseError.lineno, PermissionError
.strerror, stat_result.count), fresh14 (8 depth-3+ written
owners: ttk.Button.winfo_width, MIMEApplication.preamble,
ThreadingHTTPServer.service_actions, MMDF.popitem,
EpollSelector.get_key, HTTPError.writelines, CGIHandler
.os_environ, calendar.Day.name) and C fresh4 (ns_get16,
adjtimex, duplocale, usleep), sha256 in
`cycle56_fresh_seal.log` before any variant was built. No
library change. Bench additions: the three query sets (+
declaring forms), `cycle56_python_childsel.py`, the
bleaf56/bleafpub56/d3leaf56/d3leafpub56/clean56 pricing
artifacts, cycle-56 logs, `cycle56_run.sh`, the adopted
Python/C patches, `c_atomize.py` residue fixes, and the synced
patch A/B results/score. No push.

**Patch A/B progress.** 64/160 rows (+4 from §12.55): the Pi
runner is alive, was not restarted, and quota is still
saturated (rows trickle between 429 patient sleeps), so the
symptom-pack reader measurement remains deferred rather than
competing with the headline run. EMPTY rows stay six and stay
recorded failures. Headline paired n=32: applies raw 0/32 vs
0/32, strict 4/32 vs 0/32, gold contact 20/32 vs 18/32
(hybrid-pin vs code-pin); scored paired-complete instances
27. No ranking claim at this n. 16 headline rows remain of
80. Resolved remains FAIL_TO_PASS-only on the venv-feasible
slice with PASS_TO_PASS unchecked (§12.23 deviation;
django-12155 the one pass); no gold/test material ingested.

**Builtin-base per-child selection: rejected in both forms.**
Leaf/nearest/public-child selection over module-less declaring
ancestors is 5,231 pairs over 355 children (BaseException
2,089 via every exception leaf, int 1,122 via IntEnum/bool,
operator 715 via ast nodes, str 456, tuple 398, dict 89,
list 82, ...; +31,196 alias entries, facts unchanged
49,595). Sealed fresh13 declaring reach 3/8 -> 8/8 alone and
in prod mix, precision 0.035 -> 0.229/0.231. But in-set alone
17/24 -> 16/24 (precision 0.148 -> 0.147): the
collections.defaultdict named pack fills to 26 facts / 500
tokens with the dict member surface and the named query is
lost (str.index is gained), the §12.51/§12.53 flooding
mechanism unchanged — leaf selection does not shrink the
per-child surface of a leaf child like defaultdict, and the
damage was never fanout. Public-members-only (2,412 pairs)
is worse alone, 15/24 (precision 0.138), fresh13 still 8/8
(precision 0.246). Prod mix flat 16/24 in both. Builtin-base
alias registration is now rejected in every priced form
(unbounded §12.51, fanout cap and pair cap §12.53, leaf/
nearest and leaf/nearest-public here); the remaining middle
form would need member-level selection by written-form
frequency, for which no corpus exists in-tree. Builtin-base
written owners (Counter.keys, bool.bit_count, StrEnum.upper,
OrderedDict.get) stay unfixed by construction.

**Depth-3+ closure, leaf form: adopted.** Nearest declaring
ancestor a public module owner at distance >= 3, public leaf
children only: 8,003 pairs over 108 children (tkinter.Misc
6,597 — 60 widget leaves x the Misc surface —
email.message.Message 329, tkinter.Grid/Pack/Place/BaseWidget
172/129/129/129, socketserver.BaseServer 147, enum.Enum 138,
...; +33,640 alias entries, facts unchanged 49,595).
Sealed fresh14 declaring reach 7/8 -> 8/8 alone and in prod
mix (calendar.Day.name via enum.Enum), precision
0.095 -> 0.150/0.147, mean pack 440 -> 363 tokens. In-set
flat 17/24 alone (precision 0.148, identical miss set) and
16/24 in prod mix (precision 0.127, foreign 27/412 ->
23/405); production unchanged (15/16, 0.982 in prod mix,
foreign 0/205); removal exact. Public-members-only (7,675
pairs) measures the same in-set/prod and fresh14 8/8 at
precision 0.156, but with foreign 4/125 in prod mix against
0/128; the all-members leaf form is adopted as the exact
cycle-55 form. Adopted: `out-python-stdlib/facts.tsv` is the
depth3-leaf form, regenerated byte-identically by
`cycle56_python_childsel.py depth3-leaf` from
`out-python-stdlib-pred356/` (BASE override). Claim scope:
fresh14 is depth-3+ cases by construction, n=8, and base
already reached 7/8 by member-name matching; the gain is
declaring-fact presence plus pack precision for depth-3+
written owners, not reader impact (quota). Cost recorded:
alias surface +33,640 entries (facts.tsv 12.6MB -> 14.7MB),
and the eight-patch full mix below loses one Python point.

**C signature residue: cleaned.** The §12.53 audit residue
was 2 named leaks (ns_get16, adjtimex); a full-population
audit of the 1,558 signature facts found 18: the 2
enum-definition tails plus 16 preprocessor-continuation
tails (`|| defined(_XOPEN_SOURCE) ...` glued onto the return
type, e.g. duplocale, gethostbyname, memcpy). `c_atomize.py`
now skips backslash-continued directive lines and strips a
leading anonymous enum/struct/union definition block before
prototype matching. Regeneration from musl-src v1.2.5:
residue 18 -> 0, facts 10,807 -> 10,823 (+16 net: 17
declarations previously swallowed by glued directives
recovered — ns_rr, ns_class, ifaddr, ip_opts, group_req,
in_pktinfo, sigjmp_buf, stack_t, sigval, fpos_t kinds/
signatures among them — and one duplicate memcpy signature
removed by dedup). Sealed fresh4: reach 4/4 before and
after, precision 0.521 both, mean pack 108 -> 85 tokens
alone, 100 -> 76 in prod mix. In-set flat 23/24 alone
(precision 0.486 -> 0.484) and 22/24 in prod mix
(0.372 -> 0.370); production unchanged; removal exact.
Adopted on correctness of the signature text plus pack size,
as with the Rust cleanup (§12.53): `out-c-musl/facts.tsv` is
the cleaned form, regeneration byte-identical.

**Eight-patch full mix, adopted forms** (200,276 facts):
in-set alone 162/192 (unchanged from §12.55) and full-mix
145/192 (-2 from §12.55; full-mix TS 24/24, DOM 21/24, Rust
18/24, Python 16/24, Go 15/24, Java 20/24, C++ 15/24, C
16/24 — Python loses list.pop and C loses one point against
§12.55, both single marginal packs in the non-default
co-ingest mix; coding-mix Python is identical 17/24; C
coding-mix also moves 17/24 -> 16/24); production identical (15/16,
0.981, foreign 0/203); patch removal exact in every mix.
All patches remain available, not default co-ingest. The
full-mix cost is recorded against the fresh13/14 and
signature-correctness gains above; if default co-ingest is
ever adopted, this trade needs re-pricing at that budget.

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.55;
production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix; adopted Python/C patches regenerate
byte-identically. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch full mix 200,276 facts, in-set alone 162/192,
full-mix 145/192. Inherited-member alias registration is now
priced for direct, transitive, private-module and depth-3+
edges; builtin-base registration is rejected in all priced
forms.

**Next candidates**: (1) Patch A/B headline completion when
quota frees (16 headline rows remain of 80; EMPTY rows stay
recorded failures); then the cf_r450 freeze (§12.29), and
reader impact of the symptom packs. (2) Gloss scope
expansion for the long tail per language (self-authored,
scope stated, sealed fresh per language). (3) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 145/192, alone 162/192, full-mix trade recorded
above). (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.57 Cycle 57: Java long-tail purpose gloss adopted (174 self-authored, fresh9 2/8 -> 8/8, in-set flat) and common-core tranche 2 adopted (16 topics, fresh2 0/8 -> 7/8, in-set flat); patch A/B 65/160, paired n=32 (2026-12-12)

Roadmap: §12.56 next candidates (2) gloss scope expansion
for the long tail per language, plus (1) patch A/B quota.
Java chosen (277 glossed of 13,024 subjects, the thinnest
purpose surface relative to size among glossed languages
except C/C++). Sealed fresh9 (8 symptom queries inside the
declared tranche scope: CompletableFuture.supplyAsync,
CountDownLatch.await, BigDecimal.add, Files.mismatch,
Semaphore.acquire, AtomicInteger.incrementAndGet,
Path.normalize, Executors.newFixedThreadPool) and core
fresh2 (8 symptom queries: bellman-ford,
minimum-spanning-tree, segment-tree, optimistic-locking,
write-ahead-log, database-sharding, replication-lag,
merkle-tree), sha256 in `cycle57_fresh_seal.log` before any
gloss/core authoring. No library change. Bench additions:
the two query sets, `cycle57_java_gloss.py`, core tranche 2
in `core_atomize.py`, the gloss57/core57/pre57 pricing
artifacts, cycle-57 logs, `cycle57_run.sh`, the adopted
Java/core patches, and the synced patch A/B results/score.
No push.

**Patch A/B progress.** 65/160 rows (+1 from §12.56): the Pi
runner is alive, was not restarted, and quota is still
saturated (TPD 200,000 used in full; rows trickle between
429 patient sleeps of ~11-13 min), so the symptom-pack
reader measurement remains deferred rather than competing
with the headline run. The new row (seaborn-3069
hybrid-pin: diff present, raw applies false, strict
rejected, touches gold) is unpaired, so headline paired
n stays 32: applies raw 0/32 vs 0/32, strict 4/32 vs 0/32,
gold contact 20/32 vs 18/32 (hybrid-pin vs code-pin);
scored paired-complete instances 27. EMPTY rows stay six
and stay recorded failures. No ranking claim at this n.
15 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Java long-tail gloss: adopted.** `cycle57_java_gloss.py`
appends one self-authored `purpose` fact for each of 174
subjects (no external text copied or consulted), scope
stated in the script: concurrency basics
(Executors/ExecutorService, Future, CompletableFuture
core, CountDownLatch, CyclicBarrier, Semaphore,
ConcurrentHashMap, BlockingQueue, atomic counters,
TimeUnit), exact arithmetic (BigDecimal/BigInteger core),
the java.nio.file Files/Path remainder, zip checksums and
gzip streams, and the Duration/Instant remainder. Java
patch 28,506 -> 28,680 facts; glossed subjects 277 -> 451
of 13,024. Sealed fresh9 reach 2/8 -> 8/8 alone and in
prod mix, precision 0.013 -> 0.389 alone (0.011 -> 0.369
prod mix), mean pack 429 -> 194 tokens alone. In-set flat
22/24 alone (precision 0.181 -> 0.176, same miss set:
Collections.sort symptom, ArrayList null constraint) and
22/24 in prod mix; production unchanged (15/16, 0.982 in
prod mix, foreign 0/201); removal exact. Adopted:
`out-java-std/facts.tsv` is the gloss57 form, regenerated
byte-identically by `cycle57_java_gloss.py` from
`out-java-std-pregloss57/`. Claim scope: fresh9 targets
are inside the declared gloss scope by construction,
n=8; this prices purpose surface for the tranche, not
reader impact (quota) and not the remaining ~12,600
unglossed Java subjects.

**Common-core tranche 2: adopted.** 16 self-authored
topics added to `core_atomize.py` (bellman-ford,
minimum-spanning-tree, segment-tree, fenwick-tree, b-tree,
skip-list, edit-distance, knapsack-problem, rate-limiting,
optimistic-locking, write-ahead-log, database-sharding,
replication-lag, load-balancing, message-queue,
merkle-tree), each kind + 3-4 aspect facts, aliases are
alternative names only. Core patch 68 -> 84 topics,
272 -> 351 facts; the first 272 facts are byte-identical
to the pre-57 form. Sealed core fresh2 reach 0/8 -> 7/8
alone and in prod mix (optimistic-locking still misses:
empty pack, the gate does not fire on that phrasing),
precision 0.000 -> 0.952, mean pack 277 -> 40 tokens
alone. In-set flat 21/24 alone (precision 0.643 ->
0.612) and 22/24 in prod mix (0.629 -> 0.591);
production unchanged (15/16, 0.991, foreign 0/209);
removal exact. Adopted: `out-coding-core/facts.tsv` is
the tranche-2 form, regenerated byte-identically by
`core_atomize.py`. Claim scope: fresh2 subjects were
absent from the base patch by construction, so this
prices coverage+facts jointly for the 16 topics, not
retrieval over pre-existing subjects.

**Eight-patch full mix, adopted forms** (200,450 facts):
in-set alone 162/192 (unchanged from §12.56) and full-mix
146/192 (+1 from §12.56; full-mix TS 24/24, DOM 21/24,
Rust 18/24, Python 16/24, Go 15/24, Java 20/24, C++
15/24, C 17/24 — the C point returns, all other lines
identical; coding-mix C moves 16/24 -> 14/24, marginal
packs in the non-default co-ingest mix); production
identical (15/16, 0.981, foreign 0/203); patch removal
exact in every mix. All patches remain available, not
default co-ingest; if default co-ingest is ever adopted,
the mix trade needs re-pricing at that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.56; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix; adopted Java/core patches
regenerate byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch full mix 200,450 facts,
in-set alone 162/192, full-mix 146/192; Java glossed
subjects 451/13,024; common core 84 topics / 351 facts.

**Next candidates**: (1) Patch A/B headline completion
when quota frees (15 headline rows remain of 80; EMPTY
rows stay recorded failures); then the cf_r450 freeze
(§12.29), and reader impact of the symptom packs.
(2) Gloss scope expansion for the long tail, next
language C++ (385 glossed) or C (377), self-authored,
scope stated, sealed fresh per language; Java tranche 3
(security/text/net/reflect) likewise. (3) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 146/192, alone 162/192). (4) Reader A/B at large
on HotpotQA after quota reset (§12.20). (5) LongMemEval
for supersession.

### 12.58 Cycle 58: C++ long-tail purpose gloss adopted (200 self-authored, fresh8 0/8 -> 8/8, in-set flat) and common-core tranche 3 adopted (16 topics, fresh3 0/8 -> 8/8, in-set identical); patch A/B 65/160, paired n=32 (2026-12-12)

Roadmap: §12.57 next candidates (2) gloss scope expansion
for the long tail, next language C++ (385 glossed) or C
(377), plus (1) patch A/B quota. C++ chosen (385 glossed of
4,925 subjects). Sealed fresh8 (8 symptom queries inside the
declared tranche scope: atomic::fetch_add,
condition_variable::wait, filesystem::canonical,
priority_queue::top, span::subspan, bit_ceil,
adjacent_find, sample) and core fresh3 (8 symptom queries:
floyd-warshall, strongly-connected-components,
kmp-string-matching, hyperloglog, reservoir-sampling,
event-sourcing, vector-clock, raft-consensus), sha256 in
`cycle58_fresh_seal.log` before any gloss/core authoring.
No library change. Bench additions: the two query sets,
`cycle58_cpp_gloss.py`, core tranche 3 in `core_atomize.py`,
the gloss58/core58/pre58 pricing artifacts, cycle-58 logs,
`cycle58_run.sh`, and the adopted C++/core patches. No push.

**Patch A/B progress.** 65/160 rows (unchanged from §12.57):
the Pi runner is alive, was not restarted, and quota is
still saturated (TPD 200,000 used in full; the runner is in
a 429 patient sleep), so the symptom-pack reader measurement
remains deferred rather than competing with the headline
run. Headline paired n stays 32: applies raw 0/32 vs 0/32,
strict 4/32 vs 0/32, gold contact 20/32 vs 18/32 (hybrid-pin
vs code-pin); scored paired-complete instances 27 (score
file re-derived byte-identically this cycle). EMPTY rows
stay six and stay recorded failures. No ranking claim at
this n. 15 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**C++ long-tail gloss: adopted.** `cycle58_cpp_gloss.py`
appends one self-authored `purpose` fact for each of 200
subjects (no external text copied or consulted), scope
stated in the script: the algorithms remainder (search/copy/
partition/heap/set ops, numeric scans), bit operations, the
container-adapter and set/list/forward_list/unordered_set
member remainder, atomic and condition-variable members plus
shared-mutex/latch/barrier/semaphore basics, the filesystem
remainder, and span/any/variant members. C++ patch 13,510
-> 13,710 facts; glossed subjects 385 -> 585 of 4,925.
Sealed fresh8 reach 0/8 -> 8/8 alone and in prod mix,
precision 0.000 -> 0.239 alone (0.000 -> 0.214 prod mix),
mean pack 236 -> 179 tokens alone. In-set flat 19/24 alone
(precision 0.230 -> 0.229, same miss set) and 20/24 in prod
mix; production unchanged (15/16, 0.988 in prod mix,
foreign 0/206); removal exact. Adopted:
`out-cpp-stdlib/facts.tsv` is the gloss58 form, regenerated
byte-identically by `cycle58_cpp_gloss.py` from
`out-cpp-stdlib-pregloss58/`. Claim scope: fresh8 targets
are inside the declared gloss scope by construction, n=8;
this prices purpose surface for the tranche, not reader
impact (quota) and not the remaining ~4,340 unglossed C++
subjects.

**Common-core tranche 3: adopted.** 16 self-authored topics
added to `core_atomize.py` (floyd-warshall,
strongly-connected-components, kmp-string-matching,
red-black-tree, count-min-sketch, hyperloglog,
reservoir-sampling, event-sourcing, vector-clock,
gossip-protocol, raft-consensus, two-phase-commit,
saga-pattern, backpressure, tcp-three-way-handshake,
dns-resolution), each kind + 3-4 aspect facts, aliases are
alternative names only. Core patch 84 -> 100 topics, 351 ->
431 facts; the first 351 facts are byte-identical to the
pre-58 form. Sealed core fresh3 reach 0/8 -> 8/8 alone and
in prod mix, precision 0.000 -> 1.000 alone (0.958 prod
mix), mean pack 260 -> 35 tokens alone. In-set identical
21/24 alone (precision 0.612) and 22/24 in prod mix
(0.591); production unchanged (15/16, 0.991, foreign
0/209); removal exact. Adopted: `out-coding-core/facts.tsv`
is the tranche-3 form, regenerated byte-identically by
`core_atomize.py`. Claim scope: fresh3 subjects were absent
from the base patch by construction, so this prices
coverage+facts jointly for the 16 topics, not retrieval
over pre-existing subjects.

**Eight-patch full mix, adopted forms** (200,650 facts):
in-set alone 162/192 (unchanged from §12.57) and full-mix
145/192 (-1 from §12.57; full-mix TS 24/24, DOM 21/24,
Rust 18/24, Python 16/24, Go 15/24, Java 20/24, C++
15/24, C 16/24 — the C point moves back, all other lines
identical; coding-mix C moves 14/24 -> 16/24, marginal
packs in the non-default co-ingest mix); production
identical (15/16, 0.981, foreign 0/203); patch removal
exact in every mix. All patches remain available, not
default co-ingest; if default co-ingest is ever adopted,
the mix trade needs re-pricing at that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.57; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix; adopted C++/core patches
regenerate byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch full mix 200,650 facts,
in-set alone 162/192, full-mix 145/192; C++ glossed
subjects 585/4,925; common core 100 topics / 431 facts.

**Next candidates**: (1) Patch A/B headline completion
when quota frees (15 headline rows remain of 80; EMPTY
rows stay recorded failures); then the cf_r450 freeze
(§12.29), and reader impact of the symptom packs.
(2) Gloss scope expansion for the long tail, next
language C (377 glossed), self-authored, scope stated,
sealed fresh; Java tranche 3 (security/text/net/reflect)
likewise. (3) Coding corpus: HTML/CSS (MDN CC-BY-SA)
license decision held; default co-ingest decision with
the updated materials (eight-patch full-mix 145/192,
alone 162/192). (4) Reader A/B at large on HotpotQA after
quota reset (§12.20). (5) LongMemEval for supersession.

### 12.59 Cycle 59: C long-tail purpose gloss adopted (209 self-authored, fresh5 1/8 -> 8/8, in-set reach flat, precision cost recorded) and common-core tranche 4 adopted (16 topics, fresh4 0/8 -> 8/8, in-set reach flat); patch A/B 68/160, paired n=34 (2026-12-12)

Roadmap: §12.58 next candidates (2) gloss scope expansion,
next language C (377 glossed) or Java tranche 3, plus (1)
patch A/B quota. C chosen: the tranche cycle 46 explicitly
left out (pthread, sockets, mmap). Sealed fresh5 (8 symptom
queries inside the declared tranche scope:
pthread_cond_wait, epoll_wait, mmap, pthread_create, accept,
dlopen, inotify_add_watch, sendfile) and core fresh4 (8
symptom queries: aho-corasick, tcp-congestion-control, csrf,
password-hashing, suffix-array, copy-on-write, tls-handshake,
sql-injection), sha256 in `cycle59_fresh_seal.log` before any
gloss/core authoring. No library change. Bench additions:
the two query sets, `cycle59_c_gloss.py`, core tranche 4 in
`core_atomize.py`, the gloss59/core59/pre59 pricing
artifacts, cycle-59 logs, `cycle59_run.sh`, and the adopted
C/core patches. No push.

**Patch A/B progress.** 65/160 -> 68/160 rows: the Pi runner
is alive, was not restarted, and TPD quota is still
saturated (200,000 used in full), but the sliding window now
admits roughly one row per 12-minute 429 patient sleep, so
the headline is trickling rather than stalled. The
symptom-pack reader measurement remains deferred rather
than competing with the headline run. Headline paired n
32 -> 34 (EMPTY rows counted as recorded failures, six in
total): applies raw 0/34 vs 0/34, strict 4/34 vs 0/34, gold
contact 22/34 vs 20/34 (hybrid-pin vs code-pin); scored
paired-complete instances 29. No ranking claim at this n.
12 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**C long-tail gloss: adopted, with a recorded precision
cost.** `cycle59_c_gloss.py` appends one self-authored
`purpose` fact for each of 209 subjects (no external text
copied or consulted), scope stated in the script: pthread
core (create/join/mutex/cond/rwlock/once/keys/spin/barrier/
cancellation/attributes), sockets plus netdb and arpa/inet
conversion, sys/mman, poll/epoll/eventfd/timerfd/inotify,
POSIX semaphores and message queues, aio, dlfcn, signal
remainder, posix_spawn basics, scatter-gather and zero-copy
I/O, and regex/search/glob/fnmatch/iconv. C patch 10,823 ->
11,032 facts; glossed subjects 377 -> 586 of 8,855. Sealed
fresh5 reach 1/8 -> 8/8 alone and in prod mix, precision
0.030 -> 0.635 alone (0.030 -> 0.507 prod mix), mean pack
170 -> 57 tokens alone. In-set reach flat 23/24 alone (same
miss: rand constraint) but precision 0.484 -> 0.405 and mean
pack 136 -> 162 tokens; prod mix 22/24 -> 21/24 (the rand
constraint pack flips to empty at the gate). A bounded
ablation dropping the 19 search/regex/glob/fnmatch/iconv
glosses recovered precision only to 0.429 with prod mix
still 21/24, so the dilution is broad — new purpose facts
with generic vocabulary (memory, file, thread) enter packs
for the generic in-set queries — and the bounded form was
rejected in favour of full coverage. Production unchanged
(15/16, 0.991 in prod mix, foreign 0/210); removal exact.
Adopted on reach grounds: fresh +7, alone reach flat,
eight-patch full-mix +1 (below), production identical; the
precision/pack cost is recorded here rather than hidden,
and packs stay far under the 500 budget. `out-c-musl/
facts.tsv` is the gloss59 form, regenerated byte-identically
by `cycle59_c_gloss.py` from `out-c-musl-pregloss59/`. Claim
scope: fresh5 targets are inside the declared gloss scope
by construction, n=8; this prices purpose surface for the
tranche, not reader impact (quota) and not the remaining
~8,270 unglossed C subjects.

**Common-core tranche 4: adopted.** 16 self-authored topics
added to `core_atomize.py` (aho-corasick, suffix-array,
radix-sort, avl-tree, copy-on-write, virtual-memory,
tcp-congestion-control, tls-handshake, http-caching, csrf,
sql-injection, cross-site-scripting, password-hashing,
public-key-cryptography, digital-signature, oauth2), each
kind + 4 aspect facts, aliases are alternative names only.
Core patch 100 -> 116 topics, 431 -> 511 facts; the first
431 facts are byte-identical to the pre-59 form. Sealed
core fresh4 reach 0/8 -> 8/8 alone and in prod mix,
precision 0.000 -> 0.938 alone (0.875 prod mix), mean pack
362 -> 37 tokens alone. In-set reach flat 21/24 alone and
22/24 in prod mix, precision 0.602 -> 0.555 alone (same
dilution pattern as the C gloss); production unchanged
(15/16, 0.991, foreign 0/209); removal exact. Adopted:
`out-coding-core/facts.tsv` is the tranche-4 form,
regenerated byte-identically by `core_atomize.py`. Claim
scope: fresh4 subjects were absent from the base patch by
construction, so this prices coverage+facts jointly for the
16 topics, not retrieval over pre-existing subjects.

**Eight-patch full mix, adopted forms** (200,859 facts):
in-set alone 162/192 (unchanged from §12.58) and full-mix
146/192 (+1 from §12.58; full-mix TS 24/24, DOM 21/24,
Rust 18/24, Python 16/24, Go 15/24, Java 20/24, C++ 15/24,
C 17/24 — the C point moves up, all other lines identical;
coding-mix C 17/24); production identical (15/16, 0.981,
foreign 0/203); patch removal exact in every mix. All
patches remain available, not default co-ingest; if default
co-ingest is ever adopted, the mix trade needs re-pricing at
that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.58;
production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix; adopted C/core patches regenerate
byte-identically. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch full mix 200,859 facts, in-set alone 162/192,
full-mix 146/192; C glossed subjects 586/8,855; common core
116 topics / 511 facts.

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (12 headline rows remain of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Gloss scope
expansion for the long tail, next Java tranche 3
(security/text/net/reflect), self-authored, scope stated,
sealed fresh; C remainder (math/complex/tgmath variants,
wchar, termios, sched) likewise. (3) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 146/192, alone 162/192). (4) Reader A/B at large
on HotpotQA after quota reset (§12.20). (5) LongMemEval
for supersession.

### 12.60 Cycle 60: Java tranche 3 purpose gloss adopted in bounded form (160 self-authored, fresh10 2/8 -> 7/8, in-set flat; reflect tranche of 31 rejected, in-set alone 22/24 -> 18/24) and common-core tranche 5 adopted (16 topics, fresh5 0/8 -> 8/8, in-set reach flat); patch A/B 70/160, paired n=35 (2026-12-12)

Roadmap: §12.59 next candidates (2) gloss scope expansion,
Java tranche 3 (security/text/net/reflect), plus (1) patch
A/B quota. Sealed fresh10 (8 symptom queries inside the
declared tranche scope: MessageDigest::digest,
Cipher::doFinal, NumberFormat::getCurrencyInstance,
URLEncoder::encode, ServerSocket::accept, Method::invoke,
SecureRandom::nextBytes, Collator::compare) and core fresh5
(8 symptom queries: circular-buffer, inverted-index,
pagerank, garbage-collection, thread-pool,
symmetric-encryption, base64-encoding, b-plus-tree), sha256
in `cycle60_fresh_seal.log` before any gloss/core authoring.
No library change. Bench additions: the two query sets,
`cycle60_java_gloss.py`, core tranche 5 in `core_atomize.py`,
the gloss60/core60/pre60 pricing artifacts including the
package-group ablations, cycle-60 logs, `cycle60_run.sh`,
and the adopted Java/core patches. No push.

**Patch A/B progress.** 68/160 -> 70/160 rows: the Pi runner
is alive, was not restarted, and TPD quota is still
saturated (200,000 used in full) with the sliding window
admitting roughly one row per 12-minute 429 patient sleep,
so the headline is still trickling rather than stalled.
The symptom-pack reader measurement remains deferred rather
than competing with the headline run. Headline paired n
34 -> 35 (EMPTY rows counted as recorded failures, six in
total): applies raw 0/35 vs 0/35, strict 4/35 vs 0/35, gold
contact 23/35 vs 21/35 (hybrid-pin vs code-pin); scored
paired-complete instances 30. No ranking claim at this n.
10 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Java tranche 3 gloss: adopted in bounded form; the
reflect tranche is rejected.** `cycle60_java_gloss.py`
appends one self-authored `purpose` fact per subject (no
external text copied or consulted), scope stated in the
script: java.security core (digests, secure random, key
pairs/factories, signatures, key stores, X.509 basics),
javax.crypto core (cipher, MAC, key generation, PBKDF2
specs), java.text (number/currency/percent and date
formatting, collation, message format, break iteration,
normalization), and java.net core (form encoding, URI/URL
remainder, address resolution, TCP/UDP sockets, HTTP
connections, network interfaces). The full authored form
also carried 31 java.lang.reflect entries (191 gloss total):
sealed fresh10 reach 2/8 -> 8/8 alone, but in-set alone
reach fell 22/24 -> 18/24 (new misses String.length,
random whole number, file presence, List.of modifiable),
while prod-mix in-set stayed 22/24. Package-group
ablations localized the harm entirely to the reflect
entries: dropping security/crypto, text, or net each left
in-set alone at 18/24, dropping reflect restored 22/24;
dropping only Method/Field entries still left 18/24, so
the harm is not one generic owner name. The reflect
tranche was therefore rejected as a package and removed
from the script (keeping only the fresh-target
Method::invoke entry priced 8/8 fresh with in-set flat,
but selecting exactly the sealed target would be
cherry-picking, so it was not adopted). Adopted bounded
form: 160 gloss, Java patch 28,680 -> 28,840 facts;
glossed subjects 451 -> 611 of 13,024. Sealed fresh10
reach 2/8 -> 7/8 alone and in prod mix (the remaining
miss is the rejected reflect target), precision
0.017 -> 0.349 alone (0.018 -> 0.356 prod mix), mean pack
494 -> 282 tokens alone. In-set reach flat 22/24 alone
and in prod mix, precision 0.176 -> 0.174 alone, mean
pack 263 -> 259 tokens; production unchanged (15/16,
0.982 in prod mix, foreign 0/201); removal exact.
`out-java-std/facts.tsv` is the gloss60 bounded form,
regenerated byte-identically by `cycle60_java_gloss.py`
from `out-java-std-pregloss60/`. Claim scope: fresh10
targets are inside the declared gloss scope by
construction, n=8, and one target sits in the rejected
reflect tranche; this prices purpose surface for the
adopted scope, not reader impact (quota), not reflect
coverage, and not the remaining ~12,400 unglossed Java
subjects. Why reflect gloss displaces unrelated in-set
gold alone but not in prod mix is unmeasured; the
mechanism is a candidate for a later cycle, not claimed
here.

**Common-core tranche 5: adopted.** 16 self-authored topics
added to `core_atomize.py` (circular-buffer, cuckoo-hashing,
b-plus-tree, log-structured-merge-tree, inverted-index,
tf-idf, pagerank, kruskal-algorithm, counting-sort,
insertion-sort, garbage-collection,
just-in-time-compilation, thread-pool, actor-model,
symmetric-encryption, base64-encoding), each kind + 4
aspect facts, aliases are alternative names only. Core
patch 116 -> 132 topics, 511 -> 591 facts; the first 511
facts are byte-identical to the pre-60 form. Sealed core
fresh5 reach 0/8 -> 8/8 alone and in prod mix, precision
0.000 -> 0.779 alone (0.762 prod mix), mean pack
478 -> 117 tokens alone. In-set reach flat 21/24 alone
and 22/24 in prod mix, precision 0.555 -> 0.466 alone
(the same dilution pattern as tranches 3-4), mean pack
153 -> 208 tokens alone; production unchanged (15/16,
0.991, foreign 0/209); removal exact. Adopted:
`out-coding-core/facts.tsv` is the tranche-5 form,
regenerated byte-identically by `core_atomize.py`. Claim
scope: fresh5 subjects were absent from the base patch by
construction, so this prices coverage+facts jointly for
the 16 topics, not retrieval over pre-existing subjects.

**Eight-patch full mix, adopted forms** (201,019 facts):
in-set alone 162/192 (unchanged from §12.59) and full-mix
144/192 (-2 from §12.59; full-mix TS 24/24, DOM 21/24,
Rust 18/24, Python 16/24, Go 15/24, Java 20/24, C++ 15/24,
C 15/24 — the C line drops two, malloc/memcpy named
queries flipping to miss in the eight-patch mix, all other
lines identical; coding-mix 147/192, C 16/24); production
identical (15/16, 0.981, foreign 0/203); patch removal
exact in every mix. The C drop does not reproduce
pairwise: Java+C two-patch mix prices C at 16/24 both
before and after gloss60, so the -2 is a multi-patch
interaction at the 500 budget, recorded here as the
co-ingest price of the adopted gloss rather than hidden.
All patches remain available, not default co-ingest; if
default co-ingest is ever adopted, the mix trade needs
re-pricing at that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.59; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix; adopted Java/core patches
regenerate byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch full mix 201,019 facts,
in-set alone 162/192, full-mix 144/192; Java glossed
subjects 611/13,024; common core 132 topics / 591 facts.

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (10 headline rows remain of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Gloss scope
expansion for the long tail, next C remainder
(math/complex/tgmath variants, wchar, termios, sched) or
Java reflect re-priced with a mechanism hypothesis for
the alone-only displacement, self-authored, scope stated,
sealed fresh. (3) Coding corpus: HTML/CSS (MDN CC-BY-SA)
license decision held; default co-ingest decision with
the updated materials (eight-patch full-mix 144/192,
alone 162/192). (4) Reader A/B at large on HotpotQA after
quota reset (§12.20). (5) LongMemEval for supersession.

### 12.61 Cycle 61: C remainder gloss rejected (415 self-authored/derived, fresh6 0/8 -> 8/8 but in-set alone 23/24 -> 21/24 and prod mix 21/24 -> 20/24 in every bounded form), common-core tranche 6 adopted (16 topics, fresh6 0/8 -> 8/8, prod-mix in-set flat, alone -1 recorded); patch A/B 71/160, paired n=35 (2026-12-12)

Roadmap: §12.60 next candidates (2) gloss scope expansion,
C remainder (math/complex/tgmath variants, wchar, termios,
sched), plus (1) patch A/B quota, and core tranche 6.
Sealed fresh6 sets (8 C symptom queries inside the declared
tranche scope: cfmakeraw, sched_setaffinity, sched_yield,
cabs, conj, mbsnrtowcs, wcwidth, hypotf; 8 core symptom
queries: priority-queue, huffman-coding, diffie-hellman,
websocket, memory-paging, file-descriptor, context-switch,
cpu-cache), sha256 in `cycle61_fresh_seal.log` before any
gloss/core authoring. No library change. Bench additions:
the two query sets, `cycle61_c_gloss.py`, core tranche 6 in
`core_atomize.py`, the gloss61/core61 pricing artifacts
including area ablations, cycle-61 logs, `cycle61_run.sh`.
No push.

**Patch A/B progress.** 70/160 -> 71/160 rows: the Pi runner
is alive, was not restarted, and TPD quota is still
saturated (200,000/day) with the sliding window admitting
roughly one row per 11-13-minute 429 patient sleep, so the
headline is still trickling rather than stalled. The
symptom-pack reader measurement remains deferred rather
than competing with the headline run. Headline paired n
stays 35 (the 71st row is an unpaired hybrid-pin row;
EMPTY rows counted as recorded failures, six in total):
applies raw 0/35 vs 0/35, strict 4/35 vs 0/35, gold
contact 23/35 vs 21/35 (hybrid-pin vs code-pin); scored
65, paired-complete instances 30. No ranking claim at
this n. 9 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**C remainder gloss: rejected.** `cycle61_c_gloss.py`
appends one self-authored `purpose` fact per subject (no
external text copied or consulted), scope stated in the
script: function subjects only in math (float/long-double
variants and remainder), complex, tgmath type-generic
forms, wchar remainder plus wctype, termios, and sched
(CPU sets, scheduling, namespaces); constants and types
(FP_*, M_*, CLONE_*, SCHED_*, cc_t, cpu_set_t, ...) stay
unglossed. 415 gloss (136 explicitly authored base
functions + 279 derived variants reusing the base gloss
with a stated precision/form suffix: f/l, _unlocked, _l
locale, CPU_*_S, tgmath type-generic), C patch would go
11,032 -> 11,447 facts, glossed subjects 586 -> 1,001 of
8,855. Sealed fresh6 reach 0/8 -> 8/8 alone and in prod
mix, precision 0.000 -> 0.436 alone, mean pack 152 -> 140
tokens; production unchanged (15/16, 0.991, foreign
0/209); removal exact. But in-set reach fell 23/24 ->
21/24 alone (new misses: strlen symptom, rand constraint)
and 21/24 -> 20/24 in prod mix, precision 0.405 -> 0.387
alone. Unlike the Java reflect tranche (§12.60), the harm
does not localize: dropping any single area (math,
complex, tgmath, wchar, wctype, termios) left in-set
alone at 21/24, dropping sched recovered only to 22/24;
authored-only (136), no-derived-math/tgmath (226),
no-wchar/wctype (330), no-wchar/wctype/sched (295), and
termios+sched+complex-only (119) forms all priced
21-22/24 alone and 20/24 in prod mix. No bounded form
recovers the base reach, so the tranche is rejected as a
whole and `out-c-musl/facts.tsv` stays the gloss59 form;
the script and pricing artifacts are kept for a future
mechanism cycle. Claim scope: fresh6 targets are inside
the declared gloss scope by construction, n=8; this
prices purpose surface for the tranche, not reader
impact (quota). The broad-dilution pattern (generic
vocabulary in new purpose facts displacing in-set gold,
cf. §12.59/§12.60) now costs reach, not only precision,
at this tranche size; why is unmeasured.

**Common-core tranche 6: adopted.** 16 self-authored
topics added to `core_atomize.py` (priority-queue, deque,
quickselect, huffman-coding, run-length-encoding,
diffie-hellman, hmac, websocket, remote-procedure-call,
container, hypervisor, memory-paging, file-descriptor,
system-call, context-switch, cpu-cache), each kind + 4
aspect facts, aliases are alternative names only. Core
patch 132 -> 148 topics, 591 -> 671 facts; the first 591
facts are byte-identical to the pre-61 form. Sealed core
fresh6 reach 0/8 -> 8/8 alone and in prod mix, precision
0.000 -> 0.675 alone (0.625 prod mix), mean pack 441 ->
85 tokens alone. In-set reach 21/24 -> 20/24 alone (the
observer-pattern symptom flips to miss, pack 483 tokens)
but flat 22/24 in prod mix, precision 0.466 -> 0.426
alone; production unchanged (15/16, 0.991, foreign
0/209); removal exact. Half-tranche ablations localize
the alone displacement to the first eight topics, but
dropping websocket (or websocket+hmac+diffie-hellman)
does not recover it, so it is the same broad dilution,
not one topic. Adopted on reach grounds: fresh +8,
prod-mix in-set flat, production identical; the alone
-1 and precision cost are recorded here rather than
hidden. This is the line against the C tranche above,
which also lost prod-mix reach. `out-coding-core/
facts.tsv` is the tranche-6 form, regenerated
byte-identically by `core_atomize.py`. Claim scope:
fresh6 subjects were absent from the base patch by
construction, so this prices coverage+facts jointly for
the 16 topics, not retrieval over pre-existing subjects.

**Eight-patch full mix, adopted forms** (201,019 facts,
unchanged from §12.60 since the C tranche was rejected
and core is not in the eight): identical to §12.60 except ingest
timing lines; in-set alone 162/192, full-mix 144/192;
production identical (15/16, 0.981, foreign 0/203);
patch removal exact in every mix. All patches remain
available, not default co-ingest; if default co-ingest
is ever adopted, the mix trade needs re-pricing at that
budget (§12.56).

**Invariants.** Library source unchanged. Test suite
126/126 (114+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.60; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix; adopted core patch
regenerates byte-identically; C patch unchanged (gloss59
form, 11,032 facts, glossed subjects 586/8,855). Corpus
totals: eight available coding patches (plus WebWorker
and common core, also available), eight-patch full mix
201,019 facts, in-set alone 162/192, full-mix 144/192;
common core 148 topics / 671 facts.

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (9 headline rows remain of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Dilution
mechanism: gloss/core additions now cost in-set reach
(C remainder rejected, core alone -1, Java reflect
rejected §12.60) — a mechanism hypothesis and pricing
(e.g. purpose-fact scoring weight, owner caps) before
further gloss tranches; Java reflect and C remainder
re-price under it. (3) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest
decision with the updated materials (eight-patch
full-mix 144/192, alone 162/192). (4) Reader A/B at
large on HotpotQA after quota reset (§12.20).
(5) LongMemEval for supersession.

### 12.62 Cycle 62: dilution mechanism — code-shaped short-token drop adopted (full content-only and ungated forms rejected), C remainder gloss and Java reflect gloss adopted under it; patch A/B 73/160, paired n=36 (2026-12-12)

Roadmap: §12.61 next candidates (2) dilution mechanism
before further gloss tranches, with the Java reflect and C
remainder tranches re-priced under it, plus (1) patch A/B
quota. Sealed fresh sets before any mechanism run:
`queries_c_fresh7.tsv` (8 symptom queries inside the
cycle-61 C gloss scope: unshare, sched_getcpu, cpow,
tcgetattr, tcdrain, iswalpha, towlower, cbrtf) and
`queries_java_fresh11.tsv` (8 symptom queries inside the
reflect scope: Constructor::newInstance, Field::get,
Field::set, Array::newInstance, Modifier::isPublic,
Proxy::newProxyInstance, Method::getParameterTypes,
Array::getLength), sha256 in `cycle62_fresh_seal.log`.
Library change: `src/retrieve.rs` seed-query filter plus
one unit test. Bench additions: the two query sets,
`cycle62_java_reflect.py`, cycle-62 pricing logs,
`cycle62_run.sh`, and the adopted C/Java patches. No push.

**Patch A/B progress.** 71/160 -> 73/160 rows: the Pi
runner is alive, was not restarted, and TPD quota is still
saturated with the sliding window admitting roughly one
row per 12-minute 429 patient sleep, so the headline is
still trickling rather than stalled. The symptom-pack
reader measurement remains deferred rather than competing
with the headline run. Headline paired n 35 -> 36 (EMPTY
rows counted as recorded failures, six in total): applies
raw 0/36 vs 0/36, strict 4/36 vs 0/36, gold contact
23/36 vs 21/36 (hybrid-pin vs code-pin); scored 67,
paired-complete instances 31. No ranking claim at this n.
7 headline rows remain of 80. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Diagnosis.** The §12.59-§12.61 dilution losses are not
budget exhaustion: the displaced packs sit well under 500
tokens (C strlen symptom 12 facts / 247 tokens, exit named
8 / 149). The ranking score sums surprisal over every
shared token, including closed-class function words and
one-character Latin tokens, while the relevance gate
deliberately ignores the ranking score for exactly that
reason. Junk tops price the pack's relative floor:
`cpio::C_ISVTX` tops the exit query matching only
"C"/"is"/"a"/"in", `stropts::I_FIND` enters the strlen
pack matching "I"; each gloss tranche then accumulates
mid-band purpose facts sharing generic vocabulary until
gold falls under the floor or the marginal-gain cut. A
purpose-fact weight cannot reorder purpose against
purpose, and owner caps were priced and rejected in
§12.32, so the mechanism priced here removes the junk-top
currency from seed scoring.

**Mechanism pricing, three forms** (`BABELEA_CONTENT_SCORE`,
same binary). Mode 1, full content-only seed query (the
gate's `is_content_token` classification): C base alone
23/24 -> 24/24 and C gloss61 alone 21/24 -> 23/24, but
eight-patch in-set alone 162/192 -> 155/192 (six patches
lose, Java 22 -> 20) while full-mix gains 144 -> 148;
rejected. Mode 2, drop only sub-two-character non-CJK
query tokens, keep function words: alone 162/192 flat
(Python +1, Go -1), coding-mix 147 flat, full-mix
144 -> 145, C gloss61 alone 21 -> 23 (= base), Java flat
22/24, core alone 20 -> 21 but prod-mix 22 -> 20; but
HotpotQA small both-covered falls 20/48/67 -> 16/47/66
at budgets 100/250/500, because one-character tokens are
meaningful in prose questions; rejected ungated. Mode 3,
the mode-2 drop gated on code-shaped seeds (the §12.40 /
§12.43 discriminator, seed code fraction >= 0.5): coding
numbers identical to mode 2, production gold and packs
identical to the pre-62 lines (15/16, 0.991 prod-only,
0.981 and foreign 0/203 full-mix), core in-set identical
to pre-62 (20/24 alone, 22/24 prod-mix), HotpotQA small
pack export byte-identical to pre-62 (20/48/67), probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.61. **Mode 3 adopted as the default**;
`BABELEA_CONTENT_SCORE=0` reproduces the pre-62 ranking,
modes 1/2 remain for same-binary measurement. Claim
scope: the gate reads the first retrieval's seed shape,
so a code query whose first seeds are not code-shaped
keeps the old ranking; that population is unmeasured.
The mechanism prices pack reach, not reader impact
(quota).

**C remainder gloss: adopted under the mechanism.** The
§12.61 tranche (415 gloss, `cycle61_c_gloss.py`, now
defaulting to the gloss59 pre-form) re-priced: in-set
alone 23/24, flat against the gloss59 base under the
mechanism (21/24 without it), precision 0.439 vs base
0.548; prod-mix 23/24 against base 24/24, the -1 recorded
rather than hidden (the mirror of the core tranche-6
alone -1, §12.61); sealed fresh6 8/8 alone and in prod
mix, sealed fresh7 2/8 -> 8/8 alone and in prod mix;
production unchanged (15/16, 0.991, foreign 0/209);
removal exact. Adopted on reach grounds: fresh +14 over
the two sealed sets, alone flat, one prod-mix point
recorded. C patch 11,032 -> 11,447 facts, glossed
subjects 586 -> 1,001 of 8,855; `out-c-musl/facts.tsv`
is the gloss61 form, regenerated byte-identically.

**Java reflect gloss: adopted under the mechanism.** The
cycle-60 reflect text was not retained, so
`cycle62_java_reflect.py` re-authors 31 self-authored
gloss over the same declared scope (methods, fields,
constructors, reflective arrays, modifiers, dynamic
proxies, accessible-object access control; no external
text); it is not the cycle-60 text and no claim is made
that the two price identically. In-set alone 22/24 flat
(18/24 in cycle 60 without the mechanism), precision
0.181 -> 0.184, prod-mix 22/24 flat; sealed fresh11
1/8 -> 8/8 alone, 7/8 in prod mix; fresh10 7/8 -> 8/8
(the Method::invoke target recovered); production
unchanged; removal exact. Java patch 28,840 -> 28,871
facts, glossed subjects 611 -> 642 of 13,024;
`out-java-std/facts.tsv` is the reflect62 form,
regenerated byte-identically from the gloss60 pre-form.

**Eight-patch full mix, adopted forms** (201,465 facts):
in-set alone 162/192 (TS 24, DOM 21, Rust 19, Python 18,
Go 16, Java 22, C++ 19, C 23), coding-mix 147/192,
full-mix 145/192 (+1 from §12.61; TS 24, DOM 21, Rust 18,
Python 16, Go 15, Java 20, C++ 15, C 16); production
identical (15/16, 0.981, foreign 0/203); patch removal
exact in every mix, final counts equal prod-only. All
patches remain available, not default co-ingest; if
default co-ingest is ever adopted, the mix trade needs
re-pricing at that budget (§12.56).

**Invariants.** Library change confined to the seed-query
filter in `candidates_for_query_params` plus
`drop_short_tokens` and its unit test. Test suite
127/127 (115+6+6, one new) plus 12 atomizer unit tests;
probe, Japanese gate (relevant 30/30, leaks 0/24) and
English production gate (leaks 0/10) logs byte-identical
to §12.61; HotpotQA small export byte-identical to the
pre-62 form; production gold 15/16 prod-only (0.991) and
in the eight-patch full mix (0.981, foreign 0/203);
patch removal exact in every mix; adopted C/Java patches
regenerate byte-identically. Corpus totals: eight
available coding patches (plus WebWorker and common
core, also available), eight-patch full mix 201,465
facts, in-set alone 162/192, full-mix 145/192; common
core 148 topics / 671 facts; C glossed 1,001/8,855, Java
glossed 642/13,024.

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (7 headline rows remain of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Gloss scope
expansion resumes under the mechanism (Java/C/C++
long tail, self-authored, sealed fresh per tranche);
the remaining dilution shape is the mid-band generic
vocabulary itself, now that junk tops no longer price
the floor. (3) Coding corpus: HTML/CSS (MDN CC-BY-SA)
license decision held; default co-ingest decision with
the updated materials (eight-patch full-mix 145/192,
alone 162/192). (4) Reader A/B at large on HotpotQA after
quota reset (§12.20). (5) LongMemEval for supersession.

### 12.63 Cycle 63: C++ modern-remainder gloss adopted (150 self-authored, fresh9 1/8 -> 7/8, in-set flat), seed-shape population measured; patch A/B 75/160, paired n=37 (2026-12-12)

Roadmap: §12.62 next candidates (2) gloss scope expansion
under the mechanism and (1) patch A/B quota, plus the §12.62
unmeasured seed-shape population. Sealed fresh set before any
gloss authoring: `queries_cpp_fresh9.tsv` (8 symptom queries
inside the declared tranche scope: views::filter, views::zip,
views::split, ranges::fold_left, chrono::floor,
chrono::current_zone, future::wait_for, optional::and_then),
sha256 in `cycle63_fresh_seal.log`. No library change; one
bench-harness addition (`prodpatch` mode in
`examples/cycle40_shape.rs`). Bench additions: the query set,
`cycle63_cpp_gloss.py`, cycle-63 pricing/shape logs,
`cycle63_run.sh`, and the adopted C++ patch. No push.

**Patch A/B progress.** 73/160 -> 75/160 rows: the Pi
runner is alive, was not restarted, and TPD quota is still
saturated with the sliding window admitting roughly one row
per 12-17-minute 429 patient sleep, so the headline is still
trickling rather than stalled. The symptom-pack reader
measurement remains deferred rather than competing with the
headline run. Headline paired n 36 -> 37 (EMPTY rows counted
as recorded failures, seven in total): applies raw 0/37 vs
0/37, strict 5/37 vs 0/37, gold contact 24/37 vs 21/37
(hybrid-pin vs code-pin); scored 68, paired-complete
instances 31. No ranking claim at this n. 5 headline rows
remain of 80. Resolved remains FAIL_TO_PASS-only on the
venv-feasible slice with PASS_TO_PASS unchecked (§12.23
deviation; django-12155 the one pass); no gold/test material
ingested.

**C++ modern-remainder gloss: adopted.** C++ was chosen over
Java/C for this tranche: lowest in-set reach of the three
(19/24 vs 22/24 and 23/24) and a completely unglossed modern
surface (ranges views 0 glossed). `cycle63_cpp_gloss.py`
appends one self-authored `purpose` fact per subject (no
external text copied or consulted), scope stated in the
script: ranges views and the ranges algorithms present in
the patch, chrono durations/clocks/calendar/time-zone
lookup, the thread/future/promise/packaged_task/
shared_future remainder, and optional's monadic operations
plus make_optional; concepts, traits, result types,
operators, constructors/destructors and literals stay
unglossed. 150 gloss, C++ patch 13,710 -> 13,860 facts,
glossed subjects 585 -> 735 of 4,925. Sealed fresh9 reach
1/8 -> 7/8 alone and in prod mix, precision 0.011 -> 0.086
alone (0.014 -> 0.081 prod mix), mean pack 244 -> 259
tokens alone; the views::zip symptom stays a miss in both
stores (pack 22 facts / 469 tokens alone, generic
range/element vocabulary dilution, recorded not tuned
against the sealed set). In-set reach flat 19/24 alone
(precision 0.228 flat) and 20/24 in prod mix (0.233 ->
0.232); production unchanged (15/16, 0.991 prod-only, 0.988
and foreign 1/111 on the fresh9 prod mix); removal exact;
regeneration byte-identical from
`out-cpp-stdlib-pregloss63/`. `out-cpp-stdlib/facts.tsv` is
the gloss63 form. Claim scope: fresh9 targets are inside
the declared gloss scope by construction, n=8; this prices
purpose surface for the tranche, not reader impact (quota).
Coverage hole recorded: the patch carries only part of the
views adaptor objects (no views::transform / take / drop
subjects), so those written forms stay uncovered regardless
of gloss; atomizer coverage for them is a separate tranche.

**Seed-shape population (§12.62 hole), measured.** The
code-shaped gate reads the first retrieval's seed shape, so
a code query whose first seeds are not code-shaped keeps
the old ranking. On the authored in-set queries (24 per
patch, unrelated excluded) in patch-alone stores, all
192/192 have seed code fraction >= 0.5 (medians 0.906-1.000),
which is near-vacuous since the store holds only code
facts. In production+patch mixed stores (new `prodpatch`
shape mode; C++/Java/C/DOM priced), C++ and DOM stay 24/24
>= 0.5 and Java and C each have exactly 1/24 below 0.5
(minima 0.438 and 0.328); C++ fresh9 in prod mix is 8/8
(min 0.953). So on authored in-set queries the non-code-
shaped population is small (2/96 in the mixed pricing), not
zero. Claim limits: the shape tool reads the final scored
seed set, a proxy for the gate's first-retrieval seeds;
authored queries only; the eight-patch full-mix shape and
real user phrasing remain unmeasured.

**Eight-patch full mix, adopted forms** (201,615 facts):
in-set alone 162/192 (TS 24, DOM 21, Rust 19, Python 18,
Go 16, Java 22, C++ 19, C 23), coding-mix 147/192,
full-mix 145/192 (flat from §12.62; TS 24, DOM 21, Rust 18,
Python 16, Go 15, Java 20, C++ 15, C 16); production
identical (15/16, 0.981, foreign 0/203); patch removal
exact in every mix, final counts equal prod-only. All
patches remain available, not default co-ingest; if
default co-ingest is ever adopted, the mix trade needs
re-pricing at that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.62; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix; adopted C++ patch regenerates
byte-identically. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch full mix 201,615 facts, in-set alone 162/192,
full-mix 145/192; common core 148 topics / 671 facts;
C++ glossed 735/4,925, Java glossed 642/13,024, C glossed
1,001/8,855.

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (5 headline rows remain of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Gloss scope
expansion continues under the mechanism (Java stream/time/
io remainder, C++ locale/regex/format remainder, or the
C++ views-adaptor atomizer coverage hole above;
self-authored, sealed fresh per tranche). (3) Coding
corpus: HTML/CSS (MDN CC-BY-SA) license decision held;
default co-ingest decision with the updated materials
(eight-patch full-mix 145/192, alone 162/192). (4) Reader
A/B at large on HotpotQA after quota reset (§12.20).
(5) LongMemEval for supersession.

### 12.64 Cycle 64: C++ atomizer coverage fix adopted (76 subjects recovered, 16 junk removed; bounded gloss 57, fresh10 0/8 -> 8/8 alone, in-set flat); patch A/B 76/160, paired n=38 (2026-12-12)

Roadmap: §12.63 next candidate (2), the C++ views-adaptor
atomizer coverage hole, plus (1) patch A/B quota. Sealed
fresh set before any atomizer or gloss work:
`queries_cpp_fresh10.tsv` (8 symptom queries: zip_view,
iota_view, enable_if, coroutine_handle, defer_lock,
in_place, dynamic_extent, subrange), sha256 in
`cycle64_fresh_seal.log`. No library change. Bench
additions: the query set, `cycle64_cpp_gloss.py`, the
`cpp_atomize.py` coverage fix, cycle-64 pricing logs,
`cycle64_run.sh`, and the adopted C++ patch. No push.

**Patch A/B progress.** 75/160 -> 76/160 rows: the Pi
runner is alive, was not restarted, and TPD quota is still
saturated (429 patient sleeps of roughly 9-17 minutes
between rows), so the headline keeps trickling. The
symptom-pack reader measurement remains deferred rather
than competing with the headline run. Headline paired
n 37 -> 38 (EMPTY rows counted as recorded failures, seven
in total): applies raw 0/38 vs 0/38, strict 5/38 vs 0/38,
gold contact 25/38 vs 22/38 (hybrid-pin vs code-pin);
scored 69, paired-complete instances 32. No ranking claim
at this n. 4 headline rows remain of 80; the cf_r450
freeze (§12.29) preparation waits on headline completion.
Resolved remains FAIL_TO_PASS-only on the venv-feasible
slice with PASS_TO_PASS unchecked (§12.23 deviation;
django-12155 the one pass); no gold/test material
ingested.

**Atomizer coverage fix: adopted.** Population measured
before the fix: 14 forward-declared class names and 18
inline-constexpr variable names present in the libc++
synopses had no subject. Root causes, all in
`cpp_atomize.py` declaration handling: (a) forward-declared
class templates were rejected when the template parameter
list or requires clause contained `=` or `(` (enable_if,
coroutine_handle, ranges::subrange, zip_view, iota_view,
common_view, lazy_split_view, repeat_view,
basic_istream_view, common_iterator, flat_map,
flat_multimap, aligned_storage, compare_three_way_result,
chrono::zoned_time, extent); (b) template variables were
dropped by the bare-template-head guard (views::elements,
in_place_type, in_place_index, extent_v,
is_nothrow_convertible_v, range_*_t aliases); (c)
brace-initialized constexpr objects were swallowed by the
`{` token (defer_lock, try_to_lock, adopt_lock, in_place,
allocator_arg, piecewise_construct, unexpect, from_range,
destroying_delete, default_sentinel, unreachable_sentinel,
sorted_unique, sorted_equivalent, views::empty, chrono
weekday/month constants and last); (d) constants with
parenthesized initializers were rejected (dynamic_extent,
basic_string_view::npos); (e) trailing synopsis
placeholder residue made junk subjects
(`typedef unspecified node_type unspecified` ->
unordered_set::unspecified; the synopsis typo
`views::as_rvalue ) unspecified` -> views::unspecified).
Fixes are general declaration-shape rules, not name lists:
tail-after-name validation for forward declarations,
template-stripped body for the function/variable `=`
guards, brace-init variable emission, placeholder-residue
stripping; hidden-friend functions/operators stay emitted
(a first cut that skipped all friend declarations lost 108
operator subjects and was corrected before pricing).
Regenerated base vs cycle-49 base: +76 subjects, -16
subjects, every removal junk (template-parameter names
T/I/Extent/Align/traits/true/... and bare `unspecified`),
facts 13,125 -> 13,278. The 48/49/58/63 gloss chain
re-applies unchanged on the new base. Coverage alone
prices fresh10 0/8 -> 2/8 alone (precision 0.000 ->
0.019) and 0/8 -> 1/8 in prod mix; in-set flat 19/24
alone (0.228) and 20/24 prod mix (0.232), identical to
§12.63. Remaining source hole, recorded: the synopsis
itself omits the views::transform / take / drop / reverse
/ join / single / iota / common adaptor objects, so those
written forms stay uncovered regardless of parser fixes;
only their *_view classes are in the patch.

**Recovered-subject gloss: adopted bounded (57).**
`cycle64_cpp_gloss.py` appends one self-authored `purpose`
fact per recovered subject (no external text copied or
consulted), scope stated in the script. The full 76-gloss
form prices fresh10 8/8 alone and 7/8 prod mix but flips
one prod-mix in-set query (20/24 -> 19/24, string::substr
constraint); excluding the 19 chrono calendar constants
(weekday/month names, self-evident written forms) recovers
20/24 prod mix (precision 0.231) with fresh10 unchanged
8/8 alone (0.156, mean pack 199 tokens) and 7/8 prod mix
(0.125), in-set alone flat 19/24 (0.227). The bounded
57-gloss form is adopted: C++ patch 13,860 -> 14,070
facts, subjects 4,925 -> 4,985, glossed 735 -> 792 of
4,985. Production unchanged (15/16, 0.991 prod-only,
0.988 and foreign 0/206 on the fresh10 prod mix); removal
exact; regeneration byte-identical from `libcxx-src`
through the full gloss chain. `out-cpp-stdlib/facts.tsv`
is the gloss64 bounded form, `out-cpp-stdlib-pregloss64/`
the coverage-only form. Claim scope: fresh10 targets are
inside the recovered scope by construction, n=8; this
prices coverage plus purpose surface for the recovered
set, not reader impact (quota).

**Eight-patch full mix, adopted forms** (201,825 facts):
in-set alone 162/192 (TS 24, DOM 21, Rust 19, Python 18,
Go 16, Java 22, C++ 19, C 23), coding-mix 147/192,
full-mix 145/192 (all flat from §12.63; TS 24, DOM 21,
Rust 18, Python 16, Go 15, Java 20, C++ 15, C 16);
production identical (15/16, 0.981, foreign 0/203); patch
removal exact in every mix, final counts equal prod-only.
All patches remain available, not default co-ingest; if
default co-ingest is ever adopted, the mix trade needs
re-pricing at that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.63; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix; adopted C++ patch regenerates
byte-identically. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch full mix 201,825 facts, in-set alone 162/192,
full-mix 145/192; common core 148 topics / 671 facts;
C++ glossed 792/4,985, Java glossed 642/13,024, C glossed
1,001/8,855.

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (4 headline rows remain of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Gloss scope
expansion continues (Java stream/time/io remainder, C++
locale/regex/format remainder; self-authored, sealed
fresh per tranche), or the same declaration-shape coverage
audit on the other atomizers (Java/Go/Rust/Python/C), which
may carry analogous silent drops. (3) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 145/192, alone 162/192). (4) Reader A/B at large
on HotpotQA after quota reset (§12.20). (5) LongMemEval
for supersession.

### 12.65 Cycle 65: cross-atomizer declaration-shape audit -- silent drops found and fixed in all five other atomizers (Java eq-in-annotation +128 subjects, Python class-body Assign +615, C enum constants +220, Go multi-name fields +83, Rust exported macros +36; bounded gloss 252, fresh 0/8 -> 8/8 in four languages and 7/8 Java coverage-only, in-set reach flat everywhere); patch A/B 76/160 unchanged (2026-12-12)

Roadmap: §12.64 next candidate (2), the same declaration-shape
coverage audit on the other atomizers, plus (1) patch A/B
quota. Sealed fresh sets before any atomizer or gloss work
(8 symptom queries each, sha256 in `cycle65_fresh_seal.log`;
two Java gold subjects corrected and resealed before any fix
after owner verification): `queries_python_fresh15.tsv`,
`queries_go_fresh11.tsv`, `queries_rust_fresh11.tsv`,
`queries_java_fresh12.tsv`, `queries_c_fresh8.tsv`. All five
price 0/8 alone and in prod mix on the cycle-64 adopted
patches. No library change. Bench additions: the query sets,
`cycle65_audit.py`, `cycle65_gloss.py`, the five atomizer
fixes, cycle-65 pricing logs, `cycle65_run.sh`, and the
adopted patches. No push.

**Patch A/B progress.** Unchanged at 76/160 rows: the Pi
runner is alive, was not restarted, and TPD quota is still
saturated (429 patient sleeps of roughly 9-12 minutes), so
the headline keeps trickling and the symptom-pack reader
measurement stays deferred rather than competing with it.
Paired n=38 as in §12.64 (applies raw 0/38 vs 0/38, strict
5/38 vs 0/38, gold contact 25/38 vs 22/38, hybrid-pin vs
code-pin; EMPTY rows counted as recorded failures). No
ranking claim at this n. 4 headline rows remain of 80; the
cf_r450 freeze (§12.29) preparation waits on headline
completion. Resolved remains FAIL_TO_PASS-only on the
venv-feasible slice with PASS_TO_PASS unchecked (§12.23
deviation; django-12155 the one pass); no gold/test material
ingested.

**Audit method.** `cycle65_audit.py` enumerates declaration
shapes directly from each pinned source with independent
patterns and asks whether the adopted patch carries a
subject: Java generic-comma fields, annotation elements with
defaults, annotation-with-parens in parameters, enum
constants with class bodies; Go multi-name var/const/grouped/
field specs and generic declarations (linux/amd64 build
filters applied, experiment-gated packages out of scope);
Python class-body plain assignment and tuple targets (AST);
C enum constants, multi-declarator typedef/extern, typedef
array/function types, _Capital macros; Rust #[macro_export]
macro_rules, renamed pub-use re-exports, pub static mut.
Every language had a silent-drop class. Remaining audit
misses after the fixes are documented exclusions (private
record, non-public owners, unexported struct fields,
version/platform-gated Python members, _Capital feature-test
macros, doc-hidden/unstable Rust macros).

**Fixes, adopted (all general declaration-shape rules).**
Java (`java_atomize.py`): the largest class was not in the
audit shapes -- an `=` inside an annotation
(@Deprecated(since="17", forRemoval=true)) was read as a
field initializer and dropped the member; 128 subjects
recovered (Thread.stop/suspend/resume, Boolean/Byte/...
constructors, BigDecimal.ROUND_*, System.setSecurityManager
and getSecurityManager, @Deprecated.since/forRemoval,
SuppressWarnings.value, ...). Also: top-level-comma splitting
for fields and record components (ZoneId.SHORT_IDS,
StringTemplate.RAW/STR), parenthesized annotations in
parameter lists, annotation-element defaults, @interface
members counted public, and enum constants with class bodies
(AccessFlag 17 of 20 -- ANNOTATION/ENUM/MANDATED still lost
to brace-blanking depth asymmetry in a switch body,
recorded; Locale.IsoCountryCode, IsoFields.Field). 41 junk
subjects removed (enum-argument fragments ChronoField::DAYS,
BasicType::int, MatchKind::true, private-enum constants).
Net subjects 13,024 -> 13,111, facts 28,871 -> 29,192 after
the split-alias and 47/48/57/60/62 gloss chain re-applied
unchanged. Coverage alone prices fresh12 0/8 -> 7/8 alone
(0.052) and 7/8 prod mix; in-set flat 22/24 alone with a
precision cost recorded (0.184 -> 0.154, mean pack 230 ->
293 tokens: the recovered deprecated surface matches more
packs). No Java gloss this cycle.
Python (`python_atomize.py`): class-body plain Assign is how
typeshed declares enum members and class constants; only
AnnAssign was emitted, so 615 subjects were absent
(signal.Signals.SIGINT, socket.AddressFamily.AF_INET,
re.RegexFlag.IGNORECASE, calendar.Month.JANUARY,
http.HTTPStatus members via re-export, ...). Adopted as a
delta on the adopted patch (the 51/53/54/55/56 alias chain
is not idempotent under re-running trans2, +538 alias
entries, so inherited-alias registration for the new members
is unpriced and recorded); facts 49,595 -> 51,183 coverage,
51,274 with gloss.
Go (`go_atomize.py`): multi-name struct fields and grouped
specs (image.Rectangle.Min/Max, color.RGBA.R/G/B/A,
pkix.Name.Country/CommonName, x509.Certificate.NotBefore/
NotAfter, xml.Name.Space/Local, tls.VersionTLS13) were
dropped by the single-name patterns; 83 subjects recovered,
facts 23,017 -> 23,187 coverage (cycle-53 transitive alias
re-applied from the new base), 23,270 with gloss.
Rust (`rust_atomize.py`): #[macro_export] macro_rules
definitions are public API items and were never minted;
36 stable non-hidden macros recovered under their written
form (println!, vec!, format!, panic!, assert_eq!, matches!,
todo!, thread_local!, env!, cfg!, ...; r! deprecated),
facts 17,585 -> 17,703 coverage (cycle-52 Deref alias
re-applied), 17,739 with gloss.
C (`c_atomize.py`): enum constants were never emitted (209:
thrd_success, mtx_recursive, P_PID, ENTER, ns_t_a, ...) and
multi-declarator typedef/extern emitted only the last name
(u_short, opterr, in6addr_any); 220 subjects recovered,
facts 11,447 -> 11,671 coverage (59/61 gloss chain
re-applied), 11,713 with gloss.

**Bounded gloss: adopted (252).** `cycle65_gloss.py`
appends one self-authored purpose fact per subject (no
external text copied or consulted), scopes stated in the
script: all 36 Rust macros (second, symptom-vocabulary
purpose; the doc purpose stays), all 83 Go recovered
subjects, Python signal/re/calendar enum members plus common
socket.AddressFamily/SocketKind forms (91), C recovered
subjects outside the nameser/tcp/elf long tails plus ten
common DNS record types (42). Coverage alone prices fresh
2/8 Python, 3/8 Go, 2/8 Rust, 0/8 C; with gloss all four
price 8/8 alone and 8/8 prod mix (precision alone: Python
0.113, Go 0.233, Rust 0.078, C 0.500). In-set reach flat
everywhere alone (Python 18/24, Go 16/24, Rust 19/24,
Java 22/24, C 23/24; precision Python 0.148 -> 0.151, Go
0.146 flat, Rust 0.295 flat, C 0.439 -> 0.453, Java cost
above). Claim scope: fresh targets are inside the recovered
and glossed scopes by construction, n=8 per language; this
prices coverage plus purpose surface, not reader impact
(quota).

**Eight-patch full mix, adopted forms** (204,498 facts with
production, 183,632 coding): in-set alone 162/192 flat
(TS 24, DOM 21, Rust 19, Python 18, Go 16, Java 22, C++ 19,
C 23), coding-mix 147/192 -> 144/192 (TS 24 -> 23, Python
17 -> 16, Java 21 -> 20; recorded), full-mix 145/192 flat
(TS 23, DOM 21, Rust 18, Python 15, Go 16, Java 21, C++ 15,
C 16); production identical (15/16, 0.981, foreign 0/203);
patch removal exact in every mix, final counts equal
prod-only. All patches remain available, not default
co-ingest; if default co-ingest is ever adopted, the mix
trade needs re-pricing at that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.64;
production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch coding mix 183,632 facts, in-set alone 162/192,
full-mix 145/192; common core 148 topics / 671 facts;
glossed C++ 792/4,985, Java 642/13,111, C 1,043/9,075
(1,001 + 42 cycle-65; denominator is recovered subjects).

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (4 headline rows remain of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Gloss scope
expansion continues (Java stream/time/io remainder and the
128 recovered deprecated surface, C++ locale/regex/format
remainder, Python ssl/http/tkinter recovered enum members,
C nameser/tcp enum long tail; self-authored, sealed fresh
per tranche); Python inherited-alias registration for the
615 recovered members, priced as its own form. (3) Coding
corpus: HTML/CSS (MDN CC-BY-SA) license decision held;
default co-ingest decision with the updated materials
(eight-patch full-mix 145/192, alone 162/192, coding-mix
144/192). (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.66 Cycle 66: Python recovered-member inherited alias adopted (fresh16 declaring reach 3/8 -> 8/8, in-set flat; trans2 non-idempotency diagnosed as private-owner registration), Java switch-label enum-region fix adopted (+4 AccessFlag constants, fresh13 0/8 -> 6/8 coverage, 8/8 with bounded gloss 4), Python ssl/http recovered-enum gloss adopted (143, fresh17 4/8 -> 7/8, in-set flat); patch A/B 76/160 -> 79/160, paired n=39 (2026-12-12)

Roadmap: §12.65 next candidates (2) Python inherited-alias
registration for the 615 recovered members priced as its own
form, the recorded Java AccessFlag residue, and gloss scope
expansion (Python ssl/http tranche), plus (1) patch A/B quota.
Sealed fresh sets before any variant was built (sha256 in
`cycle66_fresh_seal.log`): `queries_python_fresh16.tsv` +
`queries_python_fresh16_decl.tsv` (8 named written-owner
queries for recovered members: 4 direct, 3 depth-2, 1 depth-3;
declaring gold), `queries_java_fresh13.tsv` (4 symptom + 4
named over the 4 unrecovered AccessFlag constants), and
`queries_python_fresh17.tsv` (8 symptom inside the ssl/http
gloss scope). No library change. Bench additions: the query
sets, `cycle66_python_recalias.py`, `cycle66_java_gloss.py`,
`cycle66_python_gloss.py`, the `java_atomize.py` switch-label
fix, cycle-66 pricing logs, `cycle66_run.sh`, the adopted
Python/Java patches, and the synced patch A/B results/score.
No push.

**Patch A/B progress.** 76/160 -> 79/160 rows: the Pi runner
is alive, was not restarted, and TPD quota is still saturated
(429 patient sleeps, last observed roughly 27 minutes), so the
headline keeps trickling and the symptom-pack reader
measurement stays deferred rather than competing with it.
Headline paired n=39 (EMPTY rows counted as recorded
failures, eight in total, one new this cycle): applies raw
0/39 vs 0/39, strict 5/39 vs 1/39, gold contact 25/39 vs
23/39 (hybrid-pin vs code-pin); scored 71. No ranking claim
at this n. 1 headline row remains of 80 (hybrid-pin complete
at 40, code-pin 39); the cf_r450 freeze (§12.29) preparation
waits on headline completion. Resolved remains
FAIL_TO_PASS-only on the venv-feasible slice with
PASS_TO_PASS unchecked (§12.23 deviation; django-12155 the
one pass); no gold/test material ingested.

**Python recovered-member inherited alias: adopted
(adopted-rules form).** Diagnosis first: re-running the
cycle-53 trans2 script on the adopted pre-66 patch adds 538
alias entries (278 unique), all declaring on private owners
(_io._IOBase/_BufferedIOBase/_TextIOBase/_RawIOBase,
email._policybase._PolicyBase) -- trans2 has no private-owner
exclusion, while the adopted form registers private-module
members only under cycle-55 leaf/nearest/public-child
selection. The non-idempotency is unrelated to the recovered
members. `cycle66_python_recalias.py` therefore prices a
delta restricted to the 615 recovered declaring subjects:
nearest declaring ancestor overall wins (recovered or not),
distance 1-2 for any child (cycle-51/53 rules), distance >=3
only for public leaf children with a public module declaring
owner (cycle-56 depth3-leaf rule), dotted + spaced alias
forms, facts unchanged. Population: 1,261 child-member pairs
over 124 children (d1 225, d2 269, d3+ 767; tkinter.Misc 475,
Grid 188, Pack 186, Place 126, Wm 124, the rest small --
most recovered subjects are enum members with no subclasses),
+5,242 alias entries. Sealed fresh16 declaring reach 3/8 ->
8/8 alone (precision 0.040 -> 0.138) and 8/8 in prod mix
(0.136). In-set flat: 18/24 alone (0.151, identical miss
set) and 17/24 prod mix (0.140), production unchanged
(15/16, 0.982, foreign 0/202); removal exact. The leaf-only
ablation (872 pairs, +3,494 entries) also prices fresh16 8/8
(0.143/0.141) with in-set identical, but drops the Wm and
encodings.Codec registrations; the adopted-rules form is
adopted for consistency with the registration rules every
other member already follows, at no measured cost. Claim
scope: fresh16 targets are inside the recovered scope by
construction, n=8; this prices written-owner reach, not
reader impact (quota).

**Java switch-label enum-region fix: adopted (+4 subjects,
bounded gloss 4).** Root cause of the recorded AccessFlag
residue, found by tracing the parser, not by name list: the
constants-region close rule treated a modifier-led head as
the first member declaration, and `default` is in MODS for
interface default methods -- so the switch label
`default -> Location.EMPTY_SET` inside
AccessFlag.SYNTHETIC's anonymous-class body closed the
constants region and dropped every later constant
(ANNOTATION/ENUM/MANDATED and also MODULE; §12.65's
"17 of 20" undercounted, the enum has 23 constants, 19 were
present). A population audit over java.base found exactly
one such region-close head (the other two modifier-led
closes, IsoFields.Field and Locale.IsoCountryCode, are real
member declarations). Fix in `java_atomize.py`: keyword-led
heads and `default ->`/`default :` label heads are body
fragments and never close the region. Regenerated base vs
cycle-65 base: +4 subjects, -0, facts 28,550 -> 28,554; the
split-alias and 47/48/57/60/62 gloss chain re-applies
unchanged (verified byte-identical on the cycle-65 base
before the fix). Coverage alone prices fresh13 0/8 -> 6/8
alone and prod mix (ENUM misses both forms, the bare word
matches the whole enum surface); in-set flat 22/24 alone
(0.154) and 22/24 prod mix (0.122). Bounded gloss
(`cycle66_java_gloss.py`, 4 self-authored purpose facts,
scope exactly the recovered constants) prices fresh13 8/8
alone (0.097) and 8/8 prod mix (0.097). Adopted: Java patch
29,192 -> 29,200 facts, subjects 13,111 -> 13,115, glossed
642 -> 646 of 13,115. Claim scope: fresh13 is 8 queries over
4 subjects inside the recovered scope by construction.

**Python ssl/http recovered-enum gloss: adopted (143).**
`cycle66_python_gloss.py` appends one self-authored
member-specific purpose fact per recovered enum member of
http.HTTPMethod (9), http.HTTPStatus (62),
ssl.AlertDescription (27), ssl.Options (17), ssl.Purpose
(2), ssl.SSLErrorNumber (9), ssl.TLSVersion (7),
ssl.VerifyFlags (7), ssl.VerifyMode (3); no external text
copied or consulted, scope stated in the script. Their
existing purpose fact is the enum class docstring, identical
for every member. Sealed fresh17 prices 4/8 -> 7/8 alone
(precision 0.066 -> 0.203) and 7/8 in prod mix (0.071 ->
0.276); the remaining miss is CERT_REQUIRED in both. In-set
flat: 18/24 alone (0.151 -> 0.152) and 17/24 prod mix
(0.140 -> 0.139); production unchanged (15/16, 0.982,
foreign 0/202); removal exact. Adopted on the recalias66
form: Python patch 51,274 -> 51,417 facts. Claim scope:
fresh17 targets are inside the glossed scope by
construction, n=8; dilution cost measured flat on in-set,
reader impact unpriced (quota).

**Eight-patch full mix, adopted forms** (204,649 facts with
production, 183,783 coding): in-set alone 162/192 flat
(TS 24, DOM 21, Rust 19, Python 18, Go 16, Java 22, C++ 19,
C 23), coding-mix 144/192 flat, full-mix 145/192 flat
(TS 23, DOM 21, Rust 18, Python 15, Go 16, Java 21, C++ 15,
C 16); production identical (15/16, 0.981, foreign 0/203);
patch removal exact in every mix, final counts equal
prod-only. All patches remain available, not default
co-ingest; if default co-ingest is ever adopted, the mix
trade needs re-pricing at that budget (§12.56).

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.65;
production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch coding mix 183,783 facts, in-set alone 162/192,
full-mix 145/192; common core 148 topics / 671 facts;
glossed C++ 792/4,985, Java 646/13,115, C 1,043/9,075.

**Next candidates**: (1) Patch A/B headline completion as
quota trickles (1 headline row remains of 80; EMPTY rows
stay recorded failures); then the cf_r450 freeze (§12.29),
and reader impact of the symptom packs. (2) Gloss scope
expansion continues (Java stream/time/io remainder and the
128 recovered deprecated surface, C++ locale/regex/format
remainder, Python tkinter.EventType and socket long-tail
recovered members, C nameser/tcp enum long tail;
self-authored, sealed fresh per tranche). (3) Coding
corpus: HTML/CSS (MDN CC-BY-SA) license decision held;
default co-ingest decision with the updated materials
(eight-patch full-mix 145/192, alone 162/192, coding-mix
144/192). (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.67 Cycle 67: patch A/B headline complete (paired n=40, strict 5/40 vs 1/40, resolved 1/5 vs 1/1 FAIL_TO_PASS-only), cf_r450 freeze prepared (pin replication 40/40), C++ regex/locale gloss adopted (116, fresh11 0/8 -> 8/8, in-set flat), Python tkinter.EventType gloss rejected (fresh18 2/8 -> 8/8 but in-set -1 in every bounded form), CAND_K=128 priced (alone 162 -> 164, coding-mix 144 -> 145, full-mix 145 -> 146; not adopted) (2026-12-12/13)

Roadmap: §12.66 next candidates (1) patch A/B headline
completion then the cf_r450 freeze, (2) gloss scope
expansion (C++ locale/regex/format remainder, Python
tkinter.EventType), plus the coding-mix tax. Sealed fresh
sets before any variant was built (sha256 in
`cycle67_fresh_seal.log`): `queries_python_fresh18.tsv`
(8 symptom inside tkinter.EventType) and
`queries_cpp_fresh11.tsv` (8 symptom inside the C++
regex/locale scope). No library change. Bench additions:
the query sets, `cycle67_python_gloss.py`,
`cycle67_cpp_gloss.py`, `bench/swe_bench/make_prompts_cf.py`,
cycle-67 pricing logs, `cycle67_run.sh`, the adopted C++
patch, and the synced patch A/B results/scores/resolved.
No push.

**Patch A/B headline: complete.** The Pi runner was not
restarted; the last headline row (django-11265 code-pin)
landed after a 1,611s 429 patient sleep, completing the
headline at 80/80 (hybrid-pin 40/40, code-pin 40/40). The
runner continues into the auxiliary hybrid1000 tier
(85/160 rows at sync, hybrid1000 5/40, TPD still saturated,
429 sleeps continuing); EMPTY rows stay recorded failures
(8 total: hybrid-pin 3, code-pin 5) and are counted as
failures in every paired denominator below. Headline
paired n=40, gpt-oss-20b, reasoning_effort low,
temperature 0: applies raw 0/40 vs 0/40, loose-repaired
2/40 vs 0/40, strict-repaired 5/40 vs 1/40, gold contact
26/40 vs 24/40, diff present 35/40 vs 34/40 (hybrid-pin vs
code-pin); scored 72 headline rows (77 with the auxiliary
tier, whose 5 hybrid1000 rows score strict 1/5, gold 2/5);
paired-complete (both answers non-empty) 33/40. Claim
scope: at n=40 the strict-applies gap (5 vs 1) is the
headline signal and raw applies is 0 in both arms, so the
claim is only that hybrid evidence produces more
strict-repairable, gold-touching patches under this
template and reader; no resolved-rate ranking follows
(below). Resolved, strict-applied rows only,
FAIL_TO_PASS only with PASS_TO_PASS unchecked (§12.23
deviation): hybrid-pin 1/5 (django-12155 passes;
django-17029 fails; xarray-6992, pytest-7324 and
scikit-learn-14710 fail on environment/collection, not on
the patch), code-pin 1/1 (django-16333 passes), auxiliary
hybrid1000 0/1 (scikit-learn-14710, same environment
failure). No gold/test material was ingested; gold contact
is diff-header file paths on the scoring side only, and
test_patch was read only by the post-generation resolved
evaluation.

**cf_r450 freeze: prepared, not launched.**
`make_prompts_cf.py` wraps the cycle-29 evidence packs
(hybrid-cf_r4501000, 40 packs, mean 997 evidence tokens vs
hybrid-pin 996) in the identical tiered-freeze template
and verifies byte-for-byte that re-wrapping the hybrid-pin
evidence reproduces the tiered freeze's hybrid-pin1000
prompts 40/40 -- so the completed pin arm (EMPTY retained)
is the paired control and only the 40 cf rows need reader
quota (`patch_prompts_cf.jsonl`, sha256 in
`cycle67_cf_freeze.log`, gitignored like the other prompt
freezes). Launch waits until the running auxiliary tier no
longer competes for the saturated TPD quota; scoring is
score_patches.py (raw/repaired/strict, gold contact) then
cycle44_resolved.py (FAIL_TO_PASS only), reader
gpt-oss-20b as the main result. The optional
cf_r450+beam1000+dedupe arm (§12.29) still has no prepared
packs and is not part of this freeze.

**C++ regex/locale gloss: adopted (116).**
`cycle67_cpp_gloss.py` appends one self-authored
purpose fact per subject in the stated bounded scope: the
top-level regex types/aliases and regex_constants enums,
the non-alias, non-operator, non-constructor members of
basic_regex/match_results/sub_match/regex_error/
regex_traits, and the locale surface (locale members,
collate/ctype/codecvt/messages/money/num/time facets and
byname forms, get_money/put_money, use_facet/has_facet,
setlocale/localeconv/lconv, chars_format). No external
text copied or consulted. std::format itself has no
subject in the patch, so the format remainder is only
chars_format here; that coverage hole is recorded, not
glossed over. Sealed fresh11 prices 0/8 -> 8/8 alone
(precision 0.000 -> 0.150) and 8/8 in prod mix (0.136).
In-set flat: 19/24 alone (0.227 -> 0.226) and 20/24 prod
mix (0.231 -> 0.236), identical miss sets; production
unchanged (15/16, 0.988 in the single-patch prod mix);
removal exact. Adopted: C++ patch 14,070 -> 14,186 facts,
glossed 792 -> 908 of 4,985 subjects. Claim scope:
fresh11 targets are inside the glossed scope by
construction, n=8; reader impact unpriced (quota).

**Python tkinter.EventType gloss: rejected (39).**
`cycle67_python_gloss.py` appends one self-authored
purpose fact per EventType member (the whole tkinter
surface is purpose-less in the patch). Sealed fresh18
prices 2/8 -> 8/8 alone (precision 0.035 -> 0.235) and
8/8 in prod mix (0.221), but in-set falls 18/24 -> 17/24
alone (0.152 -> 0.149) and 17/24 -> 16/24 prod mix: the
collections.defaultdict named query flips in both, its
class fact crowded out by its own members (pack dump
shows no tkinter fact entering the pack; the flip is a
global score shift, not lexical overlap). Every bounded
form flips identically: nokey (35, Key family dropped;
fresh18 7/8), first20 and last19 alphabetical halves.
CAND_K=128 on the glossed form restores prod mix only
(17/24; alone still 17/24). Dilution cost wins under the
cycle-61 precedent; the tranche is rejected and the
Python patch is unchanged at 51,417 facts. The gloss
script and logs stay as the priced record; a future
mechanism that protects class facts at the pack margin
would re-price it.

**Coding-mix tax: CAND_K=128 priced, not adopted.**
Bench-side candidate-list widening (CAND_K env, default
64; no library change) on the adopted eight-patch set:
in-set alone 162/192 -> 164/192 (Rust 19 -> 20, Python
18 -> 19, Go 16 -> 17, C++ 19 -> 18), coding-mix
144/192 -> 145/192 (Python 16 -> 17, C 16 -> 17, Java
20 -> 19), full-mix 145/192 -> 146/192 (Python 15 -> 17,
C 16 -> 17, Go 16 -> 15, Java 21 -> 20); production flat
(15/16, 0.981, foreign 0/206 vs 0/203). The tax is
therefore partly candidate truncation, but the gain is
+2/+1/+1 on the same in-set the knob was priced on, with
per-language flips in both directions; adopting it means
changing the library caller default (lib.rs/main/repack
64) and re-pricing gates, probe and a fresh set first.
Recorded as a measured candidate, not adopted. (The
CAND_K=128 run's removal phase was interrupted by a
runtime restart after all reach numbers and the
production row were recorded; removal exactness is claimed
only for the adopted CAND_K=64 form.)

**Eight-patch full mix, adopted forms** (204,765 facts
with production, 183,899 coding): in-set alone 162/192
flat (TS 24, DOM 21, Rust 19, Python 18, Go 16, Java 22,
C++ 19, C 23), coding-mix 144/192 flat, full-mix 145/192
flat (TS 23, DOM 21, Rust 18, Python 15, Go 16, Java 21,
C++ 15, C 16); production identical (15/16, 0.981,
foreign 0/203); patch removal exact in every mix, final
counts equal prod-only. All patches remain available, not
default co-ingest; default co-ingest remains a user
decision, as do the HTML/CSS MDN CC-BY-SA license and the
Java/C++ purpose-prose questions.

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.66; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/203); patch
removal exact in every mix. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch coding mix 183,899 facts,
in-set alone 162/192, full-mix 145/192; common core 148
topics / 671 facts; glossed C++ 908/4,985, Java
646/13,115, C 1,043/9,075 (denominators as recorded in
§12.66).

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier stops competing for quota; then
reader impact of the symptom packs. (2) CAND_K=128
validation on a sealed fresh set plus gates/probe/Hotpot
re-pricing before any library-default change. (3) Gloss
scope expansion continues (Java stream/time/io remainder
and the recovered deprecated surface, C nameser/tcp enum
long tail, Python socket long tail; self-authored, sealed
fresh per tranche), and the std::format coverage hole in
the C++ patch. (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest
decision with the updated materials (eight-patch full-mix
145/192, alone 162/192, coding-mix 144/192). (5) Reader
A/B at large on HotpotQA after quota reset (§12.20).
(6) LongMemEval for supersession.

### 12.68 Cycle 68: C++ synopsis-block coverage fix adopted (4 whole headers recovered incl. std::format, +52 subjects, bounded gloss 50, fresh12 2/8 -> 6/8, in-set flat), Java Collectors gloss adopted (26, fresh14 2/8 -> 8/8, in-set flat), CAND_K=128 sealed-fresh validation neutral (fresh32 alone/coding/full 23/24/24 -> 23/24/24; not adopted), patch A/B auxiliary 85 -> 87/160 (2026-12-13)

Roadmap: §12.67 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) CAND_K=128 fresh validation, (3) gloss
expansion and the std::format coverage hole. Sealed fresh
sets before any variant was built (sha256 in
`cycle68_fresh_seal.log`): `queries_cpp_fresh12.tsv` (8
symptom inside the recovered-header scope),
`queries_java_fresh14.tsv` (8 symptom inside Collectors),
and eight `queries_*_candk68.tsv` files (4 per language,
2 symptom + 1 named + 1 constraint, 32 total, gold subjects
verified present in the adopted patches; C gold uses the
bare-name convention). No library change; the gate examples
gained a bench-side CAND_K env knob (default 64, the library
caller default). Bench additions: the query sets,
`cycle68_cpp_gloss.py`, `cycle68_java_gloss.py`, the
`cpp_atomize.py` coverage fix, cycle-68 pricing logs,
`cycle68_price.sh`, `cycle68_run.sh`, the adopted C++/Java
patches, and the synced patch A/B results/score. No push.

**Patch A/B auxiliary tier.** 85 -> 87/160 rows at sync
(hybrid1000 7/40); the Pi runner is alive, was not
restarted, and quota is still trickling (2 rows in the
observed window), so the cf_r450 freeze (prepared §12.67,
pin replication 40/40, sha256 recorded) was not launched --
it would compete with the running tier for the same TPD
quota. Headline unchanged and complete: paired n=40,
gpt-oss-20b, reasoning_effort low, temperature 0, EMPTY 8
rows retained as failures, applies raw 0/40 vs 0/40, strict
5/40 vs 1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs
code-pin); scored 79 rows total (auxiliary hybrid1000
strict 1/7, gold 2/7). Resolved remains strict-applied,
FAIL_TO_PASS only, PASS_TO_PASS unchecked (hybrid 1/5,
code-pin 1/1); no resolved ranking claimed. No gold/test
material ingested.

**std::format coverage hole: root cause and fix, adopted.**
The hole was not libc++ synopsis absence and not a
name-level drop: `cpp_atomize.py` parsed only /* */ blocks
whose first 200 chars contain the word "synopsis", and four
headers -- execution, format, print, stop_token -- carry
their synopsis in a block that opens directly with
`namespace std`. A population audit over all 124 headers
found exactly those four unparsed namespace blocks and no
others. The selector now also accepts a block opening with
a namespace std declaration carrying declarations; no
previously parsed header changes. The same pass exposed
hyphenated exposition-only placeholders
(runtime-format-string, range-default-formatter,
format-arg-store) minting junk subjects; a general
hyphen-adjacency guard (class head, function name, variable
name; exposition frames stay private through access labels)
removes them population-wide: 11 junk facts / 5 subjects
removed (std::ext, std::reference, the ignore-type struct
kind, operator floating-point-type / unspecified-bool-type
members), std::ignore the variable retained. Regenerated
base vs cycle-64 base: +126 facts, -11, 52 new subjects,
base 13,278 -> 13,393 facts, subjects 4,985 -> 5,029
(std::format, std::vformat, std::formatter, std::stop_token,
std::stop_source, std::execution::par/seq/unseq/par_unseq,
the print stdout overloads, and the rest of the four
headers). The 48/49/58/63/64/67 gloss chain re-applies
unchanged (cycle67 script gained src/out argv). Coverage
alone prices sealed fresh12 2/8 -> 3/8 alone and in prod
mix (precision 0.018 -> 0.028 alone); bounded gloss
(`cycle68_cpp_gloss.py`, 50 self-authored purpose facts,
scope exactly the recovered subjects without a purpose yet;
std::print/println already had one) prices fresh12 6/8
alone (0.103) and 6/8 prod mix (0.101); the remaining
misses are std::print (crowded by the newly present format
family) and std::formatter. In-set flat: 19/24 alone
(0.226 -> 0.229) and 20/24 prod mix (0.236 -> 0.227),
production unchanged (15/16, 0.988 single-patch prod mix);
removal exact. Adopted: C++ patch 14,186 -> 14,351 facts,
glossed 908 -> 958 of 5,029 subjects. Claim scope: fresh12
targets are inside the recovered scope by construction,
n=8; reader impact unpriced (quota).

**Java Collectors gloss: adopted (26).**
`cycle68_java_gloss.py` appends one self-authored purpose
fact per java.util.stream.Collectors factory method without
one (26 of 30; groupingBy/joining/toList/toSet already
glossed); no external text copied or consulted, OpenJDK
prose still held. Sealed fresh14 prices 2/8 -> 8/8 alone
(precision 0.021 -> 0.192) and 1/8 -> 8/8 prod mix
(0.010 -> 0.134). In-set flat: 22/24 alone (0.154 ->
0.158) and 22/24 prod mix (0.122 flat); production
unchanged (15/16, 0.982 single-patch prod mix); removal
exact. Adopted: Java patch 29,200 -> 29,226 facts, glossed
646 -> 672 of 13,115. Claim scope: fresh14 targets are
inside the glossed scope by construction, n=8; reader
impact unpriced (quota).

**CAND_K=128 sealed-fresh validation: neutral, not
adopted.** On the sealed fresh32 (adopted eight-patch set,
pre-68 C++/Java forms), CAND_K 64 -> 128: alone 23/32 ->
23/32 (Rust 3/4 -> 2/4, Python 2/4 -> 3/4, other six
languages flat), coding-mix 24/32 -> 24/32, full-mix
24/32 -> 24/32 (per-language flat in both mixes);
production flat (15/16, 0.981, foreign 0/203 -> 0/206);
removal exact at both widths (final counts equal prod-only
in both runs). Gates at 128: Japanese relevant 30/30,
leaks 0/24, English leaks 0/10 -- identical verdicts to 64,
with slightly larger Japanese packs (relevant avg 6.5 ->
6.6 facts); the probe already runs candidates at 512, so
CAND_K does not reach it (log byte-identical). The in-set
gain priced in §12.67 (+2/+1/+1) does not reproduce on
sealed fresh; under the neutral-means-reject rule the
library caller default stays 64 and no library change is
made. CAND_K remains a bench pricing knob.

**Eight-patch full mix, adopted forms** (204,956 facts with
production, 184,090 coding): in-set alone 162/192 flat
(TS 24, DOM 21, Rust 19, Python 18, Go 16, Java 22, C++ 19,
C 23), coding-mix 144/192 flat, full-mix 145/192 flat
(TS 23, DOM 21, Rust 18, Python 15, Go 16, Java 21, C++ 15,
C 16); production identical (15/16, 0.981, foreign 0/203);
patch removal exact in every mix, final counts equal
prod-only. All patches remain available, not default
co-ingest; default co-ingest remains a user decision, as do
the HTML/CSS MDN CC-BY-SA license and the Java/C++
purpose-prose questions.

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.67
at the adopted CAND_K=64; production gold 15/16 prod-only
(0.991) and in the eight-patch full mix (0.981, foreign
0/203); patch removal exact in every mix. Corpus totals:
eight available coding patches (plus WebWorker and common
core, also available), eight-patch coding mix 184,090
facts, in-set alone 162/192, full-mix 145/192; common core
148 topics / 671 facts; glossed C++ 958/5,029, Java
672/13,115, C 1,043/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control) once
the auxiliary tier stops competing for quota; then reader
impact of the symptom packs. (2) Gloss scope expansion
continues (Java stream/time/io remainder and the recovered
deprecated surface, C nameser/tcp enum long tail, Python
socket long tail; self-authored, sealed fresh per tranche);
the std::print/std::formatter fresh12 misses are a
pack-margin crowding datapoint, not a gloss gap. (3)
Coding corpus: HTML/CSS (MDN CC-BY-SA) license decision
held; default co-ingest decision with the updated materials
(eight-patch full-mix 145/192, alone 162/192, coding-mix
144/192). (4) Reader A/B at large on HotpotQA after quota
reset (§12.20). (5) LongMemEval for supersession.

### 12.69 Cycle 69: C++ deprecated-boilerplate template fix adopted (bare form; fresh13 1/8 -> 6/8, fresh12 6/8 -> 7/8, C++ in-set alone 19/24 -> 24/24, coding-mix C++ 15/24 -> 20/24), Java time/stream + io class gloss adopted (27+81, fresh15 0/8 -> 8/8, fresh16 1/8 -> 6/8, in-set flat), patch A/B auxiliary 87 -> 88/160 (2026-12-13)

Roadmap: §12.68 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion and the
std::print/std::formatter fresh12 misses. Sealed fresh sets
before any variant was built (sha256 in
`cycle69_fresh_seal.log`): `queries_cpp_fresh13.tsv` (8
symptom, format/print family plus standard-library-worded
queries), `queries_java_fresh15.tsv` (8 symptom inside
java.time/java.util.stream class level), and
`queries_java_fresh16.tsv` (8 symptom inside java.io class
level); gold subjects verified present. No library change.
Bench additions: the query sets, `cycle69_java_gloss.py`,
the `cpp_atomize.py` template fix, `examples/cycle69_diag.rs`
(candidate rank/score vs pack membership), cycle-69 pricing
logs, `cycle69_price.sh`, `cycle69_run.sh`, the adopted
C++/Java patches, and the synced patch A/B results/score.
No push.

**Patch A/B auxiliary tier.** 87 -> 88/160 rows at sync
(hybrid1000 7 answered + 1 EMPTY); the Pi runner is alive,
was not restarted, and quota is still trickling (TPD 429
patient sleep, ~27 min retry-after at last check), so the
cf_r450 freeze (prepared §12.67, pin replication 40/40,
sha256 recorded) was not launched -- it would compete with
the running tier for the same TPD quota. Headline unchanged
and complete: paired n=40, gpt-oss-20b, reasoning_effort
low, temperature 0, EMPTY 8 rows retained as failures,
applies raw 0/40 vs 0/40, strict 5/40 vs 1/40, gold contact
26/40 vs 24/40 (hybrid-pin vs code-pin); scored 79 rows
total (auxiliary hybrid1000 strict 1/7, gold 2/7). Resolved
remains strict-applied, FAIL_TO_PASS only, PASS_TO_PASS
unchecked (hybrid 1/5, code-pin 1/1); no resolved ranking
claimed. No gold/test material ingested.

**std::print/std::formatter diagnosis: deprecated
boilerplate, fixed generally and adopted.** Candidate
diagnosis (`cycle69_diag`) showed the fresh12 misses were
not a gloss gap (both subjects already carry purpose
facts): the 37 deprecated facts all read "X is deprecated
in the C++ standard library", putting the rare tokens
C++/standard/library on every one. Any query mentioning
standard output or the C++ standard library ranked
deprecated junk at the top score (57.3, 1.000x) above the
std::print purpose fact (39.8, 0.694x, candidate rank 38);
std::formatter purpose sat at rank 192 (0.229x). The Java
and Python atomizers already emit the bare "X is
deprecated" form; `cpp_atomize.py` now does the same -- a
template normalization, no name list. Regenerated base
differs from the cycle-68 base in exactly the 37
deprecated statements; the 48/49/58/63/64/67/68 gloss chain
re-applies unchanged and the adopted patch differs from
pre-69 in exactly those 37 statements (14,351 facts,
unchanged count). Pricing: sealed fresh13 1/8 -> 6/8 alone
(precision 0.010 -> 0.124) and 1/8 -> 6/8 prod mix
(0.011 -> 0.080); fresh12 6/8 -> 7/8 alone (0.103 ->
0.432; std::print recovered) and 7/8 prod mix; C++ in-set
alone 19/24 -> 24/24 (0.229 -> 0.389), prod mix 20/24 ->
24/24 (0.361); production unchanged (15/16); removal
exact. Remaining misses, diagnosed not patched:
std::formatter (fresh12 rank 192 pre-fix; fresh13 purpose
fact not in candidates at all -- "renders" vs query
"render/specialize" bridge gap) and one fresh13
std::print phrasing (candidate rank 1 at 0.785x top but
not packed -- pack saturation behind std::format_to).
Both are library candidate/pack-margin datapoints, not
corpus gaps; no name-level patch made. Claim scope:
fresh13 is standard-library-worded by construction, n=8;
reader impact unpriced (quota).

**Java class-level gloss: adopted (27 + 81).**
`cycle69_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one, in two bounded
tranches priced separately: time-stream (19 java.time + 8
java.util.stream classes, none glossed before) and io (81
java.io classes, none glossed before, priced incremental
on the time-stream form); no external text copied or
consulted, OpenJDK prose still held. Sealed fresh15 prices
0/8 -> 8/8 alone (precision 0.000 -> 0.244) and 0/8 ->
8/8 prod mix (0.116); fresh16 prices 1/8 -> 6/8 alone
(0.010 -> 0.096) and 0/8 -> 5/8 prod mix (0.057). In-set
flat in both tranches: 22/24 alone (0.158 -> 0.158 ->
0.150) and 22/24 prod mix; production unchanged (15/16,
0.982 single-patch prod mix); removal exact. Adopted:
Java patch 29,226 -> 29,334 facts, glossed 672 -> 780 of
13,115. Claim scope: fresh15/16 targets are inside the
glossed scopes by construction, n=8 each; reader impact
unpriced (quota).

**Eight-patch full mix, adopted forms** (205,064 facts with
production, 184,198 coding): in-set alone 162/192 ->
167/192 (TS 24, DOM 21, Rust 19, Python 18, Go 16, Java
22, C++ 24, C 23), coding-mix 144/192 -> 149/192 (C++
15 -> 20, rest flat), full-mix 145/192 -> 150/192 (TS 23,
DOM 21, Rust 18, Python 15, Go 16, Java 21, C++ 20, C
16); production identical (15/16, 0.981, foreign 0/203);
patch removal exact in every mix, final counts equal
prod-only. The coding-mix tax (alone minus coding-mix)
stays 18: the deprecated fix lifted C++ alone and mix by
the same +5, so it was a corpus-template defect, not a
mixing effect. All patches remain available, not
default co-ingest; default co-ingest remains a user
decision, as do the HTML/CSS MDN CC-BY-SA license and the
Java/C++ purpose-prose questions.

**Invariants.** Library source unchanged (one bench
example added). Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.68; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/203); patch removal exact in every mix.
Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
coding mix 184,198 facts, in-set alone 167/192, full-mix
150/192; common core 148 topics / 671 facts; glossed C++
958/5,029, Java 780/13,115, C 1,043/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control) once
the auxiliary tier stops competing for quota; then reader
impact of the symptom packs. (2) Boilerplate-template
audit across the other atomizers (the deprecated suffix
was worth +5 alone / +5 coding-mix on C++; kind/signature
templates carrying rare language-name tokens are the same
shape); gloss scope expansion continues (Java
lang/util/concurrent class level, C nameser/tcp enum long
tail, Python socket long tail; self-authored, sealed
fresh per tranche). (3) std::formatter candidate-generation
gap and std::print pack-saturation datapoint as library
pricing candidates, sealed fresh first. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 150/192, alone 167/192, coding-mix 149/192).
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.70 Cycle 70: boilerplate-template audit across atomizers -- TS-ES deprecated boilerplate fix adopted (38 statements, fresh6 5/8 -> 7/8), Rust standard-library suffix and Python duplicated-purpose forms priced and not adopted, Java atomic/locks class gloss adopted (26, fresh18 1/8 -> 8/8; concurrent tranche priced, in-set -1, not adopted), patch A/B auxiliary 88 -> 93/160 (2026-12-13)

Roadmap: §12.69 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) boilerplate-template audit across the
other atomizers plus gloss expansion, (3) std::formatter /
std::print library datapoints. Sealed fresh sets before any
variant was built (sha256 in `cycle70_fresh_seal.log`):
`queries_rust_fresh12.tsv` (8 symptom, standard-library
worded), `queries_python_fresh19.tsv` (8 symptom in
int/str/bytes/enumeration vocabulary), `queries_ts_fresh6.tsv`
(8 symptom, browser-compatibility worded),
`queries_java_fresh17.tsv` (8 symptom inside
java.util.concurrent + atomic), and `queries_java_fresh18.tsv`
(8 symptom inside atomic/locks, sealed before that bounded
form was priced on it); gold subjects verified present. No
library change. Bench additions: the query sets,
`cycle70_boilerplate.py` (audit + variant transforms),
`cycle70_java_gloss.py`, the `ts_atomize.py` template fix,
cycle-70 pricing logs, `cycle70_price.sh`, `cycle70_run.sh`,
the adopted TS-ES/Java patches, and the synced patch A/B
results/score. No push.

**Patch A/B auxiliary tier.** 88 -> 93/160 rows at sync
(hybrid1000 12 answered + 1 EMPTY); the Pi runner is alive,
was not restarted, and quota is still trickling (TPD 429
patient sleep, ~10 min retry-after at last check), so the
cf_r450 freeze (prepared §12.67, pin replication 40/40,
sha256 recorded) was not launched -- it would compete with
the running tier for the same TPD quota. Headline unchanged
and complete: paired n=40, gpt-oss-20b, reasoning_effort
low, temperature 0, EMPTY 8 rows retained as failures,
applies raw 0/40 vs 0/40, strict 5/40 vs 1/40, gold contact
26/40 vs 24/40 (hybrid-pin vs code-pin); scored 84 rows
total (auxiliary hybrid1000 strict 2/12, gold 4/12).
Resolved remains strict-applied, FAIL_TO_PASS only,
PASS_TO_PASS unchecked (hybrid 1/5, code-pin 1/1); no
resolved ranking claimed. No gold/test material ingested.

**Boilerplate audit (mechanical, all eight patches).**
`cycle70_boilerplate.py` enumerates kind/deprecated template
suffixes and duplicated purpose texts. Three shapes priced:
Rust 2,509 kind facts end "in the standard library" (the
`since_clause` fallback when no since version is known);
TS-ES 38 deprecated facts carry the identical note "A legacy
feature for browser compatibility"; Python 5,105 purpose
facts share their text with >=10 subjects (int docstring
x2,665, str x459, "An enumeration." x412), because
`add_purposes()` reads `__doc__` off the resolved object and
for constants/enum members that is the type's docstring, not
the subject's. The other patches' kind templates carry the
package/namespace/header name (discriminating, large df) and
their deprecated forms are already bare or subject-specific;
DOM duplicated purpose is 17 facts, Go 54, the rest 0.

**TS-ES deprecated boilerplate: fixed generally, adopted.**
The 38 identical notes put the rare tokens
legacy/browser/compatibility on exactly those deprecated
facts; browser-compatibility-worded symptom queries ranked
them above the gold purpose facts. `ts_atomize.py` now
normalizes that boilerplate note to the bare "X is
deprecated" form, keeping a trailing replacement sentence
when present (2 of the 38) -- a template normalization, no
name list. The adopted patch differs from pre-70 in exactly
those 38 statements (6,145 facts, unchanged count). Pricing:
sealed fresh6 5/8 -> 7/8 alone (precision 0.087 -> 0.191)
and 5/8 -> 7/8 prod mix (0.077 -> 0.141); in-set flat
24/24 alone (0.558 flat) and 23/24 prod mix; production
unchanged (15/16); removal exact. Claim scope: fresh6 is
browser-compatibility-worded by construction, n=8; reader
impact unpriced (quota).

**Rust standard-library suffix: priced, not adopted.**
Stripping " in the standard library" from the 2,509 kind
facts: sealed fresh12 flat 6/8 alone (precision 0.144 ->
0.152), 6/8 -> 7/8 prod mix but precision 0.266 -> 0.193;
in-set flat 19/24 alone with precision 0.295 -> 0.268 and
19/24 prod mix (0.345 -> 0.287); production unchanged;
removal exact. Unlike the C++ deprecated suffix (df 37),
standard/library here have df 2,509, so the idf boost is
small and removing the suffix mostly reshuffles pack
composition at a precision cost. Under the
neutral-or-worse-means-reject rule the template stays.

**Python duplicated purpose: priced, not adopted.**
Dropping purpose facts whose text is shared by >=10 subjects
on instance subjects (variable/enum member/class variable,
4,360 facts): sealed fresh19 4/8 -> 5/8 alone (precision
0.044 -> 0.070) and 4/8 -> 5/8 prod mix, but in-set alone
18/24 -> 17/24 (0.152 -> 0.147). The wider form (also
dropping inherited method docstrings, 5,075 facts) prices
fresh19 5/8 alone / 4/8 prod mix and the same in-set
17/24. Fresh gain +1 does not pay the in-set -1 in either
form, so neither is adopted; the duplicated-purpose surface
(5,105 facts) remains a recorded corpus defect whose fix
needs a form that does not flip in-set queries, not a
threshold tuned to them.

**Java concurrent gloss: split by dilution; atomic/locks
adopted (26), concurrent not adopted.**
`cycle70_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in
java.util.concurrent (62) + atomic (16) + locks (10) = 88;
no external text copied or consulted, OpenJDK prose still
held. The full 88 price sealed fresh17 0/8 -> 7/8 alone
(precision 0.000 -> 0.249) and 1/8 -> 7/8 prod mix, but
in-set alone 22/24 -> 21/24 (the Optional.get empty
constraint query is crowded out; prod-mix in-set flat
22/24). The concurrent-only bounded form (62) prices
fresh17 6/8 and the same in-set 21/24, so it is not
adopted. The atomic/locks bounded form (26) prices sealed
fresh18 1/8 -> 8/8 alone (0.007 -> 0.243) and 2/8 -> 8/8
prod mix (0.362), with in-set identical to base (22/24
alone, 0.150; 22/24 prod mix); production unchanged
(15/16); removal exact. Adopted: Java patch 29,334 ->
29,360 facts, glossed 780 -> 806 of 13,115. Claim scope:
fresh17/18 targets are inside the glossed scopes by
construction, n=8 each; reader impact unpriced (quota).

**Eight-patch full mix, adopted forms** (205,090 facts with
production, 184,224 coding): in-set alone 167/192 flat
(TS 24, DOM 21, Rust 19, Python 18, Go 16, Java 22, C++ 24,
C 23), coding-mix 149/192 flat, full-mix 150/192 flat (TS
23, DOM 21, Rust 18, Python 15, Go 16, Java 21, C++ 20, C
16); production identical (15/16, 0.981, foreign 0/203);
patch removal exact in every mix, final counts equal
prod-only. The coding-mix tax stays 18. All patches remain
available, not default co-ingest; default co-ingest remains
a user decision, as do the HTML/CSS MDN CC-BY-SA license
and the Java/C++ purpose-prose questions.

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to §12.69;
production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch coding mix 184,224 facts, in-set alone 167/192,
full-mix 150/192; common core 148 topics / 671 facts;
glossed C++ 958/5,029, Java 806/13,115, C 1,043/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control) once
the auxiliary tier stops competing for quota; then reader
impact of the symptom packs. (2) Gloss scope expansion
continues (Java lang/util class level and the concurrent
tranche's in-set flip as a pack-margin datapoint, C
nameser/tcp enum long tail, Python socket long tail;
self-authored, sealed fresh per tranche); the Python
duplicated-purpose surface needs a non-flipping form.
(3) std::formatter candidate-generation gap and std::print
pack-saturation datapoint as library pricing candidates,
sealed fresh first. (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest decision
with the updated materials (eight-patch full-mix 150/192,
alone 167/192, coding-mix 149/192). (5) Reader A/B at large
on HotpotQA after quota reset (§12.20). (6) LongMemEval for
supersession.

### 12.71 Cycle 71: Java lang class gloss adopted (107, fresh19 lang targets 0/2 -> 2/2, in-set flat; util 110 priced, in-set -1, not adopted), C tcp gloss adopted (121, fresh9 3/8 -> 8/8, in-set flat), Python duplicated-purpose alias/stub forms priced and not adopted, patch A/B auxiliary 93 -> 95/160 (2026-12-13)

Roadmap: §12.70 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java lang/util class
level, C nameser/tcp long tail, Python socket long tail) and
a non-flipping form for the Python duplicated-purpose
surface, (3) std::formatter / std::print library datapoints.
Sealed fresh sets before any variant was built (sha256 in
`cycle71_fresh_seal.log`): `queries_java_fresh19.tsv` (8
symptom inside java.lang/java.util class level),
`queries_c_fresh9.tsv` (8 symptom inside netinet/tcp socket
options), `queries_python_fresh20.tsv` (8 symptom in
int/str/bytes/enumeration vocabulary); gold subjects verified
present. No library change; the formatter/print datapoints
were not priced this cycle and remain library candidates.
Bench additions: the query sets, `cycle71_audit.py` +
`cycle71_audit.log` (mechanical enumeration),
`cycle71_java_gloss.py`, `cycle71_c_gloss.py`,
`cycle71_python.py`, cycle-71 pricing logs,
`cycle71_price.sh`, `cycle71_price2.sh`, `cycle71_run.sh`,
the adopted Java/C patches, and the synced patch A/B
results/score. No push.

**Patch A/B auxiliary tier.** 93 -> 95/160 rows at sync
(hybrid1000 14 answered + 1 EMPTY); the Pi runner is alive,
was not restarted, and TPD quota is still exhausted
(200,000/200,000 at last check, 429 patient sleep), so the
cf_r450 freeze (prepared §12.67, pin replication 40/40,
sha256 recorded) was again not launched -- it would compete
with the running tier for the same TPD quota. Headline
unchanged and complete: paired n=40, gpt-oss-20b,
reasoning_effort low, temperature 0, EMPTY 8 rows retained
as failures, applies raw 0/40 vs 0/40, strict 5/40 vs 1/40,
gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin);
scored 86 rows total (auxiliary hybrid1000 strict 2/14,
gold 5/14). Resolved remains strict-applied,
FAIL_TO_PASS only, PASS_TO_PASS unchecked (hybrid 1/5,
code-pin 1/1); no resolved ranking claimed. No gold/test
material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle71_audit.py` counts class-level subjects without a
purpose fact by package/header/module and re-audits
kind/deprecated templates plus duplicated purpose texts
across all eight patches. Java: java.util 110, java.lang
107, java.security 76, java.net 64, java.util.concurrent 62
(the §12.70 tranche, still unadopted), then smaller
packages. C: elf 2,615, arpa/nameser 384, sys/socket 248,
netinet/in 242, arpa/telnet 172, netinet/tcp 121. Python
socket: 31 subjects without purpose, mostly RDS/SOL
constants -- low value, not priced this cycle. Boilerplate
re-audit: every kind template carries a discriminating
package/namespace/header name and deprecated forms are bare
everywhere; remaining duplicated purpose is TS-ES 484 facts
in 38 texts (typed-array inherited docstrings), DOM 17,
Go 54, Python 5,105. The TS-ES duplicated surface is
recorded as a pricing candidate, not priced this cycle.

**Java lang/util class gloss: split by dilution; lang
adopted (107), util not adopted (110).**
`cycle71_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in java.lang (107)
+ java.util (110) = 217; no external text copied or
consulted, OpenJDK prose still held. The full 217 price
sealed fresh19 0/8 -> 7/8 alone (precision 0.000 -> 0.218)
and 0/8 -> 7/8 prod mix, but in-set alone 22/24 -> 21/24
(the Optional.get empty constraint query is crowded out,
the same flip as the §12.70 concurrent tranche; prod-mix
in-set flat 22/24). The util-only bounded form (110)
prices fresh19 5/8 (5 of its 6 targets) and the same
in-set 21/24, so it is not adopted. The lang-only bounded
form (107) prices fresh19 2/8 alone and 2/8 prod mix (both
lang targets reached, 0/2 -> 2/2), with in-set flat 22/24
alone (precision 0.150 -> 0.153) and 22/24 prod mix;
production unchanged (15/16); removal exact. Adopted: Java
patch 29,360 -> 29,467 facts, glossed 806 -> 913 of
13,115. Claim scope: fresh19 targets are inside the
glossed scopes by construction, n=8; reader impact
unpriced (quota).

**C tcp gloss: adopted (121).** `cycle71_c_gloss.py`
appends one self-authored purpose fact per netinet/tcp.h
subject without one (121: socket options, connection
states, header flags/options, diagnostic attributes, and
the tcphdr/tcp_info structs); no external text copied or
consulted. Pricing: sealed fresh9 3/8 -> 8/8 alone
(precision 0.115 -> 0.164) and 3/8 -> 8/8 prod mix
(0.104 -> 0.126); in-set flat 23/24 alone (0.453 ->
0.464) and 23/24 prod mix; production unchanged (15/16);
removal exact. Adopted: C patch 11,713 -> 11,834 facts,
glossed 1,043 -> 1,164 of 9,075. Claim scope: fresh9
targets are inside the glossed scope by construction,
n=8; reader impact unpriced (quota).

**Python duplicated purpose: two weaker forms priced, not
adopted.** Cycle 70 deletion flipped in-set; this cycle
prices two weaker general forms on the same population
(text shared by >=10 subjects, instance subjects, 4,360
facts, no name list). Alias stripping (keep the fact, empty
its alias column): sealed fresh20 flat 3/8 alone and prod
mix (precision identical to base), in-set alone 18/24 ->
17/24 -- the alias path is not what ranks these facts, and
the form still flips in-set. Stub replacement (keep fact
and aliases, replace the duplicated body with "A value of
its type."): fresh20 flat 3/8 alone (precision 0.033 ->
0.044) and 3/8 -> 4/8 prod mix, in-set alone flat 18/24
(0.152 -> 0.150) but prod-mix in-set 17/24 -> 16/24.
Neither form gains on sealed fresh alone, and each flips
an in-set query in some mix, so neither is adopted; the
duplicated-purpose surface (5,105 facts) remains a
recorded corpus defect. Three priced forms (deletion,
alias, stub) now all fail the non-flipping requirement,
which points at pack-margin competition rather than the
duplicated text itself.

**Eight-patch full mix, adopted forms** (205,318 facts with
production, 184,452 coding): in-set alone 167/192 flat
(TS 24, DOM 21, Rust 19, Python 18, Go 16, Java 22, C++
24, C 23), coding-mix 149/192 flat, full-mix 150/192 ->
151/192 (TS 23, DOM 21, Rust 18, Python 16, Go 16, Java
21, C++ 20, C 16; the +1 is Python, from pack-margin
reshuffling under the Java/C additions, not a Python
change); production identical (15/16, 0.981, foreign
0/203); patch removal exact in every mix, final counts
equal prod-only. The coding-mix tax stays 18. All patches
remain available, not default co-ingest; default co-ingest
remains a user decision, as do the HTML/CSS MDN CC-BY-SA
license and the Java/C++ purpose-prose questions.

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.70; production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch coding mix 184,452 facts, in-set alone
167/192, full-mix 151/192; common core 148 topics / 671
facts; glossed C++ 958/5,029, Java 913/13,115, C
1,164/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control) once
the auxiliary tier stops competing for quota; then reader
impact of the symptom packs. (2) Gloss scope expansion
continues (Java util/concurrent tranches and their shared
Optional.get in-set flip as a pack-margin datapoint, Java
security/net class level, C nameser/sys-socket long tail,
TS-ES duplicated-purpose surface pricing; self-authored,
sealed fresh per tranche); the Python duplicated-purpose
surface needs a form that survives pack-margin
competition, or a library-side margin mechanism priced on
sealed fresh. (3) std::formatter candidate-generation gap
and std::print pack-saturation datapoint as library
pricing candidates, sealed fresh first. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 151/192, alone 167/192, coding-mix 149/192).
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.72 Cycle 72: Java security+net class gloss adopted (140, fresh20 0/8 -> 6/8 alone, 7/8 prod mix, in-set flat), C sys/socket gloss adopted (248, fresh10 0/8 -> 7/8, in-set flat), TS-ES duplicated-purpose deletion/stub priced and not adopted (fresh7 7/8 -> 5/8 both forms), patch A/B auxiliary 95 -> 97/160 (2026-12-13)

Roadmap: §12.71 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java security/net class
level, C nameser/sys-socket long tail, TS-ES duplicated-purpose
pricing), (3) std::formatter / std::print library datapoints.
Sealed fresh sets before any variant was built (sha256 in
`cycle72_fresh_seal.log`): `queries_java_fresh20.tsv` (8 symptom
inside java.security/java.net class level),
`queries_c_fresh10.tsv` (8 symptom inside sys/socket.h),
`queries_ts_fresh7.tsv` (8 symptom on typed-array methods whose
purpose text is duplicated); gold subjects verified present.
No library change; the formatter/print datapoints were not
priced this cycle and remain library candidates. Bench
additions: the query sets, `cycle72_audit.py` +
`cycle72_audit.log` (mechanical enumeration),
`cycle72_java_gloss.py`, `cycle72_c_gloss.py`, `cycle72_ts.py`,
cycle-72 pricing logs, `cycle72_price_base.sh`,
`cycle72_price.sh`, `cycle72_run.sh`, the adopted Java/C
patches, and the synced patch A/B results/score. No push.

**Patch A/B auxiliary tier.** 95 -> 97/160 rows at sync
(hybrid1000 16 answered + 1 EMPTY); the Pi runner is alive,
was not restarted, and TPD quota is still exhausted
(200,000/200,000 at last check, 429 patient sleep), so the
cf_r450 freeze (prepared §12.67, pin replication 40/40,
sha256 recorded) was again not launched -- it would compete
with the running tier for the same TPD quota. Headline
unchanged and complete: paired n=40, gpt-oss-20b,
reasoning_effort low, temperature 0, EMPTY 8 rows retained
as failures, applies raw 0/40 vs 0/40, strict 5/40 vs 1/40,
gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin);
scored 88 rows total (auxiliary hybrid1000 strict 2/16,
gold 7/16). Resolved remains strict-applied,
FAIL_TO_PASS only, PASS_TO_PASS unchecked (hybrid 1/5,
code-pin 1/1); no resolved ranking claimed. No gold/test
material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle72_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-71 adoptions,
plus the TS-ES duplicated surface. Java: java.util 110 (the
§12.71 tranche, still unadopted), java.security 76, java.net
64, java.util.concurrent 62, java.security.cert 49,
java.nio.file 44. C: elf 2,615, arpa/nameser 384, sys/socket
248 (234 macros, 8 structs, 6 function-like), netinet/in 242.
TS-ES duplicated purpose: 484 facts in 38 texts (typed-array
inherited docstrings), unchanged.

**Java security+net class gloss: adopted (140).**
`cycle72_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in java.security
(76) + java.net (64) = 140; no external text copied or
consulted, OpenJDK prose still held. Pricing: sealed fresh20
0/8 -> 6/8 alone (precision 0.000 -> 0.185) and 0/8 -> 7/8
prod mix (0.000 -> 0.155); the security-only bounded form
(76) prices fresh20 4/8 (all 4 security targets) and the
net-only form (64) 2/8 alone, 3/8 prod mix, so the combined
form dominates both and no dilution split is needed. In-set
flat 22/24 alone (precision 0.153 -> 0.152) and 22/24 prod
mix for the combined and both bounded forms; production
unchanged (15/16); removal exact. Adopted: Java patch
29,467 -> 29,607 facts, glossed 913 -> 1,053 of 13,115.
Claim scope: fresh20 targets are inside the glossed scopes
by construction, n=8; reader impact unpriced (quota). The
two fresh20 misses alone are InetAddress (crowded out) and
CookieManager (pack of 3, gate-side); CookieManager is
reached in prod mix.

**C sys/socket gloss: adopted (248).**
`cycle72_c_gloss.py` appends one self-authored purpose fact
per sys/socket.h subject without one (248: address/protocol
families, socket types and options, message flags, ancillary
types, shutdown arguments, CMSG macros, and the
msghdr/sockaddr family structs; family/protocol/level pairs
share one authored description with the role word differing);
no external text copied or consulted. Pricing: sealed
fresh10 0/8 -> 7/8 alone (precision 0.000 -> 0.312) and
0/8 -> 7/8 prod mix (0.000 -> 0.306); in-set flat 23/24
alone (0.464 -> 0.462) and 23/24 prod mix; production
unchanged (15/16); removal exact. Adopted: C patch
11,834 -> 12,082 facts, glossed 1,164 -> 1,412 of 9,075.
Claim scope: fresh10 targets are inside the glossed scope by
construction, n=8; reader impact unpriced (quota). The one
fresh10 miss is AF_UNIX (pack of 3, gate-side, both mixes).

**TS-ES duplicated purpose: deletion and stub priced, not
adopted.** `cycle72_ts.py` prices two general forms on the
484-fact / 38-text surface (text shared by >=10 subjects, no
name list). Deletion: sealed fresh7 7/8 -> 5/8 alone
(precision 0.116 -> 0.086) and 7/8 -> 5/8 prod mix, in-set
alone 24/24 -> 23/24, prod-mix in-set 23/24 -> 22/24. Stub
replacement (keep fact and aliases, body replaced with "A
value of its type."): fresh7 7/8 -> 5/8 alone (0.116 ->
0.085) and 7/8 -> 5/8 prod mix, in-set alone 24/24 ->
23/24, prod-mix in-set 23/24 -> 22/24. Unlike Python, where
the duplicated text was neutral on sealed fresh and only
flipped in-set by pack margin, the TS-ES duplicated text is
load-bearing: it is the only purpose vocabulary the
typed-array subjects carry, so removing or stubbing it loses
sealed-fresh reach directly. Neither form is adopted; the
surface remains as-is and is no longer a removal candidate
without a replacement vocabulary.

**Eight-patch full mix, adopted forms** (205,706 facts with
production, 184,840 coding): in-set alone 167/192 flat
(TS 24, DOM 21, Rust 19, Python 18, Go 16, Java 22, C++
24, C 23), coding-mix 149/192 flat, full-mix 151/192 flat
(TS 23, DOM 21, Rust 18, Python 16, Go 16, Java 21, C++
20, C 16); production identical (15/16, 0.981, foreign
0/203); patch removal exact in every mix, final counts
equal prod-only. The coding-mix tax stays 18. All patches
remain available, not default co-ingest; default co-ingest
remains a user decision, as do the HTML/CSS MDN CC-BY-SA
license and the Java/C++ purpose-prose questions.

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.71; production gold 15/16 prod-only (0.991) and in the
eight-patch full mix (0.981, foreign 0/203); patch removal
exact in every mix. Corpus totals: eight available coding
patches (plus WebWorker and common core, also available),
eight-patch coding mix 184,840 facts, in-set alone
167/192, full-mix 151/192; common core 148 topics / 671
facts; glossed C++ 958/5,029, Java 1,053/13,115, C
1,412/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control) once
the auxiliary tier stops competing for quota; then reader
impact of the symptom packs. (2) Gloss scope expansion
continues (Java util/concurrent tranches and their shared
Optional.get in-set flip as a pack-margin datapoint, Java
security.cert / nio.file class level, C nameser/netinet-in
long tail; self-authored, sealed fresh per tranche); the
Python duplicated-purpose surface needs a form that survives
pack-margin competition, or a library-side margin mechanism
priced on sealed fresh; TS-ES duplicated purpose is
load-bearing and closed as a removal candidate. (3)
std::formatter candidate-generation gap and std::print
pack-saturation datapoint as library pricing candidates,
sealed fresh first. (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest decision
with the updated materials (eight-patch full-mix 151/192,
alone 167/192, coding-mix 149/192). (5) Reader A/B at large
on HotpotQA after quota reset (§12.20). (6) LongMemEval for
supersession.

### 12.73 Cycle 73: Java security.cert+nio.file class gloss adopted (93, fresh21 0/8 -> 7/8, in-set flat), C netinet/in gloss adopted (242, fresh11 1/8 -> 8/8, in-set alone 23/24 -> 24/24), purpose-saturation full-signature keying adopted (sealed fresh cpp14 3/8 -> 4/8, eight-patch alone 168 -> 170, coding-mix 149 -> 150, full-mix 151 -> 152), patch A/B auxiliary 97 -> 103/160 (2026-12-13)

Roadmap: §12.72 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java security.cert /
nio.file, C nameser/netinet-in), (3) std::formatter /
std::print library datapoints. Sealed fresh sets before any
variant was built (sha256 in `cycle73_fresh_seal.log`):
`queries_java_fresh21.tsv` (8 symptom inside
java.security.cert/java.nio.file class level),
`queries_c_fresh11.tsv` (8 symptom inside netinet/in.h),
and for the library pricing `queries_cpp_fresh14.tsv`,
`queries_c_fresh12.tsv`, `queries_java_fresh22.tsv` (8
symptom each inside already-glossed scopes); gold subjects
verified present. Bench additions: the query sets,
`cycle73_audit.py` + `cycle73_audit.log` (mechanical
enumeration), `cycle73_java_gloss.py`, `cycle73_c_gloss.py`,
`examples/cycle73_diag.rs`, cycle-73 pricing logs and
scripts, the adopted Java/C patches, and the synced patch
A/B results/score. Library change: purpose-saturation
keying in `src/pack.rs` (below). No push.

**Patch A/B auxiliary tier.** 97 -> 103/160 rows at sync
(hybrid1000 22 answered + 1 EMPTY); the Pi runner is alive,
was not restarted, and quota is still shared with the
running tier, so the cf_r450 freeze (prepared §12.67, pin
replication 40/40, sha256 recorded) was again not launched.
Headline unchanged and complete: paired n=40, gpt-oss-20b,
reasoning_effort low, temperature 0, EMPTY 8 rows retained
as failures, applies raw 0/40 vs 0/40, strict 5/40 vs 1/40,
gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin);
scored 94 rows total (auxiliary hybrid1000 strict 3/22,
gold 11/22). Resolved remains strict-applied,
FAIL_TO_PASS only, PASS_TO_PASS unchecked (hybrid 1/5,
code-pin 1/1); no resolved ranking claimed. No gold/test
material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle73_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-72 adoptions.
Java: java.util 110, java.util.concurrent 62,
java.security.cert 49, java.nio.file 44,
java.util.function 43, javax.net.ssl 41. C: elf 2,615,
arpa/nameser 384, netinet/in 242, arpa/telnet 172,
inttypes 155. This cycle prices Java cert+nio.file and C
netinet/in; nameser (384) remains the next C tranche.

**Java security.cert+nio.file class gloss: adopted (93).**
`cycle73_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in
java.security.cert (49) + java.nio.file (44) = 93; no
external text copied or consulted, OpenJDK prose still
held. Pricing: sealed fresh21 0/8 -> 7/8 alone (precision
0.000 -> 0.146) and 0/8 -> 7/8 prod mix (0.000 -> 0.134);
the cert-only bounded form (49) prices fresh21 3/8 and the
nio-only form (44) 4/8, so the combined form dominates
both. In-set flat 22/24 alone (precision 0.152 -> 0.152)
and 22/24 prod mix; production unchanged (15/16); removal
exact. Adopted: Java patch 29,607 -> 29,700 facts, glossed
1,053 -> 1,146 of 13,115. Claim scope: fresh21 targets are
inside the glossed scopes by construction, n=8; reader
impact unpriced (quota). The one fresh21 miss is X509CRL
(crowded out by the CRL family band).

**C netinet/in gloss: adopted (242).**
`cycle73_c_gloss.py` appends one self-authored purpose
fact per netinet/in.h subject without one (242: IPPROTO
protocol numbers sharing one authored description per
protocol, INADDR/IN6 address constants and test macros,
IP/IPV6/MCAST socket options, sockaddr_in/in6 and the
multicast request structs, byte-order functions); no
external text copied or consulted. Pricing: sealed fresh11
1/8 -> 8/8 alone (precision 0.062 -> 0.158) and 2/8 -> 8/8
prod mix (0.068 -> 0.178); in-set alone 23/24 -> 24/24
(precision 0.462 -> 0.426, the free/null constraint query
recovered alone) and 23/24 prod mix (0.416 -> 0.381);
production unchanged (15/16); removal exact. Adopted: C
patch 12,082 -> 12,324 facts, glossed 1,412 -> 1,654 of
9,075. Claim scope: fresh11 targets are inside the glossed
scope by construction, n=8; reader impact unpriced
(quota).

**AF_UNIX miss diagnosed: purpose-saturation tie band.**
`cycle73_diag` on the cycle-72 corpus: the four AF/PF x
UNIX/LOCAL purpose facts tie at the top score (88.71) with
identical predicate signatures ("purpose family for local
unix domain sockets named by filesystem paths" -- entity
extraction removes the capitalised Address/Protocol), so
predicate-class saturation keys all four alike and the
third tied candidate's gain (0.7^2 = 0.49 of top) falls
under the 0.55 marginal-gain floor; AF_UNIX ranked third
in the tie and was excluded behind a 0.65x kind fact. Not
a gate failure (pack of 3, gate passed). The same
mechanism is the std::print pack-saturation datapoint
(§12.69): a purpose fact's signature is "purpose" plus its
gloss words, and class truncation keys saturation by an
arbitrary gloss prefix, merging unrelated purpose facts
that share their first gloss words. After the gloss73 C
adoption the AF pair outscores the PF pair (109.35 vs
102.13) and AF_UNIX packs even under the old keying; the
mechanism was priced on sealed fresh regardless, not on
the AF query itself.

**Purpose-saturation keying: full-signature form adopted,
per-subject form priced and not adopted.** Two general
forms, no name list, same-binary env toggle
(`BABELEA_PURPOSE_SAT`): `full` keys purpose facts by
their full predicate signature (identical-gloss dedup
only); `subject` keys them per subject (no cross-subject
saturation). Sealed fresh: cpp14 3/8 -> 4/8 alone and
prod mix under both forms (precision 0.027 -> 0.039; the
std::formatter query recovered), c12 8/8 flat (precision
0.385 -> 0.377 full, 0.376 subject), java22 8/8 flat
identical. In-set alone under `full`: C++ 24/24, C 24/24,
Java 22/24 (reach flat, precision -0.004..-0.006).
Eight-patch mixes decide between the forms: base keying
alone 168/192, coding-mix 149/192, full-mix 151/192;
`subject` alone 170, coding-mix 149, full-mix 150
(Python +1, Go -1, Java -1 in full mix); `full` alone
170, coding-mix 150, full-mix 152 (DOM/Python alone +1
each, C coding/full +1, Python coding/full +1, Go coding
-1). Production identical under all forms (15/16, 0.981,
foreign 0/204); removal exact. `full` is adopted as the
default keying; `BABELEA_PURPOSE_SAT=class` reproduces
the pre-cycle-73 keying and `=subject` keeps the priced
form. Claim scope: fresh sets are symptom queries inside
glossed scopes, n=8 each; the mix gains are single-query
flips, recorded as such; reader impact unpriced (quota).
The coding-mix tax under the adopted form is 20
(alone 170 - coding-mix 150): the alone gains (DOM,
Python) do not all survive co-ingest, and no general
mechanism for the tax was priced this cycle beyond this
keying (CAND_K=128 remains rejected, §12.68).

**Eight-patch full mix, adopted forms** (206,041 facts
with production, 185,175 coding): in-set alone 170/192
(TS 24, DOM 22, Rust 19, Python 19, Go 16, Java 22, C++
24, C 24), coding-mix 150/192, full-mix 152/192 (TS 23,
DOM 21, Rust 18, Python 17, Go 15, Java 21, C++ 20, C
17); production identical (15/16, 0.981, foreign 0/204);
patch removal exact in every mix, final counts equal
prod-only. All patches remain available, not default
co-ingest; default co-ingest remains a user decision, as
do the HTML/CSS MDN CC-BY-SA license and the Java/C++
purpose-prose questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.72 under the adopted
keying; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/204); patch
removal exact in every mix. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch coding mix 185,175 facts,
in-set alone 170/192, full-mix 152/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,146/13,115, C 1,654/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier stops competing for quota; then
reader impact of the symptom packs. (2) Gloss scope
expansion continues (C arpa/nameser 384 as the next C
tranche, split pricing if dilution appears; Java util /
concurrent tranches and their shared Optional.get in-set
flip, java.util.function 43, javax.net.ssl 41;
self-authored, sealed fresh per tranche); the Python
duplicated-purpose surface needs a form that survives
pack-margin competition. (3) Coding-mix tax (20) general
mechanisms beyond purpose keying, sealed fresh first.
(4) Coding corpus: HTML/CSS (MDN CC-BY-SA) license
decision held; default co-ingest decision with the
updated materials (eight-patch full-mix 152/192, alone
170/192, coding-mix 150/192). (5) Reader A/B at large on
HotpotQA after quota reset (§12.20). (6) LongMemEval for
supersession.

### 12.74 Cycle 74: Java util.function+javax.net.ssl class gloss adopted (84, fresh23 0/8 -> 8/8, in-set flat), C arpa/nameser modern-form gloss adopted (171 of 384, fresh13 modern targets 4/4, in-set flat; all/legacy forms priced, in-set -1, not adopted), floor-scale forms priced and not adopted (scale 0.9 coding-mix 150 -> 152, full-mix 152 -> 154, production precision 0.981 -> 0.971, foreign 0/204 -> 1/244), patch A/B auxiliary 103 -> 106/160 (2026-12-13)

Roadmap: §12.73 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (C arpa/nameser 384 split
pricing, Java util/concurrent and their Optional.get flip,
java.util.function 43, javax.net.ssl 41), (3) coding-mix tax
(20) general mechanisms beyond purpose keying, sealed fresh
first, (4) X509CRL family-band diagnosis. Sealed fresh sets
before any variant was built (sha256 in
`cycle74_fresh_seal.log`): `queries_java_fresh23.tsv` (8
symptom inside java.util.function/javax.net.ssl class level),
`queries_c_fresh13.tsv` (8 symptom inside arpa/nameser.h,
4 modern ns_* + 4 legacy targets; one target, ns_t_mx, was
found already glossed in an earlier cycle and replaced with
ns_t_dnskey and re-sealed before any variant was built), and
for the library pricing `queries_java_fresh24.tsv`,
`queries_c_fresh14.tsv`, `queries_cpp_fresh15.tsv` (8 symptom
each inside already-glossed scopes); gold subjects verified
present. Bench additions: the query sets, `cycle74_audit.py`
+ `cycle74_audit.log` (mechanical enumeration),
`cycle74_java_gloss.py`, `cycle74_c_gloss.py`,
`cycle74_x509crl_diag.log`, cycle-74 pricing logs and
scripts, the adopted Java/C patches, and the synced patch
A/B results/score. Library change: floor-scale env toggles
in `src/pack.rs`, default unchanged (below). No push.

**Patch A/B auxiliary tier.** 103 -> 106/160 rows at sync
(hybrid1000 24 answered + 2 EMPTY); the Pi runner is alive,
was not restarted, and quota is still shared with the
running tier, so the cf_r450 freeze (prepared §12.67, pin
replication 40/40, sha256 recorded) was again not launched.
Headline unchanged and complete: paired n=40, gpt-oss-20b,
reasoning_effort low, temperature 0, EMPTY 8 rows retained
as failures, applies raw 0/40 vs 0/40, strict 5/40 vs 1/40,
gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin);
scored 96 rows total (auxiliary hybrid1000 strict 3/24,
gold 12/24). Resolved remains strict-applied,
FAIL_TO_PASS only, PASS_TO_PASS unchecked (hybrid 1/5,
code-pin 1/1); no resolved ranking claimed. No gold/test
material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle74_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-73 adoptions.
Java: java.util 110, java.util.concurrent 62,
java.util.function 43, javax.net.ssl 41,
java.security.spec 35, java.lang.reflect 33. C: elf 2,615,
arpa/nameser 384, arpa/telnet 172, inttypes 155. This cycle
prices Java function+ssl and C nameser (split forms);
util/concurrent and its Optional.get flip remain for a
bounded-form pricing.

**Java util.function+javax.net.ssl class gloss: adopted
(84).** `cycle74_java_gloss.py` appends one self-authored
purpose fact per class-level subject without one in
java.util.function (43) + javax.net.ssl (41) = 84; no
external text copied or consulted, OpenJDK prose still
held. Pricing: sealed fresh23 0/8 -> 8/8 alone (precision
0.000 -> 0.121) and 0/8 -> 7/8 prod mix (0.000 -> 0.059;
the Supplier query misses in prod mix); the function-only
bounded form (43) prices fresh23 4/8 alone and 3/8 prod
mix, the ssl-only form (41) 4/8 and 4/8, so the combined
form dominates both. In-set flat 22/24 alone (precision
0.152 -> 0.148) and 22/24 prod mix; production unchanged
(15/16); removal exact. Adopted: Java patch 29,700 ->
29,784 facts, glossed 1,146 -> 1,230 of 13,115. Claim
scope: fresh23 targets are inside the glossed scopes by
construction, n=8; reader impact unpriced (quota).

**C arpa/nameser gloss: modern form adopted (171), all and
legacy forms priced and not adopted.**
`cycle74_c_gloss.py` appends one self-authored purpose fact
per nameser subject without one (384: DNS record types,
response codes, classes, opcodes, sections and header flags
sharing one authored description per value across modern
and legacy names, KEY/SIG/TSIG constants, sizes, the ns_*
parser functions and types; 10 core ns_t_* record types
were already glossed and are outside the tranche); no
external text copied or consulted. Split pricing: the
all form (384) prices sealed fresh13 0/8 -> 8/8 alone and
prod mix, but in-set alone 24/24 -> 23/24 (the rand
constraint query) and precision 0.422 -> 0.198; the legacy
form (213, NS_* macros and pre-ns_ names) prices fresh13
4/8 (its 4 targets) with the same in-set -1 (23/24,
precision 0.277); the modern form (171, ns_* subjects)
prices fresh13 4/8 (its 4 targets, 4/4) with in-set flat
24/24 alone (precision 0.422 -> 0.293) and 23/24 prod mix
flat. By the standing rule (an in-set flip rejects the
form, as with Java util/concurrent), the modern form is
adopted and the legacy half remains unglossed, priced.
Adopted: C patch 12,324 -> 12,495 facts, glossed 1,654 ->
1,825 of 9,075; production unchanged (15/16); removal
exact. Claim scope: fresh13 targets are inside the scope
by construction, n=8; the precision drop under the modern
form is recorded, not hidden; reader impact unpriced
(quota).

**X509CRL miss diagnosed: saturated marginal gain under
the floor, budget to spare.** `cycle73_diag` on the
cycle-73 corpus (`cycle74_x509crl_diag.log`): on the
fresh21 wording the X509CRL purpose fact ranks 20th at
0.519x top (the CRL gloss matches the query nearly
verbatim and tops the pack; a Certificate kind/signature
tie band sits at 0.650x), and its saturated marginal gain
falls under the effective floor, so the pack stops at 10
facts / 213 tokens with budget unused. On the fresh24
wording (X.509 named) the same fact packs at rank 11. Not
a gate failure and not a candidate-generation failure
(the fact is a candidate); it is the marginal-gain floor
doing exactly its band-noise job on a sibling of the top
hit. No name-list patch was made.

**Floor-scale forms: priced, not adopted.** Same-binary
env toggle (`BABELEA_FLOOR_SCALE`, multiplies both
effective floors; default 1.0): sealed fresh reach is flat
at scale 0.9 and 0.8 (java24 8/8, c14 8/8, cpp15 7/8 at
every scale; the std::mutex miss does not recover) with
precision falling monotonically (cpp15 alone 0.183 ->
0.139 -> 0.118). The eight-patch mixes are the only place
reach moves: scale 0.9 alone 170 flat, coding-mix 150 ->
152 (C++ 20 -> 21, C 17 -> 18), full-mix 152 -> 154,
coding-mix tax 20 -> 18 — but production pays: prod-only
precision 0.991 -> 0.969, full-mix precision 0.981 ->
0.971, foreign 0/204 -> 1/244. The bounded form
(`BABELEA_FLOOR_SCALE_TYPED`, scale only outside the prose
regime) prices identical to the unbounded form on sealed
fresh cpp15, so no bounded form separates coding gain
from production cost here. Not adopted as default; the
toggles stay for pricing, default behaviour byte-identical
to cycle 73. Claim scope: fresh sets are symptom queries
inside glossed scopes, n=8 each; the mix gains are
single-query flips against a production foreign leak,
recorded as such; reader impact unpriced (quota).

**Eight-patch full mix, adopted forms** (206,296 facts
with production, 185,430 coding): in-set alone 170/192
(TS 24, DOM 22, Rust 19, Python 19, Go 16, Java 22, C++
24, C 24), coding-mix 150/192, full-mix 152/192 (TS 23,
DOM 21, Rust 18, Python 17, Go 15, Java 21, C++ 20, C
17); production identical (15/16, 0.981, foreign 0/204);
patch removal exact in every mix, final counts equal
prod-only. All patches remain available, not default
co-ingest; default co-ingest remains a user decision, as
do the HTML/CSS MDN CC-BY-SA license and the Java/C++
purpose-prose questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.73; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
coding mix 185,430 facts, in-set alone 170/192, full-mix
152/192; common core 148 topics / 671 facts; glossed C++
958/5,029, Java 1,230/13,115, C 1,825/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier stops competing for quota; then
reader impact of the symptom packs. (2) Gloss scope
expansion continues (Java util 110 / concurrent 62 bounded
forms around their shared Optional.get in-set flip,
java.security.spec 35, java.lang.reflect 33; C arpa/telnet
172, inttypes 155, and the priced-but-unadopted nameser
legacy half 213 if a form survives its in-set flip;
self-authored, sealed fresh per tranche); the Python
duplicated-purpose surface needs a form that survives
pack-margin competition. (3) Coding-mix tax (20) general
mechanisms beyond purpose keying and floor scale, sealed
fresh first — the floor route buys mix reach only at
production precision/foreign cost. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 152/192, alone 170/192, coding-mix 150/192).
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.75 Cycle 75: Java security.spec + lang.reflect (anchored) class gloss adopted (68, fresh25 3/8 -> 5/8 combined form priced, in-set flip isolated to unanchored reflect wording; anchored form fresh27 1/8 -> 5/8, in-set flat), C arpa/telnet gloss adopted (172, fresh15 0/8 -> 8/8, in-set flat), nameser legacy NS_* split form adopted (85 of 213, fresh13 4/8 -> 5/8, in-set flat; T_*/plain forms flip in-set, not adopted), source-pack saturation priced and not adopted (0.9 coding-mix 150 -> 144, full-mix 152 -> 145, production identical), patch A/B auxiliary 106 -> 111/160 (2026-12-13)

Roadmap: §12.74 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java util/concurrent
bounded forms, security.spec 35, lang.reflect 33; C
arpa/telnet 172, inttypes 155, nameser legacy half 213 split
forms), (3) coding-mix tax (20) general mechanisms beyond
purpose keying and floor scale, sealed fresh first. Sealed
fresh sets before any variant was built (sha256 in
`cycle75_fresh_seal.log`): `queries_java_fresh25.tsv` (8
symptom inside java.security.spec/java.lang.reflect class
level), `queries_c_fresh15.tsv` (8 symptom inside
arpa/telnet.h), and for the library pricing
`queries_java_fresh26.tsv`, `queries_c_fresh16.tsv`,
`queries_cpp_fresh16.tsv` (8 symptom each inside
already-glossed scopes); gold subjects verified present.
`queries_java_fresh27.tsv` (8 symptom inside
java.lang.reflect, subjects disjoint from fresh25) was sealed
after the unanchored reflect form flipped the in-set and
before either bounded reflect form was built. Bench
additions: the query sets, `cycle75_audit.py` +
`cycle75_audit.log` (mechanical enumeration),
`cycle75_java_gloss.py`, `cycle75_java_reflect.py`,
`cycle75_c_gloss.py`, `cycle75_nameser.py`, cycle-75 pricing
logs and scripts, the adopted Java/C patches, and the synced
patch A/B results/score. Library change: source-pack
saturation env toggle in `src/pack.rs`, default unchanged
(below). No push.

**Patch A/B auxiliary tier.** 106 -> 111/160 rows at sync
(hybrid1000 29 answered + 2 EMPTY); the Pi runner is alive,
was not restarted, and TPD quota is still exhausted
(200,000/200,000, 429 patient sleep), so the cf_r450 freeze
(prepared §12.67, pin replication 40/40, sha256 recorded) was
again not launched. Headline unchanged and complete: paired
n=40, gpt-oss-20b, reasoning_effort low, temperature 0, EMPTY
8 rows retained as failures, applies raw 0/40 vs 0/40, strict
5/40 vs 1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs
code-pin); scored 101 rows total (auxiliary hybrid1000
strict 3/29, gold 17/29). Resolved remains strict-applied,
FAIL_TO_PASS only, PASS_TO_PASS unchecked (hybrid 1/5,
code-pin 1/1); no resolved ranking claimed. No gold/test
material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle75_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-74 adoptions.
Java: java.util 110, java.util.concurrent 62,
java.security.spec 35, java.lang.reflect 33,
java.nio.channels 28, javax.crypto 27. C: elf 2,615,
arpa/nameser 213 (the unadopted legacy half), arpa/telnet
172, inttypes 155. The nameser legacy half splits by general
prefix class into T_* record-type macros 79, NS_* macros 85,
and plain legacy names 49. This cycle prices Java
spec+reflect, C telnet, and the nameser legacy split forms;
util/concurrent and its Optional.get flip remain, now with
the anchored-wording form below as a candidate.

**Java security.spec + lang.reflect gloss: spec form and
anchored reflect form adopted (68), unanchored combined and
reflect forms priced and not adopted.**
`cycle75_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in
java.security.spec (35) + java.lang.reflect (33) = 68; no
external text copied or consulted, OpenJDK prose still held.
Pricing: sealed fresh25 3/8 -> 5/8 alone (precision 0.031 ->
0.111) and 4/8 -> 5/8 prod mix, but in-set alone 22/24 ->
18/24. Split pricing isolates the flip: the spec-only form
(35) prices fresh25 4/8 (its targets 3/4; ECParameterSpec
still misses) with in-set flat 22/24 alone at identical
precision (0.148) and 22/24 prod mix; the reflect-only form
(33) prices fresh25 4/8 with the full in-set flip (18/24
alone, 22/24 prod mix) — single generic English subject
names (Field, Method, Type) carry gloss wording that matches
almost any Java query and crowds named/symptom packs. Two
general bounded reflect forms were then priced on sealed
fresh27 (base 1/8 alone and prod mix): compound-name only
(23 subjects whose name has two or more capitalised parts,
original wording) prices fresh27 1/8 -> 4/8 alone with
in-set flat 22/24; domain-anchored wording (all 33, every
line anchored on reflective-access vocabulary) prices
fresh27 1/8 -> 5/8 alone (precision 0.009 -> 0.081) and
1/8 -> 5/8 prod mix with in-set flat 22/24 alone and prod
mix. The anchored form dominates and is adopted with the
spec form: Java patch 29,784 -> 29,852 facts, glossed
1,230 -> 1,298 of 13,115; production unchanged (15/16);
removal exact. Claim scope: fresh25/fresh27 targets are
inside the glossed scopes by construction, n=8 each; the
adopted anchored form was not re-priced on fresh25 (its
Field/Method targets may still miss); reader impact
unpriced (quota).

**C arpa/telnet gloss: adopted (172).**
`cycle75_c_gloss.py` appends one self-authored purpose fact
per arpa/telnet.h subject without one (172: option codes,
commands and linemode special characters sharing one authored
description per value across their TELOPT_/command/SLC_
names, authentication/encryption subnegotiation constants,
mode and flow-control bits, name tables); no external text
copied or consulted. Pricing: sealed fresh15 0/8 -> 8/8
alone (precision 0.000 -> 0.123) and 0/8 -> 8/8 prod mix;
in-set flat 24/24 alone (precision 0.293 -> 0.278) and
23/24 prod mix flat; production unchanged (15/16); removal
exact. Adopted (with the nameser NS_* form below): C patch
12,495 -> 12,752 facts, glossed 1,825 -> 2,082 of 9,075.
Claim scope: fresh15 targets are inside the scope by
construction, n=8; reader impact unpriced (quota).

**Nameser legacy split forms: NS_* form adopted (85), T_*,
plain and union forms priced and not adopted.**
`cycle75_nameser.py` partitions the cycle-74 self-authored
legacy gloss (213, in-set flip, §12.74) by general prefix
class only. Pricing on sealed fresh13 (base 4/8 alone and
prod mix, in-set 24/24 alone, 23/24 prod mix): the T_* form
(79) prices fresh13 5/8 with in-set 23/24; the plain form
(49) prices fresh13 6/8 with in-set 23/24; the NS_* form
(85) prices fresh13 5/8 alone and prod mix (the NS_PACKETSZ
target recovered) with in-set flat 24/24 alone (precision
0.293 -> 0.288) and 23/24 prod mix flat; every pairwise
union (t-ns 164, t-plain 128, ns-plain 134) prices fresh13
6-7/8 with in-set 23/24. The flip therefore lives in the
T_* and plain classes, not the NS_* class. By the standing
rule (an in-set flip rejects the form), the NS_* form is
adopted and the T_*/plain remainder (128) stays unglossed,
priced. Combined adopted C check (telnet + NS_*): fresh13
5/8, fresh15 8/8, in-set 24/24 alone (precision 0.285) and
23/24 prod mix; production unchanged (15/16); removal
exact. Claim scope: fresh13 targets are inside the scope by
construction, n=8; reader impact unpriced (quota).

**Source-pack saturation: priced, not adopted.** Same-binary
env toggle (`BABELEA_PACK_SAT`, gain multiplied by
f^(facts already selected from the same source pack), active
only when the candidate set spans at least two source packs
so single-patch and production-only packs are unchanged by
construction; default 1.0): sealed fresh alone is identical
at every scale (java26 7/8, c16 8/8, cpp16 7/8); prod-mix
precision rises where reach is flat (java26 6/8, precision
0.068 -> 0.124/0.164/0.185 at 0.9/0.85/0.8; c16 8/8,
0.124 -> 0.144/0.160/0.160) but cpp16 prod-mix reach falls
7/8 -> 6/8 at every scale (precision 0.097 -> 0.092). The
eight-patch mixes at 0.9 decide against it: alone 170/192
flat, coding-mix 150 -> 144 (Rust 18 -> 16, Python 17 ->
14, Go 14 -> 12, C 17 -> 18), full-mix 152 -> 145,
coding-mix tax 20 -> 26, production identical (15/16,
0.981, foreign 0/204); removal exact. The gold patch's own
repeated evidence is discounted along with the foreign band,
so source diversity is the wrong axis at this granularity.
0.85/0.8 were not priced on the mixes (fresh reach already
falls at 0.9). Not adopted as default; the toggle stays for
pricing, default behaviour byte-identical to cycle 74.
Claim scope: fresh sets are symptom queries inside glossed
scopes, n=8 each; reader impact unpriced (quota).

**Eight-patch full mix, adopted forms** (206,621 facts with
production, 185,755 coding): in-set alone 170/192 (TS 24,
DOM 22, Rust 19, Python 19, Go 16, Java 22, C++ 24, C 24),
coding-mix 150/192, full-mix 152/192 (TS 23, DOM 21, Rust
18, Python 17, Go 15, Java 21, C++ 20, C 17); production
identical (15/16, 0.981, foreign 0/204); patch removal
exact in every mix, final counts equal prod-only. All
patches remain available, not default co-ingest; default
co-ingest remains a user decision, as do the HTML/CSS MDN
CC-BY-SA license and the Java/C++ purpose-prose questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe, Japanese gate (relevant 30/30,
leaks 0/24) and English production gate (leaks 0/10) logs
byte-identical to §12.74; production gold 15/16 prod-only
(0.991) and in the eight-patch full mix (0.981, foreign
0/204); patch removal exact in every mix. Corpus totals:
eight available coding patches (plus WebWorker and common
core, also available), eight-patch coding mix 185,755
facts, in-set alone 170/192, full-mix 152/192; common core
148 topics / 671 facts; glossed C++ 958/5,029, Java
1,298/13,115, C 2,082/9,075.

**Next candidates**: (1) Launch the prepared cf_r450 freeze
(40 cf rows against the completed pin control) once the
auxiliary tier stops competing for quota; then reader
impact of the symptom packs. (2) Gloss scope expansion
continues (Java util 110 / concurrent 62 repriced with
domain-anchored wording against their Optional.get flip,
java.nio.channels 28, javax.crypto 27; C inttypes 155 and
the nameser T_*/plain remainder 128 if an anchored or
bounded form survives its in-set flip; self-authored, sealed
fresh per tranche); the Python duplicated-purpose surface
needs a form that survives pack-margin competition.
(3) Coding-mix tax (20) general mechanisms beyond purpose
keying, floor scale and source-pack saturation, sealed
fresh first — candidate generation and saturation axes
priced so far buy mix reach only at production or in-set
cost, or lose it outright. (4) Coding corpus: HTML/CSS
(MDN CC-BY-SA) license decision held; default co-ingest
decision with the updated materials (eight-patch full-mix
152/192, alone 170/192, coding-mix 150/192). (5) Reader A/B
at large on HotpotQA after quota reset (§12.20).
(6) LongMemEval for supersession.

### 12.76 Cycle 76: Java util/concurrent anchored, compound and no-exception forms priced, all flip in-set, not adopted (fresh28 0/8 -> 8/8, fresh29 2/8 -> 8/8, in-set 22/24 -> 21/24 every form); Java channels+crypto gloss adopted (55, fresh30 1/8 -> 8/8, in-set flat); C inttypes anchored-noptr gloss adopted (144 of 155, fresh17 0/8 -> 7/8, in-set flat; full/anchored/PRI/SCN forms flip), bridge-subject-alpha and gain-alpha axes priced not adopted (alpha 0.45 fresh precision up, alone 170 -> 166/192, full-mix 152 -> 150/192), patch A/B auxiliary 111 -> 112/160 (2026-12-13)

Roadmap: §12.75 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java util 110 /
concurrent 62 anchored repricing, java.nio.channels 28,
javax.crypto 27; C inttypes 155, nameser T_*/plain 128),
(3) coding-mix tax (20) general mechanisms beyond purpose
keying, floor scale and source-pack saturation, sealed
fresh first. Sealed fresh sets before any variant was built
(sha256 in `cycle76_fresh_seal.log`): `queries_java_fresh28.tsv`
(8 symptom inside java.util), `queries_java_fresh29.tsv`
(8 symptom inside java.util.concurrent),
`queries_java_fresh30.tsv` (8 symptom inside
java.nio.channels/javax.crypto), `queries_c_fresh17.tsv`
(8 symptom inside inttypes), and for the library pricing
`queries_java_fresh31.tsv`, `queries_c_fresh18.tsv`,
`queries_cpp_fresh17.tsv` (8 symptom each inside
already-glossed scopes); gold subjects verified present.
Bench additions: the query sets, `cycle76_audit.py` +
`cycle76_audit.log` (mechanical enumeration),
`cycle76_java_gloss.py`, `cycle76_c_gloss.py`, cycle-76
pricing logs and scripts, the adopted Java/C patches, and
the synced patch A/B results/score. No library source
change; mechanism pricing used existing env toggles only.
No push.

**Patch A/B auxiliary tier.** 111 -> 112/160 rows at sync
(hybrid1000 30 answered + 2 EMPTY); the Pi runner is alive,
was not restarted, and TPD quota is still exhausted
(200,000/200,000, 429 patient sleep), so the cf_r450 freeze
(prepared §12.67, pin replication 40/40, sha256 recorded)
was again not launched. Headline unchanged and complete:
paired n=40, gpt-oss-20b, reasoning_effort low,
temperature 0, EMPTY 8 rows retained as failures, applies
raw 0/40 vs 0/40, strict 5/40 vs 1/40, gold contact 26/40
vs 24/40 (hybrid-pin vs code-pin); scored 102 rows total
(auxiliary hybrid1000 strict 3/30, gold 18/30). Resolved
remains strict-applied, FAIL_TO_PASS only, PASS_TO_PASS
unchecked (hybrid 1/5, code-pin 1/1); no resolved ranking
claimed. No gold/test material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle76_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-75 adoptions.
Java: java.util 110, java.util.concurrent 62,
java.nio.channels 28, javax.crypto 27, java.text 25,
java.nio.file.attribute 24. C: elf 2,615, inttypes 155,
sys/prctl 136, fcntl 130, scsi/scsi 130, arpa/nameser 128
(the T_*/plain remainder). This cycle prices Java
util/concurrent bounded forms, channels+crypto, and C
inttypes split/anchored forms; nameser T_*/plain remains.

**Java util/concurrent: anchored, compound and
no-exception forms priced, none adopted.** `cycle76_java_gloss.py`
reprices the cycle-71 util (110) and cycle-70 concurrent
(62) self-authored wording in three general bounded forms,
no name list: domain-anchored wording (every line anchored
on Utility/Concurrent, generic scaffolding stripped, the
cycle-75 reflect recipe), compound-name only (util 78,
concurrent 53), and exception/error subjects excluded by
name suffix (util 88, concurrent 55). Fresh reach is large
in every form — sealed fresh28 0/8 -> 8/8 alone anchored
and no-exception (7/8 compound, precision 0.000 ->
0.180/0.190/0.148), fresh29 2/8 -> 8/8 anchored and
no-exception (6/8 compound) — but every form flips the
same in-set query alone, Optional.get, 22/24 -> 21/24
(prod mix flat 22/24), including the combined
util+concurrent forms (172/131/143). The flip is therefore
pack-margin, not a wording class: neither single-word
subjects nor the exception band carries it, and anchoring
does not remove it at this tranche size. By the standing
rule (an in-set flip rejects the form) util/concurrent
stay unglossed, priced; a library-side margin mechanism
or a much smaller tranche is the remaining route. Claim
scope: fresh28/fresh29 targets are inside the scopes by
construction, n=8 each; reader impact unpriced (quota).

**Java channels+crypto gloss: adopted (55).**
`cycle76_java_gloss.py channels-crypto` appends one
self-authored purpose fact per class-level subject without
one in java.nio.channels (28) + javax.crypto (27) = 55;
no external text copied or consulted, OpenJDK prose still
held. Pricing: sealed fresh30 1/8 -> 8/8 alone (precision
0.014 -> 0.267) and 2/8 -> 8/8 prod mix; in-set flat
22/24 alone (precision 0.148 -> 0.151) and 22/24 prod
mix; production unchanged (15/16); removal exact.
Adopted: Java patch 29,852 -> 29,907 facts, glossed
1,298 -> 1,353 of 13,115. Claim scope: fresh30 targets
are inside the scope by construction, n=8; reader impact
unpriced (quota).

**C inttypes gloss: anchored-noptr form adopted (144 of
155), full/anchored/PRI/SCN forms priced and not adopted.**
`cycle76_c_gloss.py` appends one self-authored purpose
fact per inttypes.h subject without one (155: 84 PRI and
70 SCN format macros generated from the macro name's own
pattern, plus imaxdiv_t); no external text copied or
consulted. The full form prices sealed fresh17 0/8 -> 8/8
alone but in-set 24/24 -> 22/24 alone (the printf query
pack empties — the gloss band dilutes the printf token
below the gate — and the free/null-pointer constraint
flips). Split forms isolate both: PRI-only (84) fresh17
4/8, in-set 22/24; SCN-only (71) fresh17 4/8, in-set
23/24. Anchored wording (output/input format instead of
the printf/scanf words, 155) restores the printf pack and
prices fresh17 8/8 with in-set 23/24 — the remaining flip
is free/null-pointer, matched by the PTR width class's
pointer wording. Excluding the PTR class (anchored-noptr,
144) prices fresh17 0/8 -> 7/8 alone (precision 0.000 ->
0.054; the PRIuPTR target is the priced-out remainder)
and 7/8 prod mix, with in-set flat 24/24 alone (precision
0.285 flat) and 23/24 prod mix flat; production unchanged
(15/16); removal exact. Adopted: C patch 12,752 ->
12,896 facts, glossed 2,082 -> 2,226 of 9,075; the 11 PTR
macros stay unglossed, priced. Claim scope: fresh17
targets are inside the scope by construction, n=8;
reader impact unpriced (quota).

**Bridge-subject-alpha and gain-alpha axes: priced, not
adopted.** Same-binary env toggles on sealed fresh
(java31 4/8, c18 8/8, cpp17 6/8 alone at base), adopted
patches. Bridge subject alpha (seed scoring, default
0.65): 0.75 lowers fresh precision (java31 0.090 ->
0.087 alone, c18 0.101 -> 0.081) at flat reach; lowering
raises fresh precision monotonically at flat reach
(0.55/0.45/0.35: java31 0.124/0.189/0.189, c18
0.102/0.116/0.133, cpp17 0.211/0.330/0.335) by shrinking
packs. The eight-patch mixes at 0.45 decide against it:
alone 170 -> 166/192 (DOM 22 -> 21, Rust 19 -> 17,
C 24 -> 23), coding-mix flat 150/192, full-mix 152 ->
150/192, production identical (15/16, 0.981, foreign
0/204); removal exact. The alpha's bridge-gold lift is
load-bearing for reach outside the fresh sets, consistent
with its cycle-43 adoption evidence; 0.55 was not priced
on the mixes (0.45 already loses reach). Gain length
exponent (pack order, default 0.25) at 0 and 0.5: fresh
reach flat everywhere, precision mixed (cpp17 0.219 ->
0.189 at 0, 0.217 at 0.5; java31/c18 flat), so neither
was priced on the mixes. No default changed. Claim
scope: fresh sets are symptom queries inside glossed
scopes, n=8 each; reader impact unpriced (quota).

**Eight-patch full mix, adopted forms** (206,820 facts
with production, 185,954 coding): in-set alone 170/192
(TS 24, DOM 22, Rust 19, Python 19, Go 16, Java 22,
C++ 24, C 24), coding-mix 150/192, full-mix 152/192
(TS 23, DOM 21, Rust 18, Python 17, Go 15, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. All patches remain available, not
default co-ingest; default co-ingest remains a user
decision, as do the HTML/CSS MDN CC-BY-SA license and the
Java/C++ purpose-prose questions.

**Invariants.** Library source unchanged. Test suite
127/127 (115+6+6) plus 12 atomizer unit tests; probe,
Japanese gate (relevant 30/30, leaks 0/24) and English
production gate (leaks 0/10) logs byte-identical to
§12.75; production gold 15/16 prod-only (0.991) and in
the eight-patch full mix (0.981, foreign 0/204); patch
removal exact in every mix. Corpus totals: eight
available coding patches (plus WebWorker and common core,
also available), eight-patch coding mix 185,954 facts,
in-set alone 170/192, full-mix 152/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,353/13,115, C 2,226/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier stops competing for quota; then
reader impact of the symptom packs. (2) Gloss scope
expansion continues (Java java.text 25,
java.nio.file.attribute 24, java.time.chrono 21,
java.util.zip 21, java.lang.invoke 19,
java.security.interfaces 19; C sys/prctl 136, fcntl 130,
netinet/icmp6 124, signal 119 and the nameser T_*/plain
remainder 128 / inttypes PTR 11 if a bounded form survives
its in-set flip; self-authored, sealed fresh per
tranche); util/concurrent (172) and the Python
duplicated-purpose surface need a form that survives
pack-margin competition, or a library-side margin
mechanism priced on sealed fresh. (3) Coding-mix tax (20)
general mechanisms beyond purpose keying, floor scale,
source-pack saturation, bridge-subject alpha and gain
alpha, sealed fresh first — every axis priced so far buys
fresh precision or mix reach only at in-set, alone or
production cost, or loses it outright. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 152/192, alone 170/192, coding-mix 150/192).
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.77 Cycle 77: Java text+attribute gloss adopted (49, fresh32 0/8 -> 6/8, in-set flat), C fcntl gloss adopted (130, fresh19 0/8 -> 8/8, in-set flat), seed subject cap priced not adopted (ungated cap2 production 15/16 -> 7/16; code-shaped gated cap2 fresh mixed, cap4/8 reach flat), patch A/B auxiliary 112 -> 120/160 (2026-12-13)

Roadmap: §12.76 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java java.text 25,
java.nio.file.attribute 24, java.time.chrono 21,
java.util.zip 21, java.lang.invoke 19; C sys/prctl 136,
fcntl 130, netinet/icmp6 124, signal 119, nameser T_*/plain
128 / inttypes PTR 11 bounded forms), (3) coding-mix tax
(20) general mechanisms beyond purpose keying, floor scale,
source-pack saturation, bridge-subject alpha and gain
alpha, sealed fresh first. Sealed fresh sets before any
variant was built (sha256 in `cycle77_fresh_seal.log`):
`queries_java_fresh32.tsv` (8 symptom inside
java.text/java.nio.file.attribute), `queries_c_fresh19.tsv`
(8 symptom inside fcntl), and for the library pricing
`queries_java_fresh33.tsv`, `queries_c_fresh20.tsv`,
`queries_cpp_fresh18.tsv` (8 symptom each inside
already-glossed scopes); gold subjects verified present.
Bench additions: the query sets, `cycle77_audit.py` +
`cycle77_audit.log` (mechanical enumeration),
`cycle77_java_gloss.py`, `cycle77_c_gloss.py`, cycle-77
pricing logs and scripts, the adopted Java/C patches, and
the synced patch A/B results/score. Library change: seed
subject cap env toggle in `src/retrieve.rs`, default
unchanged (below). No push.

**Patch A/B auxiliary tier.** 112 -> 120/160 rows at sync
(hybrid1000 38 answered + 2 EMPTY, its 40 complete; the
runner has moved on to raw1000 and is in 429 patient sleep
on that condition); the Pi runner is alive, was not
restarted, and TPD quota is still exhausted
(200,000/200,000), so the cf_r450 freeze (prepared §12.67,
pin replication 40/40, sha256 recorded) was again not
launched — quota competition continues until the auxiliary
tier finishes. Headline unchanged and complete: paired
n=40, gpt-oss-20b, reasoning_effort low, temperature 0,
EMPTY 8 rows retained as failures, applies raw 0/40 vs
0/40, strict 5/40 vs 1/40, gold contact 26/40 vs 24/40
(hybrid-pin vs code-pin); scored 110 rows total (auxiliary
hybrid1000 strict 6/38, gold 24/38). Resolved remains
strict-applied, FAIL_TO_PASS only, PASS_TO_PASS unchecked
(hybrid 1/5, code-pin 1/1); no resolved ranking claimed.
No gold/test material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle77_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-76
adoptions. Java: java.util 110, java.util.concurrent 62,
java.text 25, java.nio.file.attribute 24,
java.time.chrono 21, java.util.zip 21, java.lang.invoke
19, java.security.interfaces 19. C: elf 2,615, sys/prctl
136, fcntl 130, scsi/scsi 130, arpa/nameser 128 (the
T_*/plain remainder), netinet/icmp6 124, signal 119. This
cycle prices Java text+attribute and C fcntl;
util/concurrent and its pack-margin flip remain.

**Java text+attribute gloss: adopted (49).**
`cycle77_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in java.text (25)
+ java.nio.file.attribute (24) = 49; no external text
copied or consulted, OpenJDK prose still held. Pricing:
sealed fresh32 0/8 -> 6/8 alone (precision 0.000 ->
0.132) and 1/8 -> 6/8 prod mix (precision 0.005 ->
0.213; SimpleDateFormat and Collator targets still miss);
in-set flat 22/24 alone (precision 0.151 -> 0.150) and
22/24 prod mix; production unchanged (15/16); removal
exact. Adopted: Java patch 29,907 -> 29,956 facts,
glossed 1,353 -> 1,402 of 13,115. Claim scope: fresh32
targets are inside the glossed scopes by construction,
n=8; reader impact unpriced (quota).

**C fcntl gloss: adopted (130).** `cycle77_c_gloss.py`
appends one self-authored purpose fact per fcntl.h subject
without one (130: AT_* path flags, DN_* directory
notification, F_* commands and lock types, O_* access
modes, POSIX_FADV_* advice, S_* permission mode bits,
seek origins, and the 64-bit/OFD function and struct
forms); no external text copied or consulted. Pricing:
sealed fresh19 0/8 -> 8/8 alone (precision 0.000 ->
0.107) and 0/8 -> 8/8 prod mix; in-set flat 24/24 alone
(precision 0.285 -> 0.317) and 23/24 prod mix flat;
production unchanged (15/16); removal exact. Adopted: C
patch 12,896 -> 13,026 facts, glossed 2,226 -> 2,356 of
9,075. Claim scope: fresh19 targets are inside the scope
by construction, n=8; reader impact unpriced (quota).

**Seed subject cap: priced, not adopted.** Seed-diversity
axis for the coding-mix tax, env toggle in
`src/retrieve.rs` (`BABELEA_SEED_SUBJECT_CAP=<n>`, default
0 = off): at most n typed seeds per subject key, the typed
pool widened 4x and other subjects refilling to k. The
ungated form priced first destroyed production gold at
cap 2 (15/16 -> 7/16 prod-only; a production subject's
fact band is the gold evidence itself), so the cap was
gated on code-shaped seeds like the cycle-40/43/62 rules,
leaving production unchanged by construction. Gated
pricing on sealed fresh (adopted patches; base java33
7/8 alone and prod mix, c20 8/8 both, cpp18 7/8 alone
6/8 prod mix): cap 2 is mixed — java33 prod mix 7/8 ->
6/8, cpp18 prod mix 6/8 -> 7/8, alone and c20 flat;
cap 4 and cap 8 leave reach flat everywhere (java33 prod
foreign facts 22 -> 14 at cap 4, 20 at cap 8, precision
flat). No form gains fresh reach net, so none was priced
on the eight-patch mixes and no default changed; the
toggle stays for pricing, default behaviour
byte-identical to cycle 76. The seed band is therefore
not the binding constraint at these caps: diversifying
seeds trades one fresh gold for another. Claim scope:
fresh sets are symptom queries inside glossed scopes,
n=8 each; reader impact unpriced (quota).

**Eight-patch full mix, adopted forms** (206,999 facts
with production, 186,133 coding): in-set alone 170/192
(TS 24, DOM 22, Rust 19, Python 19, Go 16, Java 22,
C++ 24, C 24), coding-mix 150/192, full-mix 152/192
(TS 23, DOM 21, Rust 18, Python 17, Go 15, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. Coding-mix tax stays 20. All
patches remain available, not default co-ingest; default
co-ingest remains a user decision, as do the HTML/CSS
MDN CC-BY-SA license and the Java/C++ purpose-prose
questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.76; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every
mix. Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
coding mix 186,133 facts, in-set alone 170/192, full-mix
152/192; common core 148 topics / 671 facts; glossed
C++ 958/5,029, Java 1,402/13,115, C 2,356/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier (120/160, raw1000 next) stops
competing for quota; then reader impact of the symptom
packs. (2) Gloss scope expansion continues (Java
java.time.chrono 21, java.util.zip 21, java.lang.invoke
19, java.security.interfaces 19, java.time.temporal 16,
javax.crypto.spec 16; C sys/prctl 136, scsi/scsi 130,
netinet/icmp6 124, signal 119 and the nameser T_*/plain
remainder 128 / inttypes PTR 11 if a bounded form
survives its in-set flip; self-authored, sealed fresh per
tranche); util/concurrent (172) and the Python
duplicated-purpose surface need a form that survives
pack-margin competition, or a library-side margin
mechanism priced on sealed fresh. (3) Coding-mix tax
(20) general mechanisms beyond purpose keying, floor
scale, source-pack saturation, bridge-subject alpha,
gain alpha and seed subject cap, sealed fresh first —
every axis priced so far buys fresh precision or mix
reach only at in-set, alone or production cost, trades
one fresh gold for another, or loses it outright.
(4) Coding corpus: HTML/CSS (MDN CC-BY-SA) license
decision held; default co-ingest decision with the
updated materials (eight-patch full-mix 152/192, alone
170/192, coding-mix 150/192). (5) Reader A/B at large on
HotpotQA after quota reset (§12.20). (6) LongMemEval for
supersession.

### 12.78 Cycle 78: Java chrono+zip gloss adopted (42, fresh34 3/8 -> 6/8, in-set flat), C signal anchored gloss adopted (119, fresh21 1/8 -> 8/8, in-set flat; all/nocode flip, code flat), pack subject/title caps priced not adopted (subj2 reach flat, title2/3 cpp reach falls), patch A/B auxiliary 120 -> 123/160 (2026-12-13)

Roadmap: §12.77 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java java.time.chrono
21, java.util.zip 21, java.lang.invoke 19,
java.security.interfaces 19; C sys/prctl 136, scsi/scsi
130, netinet/icmp6 124, signal 119, nameser T_*/plain
128 / inttypes PTR 11 bounded forms), (3) coding-mix tax
(20) general mechanisms beyond purpose keying, floor
scale, source-pack saturation, bridge-subject alpha, gain
alpha and seed subject cap, sealed fresh first, (4)
glossed-family band misses (SimpleDateFormat/Collator).
Sealed fresh sets before any variant was built (sha256 in
`cycle78_fresh_seal.log`): `queries_java_fresh34.tsv` (8
symptom inside java.time.chrono/java.util.zip),
`queries_c_fresh21.tsv` (8 symptom inside signal), and
for the library pricing `queries_java_fresh35.tsv`,
`queries_c_fresh22.tsv`, `queries_cpp_fresh19.tsv` (8
symptom each inside already-glossed scopes); gold subjects
verified present. Bench additions: the query sets,
`cycle78_audit.py` + `cycle78_audit.log` (mechanical
enumeration), `cycle78_java_gloss.py`, `cycle78_c_gloss.py`,
cycle-78 pricing logs and scripts, the adopted Java/C
patches, and the synced patch A/B results/score. Library
change: pack subject/title cap env toggles in
`src/pack.rs`, default unchanged (below). No push.

**Patch A/B auxiliary tier.** 120 -> 123/160 rows at sync
(raw1000 3 answered, gold contact 0/3, strict 0/3; the Pi
runner is alive, was not restarted, and is in 429 patient
sleep on raw1000 — TPD quota still exhausted at the
200,000 limit), so the cf_r450 freeze (prepared §12.67,
pin replication 40/40, sha256 recorded) was again not
launched — quota competition continues until the auxiliary
tier finishes. Headline unchanged and complete: paired
n=40, gpt-oss-20b, reasoning_effort low, temperature 0,
EMPTY 8 rows retained as failures, applies raw 0/40 vs
0/40, strict 5/40 vs 1/40, gold contact 26/40 vs 24/40
(hybrid-pin vs code-pin); scored 113 rows total (auxiliary
hybrid1000 strict 6/38, gold 24/38; raw1000 0/3 so far).
Resolved remains strict-applied, FAIL_TO_PASS only,
PASS_TO_PASS unchecked (hybrid 1/5, code-pin 1/1); no
resolved ranking claimed. No gold/test material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle78_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-77
adoptions. Java: java.util 110, java.util.concurrent 62,
java.time.chrono 21, java.util.zip 21, java.lang.invoke
19, java.security.interfaces 19, java.time.temporal 16,
javax.crypto.spec 16. C: elf 2,615, sys/prctl 136,
scsi/scsi 130, arpa/nameser 128 (the T_*/plain
remainder), netinet/icmp6 124, signal 119. This cycle
prices Java chrono+zip and C signal; util/concurrent and
its pack-margin flip remain.

**Java chrono+zip gloss: adopted (42).**
`cycle78_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in
java.time.chrono (21) + java.util.zip (21) = 42; no
external text copied or consulted, OpenJDK prose still
held. Pricing: sealed fresh34 3/8 -> 6/8 alone (precision
0.034 -> 0.083) and 3/8 -> 6/8 prod mix (precision 0.034
-> 0.086; CRC32 and Chronology targets still miss);
in-set flat 22/24 alone (precision 0.150 -> 0.147) and
22/24 prod mix; production unchanged (15/16); removal
exact. Adopted: Java patch 29,956 -> 29,998 facts,
glossed 1,402 -> 1,444 of 13,115. Claim scope: fresh34
targets are inside the glossed scopes by construction,
n=8; reader impact unpriced (quota).

**C signal anchored gloss: adopted (119).**
`cycle78_c_gloss.py` appends one self-authored purpose
fact per signal.h subject without one (119: siginfo code
bands, dispositions and mask operations, notification
methods and struct fields, handler types and functions);
no external text copied or consulted. The all form priced
first reached sealed fresh21 1/8 -> 8/8 alone and prod
mix but flipped the C in-set alone 24/24 -> 23/24 (the
free/null-pointer query); the nocode split (64) also
flipped it (fresh21 6/8), the code split (55) was flat
in-set but reached only 3/8. The anchored form — all
119 with the generic "pointer" wording replaced by
handler-routine / address-value wording, so the gloss
band does not dilute that query token — reaches fresh21
8/8 alone (precision 0.042 -> 0.301) and 8/8 prod mix
(0.031 -> 0.385), in-set flat 24/24 alone (precision
0.317 -> 0.284) and 23/24 prod mix flat; production
unchanged (15/16); removal exact. Adopted: C patch
13,026 -> 13,145 facts, glossed 2,356 -> 2,475 of 9,075.
Claim scope: fresh21 targets are inside the scope by
construction, n=8; reader impact unpriced (quota).

**Pack subject/title caps: priced, not adopted.**
Budget-allocation axis for the coding-mix tax and the
glossed-family misses, env toggles in `src/pack.rs`
(`BABELEA_PACK_SUBJECT_CAP=<n>` /
`BABELEA_PACK_TITLE_CAP=<n>`, default 0 = off,
code-shaped gated like the cycle-40/43/62 rules so
production is unchanged by construction): the greedy pack
skips a candidate once n facts of its subject / source
title are already selected. Sealed-fresh pricing on
adopted patches (base java35 7/8 alone and prod mix, c22
8/8 both, cpp19 4/8 alone 5/8 prod mix): subject cap 2
leaves reach flat everywhere (java35 prod-mix foreign
facts 49 -> 18, precision flat; cpp19 precision falls);
title cap 2 and 3 raise java/c precision and shrink packs
(c22 alone precision 0.199 -> 0.292/0.229, mean pack
tokens 219 -> 99/129) but cpp19 reach falls at both
(4/8 -> 3/8 alone, 5/8 -> 3/8 and 4/8 prod mix). No form
gains fresh reach net, so none was priced on the
eight-patch mixes and no default changed; the toggles
stay for pricing, default behaviour byte-identical to
cycle 77. Diagnostic on the already-used fresh32 (not
sealed for this mechanism): subject cap 2 and title cap 2
both leave it 6/8, SimpleDateFormat and Collator still
missing — the band burying them is sibling subjects in
the same package, not the same subject or source file,
so neither cap reaches it. Claim scope: fresh sets are
symptom queries inside glossed scopes, n=8 each; reader
impact unpriced (quota).

**Eight-patch full mix, adopted forms** (207,160 facts
with production, 186,294 coding): in-set alone 170/192
(TS 24, DOM 22, Rust 19, Python 19, Go 16, Java 22,
C++ 24, C 24), coding-mix 150/192, full-mix 152/192
(TS 23, DOM 21, Rust 18, Python 17, Go 15, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. Coding-mix tax stays 20. All
patches remain available, not default co-ingest; default
co-ingest remains a user decision, as do the HTML/CSS
MDN CC-BY-SA license and the Java/C++ purpose-prose
questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.77; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every
mix. Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
coding mix 186,294 facts, in-set alone 170/192, full-mix
152/192; common core 148 topics / 671 facts; glossed
C++ 958/5,029, Java 1,444/13,115, C 2,475/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier (123/160, raw1000 in progress)
stops competing for quota; then reader impact of the
symptom packs. (2) Gloss scope expansion continues (Java
java.lang.invoke 19, java.security.interfaces 19,
java.time.temporal 16, javax.crypto.spec 16,
java.lang.foreign 14; C sys/prctl 136, scsi/scsi 130,
netinet/icmp6 124, unistd 117 and the nameser T_*/plain
remainder 128 / inttypes PTR 11 if a bounded form
survives its in-set flip; self-authored, sealed fresh per
tranche); util/concurrent (172) and the Python
duplicated-purpose surface need a form that survives
pack-margin competition, or a library-side margin
mechanism priced on sealed fresh. (3) Coding-mix tax
(20) general mechanisms beyond purpose keying, floor
scale, source-pack saturation, bridge-subject alpha,
gain alpha, seed subject cap and pack subject/title
caps, sealed fresh first — every axis priced so far buys
fresh precision or mix reach only at in-set, alone or
production cost, trades one fresh gold for another, or
loses it outright; the sibling-package band behind the
SimpleDateFormat/Collator misses is the named target for
a package-level form. (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest
decision with the updated materials (eight-patch
full-mix 152/192, alone 170/192, coding-mix 150/192).
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.79 Cycle 79: Java invoke+interfaces gloss adopted (38, fresh36 3/8 -> 8/8, in-set flat), C prctl gloss adopted (136, fresh23 1/8 -> 8/8, in-set flat), pack subject saturation 0.7 adopted as default (alone 170 -> 172, coding-mix 150 -> 152, full-mix 152 -> 153), package saturation priced not adopted (java fresh reach falls), patch A/B auxiliary 123 -> 124/160 (2026-12-13)

Roadmap: §12.78 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java java.lang.invoke
19, java.security.interfaces 19, java.time.temporal 16,
javax.crypto.spec 16; C sys/prctl 136, scsi/scsi 130,
netinet/icmp6 124, unistd 117, nameser T_*/plain 128 /
inttypes PTR 11 bounded forms), (3) coding-mix tax (20)
general mechanisms, the sibling-package band behind the
SimpleDateFormat/Collator misses named as the target for a
package-level form, sealed fresh first, (4) glossed-family
band misses. Sealed fresh sets before any variant was
built (sha256 in `cycle79_fresh_seal.log`):
`queries_java_fresh36.tsv` (8 symptom inside
java.lang.invoke/java.security.interfaces),
`queries_c_fresh23.tsv` (8 symptom inside sys/prctl), and
for the library pricing `queries_java_fresh37.tsv`,
`queries_c_fresh24.tsv`, `queries_cpp_fresh20.tsv` (8
symptom each inside already-glossed scopes); gold subjects
verified present. Bench additions: the query sets,
`cycle79_audit.py` + `cycle79_audit.log` (mechanical
enumeration), `cycle79_java_gloss.py`, `cycle79_c_gloss.py`,
cycle-79 pricing logs and scripts, the adopted Java/C
patches, and the synced patch A/B results/score. Library
change: pack subject/package saturation in `src/pack.rs`,
subject saturation 0.7 adopted as the code-shaped-gated
default (below). No push.

**Patch A/B auxiliary tier.** 123 -> 124/160 rows at sync
(raw1000 4 answered, gold contact 1/4, strict 0/4; the Pi
runner is alive, was not restarted, and remains in 429
patient sleep on raw1000 — TPD quota still exhausted), so
the cf_r450 freeze (prepared §12.67, pin replication 40/40,
sha256 recorded) was again not launched — quota
competition continues until the auxiliary tier finishes.
Headline unchanged and complete: paired n=40, gpt-oss-20b,
reasoning_effort low, temperature 0, EMPTY 8 rows retained
as failures, applies raw 0/40 vs 0/40, strict 5/40 vs 1/40,
gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin);
scored 114 rows total (auxiliary hybrid1000 strict 6/38,
gold 24/38; raw1000 0/4 strict, 1/4 gold so far).
Resolved remains strict-applied, FAIL_TO_PASS only,
PASS_TO_PASS unchecked (hybrid 1/5, code-pin 1/1); no
resolved ranking claimed. No gold/test material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle79_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-78
adoptions. Java: java.util 110, java.util.concurrent 62,
java.lang.invoke 19, java.security.interfaces 19,
java.time.temporal 16, javax.crypto.spec 16,
java.lang.foreign 14. C: elf 2,615, sys/prctl 136,
scsi/scsi 130, arpa/nameser 128 (the T_*/plain
remainder), netinet/icmp6 124, unistd 117. This cycle
prices Java invoke+interfaces and C prctl; util/concurrent
and its pack-margin flip remain.

**Java invoke+interfaces gloss: adopted (38).**
`cycle79_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in
java.lang.invoke (19) + java.security.interfaces (19) =
38; no external text copied or consulted, OpenJDK prose
still held. Pricing: sealed fresh36 3/8 -> 8/8 alone
(precision 0.017 -> 0.166) and 2/8 -> 8/8 prod mix
(precision 0.011 -> 0.141); in-set flat 22/24 alone
(precision 0.147 flat) and 22/24 prod mix; production
unchanged (15/16); removal exact. Adopted: Java patch
29,998 -> 30,036 facts, glossed 1,444 -> 1,482 of 13,115.
Claim scope: fresh36 targets are inside the glossed
scopes by construction, n=8; reader impact unpriced
(quota).

**C prctl gloss: adopted (136).** `cycle79_c_gloss.py`
appends one self-authored purpose fact per sys/prctl.h
subject without one (136: PR_GET_*/PR_SET_* operations,
capability, floating-point, speculation, SVE/MTE/PAC and
descriptor bands, prctl and prctl_mm_map); no external
text copied or consulted. Pricing: sealed fresh23 1/8 ->
8/8 alone (precision 0.025 -> 0.299) and 1/8 -> 8/8 prod
mix (0.025 -> 0.203); in-set flat 24/24 alone (precision
0.284 -> 0.258) and 23/24 prod mix flat; production
unchanged (15/16); removal exact. Adopted: C patch
13,145 -> 13,281 facts, glossed 2,475 -> 2,611 of 9,075.
Claim scope: fresh23 targets are inside the scope by
construction, n=8; reader impact unpriced (quota).

**Pack subject saturation: adopted as default (0.7);
package saturation priced, not adopted.** Sibling-band
axis for the coding-mix tax and the glossed-family misses,
env toggles in `src/pack.rs`
(`BABELEA_PACK_SUBJECT_SAT=<f>` /
`BABELEA_PACK_PKG_SAT=<f>`, code-shaped gated like the
cycle-40/43/62 rules so production is unchanged by
construction): subject saturation multiplies a candidate's
gain by f^(facts already selected of its subject), so a
gold subject's first fact competes against sibling
subjects' discounted repeat facts (breadth before depth);
package saturation multiplies by f^(distinct subjects
already selected from the same container — the source
title's directory part, or the title itself when it has no
directory — excluding the candidate's own subject).
Sealed-fresh pricing on adopted patches (base java37 6/8
alone and prod mix, c24 8/8 both, cpp20 7/8 both):
subject saturation 0.5 and 0.7 both leave alone reach flat
everywhere and raise java37 prod mix 6/8 -> 7/8 (foreign
facts 41 -> 11/12); 0.7 dominates 0.5 on precision
(java37 prod mix 0.059 -> 0.076, cpp20 alone 0.074 ->
0.076). Package saturation 0.9 raises c24/cpp20 precision
(c24 alone 0.223 -> 0.264, cpp20 alone 0.074 -> 0.120,
packs shrink) but java37 reach falls 6/8 -> 5/8 alone and
prod mix — the gold subject is discounted with its
siblings, as the cycle-78 title-cap result predicted — so
it was not priced on the eight-patch mixes and its default
stays 1.0 = off. Subject saturation 0.7 on the eight-patch
mixes (against the same adopted patches at the old
default): alone 170 -> 172/192 (Python 19 -> 20, Java
22 -> 23), coding-mix 150 -> 152/192 (TS 23 -> 24, Go
14 -> 15, C++ 20 -> 21, Rust 18 -> 17), full-mix
152 -> 153/192 (TS 23 -> 24, Go 15 -> 16, Rust 18 -> 17);
production identical (15/16, 0.981, foreign 0/204);
removal exact. Pack precision falls in the mixes as
breadth replaces repeat-subject depth (e.g. Java
coding-mix precision 0.105 -> 0.059). Adopted:
`BABELEA_PACK_SUBJECT_SAT` default 0.7, `=1` reproduces
the pre-cycle-79 packing. Diagnostic on the already-used
fresh32 (not sealed for this mechanism): subject
saturation 0.5 and package saturation 0.9 both leave it
6/8, SimpleDateFormat and Collator still missing — their
band is neither repeat-subject depth nor container volume
at these scales. Claim scope: fresh sets are symptom
queries inside glossed scopes, n=8 each; the mix gains
are +2/+2/+1 on 192 in-set queries with one Rust query
traded; reader impact unpriced (quota).

**Eight-patch full mix, adopted forms** (207,334 facts
with production, 186,468 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. Coding-mix tax stays 20
(172 alone, 152 coding-mix). All patches remain
available, not default co-ingest; default co-ingest
remains a user decision, as do the HTML/CSS MDN CC-BY-SA
license and the Java/C++ purpose-prose questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.78; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every
mix. Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
coding mix 186,468 facts, in-set alone 172/192, full-mix
153/192; common core 148 topics / 671 facts; glossed
C++ 958/5,029, Java 1,482/13,115, C 2,611/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier (124/160, raw1000 in progress)
stops competing for quota; then reader impact of the
symptom packs and of subject-saturation breadth. (2)
Gloss scope expansion continues (Java java.time.temporal
16, javax.crypto.spec 16, java.lang.foreign 14,
javax.security.auth.login 13; C scsi/scsi 130,
netinet/icmp6 124, unistd 117, netinet/if_ether 112 and
the nameser T_*/plain remainder 128 / inttypes PTR 11 if
a bounded form survives its in-set flip; self-authored,
sealed fresh per tranche); util/concurrent (172) and the
Python duplicated-purpose surface need a form that
survives pack-margin competition, or a library-side
margin mechanism priced on sealed fresh — subject
saturation is the first such mechanism to gain mix reach,
so its scale (0.6/0.8) and interaction with the seed-side
forms are priced next on new sealed fresh. (3) Coding-mix
tax (20) general mechanisms beyond purpose keying, floor
scale, source-pack saturation, bridge-subject alpha,
gain alpha, seed subject cap, pack subject/title caps
and package saturation, sealed fresh first — subject
saturation bought alone/coding/full reach at mix
precision cost and one Rust trade; the
SimpleDateFormat/Collator band survives every pack-side
form priced so far and is now the named target for a
seed-side or score-side form. (4) Coding corpus:
HTML/CSS (MDN CC-BY-SA) license decision held; default
co-ingest decision with the updated materials (eight-patch
full-mix 153/192, alone 172/192, coding-mix 152/192).
(5) Reader A/B at large on HotpotQA after quota reset
(§12.20). (6) LongMemEval for supersession.

### 12.80 Cycle 80: Java temporal+crypto.spec gloss adopted (32, fresh38 3/8 -> 8/8, in-set flat), C scsi cmdtype gloss adopted (85 of 130, fresh25 0/8 -> 8/8, in-set flat; all/cmd/anchored flip), subject saturation scale 0.6/0.8 priced, 0.7 kept, owner companion priced not adopted (fresh32 diagnostic 6/8 -> 8/8, sealed/mix reach flat), patch A/B auxiliary 124 -> 128/160 (2026-12-13)

Roadmap: §12.79 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java java.time.temporal
16, javax.crypto.spec 16, java.lang.foreign 14; C scsi/scsi
130, netinet/icmp6 124, unistd 117, nameser T_*/plain 128 /
inttypes PTR 11 bounded forms), (3) subject saturation scale
0.6/0.8 on new sealed fresh, (4) seed-side/score-side form
for the SimpleDateFormat/Collator band. Sealed fresh sets
before any variant was built (sha256 in
`cycle80_fresh_seal.log`): `queries_java_fresh38.tsv` (8
symptom inside java.time.temporal/javax.crypto.spec),
`queries_c_fresh25.tsv` (8 symptom inside scsi/scsi), and
for the library pricing `queries_java_fresh39.tsv`,
`queries_c_fresh26.tsv`, `queries_cpp_fresh21.tsv` (8
symptom each inside already-glossed scopes); gold subjects
verified present. Bench additions: the query sets,
`cycle80_audit.py` + `cycle80_audit.log` (mechanical
enumeration), `cycle80_java_gloss.py`, `cycle80_c_gloss.py`,
cycle-80 pricing logs and scripts, the adopted Java/C
patches, and the synced patch A/B results/score. Library
change: owner-companion toggle in `src/pack.rs`, priced and
not adopted, default off (below). No push.

**Patch A/B auxiliary tier.** 124 -> 128/160 rows at sync
(raw1000 8 answered of which 1 EMPTY retained, gold contact
2/7 scored, strict 0/7; scored 117 rows total; the Pi
runner is alive, was not restarted, and remains in 429
patient sleep on raw1000 — TPD quota still exhausted), so
the cf_r450 freeze (prepared §12.67, pin replication 40/40,
sha256 recorded) was again not launched — quota
competition continues until the auxiliary tier finishes.
Headline unchanged and complete: paired n=40, gpt-oss-20b,
reasoning_effort low, temperature 0, EMPTY 8 rows retained
as failures, applies raw 0/40 vs 0/40, strict 5/40 vs 1/40,
gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin).
Resolved remains strict-applied, FAIL_TO_PASS only,
PASS_TO_PASS unchecked (hybrid 1/5, code-pin 1/1); no
resolved ranking claimed. No gold/test material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle80_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-79
adoptions. Java: java.util 110, java.util.concurrent 62,
java.time.temporal 16, javax.crypto.spec 16,
java.lang.foreign 14, javax.security.auth.login 13. C: elf
2,615, scsi/scsi 130, arpa/nameser 128 (the T_*/plain
remainder), netinet/icmp6 124, unistd 117,
netinet/if_ether 112. This cycle prices Java
temporal+crypto.spec and C scsi; util/concurrent and its
pack-margin flip remain.

**Java temporal+crypto.spec gloss: adopted (32).**
`cycle80_java_gloss.py` appends one self-authored purpose
fact per class-level subject without one in
java.time.temporal (16) + javax.crypto.spec (16) = 32; no
external text copied or consulted, OpenJDK prose still
held. Pricing: sealed fresh38 3/8 -> 8/8 alone (precision
0.019 -> 0.098) and 3/8 -> 7/8 prod mix (precision 0.017
-> 0.083); in-set flat 23/24 alone (precision 0.131 flat)
and 22/24 prod mix flat; production unchanged (15/16);
removal exact. Adopted: Java patch 30,036 -> 30,068 facts,
glossed 1,482 -> 1,514 of 13,115. Claim scope: fresh38
targets are inside the glossed scopes by construction,
n=8; reader impact unpriced (quota).

**C scsi cmdtype gloss: adopted (85 of 130).**
`cycle80_c_gloss.py` appends one self-authored purpose
fact per scsi/scsi.h subject without one (130); no
external text copied or consulted. The all form prices
sealed fresh25 0/8 -> 8/8 alone and prod mix but flips the
C in-set alone 24/24 -> 23/24 (the free/null-pointer
constraint query, as in cycle 78 signal); the cmd form
(114, no TYPE_*/ioctl) and the anchored form (all 130,
generic "pointer"/"does" wording replaced) flip the same
query identically, and typeioctl alone (16) is flat
in-set but reaches only 2/8 fresh. The cmdtype form —
command-opcode + peripheral-type + ioctl + struct band by
gloss-text class, sense/status/message/queue band
excluded, 85 of 130 — prices fresh25 0/8 -> 8/8 alone
(precision 0.000 -> 0.109) and 0/8 -> 8/8 prod mix
(0.000 -> 0.107), in-set flat 24/24 alone (precision
0.230 -> 0.197) and 23/24 prod mix flat; production
unchanged (15/16); removal exact. Adopted: C patch 13,281
-> 13,366 facts, glossed 2,611 -> 2,696 of 9,075. Claim
scope: fresh25 targets are inside the scope by
construction, n=8; the excluded 45 sense/status/message
subjects remain unglossed; reader impact unpriced (quota).

**Subject saturation scale: 0.6/0.8 priced, 0.7 kept.**
Sealed-fresh pricing on adopted patches (base at the 0.7
default: java39 5/8 alone and prod mix, c26 8/8 both,
cpp21 6/8 both): 0.6 and 0.8 both leave reach flat
everywhere alone and prod mix. 0.6 is identical on
java39/c26 and raises cpp21 alone precision 0.058 ->
0.059; 0.8 lowers java39 prod-mix precision 0.070 ->
0.067 (foreign facts 10 -> 14) and cpp21 prod-mix
precision 0.052 -> 0.051 while raising cpp21 alone
precision to 0.064. On the eight-patch mixes 0.6 leaves
reach identical (alone 172/192, coding-mix 152/192,
full-mix 153/192, production identical) at lower mean
precision (alone 0.228 -> 0.218, coding-mix 0.133 ->
0.127, full-mix 0.136 -> 0.129). No scale change is
adopted; the default stays 0.7, `=1` reproduces the
pre-cycle-79 packing.

**Owner companion: priced, not adopted.** Seed/score-side
candidate for the glossed-family band. Diagnosis
(`cycle80_java_fresh32_diag.log`, cycle73 diag on the
already-used fresh32): the SimpleDateFormat and Collator
purpose facts sit at candidate rank 36/22, score ratio
0.452/0.487 to top, cut by the relative floor, while
member facts of the same class and source title
(Collator::compare, Collator::getCollationKey) are packed
— the pack holds member evidence without the defining
fact of its owner. `BABELEA_PACK_OWNER_COMPANION=<f>` in
`src/pack.rs` (code-shaped gated) multiplies the gain of a
candidate whose subject's last `::` component is the stem
of its source title's file name, when another fact of the
same title is already selected and no fact of the
candidate's subject is. The gain-only form (1.5 and 2.0)
priced identical everywhere on sealed fresh39/c26/cpp21
and on the fresh32 diagnostic (6/8) — the defining fact
never reaches the gain race. Adding a relative-floor
exemption for such a candidate whose title has another
candidate above the floor raises the fresh32 diagnostic
6/8 -> 8/8 alone and prod mix, but sealed reach stays
flat (java39 5/8, c26 8/8, cpp21 6/8) at precision cost
(java39 alone 0.072 -> 0.071, prod mix 0.070 -> 0.067;
unbounded form c26 alone 0.346 -> 0.276, removed by
bounding to a capitalised title stem, the class-file
convention, which leaves c26 identical). On the
eight-patch mixes the capitalised-stem form at 1.5 leaves
reach identical (alone 172/192, coding-mix 152/192,
full-mix 153/192, production identical 15/16 / 0.981 /
foreign 0/204, removal exact) with mean precision flat
and Java alone precision 0.131 -> 0.129. With no sealed
or mix reach gain, the default stays 1.0 = off and the
toggle is retained for repricing; the band's mechanism is
now named (relative-floor cut of the defining fact), but
no general form has yet bought sealed reach for it.
Claim scope: fresh32 is a diagnostic set already used in
cycles 77-79, not sealed for this mechanism; reader
impact unpriced (quota).

**Eight-patch full mix, adopted forms** (207,451 facts
with production, 186,585 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. Coding-mix tax stays 20
(172 alone, 152 coding-mix). All patches remain
available, not default co-ingest; default co-ingest
remains a user decision, as do the HTML/CSS MDN CC-BY-SA
license and the Java/C++ purpose-prose questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.79; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every
mix. Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
coding mix 186,585 facts, in-set alone 172/192, full-mix
153/192; common core 148 topics / 671 facts; glossed
C++ 958/5,029, Java 1,514/13,115, C 2,696/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier (128/160, raw1000 in progress)
stops competing for quota; then reader impact of the
symptom packs and of subject-saturation breadth. (2)
Gloss scope expansion continues (Java java.lang.foreign
14, javax.security.auth.login 13, java.lang.annotation
12, java.lang.constant 11; C netinet/icmp6 124, unistd
117, netinet/if_ether 112, sys/mtio 105 and the nameser
T_*/plain remainder 128 / inttypes PTR 11 / scsi
sense-status-message remainder 45 if a bounded form
survives its in-set flip; self-authored, sealed fresh per
tranche); util/concurrent (172) and the Python
duplicated-purpose surface need a form that survives
pack-margin competition. (3) Coding-mix tax (20) general
mechanisms beyond purpose keying, floor scale, source-pack
saturation, bridge-subject alpha, gain alpha, seed subject
cap, pack subject/title caps, package saturation, subject
saturation scale and owner companion, sealed fresh first —
the SimpleDateFormat/Collator band is a relative-floor cut
of the defining fact, and a form that buys sealed reach
for that shape without the companion's precision cost is
the named target. (4) Coding corpus: HTML/CSS (MDN
CC-BY-SA) license decision held; default co-ingest
decision with the updated materials (eight-patch full-mix
153/192, alone 172/192, coding-mix 152/192). (5) Reader
A/B at large on HotpotQA after quota reset (§12.20).
(6) LongMemEval for supersession.

### 12.81 Cycle 81: Java annotation+constant+login gloss adopted (36 of 50, fresh40 0/8 -> 6/8, in-set flat; foreign 14 flips in-set), C unistd gloss adopted (117, fresh27 0/8 -> 8/8, in-set flat), purpose-score boost priced not adopted (sealed reach flat-to-down, 8mix alone 172 -> 168), patch A/B auxiliary 128 -> 129/160 (2026-12-13)

Roadmap: §12.80 next candidates (1) cf_r450 freeze after the
auxiliary tier, (2) gloss expansion (Java java.lang.foreign
14, javax.security.auth.login 13, java.lang.annotation 12,
java.lang.constant 11; C netinet/icmp6 124, unistd 117,
netinet/if_ether 112, sys/mtio 105, nameser/inttypes/scsi
remainders), (3) a seed-side/score-side form for the
relative-floor cut of the defining fact. Sealed fresh sets
before any variant was built (sha256 in
`cycle81_fresh_seal.log`): `queries_java_fresh40.tsv` (8
symptom inside foreign/login/annotation/constant),
`queries_c_fresh27.tsv` (8 symptom inside unistd), and for
the library pricing `queries_java_fresh41.tsv`,
`queries_c_fresh28.tsv`, `queries_cpp_fresh22.tsv` (8
symptom each inside already-glossed scopes); gold subjects
verified present. Bench additions: the query sets,
`cycle81_audit.py` + `cycle81_audit.log` (mechanical
enumeration), `cycle81_java_gloss.py`, `cycle81_c_gloss.py`,
cycle-81 pricing/invariant logs and scripts, the adopted
Java/C patches, and the synced patch A/B results/score.
Library change: purpose-score boost toggle in `src/pack.rs`,
priced and not adopted, default off (below). No push.

**Patch A/B auxiliary tier.** 128 -> 129/160 rows at sync
(raw1000 9 answered of which 1 EMPTY retained, gold contact
3/8 scored, strict 0/8; scored 118 rows total; the Pi
runner is alive, was not restarted, and remains in 429
patient sleep on raw1000 — TPD quota still exhausted), so
the cf_r450 freeze (prepared §12.67, pin replication 40/40,
sha256 recorded) was again not launched — quota
competition continues until the auxiliary tier finishes.
Headline unchanged and complete: paired n=40, gpt-oss-20b,
reasoning_effort low, temperature 0, EMPTY 8 rows retained
as failures, applies raw 0/40 vs 0/40, strict 5/40 vs 1/40,
gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin).
Resolved remains strict-applied, FAIL_TO_PASS only,
PASS_TO_PASS unchecked (hybrid 1/5, code-pin 1/1); no
resolved ranking claimed. No gold/test material ingested.

**Gloss candidate enumeration (mechanical).**
`cycle81_audit.py` recounts class-level subjects without a
purpose fact by package/header after the cycle-80
adoptions. Java: java.util 110, java.util.concurrent 62,
java.lang.foreign 14, javax.security.auth.login 13,
java.lang.annotation 12, java.lang.constant 11,
java.util.spi 10, javax.security.auth.callback 10. C: elf
2,615, arpa/nameser 128 (the T_*/plain remainder),
netinet/icmp6 124, unistd 117, netinet/if_ether 112,
sys/mtio 105. This cycle prices Java
foreign+login+annotation+constant and C unistd;
util/concurrent and its pack-margin flip remain.

**Java annotation+constant+login gloss: adopted (36 of
50).** `cycle81_java_gloss.py` appends one self-authored
purpose fact per class-level subject without one in
java.lang.foreign (14) + javax.security.auth.login (13) +
java.lang.annotation (12) + java.lang.constant (11) = 50;
no external text copied or consulted, OpenJDK prose still
held. The all form prices sealed fresh40 0/8 -> 8/8 alone
(precision 0.000 -> 0.153) and 0/8 -> 7/8 prod mix, but
flips the Java in-set alone 23/24 -> 19/24 (random, file
present, Optional.get, List.of queries; prod mix 22/24 ->
23/24). Bounded forms: foreignlogin (27) flips identically
(19/24), annconst (23) is in-set flat (23/24 alone, 22/24
prod mix, fresh40 4/8 alone = its four targets), foreign
alone (14) flips 19/24, login alone (13) is flat. The
annconstlogin form (36, foreign excluded) prices fresh40
0/8 -> 6/8 alone (precision 0.000 -> 0.079; all six
in-scope targets) and 0/8 -> 5/8 prod mix (0.000 ->
0.069), in-set flat 23/24 alone (precision 0.131 flat) and
22/24 prod mix flat; production unchanged (15/16); removal
exact. Adopted: Java patch 30,068 -> 30,104 facts, glossed
1,514 -> 1,550 of 13,115. Claim scope: fresh40 targets are
inside the glossed scopes by construction, n=8; the
foreign 14 remain unglossed and need a form that survives
the in-set flip; reader impact unpriced (quota).

**C unistd gloss: adopted (117).** `cycle81_c_gloss.py`
appends one self-authored purpose fact per unistd.h subject
without one (117: 85 function, 28 macro, 4 variable); no
external text copied or consulted. Pricing: sealed fresh27
0/8 -> 8/8 alone (precision 0.000 -> 0.283) and 0/8 -> 8/8
prod mix (0.000 -> 0.277), in-set flat 24/24 alone
(precision 0.197 -> 0.206) and 23/24 prod mix flat
(0.216 -> 0.217); production unchanged (15/16); removal
exact. Adopted: C patch 13,366 -> 13,483 facts, glossed
2,696 -> 2,813 of 9,075. Claim scope: fresh27 targets are
inside the scope by construction, n=8; reader impact
unpriced (quota).

**Purpose-score boost: priced, not adopted.** Score-side
candidate for the defining-fact relative-floor cut.
`BABELEA_PURPOSE_SCORE_BOOST=<f>` in `src/pack.rs`
(code-shaped gated) multiplies the candidate score of every
purpose-predicate fact before the relative floor, so the
defining fact competes in the gain race on its boosted
score. The prefix-detection form (`purpose` at signature
start) priced identical on every Java set while active on
C/C++: a dotted-package subject parses with predicate
signature `java purpose ...` (diagnosis
`cycle81_java_fresh32_diag.log`: SimpleDateFormat purpose
fact rank 37, 0.452x top, pred `java purpose format
using...`; Collator rank 22, 0.487x), so detection is by
signature token. Token form at 1.15: sealed java41 reach
flat 5/8 alone (precision 0.059 -> 0.089) but prod mix
7/8 -> 6/8; c28 flat 6/8 alone / 7/8 prod mix (precision
0.230 flat / 0.224 -> 0.229 at the prefix form); cpp22 flat
8/8 both (precision 0.121 -> 0.138 alone at 1.15, 0.210 at
1.3 token form). At 1.3 java41 reach falls 5/8 -> 4/8
alone, 7/8 -> 5/8 prod mix. The fresh32 diagnostic stays
6/8 at both scales (precision 0.127 -> 0.166 / 0.260 alone)
— the defining facts still do not pack. On the eight-patch
mixes 1.15 (token form) lowers alone 172 -> 168/192 and
full-mix 153 -> 152/192 at flat coding-mix 152/192
(production identical 15/16 / 0.981 / foreign 0/204,
removal exact). With no sealed or mix reach gain and a
mix reach cost, the default stays 1.0 = off and the toggle
is retained for repricing; the band survives the
companion, gain-only, floor-exempt, and score-boost forms
priced so far. Claim scope: fresh32 is a diagnostic set
already used in cycles 77-80, not sealed for this
mechanism; the token-form iteration repriced the same
sealed fresh41/c28/cpp22 after the prefix-form measurement,
as with the cycle-80 companion forms; reader impact
unpriced (quota).

**Eight-patch full mix, adopted forms** (207,604 facts
with production, 186,738 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. Coding-mix tax stays 20
(172 alone, 152 coding-mix). All patches remain
available, not default co-ingest; default co-ingest
remains a user decision, as do the HTML/CSS MDN CC-BY-SA
license and the Java/C++ purpose-prose questions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.80; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every
mix. Corpus totals: eight available coding patches (plus
WebWorker and common core, also available), eight-patch
coding mix 186,738 facts, in-set alone 172/192, full-mix
153/192; common core 148 topics / 671 facts; glossed
C++ 958/5,029, Java 1,550/13,115, C 2,813/9,075.

**Next candidates**: (1) Launch the prepared cf_r450
freeze (40 cf rows against the completed pin control)
once the auxiliary tier (129/160, raw1000 in progress)
stops competing for quota; then reader impact of the
symptom packs and of subject-saturation breadth. (2)
Gloss scope expansion continues (Java java.lang.foreign
14 if a bounded form survives its in-set flip,
java.util.spi 10, javax.security.auth.callback 10,
java.lang.module 9; C netinet/icmp6 124,
netinet/if_ether 112, sys/mtio 105, netinet/ip 104 and
the nameser T_*/plain remainder 128 / inttypes PTR 11 /
scsi sense-status-message remainder 45 if a bounded form
survives its in-set flip; self-authored, sealed fresh per
tranche); util/concurrent (172) and the Python
duplicated-purpose surface need a form that survives
pack-margin competition. (3) Coding-mix tax (20) general
mechanisms beyond purpose keying, floor scale, source-pack
saturation, bridge-subject alpha, gain alpha, seed subject
cap, pack subject/title caps, package saturation, subject
saturation scale, owner companion and purpose-score boost,
sealed fresh first — the SimpleDateFormat/Collator band
survives every form priced so far, and a seed-side
(alias/title) form is the remaining named axis. (4)
Coding corpus: HTML/CSS (MDN CC-BY-SA) license decision
held; default co-ingest decision with the updated
materials (eight-patch full-mix 153/192, alone 172/192,
coding-mix 152/192). (5) Reader A/B at large on HotpotQA
after quota reset (§12.20). (6) LongMemEval for
supersession.

### 12.82 Cycle 82: SWE definition reconciliation, extended meaning-preserving repair (strict 13 -> repair2 17 -> repair2i 18 of scored 124; paired-13 repair2 code-pin 2, hybrid-pin 2, hybrid 2, raw 1), validator + retry contract, Java spi+callback+module gloss adopted (29, fresh42 0/8 -> 7/8, in-set flat), C icmp6 upper+struct gloss adopted (85 of 124, fresh29 4/8 -> 8/8, in-set flat), seed title inheritance priced not adopted, patch A/B auxiliary 129 -> 135/160 (2026-12-13)

Roadmap: §12.81 next candidates, reprioritised mid-cycle by
user direction (2026-12-13 15:37 JST): prove the SWE
patch-generation-to-resolved stage first; gloss continues
only where it does not block that. Sealed fresh sets before
any variant was built (sha256 in `cycle82_fresh_seal.log`):
`queries_java_fresh42.tsv` (spi/callback/module),
`queries_c_fresh29.tsv` (icmp6), and for the library
pricing `queries_java_fresh43.tsv`, `queries_c_fresh30.tsv`,
`queries_cpp_fresh23.tsv`; gold subjects verified present.
Bench additions: the query sets, `cycle82_audit.py` + log,
`cycle82_java_gloss.py`, `cycle82_c_gloss.py`, cycle-82
pricing/invariant logs and scripts, the adopted Java/C
patches, `src/retrieve.rs` seed-title toggle (default off),
and on the SWE side `cycle82_repair_diag.py`,
`cycle82_repair2.py` (+ results), `cycle82_validator.py`,
`cycle82_resolved.py` (+ results), and the synced patch A/B
results/score. No push.

**Definition reconciliation (no mixed claims).** Three
different denominators were in circulation. (1) Headline
paired n=40 (hybrid-pin1000 vs babelea1000-code-pin, both
complete at 40 rows, EMPTY 3 + 5 retained as failures):
raw applies 0/40 vs 0/40, strict-repair applies 5/40 vs
1/40, gold contact 26/40 vs 24/40. (2) Auxiliary scored
table (`score_patches.py`): EMPTY rows are retained in the
results file but excluded from scored n, so at sync scored
= 124 of 135 rows (raw1000 14, hybrid1000 38, code-pin 35,
hybrid-pin 37); its `applies` column is raw `git apply`
(0 in every condition) and its `strict` column is the
cycle-28 strict repair (1/6/1/5). "Applies 0" and "strict
5/40 vs 1/40" are therefore both true, of different
metrics. (3) Paired-complete = instances with a scored
(non-EMPTY) row in all four conditions: 13 at sync; the
score script's paired metric is raw apply+gold, hence
0 win / 0 loss / 13 tie in every pairing. Resolved remains
FAIL_TO_PASS only, PASS_TO_PASS unchecked, and is claimed
only inside a stated instance set. No gold/test material
ingested; gold file paths are scoring-side only.

**Patch A/B auxiliary tier.** 129 -> 135/160 rows at sync
(raw1000 15 answered of which 1 EMPTY retained, gold
contact 6/14 scored, strict 1/14; scored 124 total; the Pi
runner is alive, was not restarted, and remains in 429
patient sleep on raw1000 — TPD quota still exhausted), so
the cf_r450 freeze was again not launched. Missing
generation is exactly raw1000 25 rows; paired-complete can
rise from 13 to at most 33 when raw1000 completes (7
instances are blocked by EMPTY rows in the other
conditions: django-13670, django-16333, django-16527,
django-17029, matplotlib-25122, xarray-6992, sympy-21596).
Headline unchanged (above).

**Repair failure decomposition.** `cycle82_repair_diag.py`
classifies the first failing hunk of every scored row
against the base_commit tree only: strict applies 13,
no_diff 8, context_not_found 80, target_file_missing 15,
context_ambiguous 5, strict_repaired_apply_fail 1 (at
scored 122; proportions unchanged at 124). Most
context_not_found hunks quote old lines that do not occur
in the target file at all (present-ratio near 0) — reader
hallucination that no meaning-preserving repair can fix.
Target-missing basenames are never unique in the tree
(0 recoverable by path completion, which would in any case
be target guessing). Meaning-preserving shapes present:
minus-only-unique 5, drop-one-context 2,
minus-subsequence 1, indent-shift 1.

**Extended repair (repair2 / repair2i): adopted as the
harness repair stage.** `cycle82_repair2.py` adds, identically
for every condition and using only the reader diff plus the
base tree: trailer-sentinel stripping anywhere in the diff
(`*** End of File ***` mid-diff in 88/124 rows; not binding
alone), minus_only (drop wrong context, +/- byte-identical),
drop_one_context, minus_subsequence (intervening file lines
become context), and in repair2i indent_shift (old side to
file-exact form, '+' lines shifted equally). Every
transformed diff must still pass strict repair and
`git apply --check`. Same generated patches, same reader
conditions, EMPTY retained in denominators: strict 13/124
scored -> repair2 17/124 -> repair2i 18/124. Per condition
(scored): raw1000 1/14 -> 1 -> 1; hybrid1000 6/38 -> 7 -> 7;
code-pin 1/35 -> 4 -> 4; hybrid-pin 5/37 -> 5 -> 6.
Headline denominators: hybrid-pin 5/40 -> 5/40 -> 6/40,
code-pin 1/40 -> 4/40 -> 4/40 — the repair stage helps the
code-pin condition more and narrows the strict gap; the
5-vs-1 strict headline must not be quoted without the
repair stage it was measured under. Paired-complete 13:
strict raw 1, hybrid 2, code-pin 0, hybrid-pin 2;
repair2 raw 1, hybrid 2, code-pin 2, hybrid-pin 2;
repair2i hybrid-pin 3, others unchanged. Gold contact
paired-13: code-pin 7, hybrid-pin 6, raw 5, hybrid 4.
Claim scope: applies-rate improvement of the harness stage
on existing generations; not a reader or pack improvement,
and no resolved ranking (below).

**Resolved under repair2i.** All 18 repair2i-applied rows
evaluated (`cycle82_resolved.py`, FAIL_TO_PASS only,
PASS_TO_PASS unchecked; 2 sympy rows env-infeasible,
f2p=None): code-pin 2/3 evaluated, hybrid-pin 1/5,
hybrid1000 2/7, raw1000 1/1. Newly applying rows: django-
12155 code-pin and hybrid1000 both resolve (minus_only),
scikit-learn-14710 code-pin does not (minus_subsequence),
sympy-13877 hybrid-pin and sympy-20801 code-pin
env-infeasible. Inside paired-complete 13 the only
resolved row is raw1000 django-14493; no condition ranking
is claimed at n=13 with 25 raw rows still missing.

**Validator + retry contract (designed, generation
quota-gated).** `cycle82_validator.py` codes every scored
row: CONTEXT_NOT_FOUND 77, TARGET_MISSING 15, OK 18,
NO_DIFF 8, CONTEXT_AMBIGUOUS 5, APPLY_FAIL 1 (of 124).
Retry contract: same reader (gpt-oss-20b, reasoning_effort
low, temperature 0), original prompt plus one mechanical
feedback block naming the reason code and offending
path/hunk, at most 2 retries, EMPTY retained, all attempts
recorded; feedback contains no gold/test information.
Exact-replacement output format (FILE/OLD/NEW/END, harness
builds the diff) dry-run by converting existing diffs:
12/124 would validate, worse than repair2i 18/124, because
pure-addition hunks have no OLD anchor (NO_ANCHOR 33);
whether a reader asked for that format quotes anchors
better is a generation question. Both retry and format
generation queue behind the auxiliary tier's quota (raw1000
25 rows first, since paired completeness gates every
resolved claim); minimum next generation is those 25 rows,
then validator-retry on the paired-complete subset.

**Java spi+callback+module gloss: adopted (29).**
`cycle82_java_gloss.py`, self-authored, bounded scope as
named (10+10+9). Sealed fresh42 0/8 -> 7/8 alone
(precision 0.000 -> 0.191) and 0/8 -> 7/8 prod mix
(0.000 -> 0.167; miss: CurrencyNameProvider), in-set flat
23/24 alone (precision 0.131 -> 0.132) and 22/24 prod mix;
production unchanged (15/16); removal exact. Adopted: Java
patch 30,104 -> 30,133 facts, glossed 1,550 -> 1,579 of
13,115. Claim scope: fresh42 targets inside the glossed
scopes by construction, n=8; reader impact unpriced.

**C icmp6 gloss: adopted bounded (85 of 124).**
`cycle82_c_gloss.py`, self-authored. All form (124):
fresh29 4/8 -> 8/8 alone/prod mix but in-set alone
24/24 -> 23/24 (free/null-pointer query flips). Macro form
(106) flips identically; struct (18) is flat at fresh29
5/8; lower-case field macros (57) are the flip source
(23/24); upper-case macro names (67) are flat at fresh29
7/8. Adopted upper+struct (85): fresh29 4/8 -> 8/8 alone
(precision 0.024 -> 0.076) and prod mix (0.023 -> 0.076),
in-set flat 24/24 alone (0.206 -> 0.207) and 23/24 prod
mix; production unchanged; removal exact. C patch
13,483 -> 13,568 facts, glossed 2,813 -> 2,898 of 9,075;
the 39 lower-case field macros remain unglossed. Claim
scope as Java.

**Seed title inheritance: priced, not adopted.**
`BABELEA_SEED_TITLE_ALPHA=<f>` in `src/retrieve.rs`
(code-shaped gated, default 0 = off) raises a defining
purpose candidate (subject last component = capitalised
title file stem) to alpha times the best other candidate
score sharing its source title, before the pack floor.
Alpha 0.65: sealed fresh43/c30/cpp23 and the fresh32
diagnostic all identical to base (7/8, 8/8, 8/8, 6/8).
Alpha 0.8: sealed sets still identical (reach and
precision), fresh32 diagnostic 6/8 -> 7/8 alone
(precision 0.127 -> 0.143) and prod mix, eight-patch mixes
flat (alone 172, coding-mix 152, full-mix 153; production
identical 15/16 / 0.981 / foreign 0/204, removal exact).
Diagnostic-only gain with sealed and mix reach flat is the
cycle-80 companion pattern; default stays off, toggle
retained. The defining-fact band survives companion, gain,
floor-exempt, purpose-score boost, and seed title
inheritance forms; remaining named axis is alias-side
(seed alias word overlap / stemming), sealed fresh first.

**Eight-patch full mix, adopted forms** (207,718 facts
with production, 186,852 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. Coding-mix tax stays 20. All
patches remain available, not default co-ingest; default
co-ingest, HTML/CSS MDN CC-BY-SA license, and Java/C++
purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.81; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 186,852 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,579/13,115, C 2,898/9,075.

**Next candidates**: (1) Finish raw1000 (25 rows) for
paired-complete up to 33, then validator-retry generation
on the paired subset and the cf_r450 freeze, in that quota
order; resolved ranking only inside the completed paired
set. (2) Exact-replacement format generation pricing if
retry does not lift applies. (3) Gloss expansion (Java
java.lang.foreign 14 bounded, java.time.format 8,
javax.security.auth 8, java.nio.charset 7; C
netinet/if_ether 112, sys/mtio 105, netinet/ip 104,
icmp6 lower field macros 39, nameser remainder 128 /
inttypes PTR 11 / scsi remainder 45 bounded; self-authored,
sealed fresh per tranche); util/concurrent (172) and the
Python duplicated-purpose surface need a form that
survives pack-margin competition. (4) Coding-mix tax (20)
and the defining-fact band: alias-side seed form next.
(5) HTML/CSS license and default co-ingest decisions held.
(6) Reader A/B at large on HotpotQA after quota reset
(§12.20). (7) LongMemEval for supersession.

### 12.83 Cycle 83: repair3 adopted as harness stage (drop no-op hunks + cross-file-unique retarget; repair2i 18 -> repair3 22 of scored 125, paired-14 raw 3 / hybrid 3 / code-pin 2 / hybrid-pin 4), validator-retry and exact-replacement prompts frozen (41 rows each, quota-gated behind raw1000), Java small-package gloss adopted (43, fresh44 1/8 -> 7/8, in-set flat), C if_ether gloss adopted (112, fresh31 0/8 -> 8/8, in-set flat), patch A/B auxiliary 135 -> 137/160 (2026-12-13)

Roadmap: §12.82 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle83_fresh_seal.log`):
`queries_java_fresh44.tsv`, `queries_c_fresh31.tsv`. Bench
additions: the query sets, `cycle83_audit.py` + log,
`cycle83_java_gloss.py`, `cycle83_c_gloss.py`, cycle-83
pricing/invariant logs and scripts, the adopted Java/C
patches, and on the SWE side `cycle83_repair3_diag.py`,
`cycle83_crossfile_diag.py`, `cycle83_repair3.py`
(+ results), `cycle83_resolved.py` (+ results),
`cycle83_retry_prep.py` (+ log; frozen prompts are
gitignored regenerable artifacts, sha256 in the log), and
the synced patch A/B results/score. No push.

**Patch A/B auxiliary tier.** 135 -> 137/160 rows at sync
(raw1000 17 answered of which 2 EMPTY retained, gold
contact 7/15 scored, strict 1/15; scored 125 total; the Pi
runner is alive, was not restarted, and remains in 429
patient sleep on raw1000 — TPD quota still exhausted; one
new EMPTY is a tool_use_failed exhaustion, retained), so
the cf_r450 freeze was again not launched. Missing
generation is exactly raw1000 23 rows; paired-complete rose
13 -> 14 and can rise to at most 33 when raw1000 completes
(EMPTY rows in other conditions cap it). Headline unchanged
and complete: paired n=40, raw applies 0/40 vs 0/40, strict
5/40 vs 1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs
code-pin). No gold/test material ingested.

**Repair3: adopted as the harness repair stage.**
Diagnosis of the 106 repair2i-failing scored rows
(`cycle83_repair3_diag.py`, `cycle83_crossfile_diag.py`):
drop-k-context first-hunk shapes 8 but 0 net under a
location-agreement guard (pure-addition anchors of one line
and later unfixable hunks); suffix-path completion 0 unique;
ambiguous-header 0 (all bare); old-subsequence / strip /
trailing-whitespace 0 beyond drop-k; cross-file-unique old
side 1; no_diff 8, all reader refusals; the rest quote old
lines absent everywhere (91) or name missing targets. One
shape was unpriced: 44 context-only no-op hunks (old side
equals new side, zero net change) in 36 rows, which strict
repair rejects when their context does not locate, failing
the whole diff. repair3 = repair2i + drop_noop_hunk +
retarget_crossfile_unique (old side occurs exactly once in
the whole tree, tests excluded; file headers rewritten,
+/- byte-identical) + guarded drop_k_context (k=2..4, 0 net
this cycle). Identical for every condition, reader diff +
base tree only, strict repair + `git apply --check`
required. Same generations, EMPTY retained: repair2i
18/125 scored -> repair3 22/125. Per condition (scored):
raw1000 1/15 -> 3, hybrid1000 7/38 -> 8, code-pin 4/35 ->
4, hybrid-pin 6/37 -> 7. Headline denominators: hybrid-pin
6/40 -> 7/40, code-pin 4/40 flat. Paired-complete 14:
strict raw 1, hybrid 2, code-pin 0, hybrid-pin 2; repair3
raw 3, hybrid 3, code-pin 2, hybrid-pin 4; gold contact
paired-14: code-pin 8, hybrid-pin 7, raw 6, hybrid 5.
Claim scope: applies-rate improvement of the harness stage
on existing generations; retarget changes the named file
only where the quoted old lines occur exactly once in the
tree, and is reported as its own shape; no resolved ranking.

**Resolved under repair3.** The 4 newly applying rows
evaluated (`cycle83_resolved.py`, FAIL_TO_PASS only,
PASS_TO_PASS unchecked): 0/4 resolve (django-11087 raw
retarget and django-14493 hybrid-pin genuine failures,
django-16560 hybrid loader failure, scikit-learn-14710 raw
distutils env failure). Cumulative repair3-applied 22 rows:
code-pin 2/3 evaluated, hybrid-pin 1/6, hybrid1000 2/8,
raw1000 1/3 (2 sympy rows env-infeasible, several
env-tainted failures counted as evaluated per cycle-82
convention). Inside paired-complete 14 the only resolved
row remains raw1000 django-14493; no condition ranking is
claimed with 23 raw rows still missing.

**Validator-retry + exact-replacement: prompts frozen,
generation quota-gated.** `cycle83_retry_prep.py` freezes
41 retry prompts (paired-complete instances failing repair3:
code-pin 11, hybrid-pin 9, hybrid 11, raw 10; reasons
CONTEXT_NOT_FOUND 22, TARGET_MISSING 7, NO_DIFF 7,
CONTEXT_AMBIGUOUS 5) as original prompt + mechanical
feedback (reason code + offending path only), and 41
exact-replacement prompts (FILE/OLD/NEW/END, OLD must
include >=2 exact context lines — the cycle-82 dry run's
OLD='-' form left pure additions anchorless; conversion
dry run with OLD=old side validates 15/124 vs minus-only
12/124 and repair3 22/124). Estimated retry cost ~175k
tokens, i.e. most of a TPD window, so generation queues
behind raw1000's 23 rows; contract unchanged (gpt-oss-20b,
reasoning_effort low, temperature 0, max 2 retries, EMPTY
retained, all attempts recorded).

**Java small-package gloss: adopted (43).**
`cycle83_java_gloss.py`, self-authored, bounded scope as
named (java.time.format 8 + javax.security.auth 8 +
java.nio.charset 7 + java.util.jar 7 + javax.security.cert
7 + java.lang.ref 6). Sealed fresh44 1/8 -> 7/8 alone
(precision 0.006 -> 0.133) and 0/8 -> 7/8 prod mix, in-set
flat 23/24 alone (precision 0.132 -> 0.133) and 22/24 prod
mix; production unchanged (15/16); removal exact. Adopted:
Java patch 30,133 -> 30,176 facts, glossed 1,579 -> 1,622
of 13,115. Claim scope: fresh44 targets inside the glossed
scopes by construction, n=8; reader impact unpriced.

**C if_ether gloss: adopted (112).** `cycle83_c_gloss.py`,
self-authored. Sealed fresh31 0/8 -> 8/8 alone (precision
0.000 -> 0.068) and prod mix (0.000 -> 0.064), in-set flat
24/24 alone (0.207 -> 0.204) and 23/24 prod mix;
production unchanged; removal exact. C patch 13,568 ->
13,680 facts, glossed 2,898 -> 3,010 of 9,075. Claim scope
as Java.

**Eight-patch full mix, adopted forms** (207,873 facts
with production, 187,007 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981,
foreign 0/204); patch removal exact in every mix, final
counts equal prod-only. Coding-mix tax stays 20. All
patches remain available, not default co-ingest; default
co-ingest, HTML/CSS MDN CC-BY-SA license, and Java/C++
purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.81; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 187,007 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,622/13,115, C 3,010/9,075.

**Next candidates**: (1) Finish raw1000 (23 rows) for
paired-complete up to 33, then the frozen validator-retry
generation (41 rows, ~175k tokens) and the cf_r450 freeze,
in that quota order; resolved ranking only inside the
completed paired set. (2) Exact-replacement format
generation (41 frozen prompts) if retry does not lift
applies. (3) Gloss expansion (Java java.lang.foreign 14
bounded, java.nio.channels.spi 6, java.text.spi 6,
java.time.zone 5; C sys/mtio 105, netinet/ip 104,
netinet/ip_icmp 99, icmp6 lower field macros 39, nameser
remainder 128 bounded; self-authored, sealed fresh per
tranche); util/concurrent (172) and the Python
duplicated-purpose surface need a form that survives
pack-margin competition. (4) Coding-mix tax (20) and the
defining-fact band: alias-side seed form next. (5) HTML/CSS
license and default co-ingest decisions held. (6) Reader
A/B at large on HotpotQA after quota reset (§12.20).
(7) LongMemEval for supersession.

### 12.84 Cycle 84: repair4 adopted as harness stage (minus_indent_shift + specific_anchor; repair3 25 -> repair4 28 of scored 130, paired-18 raw 5 / hybrid 5 / code-pin 3 / hybrid-pin 5), validator-retry + exact-replacement prompts re-frozen (54 rows each, quota-gated behind raw1000 18 rows), Java foreign gloss adopted (14, fresh45 2/8 -> 8/8, in-set flat after Linker wording anchored), C mtio gloss adopted (105, fresh32 0/8 -> 8/8, in-set flat), patch A/B auxiliary 137 -> 142/160 (2026-12-13)

Roadmap: §12.83 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle84_fresh_seal.log`):
`queries_java_fresh45.tsv`, `queries_c_fresh32.tsv`. Bench
additions: the query sets, `cycle84_audit.py` + log,
`cycle84_java_gloss.py`, `cycle84_c_gloss.py`, cycle-84
pricing/invariant logs and scripts, the adopted Java/C
patches, and on the SWE side `cycle84_diag.py`,
`cycle84_diag2.py`, `cycle84_diag3.py`, `cycle84_repair4.py`
(+ results), `cycle84_resolved.py` (+ results),
`cycle84_retry_prep.py` (+ log; frozen prompts are gitignored
regenerable artifacts, sha256 in the log), and the synced
patch A/B results/score. No push.

**Patch A/B auxiliary tier.** 137 -> 142/160 rows at final
sync (raw1000 22 answered of which 2 EMPTY retained, gold
contact 10/20 scored, strict 4/20; scored 130 total; the Pi
runner is alive, was not restarted, and remains in 429
patient sleep on raw1000 — TPD quota still exhausted, about
one row per 12 minutes), so the cf_r450 freeze was again not
launched. Missing generation is exactly raw1000 18 rows;
paired-complete rose 14 -> 18 and can rise to at most 33
when raw1000 completes (EMPTY rows in other conditions cap
it). Headline unchanged and complete: paired n=40, raw
applies 0/40 vs 0/40, strict 5/40 vs 1/40, gold contact
26/40 vs 24/40 (hybrid-pin vs code-pin). No gold/test
material ingested.

**Repair4: adopted as the harness repair stage.**
Diagnosis of the repair3-failing scored rows at their stuck
state (`cycle84_diag{,2,3}.py`, 104 failing of 126 scored at
diagnosis time): target_missing 14 (no path variant, no
minus / drop-1-context / whitespace-normalised old or minus
unique in the tree), no_diff refusals 8, no-op-only patches
3, ambiguous / proximity / new-present 0, create-file 0,
whitespace-normalised old 0, quote-normalised 0,
subsequence-wide 0, blank-context-drop 0, dedupe-context 0,
drop-k 1-line guard loosening 0; the rest quote old/minus
lines absent from the target file. Two shapes had hits.
repair4 = repair3 + minus_indent_shift ('-' lines locate
exactly once after a uniform indent shift, exactly one shift
in -12..12 locating; context dropped, '-' lines take the
file's exact form, '+' lines shift equally) +
specific_anchor (maximal subset of context lines each
occurring exactly once in the target file — specificity
guard against generic-line coincidence — which together with
every '-' line in original order forms a contiguous sequence
occurring exactly once, all maximal subsets agreeing on the
location, kept context >= 2; other context dropped, +/-
byte-identical). The specificity guard is load-bearing:
census anchor candidates included a keep-2 subset whose
lines occur 3x/22x in the file (rejected) and a keep-1
anchor (rejected, kept < 2); context_align (misquoted
context in place) candidates 2, both covered or rejected by
the same guard. Identical for every condition, reader diff
+ base tree only, strict repair + `git apply --check`
required. Same generations, EMPTY retained: repair3 25/130
scored -> repair4 28/130. Per condition (scored): raw1000
6/20 -> 6, hybrid1000 8/38 -> 10, code-pin 4/35 -> 4,
hybrid-pin 7/37 -> 8. Headline denominators: hybrid-pin
7/40 -> 8/40, code-pin 4/40 flat. Paired-complete 18:
strict raw 3, hybrid 2, code-pin 0, hybrid-pin 3; repair4
raw 5, hybrid 5, code-pin 3, hybrid-pin 5; gold contact
paired-18: code-pin 10, hybrid-pin 9, raw 8, hybrid 7.
Claim scope: applies-rate improvement of the harness stage
on existing generations; no resolved ranking.

**Resolved under repair4.** The 3 newly applying rows plus
3 newly synced strict raw rows evaluated
(`cycle84_resolved.py`, FAIL_TO_PASS only, PASS_TO_PASS
unchecked): 1/6 resolve (django-12155 raw resolves;
django-16527 hybrid-pin, hybrid and raw and django-11211
raw genuine failures, sympy-13877 hybrid env-infeasible).
Cumulative repair4-applied 28 rows: code-pin 2/3 evaluated,
hybrid-pin 1/7, hybrid1000 2/9, raw1000 2/6 (3 sympy rows
env-infeasible). Inside paired-complete 18 resolved counts
are raw 2, code-pin 1, hybrid 1, hybrid-pin 1 (django-12155
resolves in every condition); no condition ranking is
claimed with 18 raw rows still missing.

**Validator-retry + exact-replacement: prompts re-frozen,
generation quota-gated.** `cycle84_retry_prep.py` supersedes
the cycle-83 freeze (41 rows, generation never started) and
freezes 54 retry prompts (paired-complete 18 instances
failing repair4: code-pin 15, hybrid-pin 13, hybrid 13, raw
13; reasons CONTEXT_NOT_FOUND 34, TARGET_MISSING 8, NO_DIFF
7, CONTEXT_AMBIGUOUS 5) as original prompt + mechanical
feedback (reason code + offending path, plus for
CONTEXT_NOT_FOUND the quoted old lines that do not occur in
the named file — validator output from reader diff + base
tree, no gold/test information, no alternative path
suggested), and 54 exact-replacement prompts (FILE/OLD/NEW/
END, OLD with >=2 exact context lines) on the same subset.
Estimated retry cost ~221k tokens, over one TPD window, so
generation queues behind raw1000's 18 rows and will itself
span patient-sleep windows; contract unchanged (gpt-oss-20b,
reasoning_effort low, temperature 0, max 2 retries, EMPTY
retained, all attempts recorded).

**Java foreign gloss: adopted (14).**
`cycle84_java_gloss.py`, self-authored, bounded scope as
named (java.lang.foreign class-level 14). First wording:
sealed fresh45 2/8 -> 8/8 alone and prod mix, but in-set
alone 23/24 -> 19/24; core form (6) flips identically,
layout form (8) is flat in-set and flat on fresh45 (2/8),
and Linker alone flips in-set 23/24 -> 19/24 — its generic
java/code/function gloss words enter unrelated packs.
Anchored Linker wording (foreign-function/downcall/upcall/
native-library vocabulary): fresh45 2/8 -> 8/8 alone
(precision 0.025 -> 0.153) and 2/8 -> 8/8 prod mix (the
13-of-14 form without Linker reaches 7/8), in-set flat
23/24 alone (precision 0.133) and 22/24 prod mix; production
unchanged (15/16); removal exact. Adopted: Java patch
30,176 -> 30,190 facts, glossed 1,622 -> 1,636 of 13,115.
Claim scope: fresh45 targets inside the glossed scope by
construction, n=8; reader impact unpriced.

**C mtio gloss: adopted (105).** `cycle84_c_gloss.py`,
self-authored. Sealed fresh32 0/8 -> 8/8 alone (precision
0.000 -> 0.120) and prod mix (0.000 -> 0.132), in-set flat
24/24 alone (0.204 -> 0.224) and 23/24 prod mix; ops-only
form (37) reaches fresh32 6/8, also in-set flat; production
unchanged; removal exact. C patch 13,680 -> 13,785 facts,
glossed 3,010 -> 3,115 of 9,075. Claim scope as Java.

**Eight-patch full mix, adopted forms** (207,992 facts
with production, 187,126 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 153/192 (Go 15 -> 16 side
effect), full-mix 153/192 (TS 24, DOM 21, Rust 17, Python
17, Go 16, Java 21, C++ 20, C 17); production identical
(15/16, 0.981, foreign 0/204); patch removal exact in every
mix, final counts equal prod-only. Coding-mix tax 19. All
patches remain available, not default co-ingest; default
co-ingest, HTML/CSS MDN CC-BY-SA license, and Java/C++
purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.83; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 187,126 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,636/13,115, C 3,115/9,075.

**Next candidates**: (1) Finish raw1000 (18 rows) for
paired-complete up to 33, then the frozen validator-retry
generation (54 rows, ~221k tokens) and the cf_r450 freeze,
in that quota order; resolved ranking only inside the
completed paired set. (2) Exact-replacement format
generation (54 frozen prompts) if retry does not lift
applies. (3) Gloss expansion (Java java.nio.channels.spi 6,
java.text.spi 6, java.time.zone 5, java.math 4; C
netinet/ip 104, netinet/ip_icmp 99, sys/ioctl 92,
icmp6 lower field macros 39, nameser remainder 128
bounded; self-authored, sealed fresh per tranche);
util/concurrent (172) and the Python duplicated-purpose
surface need a form that survives pack-margin competition.
(4) Coding-mix tax (19) and the defining-fact band:
alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.85 Cycle 85: partial-hunk salvage priced and rejected (applies 28 -> 33/130 hypothetical, resolved 0/5 F2P-only), validator-retry generation queued behind raw1000 on the Pi (watcher, sha-checked), Java spi+zone gloss adopted (17, fresh46 4/8 -> 7/8 after anchored factory wording, in-set flat), C netinet/ip gloss adopted (104, fresh33 0/8 -> 8/8, in-set flat), patch A/B auxiliary 142/160 unchanged (2026-12-13)

Roadmap: §12.84 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle85_fresh_seal.log`):
`queries_java_fresh46.tsv`, `queries_c_fresh33.tsv`. Bench
additions: the query sets, `cycle85_audit.py` + log,
`cycle85_java_gloss.py`, `cycle85_c_gloss.py`, cycle-85
pricing/invariant logs and scripts, the adopted Java/C
patches, and on the SWE side `cycle85_diag.py` + log,
`cycle85_salvage.py` (+ log and results), and
`cycle85_retry_queue.sh`. No push.

**Patch A/B auxiliary tier.** 142/160 rows, unchanged this
cycle (raw1000 22 answered of which 2 EMPTY retained, gold
contact 10/20 scored, strict 4/20; scored 130 total; the Pi
runner is alive, was not restarted, and remains in 429
patient sleep on raw1000 — TPD quota still exhausted, about
one row per 13 minutes; the current row, xarray-6992, has
also returned tool_use_failed 400 three times interleaved
with 429 sleeps, so under the runner contract a fourth
non-429 error records it EMPTY and generation moves on), so
the cf_r450 freeze was again not launched. Missing
generation is exactly raw1000 18 rows; paired-complete stays
18 and can rise to at most 33 when raw1000 completes (EMPTY
rows in other conditions cap it). Headline unchanged and
complete: paired n=40, raw applies 0/40 vs 0/40, strict
5/40 vs 1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs
code-pin). Paired-18 repair4 unchanged: raw 5, hybrid 5,
code-pin 3, hybrid-pin 5; strict raw 3, hybrid 2, code-pin
0, hybrid-pin 3; gold contact code-pin 10, hybrid-pin 9,
raw 8, hybrid 7; resolved inside paired-18 raw 2, others 1
each (FAIL_TO_PASS only). No resolved ranking claimed. No
gold/test material ingested.

**Validator-retry generation: queued, not started.** The
frozen 54 retry prompts (paired-18 repair4 failures,
sha256 `037d90b9...` in `cycle84_retry_prep.log`) were
transferred to the Pi and sha-verified there, and
`cycle85_retry_queue.sh` was launched as a watcher
(2026-12-13 17:43 JST): it waits for the raw1000 runner to
exit, requires exactly 160 result rows and the frozen
prompts sha256, then launches the retry generation with the
identical reader contract (gpt-oss-20b, reasoning_effort
low, temperature 0, patient 429 sleep, EMPTY retained, all
attempts recorded). It never runs concurrently with raw, so
there is no quota competition; if raw ends short of 160
rows it logs and does not launch. Generation order is now
mechanically raw 18 rows -> validator-retry 54 rows ->
exact-replacement only if retry does not lift applies ->
cf_r450. The retry subset remains the paired-18 freeze even
if paired-complete grows as raw finishes; before/after will
be reported on that subset (applies, reason-code transitions,
gold contact, resolved), with any newer paired rows priced
separately.

**Partial-hunk salvage: priced, not adopted.** Diagnosis of
the 102 repair4-failing scored rows at their repair4 stuck
state (`cycle85_diag.py`) for shapes the cycle-84 censuses
did not cover: fuzzy-one-line (all-but-one old line exact,
differing line difflib ratio >= 0.8, unique window) 0,
multiset-window permutation 0, already-applied hunk 0,
basename-unique retarget 0, stuck-all-hunks-locate 0,
no_diff refusals 8, noop-only 3. The only new shape is
partial salvage: 5 rows where >=1 hunk old-side locates
uniquely and >=1 hunk is not_found (all same-file:
django-11211 hybrid-pin, django-16560 code-pin/hybrid-pin/
raw, matplotlib-21568 raw). Dropping the failing hunks
(kept hunks byte-identical, strict + `git apply --check`)
would lift applies 28/130 -> 33/130 scored and paired-18
repair4 raw 5 -> 6, hybrid 5, code-pin 3 -> 4, hybrid-pin
5 -> 7. But salvage is not meaning-preserving (the kept
subset is reader-authored, the patch is incomplete), and
resolved pricing (`cycle85_salvage.py`, FAIL_TO_PASS only,
PASS_TO_PASS unchecked) gives 0/5 env-ok rows resolving —
applies inflation without resolved gain, plus PASS_TO_PASS
risk from partial changes. Not adopted as a harness stage;
repair4 remains the applies headline. Claim scope: on
existing generations; a future salvage form would need
resolved evidence, not applies alone.

**Java spi+zone gloss: adopted (17).**
`cycle85_java_gloss.py`, self-authored, bounded scope as
named (java.nio.channels.spi 6, java.text.spi 6,
java.time.zone 5). First wording: sealed fresh46 4/8 -> 6/8
alone (precision 0.028 -> 0.066) and prod mix, missing
exactly SelectorProvider and AsynchronousChannelProvider —
generic "service provider" vocabulary competing across spi
subjects; spi form (12) 5/8, zone form (5) 5/8, in-set flat
23/24 alone and 22/24 prod mix in every form. Anchored
factory wording for the two channel providers: fresh46
4/8 -> 7/8 alone (precision 0.078) and 7/8 prod mix
(0.112), in-set flat 23/24 alone (0.133) and 22/24 prod
mix; production unchanged (15/16); removal exact. Adopted:
Java patch 30,190 -> 30,207 facts, glossed 1,636 -> 1,653
of 13,115. Claim scope: fresh46 targets inside the glossed
scope by construction, n=8; reader impact unpriced.

**C netinet/ip gloss: adopted (104).** `cycle85_c_gloss.py`,
self-authored. Sealed fresh33 0/8 -> 8/8 alone (precision
0.000 -> 0.048) and prod mix (0.000 -> 0.052), in-set flat
24/24 alone (0.224 -> 0.221) and 23/24 prod mix; opt form
(39) fresh33 2/8, tos form (49) 2/8, core form (16) 4/8
with in-set alone 23/24 (core alone flips one, the full
form is flat); production unchanged; removal exact. C
patch 13,785 -> 13,889 facts, glossed 3,115 -> 3,219 of
9,075. Claim scope as Java.

**Eight-patch full mix, adopted forms** (208,113 facts
with production, 187,247 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 153/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix tax 19. All patches remain
available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.84; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 187,247 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,653/13,115, C 3,219/9,075.

**Next candidates**: (1) raw1000 18 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set. (2) Exact-replacement
format generation (54 frozen prompts) if retry does not
lift applies. (3) Gloss expansion (Java java.math 4,
java.util.regex 4, javax.crypto.interfaces 4,
java.lang.runtime 3, java.net.spi 3, java.nio 3; C
netinet/ip_icmp 99, sys/ioctl 92, net/if_arp 89, nameser
remainder 128 bounded; self-authored, sealed fresh per
tranche); util/concurrent (172) and the Python
duplicated-purpose surface need a form that survives
pack-margin competition. (4) Coding-mix tax (19) and the
defining-fact band: alias-side seed form next. (5)
HTML/CSS license and default co-ingest decisions held.
(6) Reader A/B at large on HotpotQA after quota reset
(§12.20). (7) LongMemEval for supersession.

### 12.86 Cycle 86: PASS_TO_PASS priced for the 7 F2P-passing rows (django-12155 official-resolved in all 4 conditions; django-16333 P2P failures identical to baseline, 0 new; django-14493 raw breaks 25 P2P beyond baseline), repair5 round-2 census empty (minus-crossfile 2 rows are 1-line coincidences, ctx corroboration 0), Java small-package gloss adopted (21, fresh47 2/8 -> 8/8 alone, in-set flat), C netinet/ip_icmp gloss adopted (99, fresh34 3/8 -> 8/8 alone, in-set flat), patch A/B auxiliary 142 -> 143/160 (xarray-6992 EMPTY) (2026-12-13)

Roadmap: §12.85 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle86_fresh_seal.log`):
`queries_java_fresh47.tsv`, `queries_c_fresh34.tsv`. Bench
additions: the query sets, `cycle86_audit.py` + log,
`cycle86_java_gloss.py`, `cycle86_c_gloss.py`, cycle-86
pricing/invariant logs and scripts, the adopted Java/C
patches, and on the SWE side `cycle86_diag.py` + log,
`cycle86_p2p.py`, `cycle86_p2p_baseline.py`,
`cycle86_p2p_serial.py` (+ logs and results), and one synced
raw1000 EMPTY row. No push.

**Patch A/B auxiliary tier.** 142 -> 143/160 rows: the Pi
runner (alive, not restarted, 429 patient sleep, TPD quota
exhausted, about one row per 13 minutes) recorded
pydata__xarray-6992 raw1000 EMPTY after the fourth
tool_use_failed 400, exactly as the runner contract predicts;
the row was synced locally (prefix byte-identical, sha256
verified). Raw1000 is now 23 answered of which 3 EMPTY
retained, gold contact 10/20 scored, strict 4/20; scored 130
total; 17 raw rows still missing, so the cf_r450 freeze was
again not launched and the validator-retry watcher
(`cycle85_retry_queue.sh`, alive since 17:43 JST) has not
started generation. Paired-complete stays 18 and can rise to
at most 33 when raw1000 completes. Headline unchanged and
complete: paired n=40, raw applies 0/40 vs 0/40, strict
5/40 vs 1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs
code-pin). Paired-18 repair4 unchanged: raw 5, hybrid 5,
code-pin 3, hybrid-pin 5; strict raw 3, hybrid 2, code-pin
0, hybrid-pin 3; gold contact code-pin 10, hybrid-pin 9,
raw 8, hybrid 7. No gold/test material ingested; test_patch
read only in the scoring-side P2P evaluation below.

**PASS_TO_PASS: F2P-only resolved refined to official
definition where the environment allows.** The 7
repair4-applied rows with f2p_pass=True (§12.84, all django:
12155 in all 4 conditions, 14493 raw, 16333 code-pin and
hybrid) were run under PASS_TO_PASS (`cycle86_p2p.py`,
model patch then test patch, scoring side only). First pass
4/7, but the 3 failures (14493 raw, 16333 both) reproduced
in a no-model-patch baseline (`cycle86_p2p_baseline.py`):
django runtests.py parallel pool dies with "cannot pickle
'traceback' object" on Python 3.12. Serial re-run
(`cycle86_p2p_serial.py`, --parallel 1, baseline + model):
django-12155 baseline P2P 6/6 clean and all 4 conditions
pass P2P — official-definition resolved (F2P + P2P) in
every condition. django-16333 baseline fails 9/87 P2P and
both model rows fail exactly the same 9 (0 new, 0 fixed) —
no P2P regression from the model patch, but official
resolved is unprovable in this environment. django-14493
baseline fails 5/36 and the raw model row fails 30/36, 25
new errors beyond baseline — the raw patch breaks P2P, so
its F2P-only "resolved" does not survive the official
definition. Inside paired-18, official-resolved counts are
therefore raw 1, hybrid 1, code-pin 1, hybrid-pin 1
(django-12155 only; raw's second F2P pass was 14493); the
16333 rows sit outside paired-18. No condition ranking
claimed. Claim scope: venv environment, not the official
Docker harness; P2P baseline failures are environmental
(Python 3.12 vs era django), counted identically for every
condition.

**Repair5 round-2 census: no adoptable shape.**
`cycle86_diag.py` censused the 102 repair4-failing scored
rows at their repair4 stuck state for shapes the cycle-84/85
censuses did not cover: minus-crossfile-unique (retarget +
minus_only), minus basename/suffix disambiguation, gutter
line-number prefix, trailing-whitespace norm, tab expansion,
multi-diff answers. Only hit: minus_crossfile_unique
1-specific-line in 2 rows (astropy-13977 hybrid-pin,
flask-5014 hybrid-pin), both with context corroboration 0 in
the hit file — a single generic minus line
(`super().__init__(**kwargs)` into flask/testing.py) matching
by coincidence, not reader intent. With a corroboration
guard (>=2 minus lines or >=1 specific context line present
in the hit file) the census is 0; every other shape is 0.
Not adopted; repair4 remains the applies headline
(28/130 scored). The remaining applies gap is reader-side
(fabricated context/minus lines), which is what the queued
validator-retry generation prices next.

**Java small-package gloss: adopted (21).**
`cycle86_java_gloss.py`, self-authored, bounded scope as
named (java.math 4, java.util.regex 4,
javax.crypto.interfaces 4, java.lang.runtime 3, java.net.spi
3, java.nio 3). Sealed fresh47 2/8 -> 8/8 alone (precision
0.017 -> 0.151) and 1/8 -> 7/8 prod mix (0.010 -> 0.081);
math/regex/crypto forms each reach 4/8 alone (base 2 plus
their 2 targets), rest form (9) is flat at base 2/8 alone —
its 2 fresh targets (MappedByteBuffer,
InetAddressResolverProvider) are reached only in the full
form, where pack competition shifts; in-set flat 23/24 alone (0.133) and 22/24 prod mix;
production unchanged (15/16); removal exact. Adopted: Java
patch 30,207 -> 30,228 facts, glossed 1,653 -> 1,674 of
13,115. Claim scope: fresh47 targets inside the glossed
scope by construction, n=8; reader impact unpriced.

**C netinet/ip_icmp gloss: adopted (99).**
`cycle86_c_gloss.py`, self-authored. Sealed fresh34 3/8 ->
8/8 alone (precision 0.019 -> 0.058) and 5/8 -> 8/8 prod
mix (0.032 -> 0.051); types form (25) 6/8, codes form (45)
4/8 alone and 6/8 prod, fields form (29) 4/8; in-set flat
24/24 alone (0.221 -> 0.187) and 23/24 prod mix; production
unchanged; removal exact. C patch 13,889 -> 13,988 facts,
glossed 3,219 -> 3,318 of 9,075. Claim scope as Java.

**Eight-patch full mix, adopted forms** (208,233 facts
with production, 187,367 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 153/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix tax 19. All patches remain
available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.85; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 187,367 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,674/13,115, C 3,318/9,075.

**Next candidates**: (1) raw1000 17 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (Java java.nio.file.spi 2, java.util.random 2,
javax.net 2, javax.security.auth.x500 2; C sys/ioctl 92,
net/if_arp 89, nameser remainder 128 bounded, sys/mman 84;
self-authored, sealed fresh per tranche); util/concurrent
(172) and the Python duplicated-purpose surface need a form
that survives pack-margin competition. (4) Coding-mix tax
(19) and the defining-fact band: alias-side seed form next.
(5) HTML/CSS license and default co-ingest decisions held.
(6) Reader A/B at large on HotpotQA after quota reset
(§12.20). (7) LongMemEval for supersession.

### 12.87 Cycle 87: patch A/B auxiliary 143 -> 146/160 (sympy-21596 EMPTY, sympy-14711 + django-13112 answered; paired-complete 18 -> 20, applies/gold/official-resolved unchanged), Java last small-package gloss adopted (10, fresh48 2/8 -> 8/8 alone, in-set flat), C sys/ioctl gloss adopted (92, fresh35 0/8 -> 8/8, in-set flat) (2026-12-13)

Roadmap: §12.86 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle87_fresh_seal.log`):
`queries_java_fresh48.tsv`, `queries_c_fresh35.tsv`. Bench
additions: the query sets, `cycle87_audit.py` + log,
`cycle87_java_gloss.py`, `cycle87_c_gloss.py`, cycle-87
pricing/invariant logs and scripts, the adopted Java/C
patches, and on the SWE side `cycle87_score.py` + logs +
results and three synced raw1000 rows. No push.

**Patch A/B auxiliary tier.** 143 -> 146/160 rows: the Pi
runner (alive, not restarted, 429 patient sleep, TPD quota
exhausted, about one row per 13 minutes) recorded
sympy__sympy-21596 raw1000 EMPTY (tool_use_failed), then
sympy__sympy-14711 and django__django-13112 answered; all
three rows were synced locally (prefix byte-identical,
sha256 verified). Raw1000 is now 26 answered of which 4
EMPTY retained, gold contact 11/22 scored, strict 4/22,
repair4 6/22; scored 132 total; 14 raw rows still missing,
so the cf_r450 freeze was again not launched and the
validator-retry watcher (`cycle85_retry_queue.sh`, alive
since 17:43 JST) has not started generation (no retry
results file on the Pi). Paired-complete rose 18 -> 20
(sympy-14711, django-13112) and can rise to at most 33
when raw1000 completes. Headline unchanged and complete:
paired n=40, raw applies 0/40 vs 0/40, strict 5/40 vs
1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs
code-pin). Paired-20 (same instance set, EMPTY retained,
recomputed in full by `cycle87_score.py` with the frozen
cycle-83/84 repair functions): strict raw 3, hybrid 2,
code-pin 0, hybrid-pin 3; repair4 raw 5, hybrid 5,
code-pin 3, hybrid-pin 5 (28/132 scored overall); gold
contact code-pin 11, hybrid-pin 10, raw 9, hybrid 8. The
two new paired instances added gold contact on
sympy-14711 for every condition and no applies anywhere,
so official-definition resolved (F2P + P2P with baseline
comparison, §12.86, venv environment) inside paired-20 is
unchanged: raw 1, hybrid 1, code-pin 1, hybrid-pin 1
(django-12155 only). No condition ranking claimed. No
gold/test material ingested; gold contact uses scoring-side
diff-header file paths only.

**Java last small-package gloss: adopted (10).**
`cycle87_java_gloss.py`, self-authored, bounded scope as
named (java.nio.file.spi 2, java.util.random 2, javax.net
2, javax.security.auth.x500 2, java.nio.charset.spi 1,
javax.security.auth.spi 1 — every remaining package with
<=2 unglossed class subjects; only java.util 110 and
java.util.concurrent 62 remain at class level). Sealed
fresh48 2/8 -> 8/8 alone (precision 0.017 -> 0.125) and
2/8 -> 7/8 prod mix (0.021 -> 0.110); spi form (4) 4/8
alone, rest form (6) 6/8 alone; in-set flat 23/24 alone
(0.133) and 22/24 prod mix, byte-identical headline
numbers; production unchanged (15/16); removal exact.
Adopted: Java patch 30,228 -> 30,238 facts, glossed
1,674 -> 1,684 of 13,115. Claim scope: fresh48 targets
inside the glossed scope by construction, n=8; reader
impact unpriced.

**C sys/ioctl gloss: adopted (92).** `cycle87_c_gloss.py`,
self-authored. Sealed fresh35 0/8 -> 8/8 alone (precision
0.000 -> 0.057) and prod mix (0.000 -> 0.058); sioc form
(54) 6/8, rest form (38: line disciplines, TIOCPKT bits,
ioctl function) 2/8 — a clean partition of the fresh set;
in-set flat 24/24 alone (0.187) and 23/24 prod mix;
production unchanged; removal exact. C patch 13,988 ->
14,080 facts, glossed 3,318 -> 3,410 of 9,075. Claim
scope as Java.

**Eight-patch full mix, adopted forms** (208,335 facts
with production, 187,469 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 153/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix tax 19. All patches remain
available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.86; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 187,469 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 3,410/9,075.

**Next candidates**: (1) raw1000 14 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C net/if_arp 89, nameser remainder 128 bounded,
sys/mman 84; Java class level now only java.util 110 and
java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (19) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.88 Cycle 88: patch A/B auxiliary 146 -> 148/160 (astropy-13977 + django-10880 answered; paired-complete 20 -> 22, raw strict/repair4 +1 on astropy-13977 but its F2P fails, official-resolved unchanged), C net/if_arp gloss adopted (89, fresh36 3/8 -> 8/8, in-set flat), C sys/mman gloss adopted (84, fresh37 0/8 -> 8/8, in-set flat) (2026-12-13)

Roadmap: §12.87 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle88_fresh_seal.log`):
`queries_c_fresh36.tsv`, `queries_c_fresh37.tsv`. Bench
additions: the query sets, `cycle88_audit.py` + log,
`cycle88_c_gloss.py`, `cycle88_c_mman_gloss.py`, cycle-88
pricing/invariant logs and scripts, the adopted C patch, and
on the SWE side `cycle88_score.py`, `cycle88_resolved.py`
(+ logs and results) and two synced raw1000 rows. No push.

**Patch A/B auxiliary tier.** 146 -> 148/160 rows: the Pi
runner (alive, not restarted, 429 patient sleep, TPD quota
exhausted, about one row per 12-18 minutes) answered
astropy__astropy-13977 and django__django-10880 raw1000;
both rows were synced locally (prefix byte-identical, sha256
verified). Raw1000 is now 28 answered of which 4 EMPTY
retained, gold contact 13/24 scored, strict 5/24, repair4
7/24; scored 134 total; 12 raw rows still missing, so the
cf_r450 freeze was again not launched and the validator-retry
watcher (`cycle85_retry_queue.sh`, alive since 17:43 JST) has
not started generation (no retry results file on the Pi).
Paired-complete rose 20 -> 22 and can rise to at most 33
when raw1000 completes. Headline unchanged and complete:
paired n=40, raw applies 0/40 vs 0/40, strict 5/40 vs
1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin).
Paired-22 (same instance set, EMPTY retained, recomputed in
full by `cycle88_score.py` with the frozen cycle-83/84 repair
functions): strict raw 4, hybrid 2, code-pin 0, hybrid-pin
3; repair4 raw 6, hybrid 5, code-pin 3, hybrid-pin 5 (29/134
scored overall); gold contact code-pin 12, hybrid-pin 12,
raw 11, hybrid 10. Raw (unrepaired) applies is 0 in every
condition. The astropy-13977 raw row is the one new
strict/repair4/gold row; django-10880 added gold contact in
every condition and no applies anywhere. No gold/test
material ingested; gold contact uses scoring-side diff-header
file paths only.

**F2P for the new repair4 row; official resolved
unchanged.** `cycle88_resolved.py` (scoring side only,
test_patch read after generation, venv environment, not the
official Docker harness) evaluated the one newly
repair4-applied row not previously evaluated:
astropy-13977 raw1000 model patch applies, test patch
applies, env_ok, but FAIL_TO_PASS fails (f2p_pass=False), so
no PASS_TO_PASS run was warranted. Official-definition
resolved (F2P + P2P with baseline comparison, §12.86) inside
paired-22 is therefore unchanged: raw 1, hybrid 1, code-pin
1, hybrid-pin 1 (django-12155 only). No condition ranking
claimed.

**C net/if_arp gloss: adopted (89).** `cycle88_c_gloss.py`,
self-authored. Sealed fresh36 3/8 -> 8/8 alone (precision
0.017 -> 0.096) and prod mix (0.017 -> 0.123); hw form (67
ARPHRD types) 4/8, rest form (22 opcodes/flags/structs) 7/8
alone; in-set flat 24/24 alone (0.187 -> 0.186) and 23/24
prod mix; production unchanged (15/16); removal exact.
Claim scope: fresh36 targets inside the glossed scope by
construction, n=8; reader impact unpriced.

**C sys/mman gloss: adopted (84).**
`cycle88_c_mman_gloss.py`, self-authored, chained on the
adopted if_arp form. Sealed fresh37 0/8 -> 8/8 alone
(precision 0.000 -> 0.189) and prod mix (0.000 -> 0.254);
map form (35 MAP flags) 4/8, rest form (49 MADV/PROT/other)
4/8 — a clean partition of the fresh set; in-set flat 24/24
alone (0.186 -> 0.179) and 23/24 prod mix; production
unchanged; removal exact. C patch 14,080 -> 14,253 facts,
glossed 3,410 -> 3,583 of 9,075. Claim scope as above.

**Eight-patch full mix, adopted forms** (208,508 facts
with production, 187,642 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 153/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix tax 19. All patches remain
available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.87; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 187,642 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 3,583/9,075.

**Next candidates**: (1) raw1000 12 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C arpa/nameser 128 bounded, sys/ptrace 83,
sys/stat 79, pthread 78; Java class level only java.util
110 and java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (19) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.89 Cycle 89: patch A/B auxiliary unchanged 148/160 (no new raw1000 rows, Pi runner 429 patient sleep, paired-complete 22, strict/repair4/gold/official-resolved recomputed byte-identical), C arpa/nameser gloss adopted (128, fresh38 0/8 -> 8/8, in-set flat), C sys/ptrace gloss adopted (83, fresh39 1/8 -> 8/8 alone, in-set flat; coding-mix -1 C++ string::size, full-mix flat) (2026-12-13)

Roadmap: §12.88 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle89_fresh_seal.log`):
`queries_c_fresh38.tsv`, `queries_c_fresh39.tsv`. Bench
additions: the query sets, `cycle89_audit.py` + log,
`cycle89_c_gloss.py`, `cycle89_c_ptrace_gloss.py`, cycle-89
pricing/invariant logs and scripts, the adopted C patch, and
on the SWE side `cycle89_score.py` (+ log and results). No
push.

**Patch A/B auxiliary tier: no new rows.** 148/160 rows,
unchanged from §12.88: checked on the Pi at 20:17, 20:20,
20:23, 20:32 and 20:36 JST, the runner (alive since
2026-12-11, not restarted) is in 429 patient sleep (TPD quota
exhausted, about one row per 12-18 minutes) on
sphinx-doc__sphinx-9258 raw1000, which also drew one
tool-choice 400 before the 429; no row was written. The
validator-retry watcher (`cycle85_retry_queue.sh`, alive
since 17:43 JST) has not started generation (no retry results
file on the Pi), so validator-retry and exact-replacement
remain unstarted and the cf_r450 freeze was again not
launched (quota order: raw 12 rows, then retry, then
cf_r450). Raw1000 stands at 28 answered of which 4 EMPTY
retained, gold contact 13/24 scored, strict 5/24, repair4
7/24; scored 134 total; 12 raw rows still missing;
paired-complete 22, at most 33 when raw1000 completes.
Headline unchanged and complete: paired n=40, raw applies
0/40 vs 0/40, strict 5/40 vs 1/40, gold contact 26/40 vs
24/40 (hybrid-pin vs code-pin). `cycle89_score.py` recomputed
every scored row with the frozen cycle-83/84 repair
functions and reproduced the §12.88 score log and repair4
results byte-identically. Paired-22 (same instance set,
EMPTY retained): strict raw 4, hybrid 2, code-pin 0,
hybrid-pin 3; repair4 raw 6, hybrid 5, code-pin 3,
hybrid-pin 5 (29/134 scored overall); gold contact code-pin
12, hybrid-pin 12, raw 11, hybrid 10. Raw (unrepaired)
applies is 0 in every condition. Official-definition
resolved (F2P + P2P with baseline comparison, §12.86, venv
environment, not the official Docker harness) inside
paired-22 is unchanged: raw 1, hybrid 1, code-pin 1,
hybrid-pin 1 (django-12155 only); no new repair4 row arose,
so no new F2P/P2P evaluation was warranted. No condition
ranking claimed. No gold/test material ingested; gold
contact uses scoring-side diff-header file paths only.

**C arpa/nameser gloss: adopted (128).**
`cycle89_c_gloss.py`, self-authored. Sealed fresh38 0/8 ->
8/8 alone (precision 0.000 -> 0.069) and prod mix (0/8 ->
8/8, 0.000 -> 0.055); rr form (79 T_* record types) 5/8,
rest form (49 opcodes/response codes/classes/sizes/cert ids)
3/8 alone — a clean partition of the fresh set; in-set flat
24/24 alone (0.179 -> 0.211) and 23/24 prod mix; production
unchanged (15/16); removal exact. Claim scope: fresh38
targets inside the glossed scope by construction, n=8;
reader impact unpriced.

**C sys/ptrace gloss: adopted (83).**
`cycle89_c_ptrace_gloss.py`, self-authored, chained on the
adopted nameser form. Sealed fresh39 1/8 -> 8/8 alone
(precision 0.006 -> 0.117) and prod mix (2/8 -> 8/8,
0.021 -> 0.099); pt form (59 PTRACE_* requests/events/
options) 8/8 alone, rest form (23 legacy PT_* aliases plus
the ptrace function) 2/8; in-set flat 24/24 alone
(0.211 -> 0.246) and 23/24 prod mix; production unchanged;
removal exact. C patch 14,253 -> 14,464 facts, glossed
3,583 -> 3,794 of 9,075. Claim scope as above.

**Eight-patch full mix, adopted forms** (208,719 facts
with production, 187,853 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix is one below §12.88 (153 ->
152): the only flipped query in any mix is C++
std::string::size in coding-mix (already missed in
full-mix, which is flat), displaced at the pack margin by
the 211 new C gloss facts; adopted anyway on the fresh38/
fresh39 gains (+8/8 and +7/8 alone) with in-set alone and
full-mix flat, and the flip recorded here rather than
hidden. Coding-mix tax 20. All patches remain available,
not default co-ingest; default co-ingest, HTML/CSS MDN
CC-BY-SA license, and Java/C++ purpose-prose remain user
decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.88; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 187,853 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 3,794/9,075.

**Next candidates**: (1) raw1000 12 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C sys/stat 79, pthread 78, stropts 73,
sys/fanotify 69; Java class level only java.util 110 and
java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (20) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.90 Cycle 90: patch A/B auxiliary 148 -> 149/160 (sphinx-9258 EMPTY retained, paired-complete 22, strict/repair4/gold/official-resolved recomputed byte-identical), C sys/stat gloss adopted (79, fresh40 0/8 -> 8/8, in-set flat), C pthread gloss adopted (78, fresh41 2/8 -> 8/8 alone, in-set flat; coding-mix and full-mix flat) (2026-12-13)

Roadmap: §12.89 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle90_fresh_seal.log`):
`queries_c_fresh40.tsv`, `queries_c_fresh41.tsv`. Bench
additions: the query sets, `cycle90_audit.py` + log,
`cycle90_c_stat_gloss.py`, `cycle90_c_pthread_gloss.py`,
cycle-90 pricing/invariant logs and scripts, the adopted C
patch, and on the SWE side `cycle90_score.py` (+ log and
results) and the one new raw1000 row. No push.

**Patch A/B auxiliary tier: one new EMPTY row.** 148 ->
149/160 rows: checked on the Pi at 20:38, 20:40, 20:51,
21:04 and 21:07 JST, the runner (alive since 2026-12-11,
not restarted) stayed in 429 patient sleep (TPD quota
exhausted, about one row per 12-18 minutes) on
sphinx-doc__sphinx-9258 raw1000, which after repeated
tool-choice 400s closed as EMPTY (retained) before 21:04;
the next row django__django-11292 raw1000 is in 429 patient
sleep. The validator-retry watcher (`cycle85_retry_queue.sh`,
alive since 17:43 JST) has not started generation (no retry
results file on the Pi), so validator-retry and
exact-replacement remain unstarted and the cf_r450 freeze
was again not launched (quota order: raw 11 rows, then
retry, then cf_r450). Raw1000 stands at 29 answered of
which 5 EMPTY retained, gold contact 13/24 scored, strict
5/24, repair4 7/24; scored 134 total; 11 raw rows still
missing; paired-complete 22, at most 33 when raw1000
completes. Headline unchanged and complete: paired n=40,
raw applies 0/40 vs 0/40, strict 5/40 vs 1/40, gold
contact 26/40 vs 24/40 (hybrid-pin vs code-pin).
`cycle90_score.py` recomputed every scored row with the
frozen cycle-83/84 repair functions and reproduced the
§12.89 repair4 results byte-identically (raw total/empty
+1 only). Paired-22 (same instance set, EMPTY retained):
strict raw 4, hybrid 2, code-pin 0, hybrid-pin 3; repair4
raw 6, hybrid 5, code-pin 3, hybrid-pin 5 (29/134 scored
overall); gold contact code-pin 12, hybrid-pin 12, raw 11,
hybrid 10. Raw (unrepaired) applies is 0 in every
condition. Official-definition resolved (F2P + P2P with
baseline comparison, §12.86, venv environment, not the
official Docker harness) inside paired-22 is unchanged:
raw 1, hybrid 1, code-pin 1, hybrid-pin 1 (django-12155
only); no new repair4 row arose, so no new F2P/P2P
evaluation was warranted. No condition ranking claimed. No
gold/test material ingested; gold contact uses scoring-side
diff-header file paths only.

**C sys/stat gloss: adopted (79).**
`cycle90_c_stat_gloss.py`, self-authored. Sealed fresh40
0/8 -> 8/8 alone (precision 0.000 -> 0.267) and prod mix
(0/8 -> 8/8, 0.000 -> 0.234); mode form (37 S_* mode bits
and type tests) 3/8, rest form (42 STATX_*/UTIME_* masks,
64-bit types, stat/chmod/mkdir/mkfifo/mknod/utimens
functions) 5/8 alone — a clean partition of the fresh set;
in-set flat 24/24 alone (0.246 -> 0.246) and 23/24 prod
mix; production unchanged (15/16); removal exact. Claim
scope: fresh40 targets inside the glossed scope by
construction, n=8; reader impact unpriced.

**C pthread gloss: adopted (78).**
`cycle90_c_pthread_gloss.py`, self-authored, chained on the
adopted sys/stat form. Sealed fresh41 2/8 -> 8/8 alone
(precision 0.012 -> 0.256) and prod mix (1/8 -> 8/8,
0.007 -> 0.228); mac form (29 PTHREAD_* constants) 4/8
alone, rest form (49 attribute accessors and extensions)
6/8; in-set flat 24/24 alone (0.246 -> 0.246) and 23/24
prod mix; production unchanged; removal exact. C patch
14,464 -> 14,621 facts, glossed 3,794 -> 3,951 of 9,075.
Claim scope as above.

**Eight-patch full mix, adopted forms** (208,876 facts
with production, 188,010 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Unlike §12.89, coding-mix did not drop
this cycle (152 -> 152, full-mix 153 -> 153, per-language
full-mix identical), so both tranches are adopted under
the stricter criterion without a recorded flip. Coding-mix
tax 20. All patches remain available, not default
co-ingest; default co-ingest, HTML/CSS MDN CC-BY-SA
license, and Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.89; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 188,010 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 3,951/9,075.

**Next candidates**: (1) raw1000 11 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C stropts 73, sys/fanotify 69, stdlib 66,
resolv 65, stdio 65; Java class level only java.util 110
and java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (20) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.91 Cycle 91: patch A/B auxiliary 149 -> 151/160 (django-11292 + flask-5014 answered, paired-complete 22 -> 24, raw repair4 6 -> 7 paired, flask-5014 raw F2P pass + P2P 59/59 = official-resolved venv raw 2 vs 1/1/1, no ranking claimed), C stropts gloss adopted (73, fresh42 0/8 -> 8/8, in-set flat), C sys/fanotify gloss adopted (69, fresh43 3/8 -> 8/8 alone, in-set flat; coding-mix/full-mix flat) (2026-12-13)

Roadmap: §12.90 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle91_fresh_seal.log`):
`queries_c_fresh42.tsv`, `queries_c_fresh43.tsv`. Bench
additions: the query sets, `cycle91_audit.py` + log,
`cycle91_c_stropts_gloss.py`, `cycle91_c_fanotify_gloss.py`,
cycle-91 pricing/invariant logs and scripts, the adopted C
patch, and on the SWE side `cycle91_score.py` (+ log and
results), `cycle91_resolved.py` (+ log and results),
`cycle91_p2p.py` (+ log and results), the two new raw1000
rows, and two general `eval_resolved.py` harness fixes
(below). No push.

**Patch A/B auxiliary tier: two new answered rows.** 149 ->
151/160 rows: checked on the Pi between 21:08 and 21:32 JST,
the runner (alive since 2026-12-11, not restarted) stayed in
429 patient sleep (TPD quota exhausted, about one row per
12-18 minutes) but closed django__django-11292 raw1000 and
pallets__flask-5014 raw1000 as answered; the next row
django__django-15732 raw1000 is in 429 patient sleep. The
validator-retry watcher (`cycle85_retry_queue.sh`, alive
since 17:43 JST) has not started generation (no retry results
file on the Pi), so validator-retry and exact-replacement
remain unstarted and the cf_r450 freeze was again not
launched (quota order: raw 9 rows, then retry, then
cf_r450). Raw1000 stands at 31 answered of which 5 EMPTY
retained, gold contact 15/26 scored, strict 5/26, repair4
8/26; scored 136 total; 9 raw rows still missing;
paired-complete 24, at most 33 when raw1000 completes.
Headline unchanged and complete: paired n=40, raw applies
0/40 vs 0/40, strict 5/40 vs 1/40, gold contact 26/40 vs
24/40 (hybrid-pin vs code-pin). Both new rows touch gold
files and both fail strict (context_not_found); the
django-11292 row also fails repair4, the flask-5014 row
passes repair4 (minus_only shape). `cycle91_score.py`
recomputed every scored row with the frozen cycle-83/84
repair functions; the repair4 results differ from §12.90 by
exactly the two new rows. Paired-24 (same instance set,
EMPTY retained): strict raw 4, hybrid 2, code-pin 0,
hybrid-pin 3; repair4 raw 7, hybrid 5, code-pin 3,
hybrid-pin 5 (30/136 scored overall); gold contact code-pin
14, hybrid-pin 14, raw 13, hybrid 12. Raw (unrepaired)
applies is 0 in every condition. No gold/test material
ingested; gold contact uses scoring-side diff-header file
paths only.

**New F2P/P2P evaluation: flask-5014 raw resolved (venv).**
The new repair4 row was evaluated scoring-side
(`cycle91_resolved.py`, test patch read only after
generation): model patch and test patch apply, FAIL_TO_PASS
passes. PASS_TO_PASS with baseline comparison
(`cycle91_p2p.py`): model 59/59, baseline (test patch only)
59/59, so official-definition resolved (F2P + P2P with
baseline comparison, venv environment, not the official
Docker harness) inside paired-24 is now raw 2
(django-12155, flask-5014), hybrid 1, code-pin 1,
hybrid-pin 1. A one-instance gap at n=24 is not a ranking;
no condition ranking claimed. Getting the first flask
evaluation to run exposed three environment faults, fixed
generally, none touching reader conditions: (1)
`eval_resolved.py` PYTHONPATH now includes `dest/src` for
src-layout repos (flask imports failed before); (2) the
pytest invocation suppresses DeprecationWarning only, so
era filterwarnings=error configs do not turn Python-3.12 /
pytest deprecations into collection errors; (3) the flask
venv (not in git) is pinned to pytest<8 and era deps
(werkzeug 2.3.7 etc.), since pytest 8 removed
monkeypatch.notset that the flask 2.3 conftest uses. The
first two fixes are in `eval_resolved.py`; previously
recorded F2P results were not re-run.

**C stropts gloss: adopted (73).**
`cycle91_c_stropts_gloss.py`, self-authored. Sealed fresh42
0/8 -> 8/8 alone (precision 0.000 -> 0.155) and prod mix
(0/8 -> 8/8, 0.000 -> 0.115); cmd form (29 I_* STREAMS
ioctl commands) 4/8, rest form (44 flush/signal/read-mode
macros, strbuf-family structs, ioctl/isastream) 4/8 alone —
a clean partition of the fresh set; in-set flat 24/24 alone
(0.246 -> 0.252) and 23/24 prod mix; production unchanged
(15/16); removal exact. Claim scope: fresh42 targets inside
the glossed scope by construction, n=8; reader impact
unpriced.

**C sys/fanotify gloss: adopted (69).**
`cycle91_c_fanotify_gloss.py`, self-authored, chained on the
adopted stropts form. Sealed fresh43 3/8 -> 8/8 alone
(precision 0.082 -> 0.113) and prod mix (3/8 -> 8/8,
0.082 -> 0.102); ev form (22 FAN_* event masks) 5/8 alone,
rest form (47 mark/init/report flags, permission responses,
event structs, fanotify_init/mark) 6/8 alone and 5/8 prod
mix; in-set flat 24/24 alone (0.252 -> 0.251) and 23/24
prod mix; production unchanged; removal exact. C patch
14,621 -> 14,763 facts, glossed 3,951 -> 4,093 of 9,075.
Claim scope as above.

**Eight-patch full mix, adopted forms** (209,018 facts
with production, 188,152 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix and full-mix are flat again
(152 -> 152, 153 -> 153, per-language full-mix identical),
so both tranches are adopted under the stricter criterion
without a recorded flip. Coding-mix tax 20. All patches
remain available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.90; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 188,152 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 4,093/9,075.

**Next candidates**: (1) raw1000 9 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C stdlib 66, resolv 65, stdio 65, scsi/sg 63,
stdint 61; Java class level only java.util 110 and
java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (20) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.92 Cycle 92: patch A/B auxiliary 151 -> 153/160 (django-15732 + seaborn-3069 answered, paired-complete 24 -> 26, django-15732 raw strict+F2P pass + P2P 63/63 official-resolved venv raw 3 vs 1/1/1 no ranking, seaborn-3069 raw repair4 F2P fail), C stdlib gloss adopted (66, fresh44 0/8 -> 8/8, in-set flat), C resolv gloss adopted (65, fresh45 1/8 -> 8/8 alone, in-set flat; coding-mix/full-mix flat) (2026-12-13)

Roadmap: §12.91 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle92_fresh_seal.log`):
`queries_c_fresh44.tsv`, `queries_c_fresh45.tsv`. Bench
additions: the query sets, `cycle92_audit.py` + log,
`cycle92_c_stdlib_gloss.py`, `cycle92_c_resolv_gloss.py`,
cycle-92 pricing/invariant logs and scripts, the adopted C
patch, and on the SWE side `cycle92_score.py` (+ log and
results), `cycle92_resolved.py` (+ log and results),
`cycle92_p2p.py` (+ log and results), and the two new raw1000
rows. No push.

**Patch A/B auxiliary tier: two new answered rows.** 151 ->
153/160 rows: checked on the Pi between 21:33 and 21:54 JST,
the runner (alive since 2026-12-11, not restarted) stayed in
429 patient sleep (TPD quota exhausted, about one row per
12-18 minutes) but closed django__django-15732 raw1000 and
mwaskom__seaborn-3069 raw1000 as answered; the next row
sphinx-doc__sphinx-7590 raw1000 is in 429 patient sleep. The
validator-retry watcher (`cycle85_retry_queue.sh`, alive
since 17:43 JST) has not started generation (no retry results
file on the Pi), so validator-retry and exact-replacement
remain unstarted and the cf_r450 freeze was again not
launched (quota order: raw 7 rows, then retry, then
cf_r450). Raw1000 stands at 33 answered of which 5 EMPTY
retained, gold contact 16/28 scored, strict 6/28, repair4
10/28; scored 138 total; 7 raw rows still missing;
paired-complete 26, at most 33 when raw1000 completes.
Headline unchanged and complete: paired n=40, raw applies
0/40 vs 0/40, strict 5/40 vs 1/40, gold contact 26/40 vs
24/40 (hybrid-pin vs code-pin). The django-15732 row touches
gold and passes strict outright; the seaborn-3069 row does
not touch gold, fails strict (strict_repaired_apply_fail)
and passes repair4 (trailer_strip + drop_noop_hunk shapes).
`cycle92_score.py` recomputed every scored row with the
frozen cycle-83/84 repair functions; the repair4 results
differ from §12.91 by exactly the two new rows. Paired-26
(same instance set, EMPTY retained): strict raw 5, hybrid 2,
code-pin 0, hybrid-pin 3; repair4 raw 9, hybrid 5, code-pin
3, hybrid-pin 5 (32/138 scored overall); gold contact
code-pin 16, hybrid-pin 16, raw 14, hybrid 14. Raw
(unrepaired) applies is 0 in every condition. No gold/test
material ingested; gold contact uses scoring-side diff-header
file paths only.

**New F2P/P2P evaluation: django-15732 raw resolved (venv),
seaborn-3069 raw F2P fail.** Both new repair4 rows were
evaluated scoring-side (`cycle92_resolved.py`, test patch
read only after generation): django-15732 model patch and
test patch apply, FAIL_TO_PASS passes; seaborn-3069 applies
but FAIL_TO_PASS fails. PASS_TO_PASS with baseline comparison
for django-15732 (`cycle92_p2p.py`, django serial runner):
62 of 125 PASS_TO_PASS entries are docstrings, not test
labels (dataset pollution), excluded and recorded; of the 63
label-form entries model 63/63, baseline (test patch only)
63/63, so official-definition resolved (F2P + P2P with
baseline comparison, venv environment, not the official
Docker harness) inside paired-26 is now raw 3
(django-12155, flask-5014, django-15732), hybrid 1, code-pin
1, hybrid-pin 1. Raw still has 7 rows missing and n=26 is
small; no condition ranking claimed. Previously recorded
F2P results were not re-run.

**C stdlib gloss: adopted (66).**
`cycle92_c_stdlib_gloss.py`, self-authored. Sealed fresh44
0/8 -> 8/8 alone (precision 0.000 -> 0.485) and prod mix
(0/8 -> 8/8, 0.000 -> 0.596); fn form (56 functions and
wait-status macros) 8/8, rest form (10 exit/status macros
and div types) 0/8 alone — a clean partition of the fresh
set; in-set flat 24/24 alone (0.251 -> 0.243) and 23/24 prod
mix; production unchanged (15/16); removal exact. Claim
scope: fresh44 targets inside the glossed scope by
construction, n=8; reader impact unpriced.

**C resolv gloss: adopted (65).**
`cycle92_c_resolv_gloss.py`, self-authored, chained on the
adopted stdlib form. Sealed fresh45 1/8 -> 8/8 alone
(precision 0.007 -> 0.144) and prod mix (2/8 -> 8/8,
0.011 -> 0.140); fn form (10 dn_*/res_* functions and the
res_sym struct) 7/8 alone, opt form (55 RES_* options, limits
and print flags) 2/8 alone, one fresh target reached by both
forms; in-set flat 24/24 alone (0.247) and 23/24 prod mix;
production unchanged; removal exact. C patch 14,763 ->
14,894 facts, glossed 4,093 -> 4,224 of 9,075. Claim scope
as above.

**Eight-patch full mix, adopted forms** (209,149 facts
with production, 188,283 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix and full-mix are flat again
(152 -> 152, 153 -> 153, per-language full-mix identical),
so both tranches are adopted under the stricter criterion
without a recorded flip. Coding-mix tax 20. All patches
remain available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.91; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 188,283 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 4,224/9,075.

**Next candidates**: (1) raw1000 7 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C stdio 65, scsi/sg 63, stdint 61, langinfo 60,
netdb 60; Java class level only java.util 110 and
java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (20) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.93 Cycle 93: patch A/B auxiliary 153 -> 155/160 (sphinx-7590 + requests-1921 answered, paired-complete 26 -> 28, both raw gold contact strict/repair4 fail, official-resolved venv unchanged raw 3 vs 1/1/1 no ranking), C stdio gloss adopted (65, fresh46 0/8 -> 8/8, in-set flat), C scsi/sg gloss adopted (63, fresh47 2/8 -> 8/8, in-set flat; coding-mix/full-mix flat) (2026-12-13)

Roadmap: §12.92 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle93_fresh_seal.log`):
`queries_c_fresh46.tsv`, `queries_c_fresh47.tsv`. Bench
additions: the query sets, `cycle93_audit.py` + log,
`cycle93_c_stdio_gloss.py`, `cycle93_c_sg_gloss.py`, cycle-93
pricing/invariant logs and scripts, the adopted C patch, and
on the SWE side `cycle93_score.py` (+ log and results) and
the two new raw1000 rows. No push.

**Patch A/B auxiliary tier: two new answered rows.** 153 ->
155/160 rows: checked on the Pi between 21:55 and 22:19 JST,
the runner (alive since 2026-12-11, not restarted) stayed in
429 patient sleep (TPD quota exhausted, about one row per
12-18 minutes) but closed sphinx-doc__sphinx-7590 raw1000
and psf__requests-1921 raw1000 as answered; the next row
pylint-dev__pylint-4551 raw1000 is in 429 patient sleep. The
validator-retry watcher (`cycle85_retry_queue.sh`, alive
since 17:43 JST) has not started generation (no retry results
file on the Pi), so validator-retry and exact-replacement
remain unstarted and the cf_r450 freeze was again not
launched (quota order: raw 5 rows, then retry, then
cf_r450). Raw1000 stands at 35 answered of which 5 EMPTY
retained, gold contact 18/30 scored, strict 6/30, repair4
10/30; scored 140 total; 5 raw rows still missing;
paired-complete 28, at most 33 when raw1000 completes.
Headline unchanged and complete: paired n=40, raw applies
0/40 vs 0/40, strict 5/40 vs 1/40, gold contact 26/40 vs
24/40 (hybrid-pin vs code-pin). Both new rows touch gold
(only-gold files) and fail strict (context_not_found) and
repair4 (drop_noop_hunk shape only), so neither enters F2P
evaluation. `cycle93_score.py` recomputed every scored row
with the frozen cycle-83/84 repair functions; the repair4
results differ from §12.92 by exactly the two new rows.
Paired-28 (same instance set, EMPTY retained): strict raw 5,
hybrid 3, code-pin 0, hybrid-pin 3; repair4 raw 9, hybrid 6,
code-pin 3, hybrid-pin 5 (32/140 scored overall); gold
contact code-pin 18, hybrid-pin 18, raw 16, hybrid 15. Raw
(unrepaired) applies is 0 in every condition. No gold/test
material ingested; gold contact uses scoring-side diff-header
file paths only.

**Resolved: unchanged.** The two instances entering the
paired set add no resolved row: both new raw rows fail
repair4, and the previously evaluated hybrid1000
sphinx-7590 row is F2P-fail (venv distutils environment
note recorded earlier); requests-1921 has no repair4 pass
in any condition. Official-definition resolved (F2P + P2P
with baseline comparison, venv environment, not the
official Docker harness) inside paired-28 therefore stays
raw 3 (django-12155, flask-5014, django-15732), hybrid 1,
code-pin 1, hybrid-pin 1. Raw still has 5 rows missing and
n=28 is small; no condition ranking claimed. Previously
recorded F2P/P2P results were not re-run.

**C stdio gloss: adopted (65).**
`cycle93_c_stdio_gloss.py`, self-authored. Sealed fresh46
0/8 -> 8/8 alone (precision 0.000 -> 0.255) and prod mix
(0/8 -> 8/8, 0.000 -> 0.253); fn form (45 functions) 8/8,
rest form (20 macros, types and standard streams) 0/8 alone
— a clean partition of the fresh set; in-set flat 24/24
alone (0.247 -> 0.245) and 23/24 prod mix; production
unchanged (15/16); removal exact. Claim scope: fresh46
targets inside the glossed scope by construction, n=8;
reader impact unpriced.

**C scsi/sg gloss: adopted (63).**
`cycle93_c_sg_gloss.py`, self-authored, chained on the
adopted stdio form. Sealed fresh47 2/8 -> 8/8 alone
(precision 0.013 -> 0.156) and prod mix (2/8 -> 8/8,
0.013 -> 0.154); cmd form (23 ioctl commands) 6/8 alone,
rest form (40 constants and types) 4/8 alone, two fresh
targets reached by both forms; in-set flat 24/24 alone
(0.245) and 23/24 prod mix; production unchanged; removal
exact. C patch 14,894 -> 15,022 facts, glossed 4,224 ->
4,352 of 9,075. Claim scope as above.

**Eight-patch full mix, adopted forms** (209,277 facts
with production, 188,411 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix and full-mix are flat again
(152 -> 152, 153 -> 153, per-language full-mix identical),
so both tranches are adopted under the stricter criterion
without a recorded flip. Coding-mix tax 20. All patches
remain available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.92; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 188,411 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 4,352/9,075.

**Next candidates**: (1) raw1000 5 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C stdint 61, langinfo 60, netdb 60, limits 58,
net/route 57; Java class level only java.util 110 and
java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (20) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.94 Cycle 94: patch A/B auxiliary 155 -> 157/160 (pylint-4551 raw refusal, paired-complete 28 -> 29; django-17029 raw strict/repair4 pass, gold contact, F2P fail, outside paired set; official-resolved venv unchanged raw 3 vs 1/1/1 no ranking), C stdint gloss adopted (61, fresh48 0/8 -> 8/8, in-set flat), C langinfo gloss adopted (60, fresh49 2/8 -> 8/8 alone, in-set flat; coding-mix/full-mix flat) (2026-12-13)

Roadmap: §12.93 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle94_fresh_seal.log`):
`queries_c_fresh48.tsv`, `queries_c_fresh49.tsv`. Bench
additions: the query sets, `cycle94_audit.py` + log,
`cycle94_c_stdint_gloss.py`, `cycle94_c_langinfo_gloss.py`,
cycle-94 pricing/invariant logs and scripts, the adopted C
patch, and on the SWE side `cycle94_score.py`,
`cycle94_resolved.py` (+ logs and results) and the two new
raw1000 rows. No push.

**Patch A/B auxiliary tier: two new answered rows.** 155 ->
157/160 rows: checked on the Pi between 22:19 and 22:38 JST,
the runner (alive since 2026-12-11, not restarted) stayed in
429 patient sleep (TPD quota exhausted, about one row per
12-18 minutes) but closed pylint-dev__pylint-4551 raw1000
and django__django-17029 raw1000 as answered. The
pylint-4551 answer is a refusal with no diff (the
hybrid-pin1000 row for the same instance is the same
refusal), so it touches no gold file and fails strict and
repair4. The django-17029 answer passes strict and repair4
and touches only the gold file, but code-pin1000 is EMPTY
for that instance, so it stays outside the paired set. The
next row astropy__astropy-14995 raw1000 is in 429 patient
sleep. The validator-retry watcher
(`cycle85_retry_queue.sh`, alive since 17:43 JST) has not
started generation (no retry results file on the Pi), so
validator-retry and exact-replacement remain unstarted and
the cf_r450 freeze was again not launched (quota order: raw
3 rows, then retry, then cf_r450). Raw1000 stands at 37
answered of which 5 EMPTY retained, gold contact 19/32
scored, strict 7/32, repair4 11/32; scored 142 total; 3 raw
rows still missing (astropy-14995, django-16333,
django-11265); paired-complete 29, at most 33
when raw1000 completes. Headline unchanged and complete:
paired n=40, raw applies 0/40 vs 0/40, strict 5/40 vs
1/40, gold contact 26/40 vs 24/40 (hybrid-pin vs code-pin).
`cycle94_score.py` recomputed every scored row with the
frozen cycle-83/84 repair functions and appended the two
strict score rows; the repair4 results differ from §12.93 by
exactly the two new rows. Paired-29 (same instance set,
EMPTY retained): strict raw 5, hybrid 3, code-pin 0,
hybrid-pin 3; repair4 raw 9, hybrid 6, code-pin 3,
hybrid-pin 5 (33/142 scored overall); gold contact code-pin
18, hybrid-pin 18, raw 16, hybrid 15. Raw (unrepaired)
applies is 0 in every condition. No gold/test material
ingested; gold contact uses scoring-side diff-header file
paths only.

**Resolved: unchanged.** The instance entering the paired
set adds no resolved row: pylint-4551 has no repair4 pass
in any condition. The django-17029 raw1000 row outside the
paired set was F2P-evaluated (`cycle94_resolved.py`, venv
environment, test patch applied after generation on the
scoring side only): model patch and test patch apply, F2P
fails, so no P2P run and no resolved addition there
either.
Official-definition resolved (F2P + P2P with baseline
comparison, venv environment, not the official Docker
harness) inside paired-29 therefore stays raw 3
(django-12155, flask-5014, django-15732), hybrid 1,
code-pin 1, hybrid-pin 1. Raw still has 3 rows missing and
n=29 is small; no condition ranking claimed. Previously
recorded F2P/P2P results were not re-run.

**C stdint gloss: adopted (61).**
`cycle94_c_stdint_gloss.py`, self-authored. Sealed fresh48
0/8 -> 8/8 alone (precision 0.000 -> 0.070) and prod mix
(0/8 -> 8/8, 0.000 -> 0.072); lim form (49 limit and
constant macros) 6/8 alone, type form (12 least/fast types)
2/8 alone — a clean partition of the fresh set; in-set flat
24/24 alone (0.245 -> 0.248) and 23/24 prod mix; production
unchanged (15/16); removal exact. Claim scope: fresh48
targets inside the glossed scope by construction, n=8;
reader impact unpriced.

**C langinfo gloss: adopted (60).**
`cycle94_c_langinfo_gloss.py`, self-authored, chained on the
adopted stdint form. Sealed fresh49 2/8 -> 8/8 alone
(precision 0.011 -> 0.061) and prod mix (1/8 -> 8/8,
0.005 -> 0.055); rest form (22 format, numeric, era and
function subjects) 6/8 alone, daymon form (38 day/month
name items) 3/8 alone, one fresh target reached by both
forms; in-set flat 24/24 alone (0.246) and 23/24 prod mix;
production unchanged; removal exact. C patch 15,022 ->
15,143 facts, glossed 4,352 -> 4,473 of 9,075. Claim scope
as above.

**Eight-patch full mix, adopted forms** (209,398 facts
with production, 188,532 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix and full-mix are flat again
(152 -> 152, 153 -> 153, per-language full-mix identical),
so both tranches are adopted under the stricter criterion
without a recorded flip. Coding-mix tax 20. All patches
remain available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.93; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 188,532 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 4,473/9,075.

**Next candidates**: (1) raw1000 3 rows finish (paired-
complete up to 33), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C netdb 60, limits 58, net/route 57, sys/mount
55, sys/quota 55; Java class level only java.util 110 and
java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (20) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.95 Cycle 95: patch A/B auxiliary 157 -> 158/160 (astropy-14995 raw strict/repair4 pass, gold contact, F2P fail, paired-complete 29 -> 30; official-resolved venv unchanged raw 3 vs 1/1/1 no ranking), C netdb gloss adopted (60, fresh50 0/8 -> 8/8, in-set flat), C limits gloss adopted (58, fresh51 0/8 -> 8/8, in-set flat; coding-mix/full-mix flat) (2026-12-13)

Roadmap: §12.94 next candidates with the 2026-12-13 15:37 JST
SWE-first priority. Sealed fresh sets before any variant was
built (sha256 in `cycle95_fresh_seal.log`):
`queries_c_fresh50.tsv`, `queries_c_fresh51.tsv`. Bench
additions: the query sets, `cycle95_audit.py` + log,
`cycle95_c_netdb_gloss.py`, `cycle95_c_limits_gloss.py`,
cycle-95 pricing/invariant logs and scripts, the adopted C
patch, and on the SWE side `cycle95_score.py`,
`cycle95_resolved.py` (+ logs and results) and the one new
raw1000 row. No push.

**Patch A/B auxiliary tier: one new answered row.** 157 ->
158/160 rows: checked on the Pi between 22:40 and 22:56 JST,
the runner (alive since 2026-12-11, not restarted) stayed in
429 patient sleep (TPD quota exhausted, about one row per
12-18 minutes) but closed astropy__astropy-14995 raw1000 as
answered; the next row django__django-16333 raw1000 is in
429 patient sleep (703s). The validator-retry watcher
(`cycle85_retry_queue.sh`, alive since 17:43 JST) has not
started generation (no retry results file on the Pi), so
validator-retry and exact-replacement remain unstarted and
the cf_r450 freeze was again not launched (quota order: raw
2 rows, then retry, then cf_r450). Raw1000 stands at 38
answered of which 5 EMPTY retained, gold contact 20/33
scored, strict 8/33, repair4 12/33; scored 143 total; 2 raw
rows still missing (django-16333, django-11265);
paired-complete 30, at most 32 when raw1000 completes.
Headline unchanged and complete: paired n=40, raw applies
0/40 vs 0/40, strict 5/40 vs 1/40, gold contact 26/40 vs
24/40 (hybrid-pin vs code-pin). `cycle95_score.py`
recomputed every scored row with the frozen cycle-83/84
repair functions and appended the one strict score row; the
repair4 results differ from §12.94 by exactly the one new
row. The astropy-14995 answer passes strict and repair4 and
touches only the gold file. Paired-30 (same instance set,
EMPTY retained): strict raw 6, hybrid 3, code-pin 0,
hybrid-pin 3; repair4 raw 10, hybrid 6, code-pin 3,
hybrid-pin 5 (34/143 scored overall); gold contact code-pin
19, hybrid-pin 19, raw 17, hybrid 16. Raw (unrepaired)
applies is 0 in every condition. No gold/test material
ingested; gold contact uses scoring-side diff-header file
paths only.

**Resolved: unchanged.** The instance entering the paired
set was F2P-evaluated (`cycle95_resolved.py`, venv
environment, test patch applied after generation on the
scoring side only): model patch and test patch apply, F2P
fails, so no P2P run and no resolved addition.
Official-definition resolved (F2P + P2P with baseline
comparison, venv environment, not the official Docker
harness) inside paired-30 therefore stays raw 3
(django-12155, flask-5014, django-15732), hybrid 1,
code-pin 1, hybrid-pin 1. Raw still has 2 rows missing and
n=30 is small; no condition ranking claimed. Previously
recorded F2P/P2P results were not re-run.

**C netdb gloss: adopted (60).**
`cycle95_c_netdb_gloss.py`, self-authored. Sealed fresh50
0/8 -> 8/8 alone (precision 0.000 -> 0.541) and prod mix
(0/8 -> 8/8, 0.000 -> 0.422); macro form (38 flags and
error codes) 5/8 alone, rest form (22 structures and
functions) 3/8 alone — a clean partition of the fresh set;
in-set flat 24/24 alone (0.246 -> 0.244) and 23/24 prod
mix; production unchanged (15/16); removal exact. Claim
scope: fresh50 targets inside the glossed scope by
construction, n=8; reader impact unpriced.

**C limits gloss: adopted (58).**
`cycle95_c_limits_gloss.py`, self-authored, chained on the
adopted netdb form. Sealed fresh51 0/8 -> 8/8 alone
(precision 0.000 -> 0.203) and prod mix (0/8 -> 8/8,
0.000 -> 0.311); type form (22 integer type limit macros)
3/8 alone, sys form (36 system limit macros) 5/8 alone — a
clean partition; in-set flat 24/24 alone (0.246) and 23/24
prod mix; production unchanged; removal exact. C patch
15,143 -> 15,261 facts, glossed 4,473 -> 4,591 of 9,075.
Claim scope as above.

**Eight-patch full mix, adopted forms** (209,516 facts
with production, 188,650 coding): in-set alone 172/192
(TS 24, DOM 22, Rust 19, Python 20, Go 16, Java 23,
C++ 24, C 24), coding-mix 152/192, full-mix 153/192
(TS 24, DOM 21, Rust 17, Python 17, Go 16, Java 21,
C++ 20, C 17); production identical (15/16, 0.981, foreign
0/204); patch removal exact in every mix, final counts
equal prod-only. Coding-mix and full-mix are flat again
(152 -> 152, 153 -> 153, per-language full-mix identical),
so both tranches are adopted under the stricter criterion
without a recorded flip. Coding-mix tax 20. All patches
remain available, not default co-ingest; default co-ingest,
HTML/CSS MDN CC-BY-SA license, and Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 (115+6+6) plus 12
atomizer unit tests; probe (direct/bridge recall 1.000,
paraphrase 0.833/1.000/1.000), Japanese gate (relevant
30/30, leaks 0/24) and English production gate (leaks
0/10) logs byte-identical to §12.94; production gold
15/16 prod-only (0.991) and in the eight-patch full mix
(0.981, foreign 0/204); patch removal exact in every mix.
Corpus totals: eight-patch coding mix 188,650 facts,
in-set alone 172/192, full-mix 153/192; common core 148
topics / 671 facts; glossed C++ 958/5,029, Java
1,684/13,115, C 4,591/9,075.

**Next candidates**: (1) raw1000 2 rows finish (paired-
complete up to 32), then the queued validator-retry
generation (54 rows, ~221k tokens, watcher-launched) and
the cf_r450 freeze, in that quota order; resolved ranking
only inside the completed paired set, official definition
(F2P + P2P with baseline comparison) where the environment
allows. (2) Exact-replacement format generation (54 frozen
prompts) if retry does not lift applies. (3) Gloss
expansion (C net/route 57, sys/mount 55, sys/quota 55,
sys/timex 53, syslog 52; Java class level only java.util
110 and java.util.concurrent 62, which with the Python
duplicated-purpose surface need a form that survives
pack-margin competition; self-authored, sealed fresh per
tranche). (4) Coding-mix tax (20) and the defining-fact
band: alias-side seed form next. (5) HTML/CSS license and
default co-ingest decisions held. (6) Reader A/B at large
on HotpotQA after quota reset (§12.20). (7) LongMemEval
for supersession.

### 12.96 Cycle 96: push done; repair4 stuck census (minus_absent dominant, trailer pricing 0 flips); C net/route + sys/mount gloss adopted (2026-12-13)

**Push.** Local main (16 commits ahead, through cycle 95
`051aed4`) pushed to origin (private
github.com/deshihito/Babelea) at a clean cycle boundary.
`.gitignore` already excludes the large bench data (fetched
upstream sources, `out-*/` pricing facts, SWE repos /
instances / gold packs, external corpora, aliases, bands,
model weights); tracked content is source, SPEC, examples,
tools, bench scripts and small results (~25 MiB objects).

**SWE patch A/B: unchanged, quota-bound.** Auxiliary tier
still 158/160 (raw1000 missing django-16333, django-11265);
Pi runner alive in patient 429 sleep (TPD window), retry
watcher alive behind it. Quota order unchanged: raw 2 rows
-> validator-retry 54 -> cf_r450. No ranking claim.

**Repair4 stuck census** (`cycle96_stuck_census.py`, 143
scored rows, stuck state after every repair4 transform):
repair4_ok 34; failures minus_absent 70, target_missing
14, context_absent_no_minus 10, no_diff 9,
all_locate_apply_fail 5, malformed_other 1. Per condition
minus_absent: code-pin 22, hybrid-pin 18, hybrid 17, raw
13 — the dominant failure is the reader quoting '-'
lines absent verbatim from the target file, which no
meaning-preserving mechanical repair can invent. A raw-diff
census first suggested malformed_body (51 rows), but those
are trailer lines the pipeline already strips: explicit
trailer-strip pricing flips 0/109. Mechanical repair is
saturated at this reader; applies-rate gains must come
from validator-retry / exact-replacement generation
(queued, quota-bound), not repair5 shapes.

**C net/route gloss: adopted (57).**
`cycle96_c_route_gloss.py`, self-authored. Sealed fresh52
alone 1/8 -> 6/8 all form (precision 0.006 -> 0.051);
flag form 4/8, rest form 4/8; in-set flat 24/24 alone,
23/24 full-mix. Misses RTF_UP, RTF_MTU.

**C sys/mount gloss: adopted (55), chained on route all.**
`cycle96_c_mount_gloss.py`, self-authored. Sealed fresh53
alone 1/8 -> 7/8 all form (precision 0.010 -> 0.113);
ms form 4/8, rest form 4/8; in-set flat 24/24 alone,
23/24 full-mix. Miss MS_PRIVATE. C patch 15,261 -> 15,373
facts, glossed 4,591 -> 4,703 of 9,075. Claim scope:
fresh targets inside the glossed scope by construction,
n=8; reader impact unpriced.

**Eight-patch full mix, adopted forms** (209,628 facts
with production, 188,762 coding): in-set alone 172/192,
coding-mix 152/192, full-mix 153/192 — all identical to
cycle 95; production identical (15/16, 0.981, foreign
0/204); patch removal exact, final counts equal prod-only.
Coding-mix tax 20. All patches remain available, not
default co-ingest; default co-ingest, HTML/CSS MDN
CC-BY-SA license, and Java/C++ purpose-prose remain user
decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe, Japanese gate and English production gate
logs byte-identical to cycle 95; production gold 15/16
prod-only (0.991) and in the eight-patch full mix (0.981,
foreign 0/204); patch removal exact in every mix.

**Next candidates**: (1) raw1000 2 rows finish, then
validator-retry generation (54 rows) and cf_r450 freeze,
in that quota order; paired strict resolved ranking only
inside the completed paired set. (2) Exact-replacement
format generation (54 frozen prompts) if retry does not
lift applies. (3) Gloss expansion (C sys/quota 55,
sys/timex 53, syslog 52, net/if 50; elf 2,615 is a
separate scale; Java class level java.util 110 and
java.util.concurrent 62 need a form that survives
pack-margin competition). (4) Coding-mix tax (20),
alias-side seed form. (5) HTML/CSS license and default
co-ingest decisions held. (6) HotpotQA reader A/B at
large after quota reset. (7) LongMemEval for
supersession.

### 12.97 Cycle 97: C sys/quota + sys/timex gloss adopted; patch A/B still quota-bound (2026-12-13)

**SWE patch A/B: unchanged.** Auxiliary tier still
158/160; Pi runner in patient 429 sleep, validator-retry
watcher behind it. Quota order unchanged. No ranking
claim.

**C sys/quota gloss: adopted (55).**
`cycle97_c_quota_gloss.py`, self-authored. Sealed fresh54
alone 1/8 -> 7/8 all form (precision 0.006 -> 0.061);
flag form 4/8, rest form 3/8; in-set flat.

**C sys/timex gloss: adopted (53), chained on quota all.**
`cycle97_c_timex_gloss.py`, self-authored. Sealed fresh55
alone 0/8 -> 8/8 all form (precision 0.000 -> 0.102);
adj form 4/8, rest form 4/8; in-set flat 24/24 alone
(precision 0.246, unchanged). C patch 15,373 -> 15,481
facts, glossed 4,703 -> 4,811 of 9,075. Claim scope:
fresh targets inside the glossed scope by construction,
n=8; reader impact unpriced.

**Eight-patch full mix, adopted forms** (209,736 facts
with production, 188,870 coding): in-set alone 172/192,
coding-mix 152/192, full-mix 153/192 — identical to
cycle 96; production identical (15/16, 0.981, foreign
0/204); patch removal exact, final counts equal prod-only.
Coding-mix tax 20. Default co-ingest, HTML/CSS license,
and Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe, Japanese gate and English production gate
logs byte-identical to cycle 96; patch removal exact.

**Next candidates**: (1) raw1000 2 rows, then
validator-retry 54 and cf_r450, quota order; paired
strict resolved ranking inside the completed paired set.
(2) Exact-replacement generation if retry does not lift
applies. (3) Gloss expansion (C syslog 52, net/if 50,
sys/resource 46, scsi/scsi 45, sched 41; elf 2,615
separate scale; Java java.util 110 / concurrent 62 need
pack-margin-proof form). (4) Coding-mix tax (20),
alias-side seed form. (5) HTML/CSS license and default
co-ingest held. (6) HotpotQA reader A/B at large after
quota reset. (7) LongMemEval for supersession.

### 12.98 Cycle 98: raw1000 complete 160/160, validator-retry launched; C syslog + net/if gloss adopted (2026-12-13)

**SWE patch A/B: auxiliary tier complete.** Raw runner
finished 160/160 on the Pi; the watcher verified the
frozen retry prompts (sha256 match) and launched the
validator-retry generation (54 rows) the same minute.
Last raw rows: django-16333 EMPTY (error retained),
django-11265 answered, gold contact, strict/repair4 fail
(context_not_found). Paired-complete 30 -> 31 (ceiling 31,
not 32: django-16333 EMPTY). Paired n=31: raw strict 6 /
repair4 10 / gold 18; hybrid1000 3/6/17; hybrid-pin1000
3/5/20; code-pin 0/3/20. Headline /40 unchanged for the
pin conditions (hybrid-pin strict 5, repair4 8, gold 26;
code-pin 1/4/24). Official resolved unchanged (raw 3 vs
1/1/1); no ranking claim until retry completes and the
paired strict set is recomputed.

**C syslog gloss: adopted (52).**
`cycle98_c_syslog_gloss.py`, self-authored. Sealed fresh56
alone 0/8 -> 8/8 all form (precision 0.000 -> 0.305);
pri form 4/8, rest form 4/8; in-set flat.

**C net/if gloss: adopted (50), chained on syslog all.**
`cycle98_c_netif_gloss.py`, self-authored. Sealed fresh57
alone 0/8 -> 7/8 all form (precision 0.000 -> 0.451);
flag form 3/8, rest form 4/8; in-set 24/24 alone
(precision 0.246 -> 0.242). C patch 15,481 -> 15,583
facts, glossed 4,811 -> 4,913 of 9,075. Claim scope as
before (fresh inside glossed scope, n=8, reader impact
unpriced).

**Eight-patch full mix, adopted forms** (209,838 facts
with production, 188,972 coding): in-set alone 172/192,
coding-mix 152/192, full-mix 153/192 — identical to
cycle 97; production identical (15/16, 0.981, foreign
0/204); patch removal exact. Coding-mix tax 20. Default
co-ingest, HTML/CSS license, Java/C++ purpose-prose
remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 97; patch
removal exact.

**Next candidates**: (1) validator-retry 54 rows complete
-> paired strict resolved recompute (applies lift is the
question); then cf_r450 freeze. (2) Exact-replacement
generation if retry does not lift applies. (3) Gloss
expansion (C sys/resource 46, scsi/scsi 45, sched 41,
netinet/icmp6 39, time 38; elf 2,615 separate; Java
java.util 110 / concurrent 62 pack-margin form).
(4) Coding-mix tax (20), alias-side seed form.
(5) HTML/CSS license and default co-ingest held.
(6) HotpotQA reader A/B at large after quota reset.
(7) LongMemEval for supersession.

### 12.99 Cycle 99: C sys/resource + scsi/scsi gloss adopted; validator-retry quota-bound (2026-12-13)

**SWE patch A/B.** Validator-retry generation running on
the Pi, quota-bound (patient 429 sleep, 0/54 rows at cycle
close). Paired-complete 31 stands. No ranking claim.

**C sys/resource gloss: adopted (46).**
`cycle99_c_resource_gloss.py`, self-authored. Sealed
fresh58 alone 2/8 -> 8/8 all form (precision 0.011 ->
0.289); lim form 4/8, rest form 6/8; in-set flat.

**C scsi/scsi gloss: adopted (45), chained on resource
all.** `cycle99_c_scsi_gloss.py`, self-authored. Sealed
fresh59 alone 2/8 -> 8/8 all form (precision 0.011 ->
0.107); stat form 5/8, rest form 5/8; in-set 24/24 alone
(precision 0.242 -> 0.235). C patch 15,583 -> 15,674
facts, glossed 4,913 -> 5,004 of 9,075. Claim scope as
before.

**Eight-patch full mix, adopted forms** (209,929 facts
with production, 189,063 coding): in-set alone 172/192,
coding-mix 151/192 (TS 24 -> 23 flip recorded),
full-mix 153/192; production identical (15/16, 0.981,
foreign 0/204); patch removal exact. Coding-mix tax 21.
Default co-ingest, HTML/CSS license, Java/C++
purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 98; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C sched 41, netinet/icmp6 39, time
38, netinet/ip6 37, netpacket/packet 35, sys/personality
35; elf 2,615 separate; Java java.util 110 / concurrent
62 pack-margin form). (4) Coding-mix tax (21),
alias-side seed form. (5) HTML/CSS license and default
co-ingest held. (6) HotpotQA reader A/B at large after
quota reset. (7) LongMemEval for supersession.

### 12.100 Cycle 100: C sched + netinet/icmp6 gloss adopted; validator-retry 1/54 (2026-12-13)

**SWE patch A/B.** Validator-retry 1/54 rows, quota-bound.
Paired-complete 31 stands. No ranking claim.

**C sched gloss: adopted (41).** `cycle100_c_sched_gloss.py`,
self-authored. Sealed fresh60 alone 0/8 -> 8/8 all form
(precision 0.000 -> 0.319); clone form 4/8, rest form
4/8; in-set flat.

**C netinet/icmp6 gloss: adopted (39), chained on sched
all.** `cycle100_c_icmp6_gloss.py`, self-authored. Sealed
fresh61 alone 0/8 -> 8/8 all form (precision 0.000 ->
0.077); nd form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.235 -> 0.242). C patch 15,674 -> 15,754
facts, glossed 5,004 -> 5,084 of 9,075. Claim scope as
before.

**Eight-patch full mix, adopted forms** (210,009 facts
with production, 189,143 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 99; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C time 38, netinet/ip6 37,
netpacket/packet 35, sys/personality 35; elf 2,615
separate; Java java.util 110 / concurrent 62 pack-margin
form). (4) Coding-mix tax (21), alias-side seed form.
(5) HTML/CSS license and default co-ingest held.
(6) HotpotQA reader A/B at large after quota reset.
(7) LongMemEval for supersession.

### 12.101 Cycle 101: C time + netinet/ip6 gloss adopted; validator-retry 2/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 2/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C time gloss: adopted (38).** `cycle101_c_time_gloss.py`,
self-authored. Sealed fresh62 alone 0/8 -> 8/8 all form
(precision 0.000 -> 0.583); clock form 4/8, rest form
4/8; in-set 24/24 alone (precision 0.242 -> 0.251).

**C netinet/ip6 gloss: adopted (37), chained on time
all.** `cycle101_c_ip6_gloss.py`, self-authored. Sealed
fresh63 alone 0/8 -> 8/8 all form (precision 0.000 ->
0.063); hdr form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.242 -> 0.249 cumulative). C patch 15,754 ->
15,829 facts, glossed 5,084 -> 5,159 of 9,075. Claim scope
as before.

**Eight-patch full mix, adopted forms** (210,084 facts
with production, 189,218 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 100; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C netpacket/packet 35,
sys/personality 35, math 34, sys/shm 34; elf 2,615
separate; Java java.util 110 / concurrent 62 pack-margin
form). (4) Coding-mix tax (21), alias-side seed form.
(5) HTML/CSS license and default co-ingest held.
(6) HotpotQA reader A/B at large after quota reset.
(7) LongMemEval for supersession.

### 12.102 Cycle 102: C netpacket/packet + sys/personality gloss adopted; validator-retry 2/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 2/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C netpacket/packet gloss: adopted (35).**
`cycle102_c_packet_gloss.py`, self-authored. Sealed fresh64
alone 2/8 -> 8/8 all form (precision 0.011 -> 0.191);
type form 5/8, rest form 5/8; in-set 24/24 alone
(precision 0.249 -> 0.248).

**C sys/personality gloss: adopted (35), chained on packet
all.** `cycle102_c_personality_gloss.py`, self-authored.
Sealed fresh65 alone 3/8 -> 8/8 all form (precision 0.084 ->
0.326); per form 5/8, rest form 6/8; in-set 24/24 alone
(precision 0.249 -> 0.240 cumulative). C patch 15,829 ->
15,899 facts, glossed 5,159 -> 5,229 of 9,075. Claim scope
as before.

**Eight-patch full mix, adopted forms** (210,154 facts
with production, 189,288 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 101; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C math 34, sys/shm 34, threads 33,
dirent 29; elf 2,615 separate; Java java.util 110 /
concurrent 62 pack-margin form). (4) Coding-mix tax (21),
alias-side seed form. (5) HTML/CSS license and default
co-ingest held. (6) HotpotQA reader A/B at large after
quota reset. (7) LongMemEval for supersession.

### 12.103 Cycle 103: C math + sys/shm gloss adopted; validator-retry 3/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 3/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C math gloss: adopted (34).** `cycle103_c_math_gloss.py`,
self-authored. Sealed fresh66 alone 2/8 -> 8/8 all form
(precision 0.013 -> 0.428); const form 5/8, rest form
5/8; in-set 24/24 alone (precision 0.240 -> 0.243).

**C sys/shm gloss: adopted (34), chained on math
all.** `cycle103_c_shm_gloss.py`, self-authored. Sealed
fresh67 alone 0/8 -> 8/8 all form (precision 0.000 ->
0.061); ops form 5/8, rest form 4/8; in-set 24/24 alone
(precision 0.240 -> 0.242 cumulative). C patch 15,899 ->
15,967 facts, glossed 5,229 -> 5,297 of 9,075. Claim scope
as before.

**Eight-patch full mix, adopted forms** (210,222 facts
with production, 189,356 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 102; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C threads 33, dirent 29, float 28,
sys/inotify 28; elf 2,615 separate; Java java.util 110 /
concurrent 62 pack-margin form). (4) Coding-mix tax (21),
alias-side seed form. (5) HTML/CSS license and default
co-ingest held. (6) HotpotQA reader A/B at large after
quota reset. (7) LongMemEval for supersession.

### 12.104 Cycle 104: C threads + dirent gloss adopted; validator-retry 4/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 4/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C threads gloss: adopted (33).**
`cycle104_c_threads_gloss.py`, self-authored. Sealed fresh68
alone 0/8 -> 8/8 all form (precision 0.000 -> 0.243);
thrd form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.242 -> 0.242).

**C dirent gloss: adopted (29), chained on threads
all.** `cycle104_c_dirent_gloss.py`, self-authored. Sealed
fresh69 alone 0/8 -> 8/8 all form (precision 0.000 ->
0.176); types form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.242 -> 0.242 cumulative). C patch 15,967 ->
16,029 facts, glossed 5,297 -> 5,359 of 9,075. Claim scope
as before.

**Eight-patch full mix, adopted forms** (210,284 facts
with production, 189,418 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 103; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C float 28, sys/inotify 28, spawn 27,
sys/ttydefaults 27; elf 2,615 separate; Java java.util 110 /
concurrent 62 pack-margin form). (4) Coding-mix tax (21),
alias-side seed form. (5) HTML/CSS license and default
co-ingest held. (6) HotpotQA reader A/B at large after
quota reset. (7) LongMemEval for supersession.

### 12.105 Cycle 105: C float + sys/inotify gloss adopted; validator-retry 6/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 6/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C float gloss: adopted (28).**
`cycle105_c_float_gloss.py`, self-authored. Sealed fresh70
alone 0/8 -> 8/8 all form (precision 0.000 -> 0.127);
flt form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.242 -> 0.241, small dip within precedent).

**C sys/inotify gloss: adopted (28), chained on float
all.** `cycle105_c_inotify_gloss.py`, self-authored. Sealed
fresh71 alone 1/8 -> 8/8 all form (precision 0.005 ->
0.094); events form 4/8, rest form 5/8; in-set 24/24 alone
(precision 0.242 -> 0.241 cumulative). C patch 16,029 ->
16,085 facts, glossed 5,359 -> 5,415 of 9,075. Claim scope
as before.

**Eight-patch full mix, adopted forms** (210,340 facts
with production, 189,474 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 104; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C spawn 27, sys/ttydefaults 27,
arpa/ftp 26, fmtmsg 26; elf 2,615 separate; Java java.util
110 / concurrent 62 pack-margin form). (4) Coding-mix tax
(21), alias-side seed form. (5) HTML/CSS license and
default co-ingest held. (6) HotpotQA reader A/B at large
after quota reset. (7) LongMemEval for supersession.

### 12.106 Cycle 106: C spawn + sys/ttydefaults gloss adopted; validator-retry 7/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 7/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C spawn gloss: adopted (27).**
`cycle106_c_spawn_gloss.py`, self-authored. Sealed fresh72
alone 0/8 -> 8/8 all form (precision 0.000 -> 0.125);
flags form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.241 -> 0.203, a larger dip than recent
cycles; reach and owner precision 0.066 flat, mix and
production unchanged below).

**C sys/ttydefaults gloss: adopted (27), chained on spawn
all.** `cycle106_c_ttydefaults_gloss.py`, self-authored.
Sealed fresh73 alone 0/8 -> 8/8 all form (precision 0.000
-> 0.237); chars form 4/8, rest form 4/8; in-set 24/24
alone (precision 0.203 cumulative, no further dip). C
patch 16,085 -> 16,139 facts, glossed 5,415 -> 5,469 of
9,075. Claim scope as before.

**Eight-patch full mix, adopted forms** (210,394 facts
with production, 189,528 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 105; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C arpa/ftp 26, fmtmsg 26, tar 25,
net/ethernet 24; elf 2,615 separate; Java java.util
110 / concurrent 62 pack-margin form). (4) Coding-mix tax
(21), alias-side seed form. (5) HTML/CSS license and
default co-ingest held. (6) HotpotQA reader A/B at large
after quota reset. (7) LongMemEval for supersession.

### 12.107 Cycle 107: C arpa/ftp gloss adopted, fmtmsg class partial adopted (rest held); validator-retry 9/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 9/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C arpa/ftp gloss: adopted (26).**
`cycle107_c_ftp_gloss.py`, self-authored. Sealed fresh74
alone 3/8 -> 8/8 all form (precision 0.018 -> 0.463);
codes form 4/8, rest form 5/8; in-set 24/24 alone
(precision 0.203 flat, owner precision 0.066 flat; no
further dip after the cycle 106 spawn dip).

**C fmtmsg gloss: class partial adopted (10 of 26),
chained on ftp all; rest held (16).**
`cycle107_c_fmtmsg_gloss.py`, self-authored. Sealed fresh75
alone 1/8 -> 8/8 all form (precision 0.006 -> 0.332), but
all form drops in-set alone 24/24 -> 23/24 (precision
0.203 -> 0.195; the free/null-pointer constraint query is
crowded out, alone only). Form split isolates it: class
form fresh75 4/8 with in-set 24/24 (precision 0.203 flat),
rest form fresh75 4/8 with in-set 23/24 (precision 0.195;
the MM_NULL* null values in rest crowd the null query).
Adoption rule (fresh improves, in-set reach does not
worsen) therefore adopts class only and holds rest. C
patch 16,139 -> 16,175 facts, glossed 5,469 -> 5,505 of
9,075. Claim scope as before.

**Eight-patch full mix, adopted forms** (210,430 facts
with production, 189,564 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 106; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C tar 25, net/ethernet 24,
netinet/igmp 24, values 24; fmtmsg rest 16 held on
in-set reach, needs a form that does not crowd the null
query; elf 2,615 separate; Java java.util 110 /
concurrent 62 pack-margin form). (4) Coding-mix tax
(21), alias-side seed form. (5) HTML/CSS license and
default co-ingest held. (6) HotpotQA reader A/B at large
after quota reset. (7) LongMemEval for supersession.

### 12.108 Cycle 108: C tar + net/ethernet gloss adopted; validator-retry 10/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 10/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C tar gloss: adopted (25).**
`cycle108_c_tar_gloss.py`, self-authored. Sealed fresh76
alone 0/8 -> 8/8 all form (precision 0.000 -> 0.125);
types form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.203 flat, owner precision 0.066 flat).

**C net/ethernet gloss: adopted (24), chained on tar all.**
`cycle108_c_ethernet_gloss.py`, self-authored. Sealed
fresh77 alone 2/8 -> 8/8 all form (precision 0.014 ->
0.115); types form 5/8, rest form 5/8; in-set 24/24 alone
(precision 0.203 flat, owner precision 0.066 flat). No
in-set crowding this cycle, so both all forms adopted
whole. C patch 16,175 -> 16,224 facts, glossed 5,505 ->
5,554 of 9,075. Claim scope as before.

**Eight-patch full mix, adopted forms** (210,479 facts
with production, 189,613 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 107; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C netinet/igmp 24, values 24,
regex 23, sys/epoll 23; fmtmsg rest 16 held on in-set
reach, needs a form that does not crowd the null query;
elf 2,615 separate; Java java.util 110 / concurrent 62
pack-margin form). (4) Coding-mix tax (21), alias-side
seed form. (5) HTML/CSS license and default co-ingest
held. (6) HotpotQA reader A/B at large after quota reset.
(7) LongMemEval for supersession.

### 12.109 Cycle 109: C netinet/igmp + values gloss adopted; validator-retry 10/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 10/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C netinet/igmp gloss: adopted (24).**
`cycle109_c_igmp_gloss.py`, self-authored. Sealed fresh78
alone 2/8 -> 8/8 all form (precision 0.012 -> 0.089);
msgs form 5/8, rest form 5/8; in-set 24/24 alone
(precision 0.203 -> 0.241, owner precision 0.066 flat).

**C values gloss: adopted (24), chained on igmp all.**
`cycle109_c_values_gloss.py`, self-authored. Sealed
fresh79 alone 0/8 -> 8/8 all form (precision 0.000 ->
0.085); bits form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.241 flat, owner precision 0.066 flat). No
in-set crowding this cycle, so both all forms adopted
whole. C patch 16,224 -> 16,272 facts, glossed 5,554 ->
5,602 of 9,075. Claim scope as before.

**Eight-patch full mix, adopted forms** (210,527 facts
with production, 189,661 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 108; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C regex 23, sys/epoll 23, endian 22,
cpio 21; fmtmsg rest 16 held on in-set reach, needs a form
that does not crowd the null query; elf 2,615 separate;
Java java.util 110 / concurrent 62 pack-margin form).
(4) Coding-mix tax (21), alias-side seed form. (5) HTML/CSS
license and default co-ingest held. (6) HotpotQA reader
A/B at large after quota reset. (7) LongMemEval for
supersession.

### 12.110 Cycle 110: C regex + sys/epoll gloss adopted; validator-retry 11/54 (2026-12-14)

**SWE patch A/B.** Validator-retry 11/54 rows, quota-bound,
untouched this cycle. Paired-complete 31 stands. No ranking
claim.

**C regex gloss: adopted (23).**
`cycle110_c_regex_gloss.py`, self-authored. Sealed fresh80
alone 0/8 -> 8/8 all form (precision 0.000 -> 0.272);
errs form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.241 -> 0.238, owner precision 0.066 flat;
errs form precision 0.241 flat, rest form 0.238, so the
dip is rest-side dilution with no reach loss).

**C sys/epoll gloss: adopted (23), chained on regex all.**
`cycle110_c_epoll_gloss.py`, self-authored. Sealed
fresh81 alone 1/8 -> 8/8 all form (precision 0.006 ->
0.165); ev form 4/8, rest form 4/8; in-set 24/24 alone
(precision 0.238 flat, owner precision 0.066 flat). No
in-set reach loss this cycle, so both all forms adopted
whole. C patch 16,272 -> 16,318 facts, glossed 5,602 ->
5,648 of 9,075. Claim scope as before.

**Eight-patch full mix, adopted forms** (210,573 facts
with production, 189,707 coding): in-set alone 172/192,
coding-mix 151/192, full-mix 153/192; production
identical (15/16, 0.981, foreign 0/204); patch removal
exact. Coding-mix tax 21. Default co-ingest, HTML/CSS
license, Java/C++ purpose-prose remain user decisions.

**Invariants.** Test suite 127/127 plus 12 atomizer unit
tests; probe/gate logs byte-identical to cycle 109; patch
removal exact.

**Next candidates**: (1) validator-retry 54 complete ->
paired strict resolved recompute; then cf_r450.
(2) Exact-replacement if retry does not lift applies.
(3) Gloss expansion (C endian 22, cpio 21, locale 21,
sys/time 21; fmtmsg rest 16 held on in-set reach, needs a
form that does not crowd the null query; elf 2,615
separate; Java java.util 110 / concurrent 62 pack-margin
form). (4) Coding-mix tax (21), alias-side seed form.
(5) HTML/CSS license and default co-ingest held.
(6) HotpotQA reader A/B at large after quota reset.
(7) LongMemEval for supersession.

## 13. Neon modules and MemoryIndex vs ChronoResonance / neveremem (2026-12-14)

Two external commits landed on main after cycle 110 (`e5c84c1`,
`96aadc5`, +6,217/-46 lines). Inventory:

- `src/bpack.rs` (1,651 lines): `.bpack` v1 zero-copy mmap binary
  knowledge pack. Block-Max WAND pruning, facet-mask cross-patch
  isolation, CSR relation graphs, sidecar `.btomb` tombstones.
  This gives the store a persistent on-disk form; previously the
  store existed only as an in-memory build from statement files.
- `src/overlay.rs` (612 lines): two-layer LSM-style overlay —
  immutable mmap `.bpack` base + tombstone bitset + small live
  in-memory delta. `repack` runs against the 2-layer engine;
  `compact_to_path` merges base + delta - tombstones.
- `src/serve.rs` (749 lines): persistent JSON-RPC 2.0 / MCP stdio
  server (`babelea serve`) over the overlay engine: query, repack,
  upsert, tombstone, compact, stats.
- `src/memory.rs` (602 lines): `MemoryIndex`, a conversational
  retrieval path separate from the fact pipeline. Write-time date
  normalization, stem + bigram indexing, session calendar
  (year/month) indexing, temporal cues, turn adjacency. Query-time
  stemmed BM25 (k1=1.2, b=0.5) + bigram proximity + temporal boost
  + same-session neighbor/session resonance + 1-hop rare-stem
  bridge, then submodular coverage packing of <=8-token excerpts
  per turn within the exact o200k budget.
- `tools/babelea_build.py` (919 lines): offline compiler pipeline.
- Existing pipeline files were barely touched (`main.rs` extended,
  `lib.rs`/`store.rs` minor), so cycle 1-110 assets do not conflict.

### 13.1 MemoryIndex retrieval at the 500-token regulation budget

Measured with `examples/mem_retrieval_bench.rs` (budget argument
added) on eval TSVs generated by the neveremem/ChronoState loaders
themselves (`chronostate-100tok` `datasets.py` + `evidence_sessions`,
LoCoMo categories 1-5 included, LongMemEval-S cleaned). Same data,
same o200k budget accounting cap, same TURN/MEAN/SESSION definitions
(strict all-evidence / mean evidence-turn / strict all-evidence
session recall, empty-gold excluded; LoCoMo n=1,977, LME-S n=479).

| System (500 tok) | LoCoMo TURN | LoCoMo MEAN | LoCoMo SESSION | LME-S TURN | LME-S MEAN | LME-S SESSION |
|---|---:|---:|---:|---:|---:|---:|
| **Babelea MemoryIndex (this run)** | **0.800** | **0.850** | **0.951** | **0.902** | **0.934** | **0.962** |
| ChronoResonance current (o200k) | 0.848 | 0.894 | 0.909 | 0.942 | 0.964 | 0.960 |
| neveremem 500tok ref | 0.841 | 0.891 | 0.860 | 0.754 | 0.829 | 0.680 |
| BM25 500tok (existing chart) | 0.074 | 0.082 | 0.074 | 0.010 | 0.010 | 0.010 |

Sources: ChronoResonance and neveremem-ref from
`chronostate-100tok/README.md` "Python 500-token tight-budget recall"
(ChronoResonance reproduced locally at 0.848/0.942 in
`BASELINE-100-250.md`; neveremem column is a cited reference,
tokenizer unspecified). BM25 from
`chronostate-100tok/results/comparison_500tok.svg` (existing
measurement, not re-run; that BM25 ranks complete sessions, which
is why it collapses at 500 tok — unit difference, not a turn-level
BM25). neveremem 100tok strengthened scores (LoCoMo 0.719,
LME-S 0.806, PR #27) are reference only; budget differs.

Verdict at 500 tok: **MemoryIndex does not beat current
ChronoResonance on TURN/MEAN** (LoCoMo 0.800 vs 0.848, LME-S 0.902
vs 0.942), and this is despite a budget-accounting advantage:
MemoryIndex packs bare <=8-token excerpts with no session headers
or speaker names charged to the budget, while ChronoResonance
renders headers/dates inside its budget. It does beat the
neveremem 500tok reference on LME-S by a wide margin (0.902 vs
0.754 TURN) and on SESSION both benchmarks (0.951 vs 0.909/0.860;
0.962 vs 0.960/0.680), and loses LoCoMo TURN to neveremem-ref
narrowly (0.800 vs 0.841). Weak categories: LoCoMo MH 0.335 /
OD 0.337 (ChronoResonance 500tok MH 0.413 / OD 0.494), LME-S
Multi 0.800 / Temp 0.871 (ChronoResonance 0.880 / 0.947).

Reference only (budget sweep run before the 500-only instruction;
not part of the claim): 100tok LoCoMo TURN 0.657 / LME-S 0.645;
250tok 0.757 / 0.843. At 100 tok it loses to neveremem's
strengthened 0.719 / 0.806 as well.

**Invariants.** Full test suite passes after the Neon commits
(116 + 4 + 3 + 6 + 6 = 135 tests, release). The Neon modules are
additive; the fact pipeline, probe, and gate paths were not
modified by them, and no invariant regression was observed in the
suite. Probe/gate byte-level re-verification was not re-run in
this task (loop stopped by user instruction; not restarted).

### 13.2 MemoryIndex v7 re-measurement (2026-12-14)

`e65b8fc` "Upgrade MemoryIndex v7: 4-pass stemmer, date-window
resolution, role attribution" landed after §13.1. Babelea side only
re-measured, same eval TSVs/definitions/500tok o200k budget
(`examples/mem_retrieval_bench.rs`); BM25 / neveremem /
ChronoResonance cited, not re-run. Chart:
`bench/charts/comparison_500tok_v7.png` (cited columns from
`chronostate-100tok/results/comparison_500tok.svg`; its
ChronoResonance overall differs slightly from the README table used
in §13.1 — LoCoMo MEAN 89.6 vs 89.4, SESSION 91.3 vs 90.9, LME-S
TURN 93.7 vs 94.2 — chart uses the SVG set consistently because the
category values come from the same source).

| System (500 tok, %) | LoCoMo TURN | MEAN | SESSION | LME-S TURN | MEAN | SESSION |
|---|---:|---:|---:|---:|---:|---:|
| **Babelea MemoryIndex v7 (this run)** | **85.5** | **89.8** | **94.7** | 92.1 | 95.3 | **97.8** |
| ChronoResonance (cited, SVG set) | 84.8 | 89.6 | 91.3 | **93.7** | **96.2** | 95.6 |
| neveremem ref (cited) | 84.1 | 89.1 | 86.0 | 75.4 | 82.9 | 68.0 |
| BM25 (cited, session-unit) | 7.4 | 8.2 | 7.4 | 1.0 | 1.0 | 1.0 |

Category TURN (%): LoCoMo Babelea C1 MH 43.4 / C2 Temp 89.4 /
C3 OD 52.8 / C4 SH 95.6 / C5 ADV 96.6 (ChronoResonance cited
42.0 / 88.1 / 48.3 / 96.4 / 94.8). LME-S Babelea SSU 100.0 /
SSA 100.0 / SSP 76.7 / Multi 84.8 / Temp 91.7 / KU 98.6
(ChronoResonance cited 98.4 / 100.0 / 83.3 / 88.0 / 93.2 / 100.0).

Verdict: v7 flips LoCoMo — Babelea now leads ChronoResonance on
TURN/MEAN/SESSION (85.5 vs 84.8 TURN) and 4 of 5 categories.
LME-S still trails on TURN/MEAN (92.1 vs 93.7; SSP/Multi/Temp/KU
behind), leads SESSION (97.8 vs 95.6) and SSU/SSA. The commit
message's "LME 99.4%, LoCoMo 88.5%" did not reproduce under these
conditions (92.1 / 85.5 measured); presumably different n or
definitions. Budget-accounting caveat from §13.1 still applies
(<=8-token excerpts, no headers charged).

### 13.3 MemoryIndex v10 re-measurement (2026-12-14)

User said "v9" but no v9 commit was pushed; v8 (`bdc5e0b`) and then
v10 (`7887fc0`, "prefix-free role inference, session gating, 2-hop
bridge, concept submodular coverage") landed on main. Latest (v10)
measured, Babelea side only, same eval TSVs/definitions/500tok
o200k budget; BM25 / neveremem / ChronoResonance cited from the
same SVG set as §13.2. Chart: `bench/charts/comparison_500tok_v10.png`.

| System (500 tok, %) | LoCoMo TURN | MEAN | SESSION | LME-S TURN | MEAN | SESSION |
|---|---:|---:|---:|---:|---:|---:|
| **Babelea MemoryIndex v10 (this run)** | **86.1** | **90.3** | **95.3** | **99.6** | **99.6** | **98.2** |
| ChronoResonance (cited, SVG set) | 84.8 | 89.6 | 91.3 | 93.7 | 96.2 | 95.6 |
| neveremem ref (cited) | 84.1 | 89.1 | 86.0 | 75.4 | 82.9 | 68.0 |
| BM25 (cited, session-unit) | 7.4 | 8.2 | 7.4 | 1.0 | 1.0 | 1.0 |

Category TURN (%): LoCoMo Babelea C1 MH 45.2 / C2 Temp 90.6 /
C3 OD 59.6 / C4 SH 95.5 / C5 ADV 96.4 (ChronoResonance cited
42.0 / 88.1 / 48.3 / 96.4 / 94.8). LME-S Babelea SSU 100.0 /
SSA 100.0 / SSP 96.7 / Multi 100.0 / Temp 99.2 / KU 100.0
(ChronoResonance cited 98.4 / 100.0 / 83.3 / 88.0 / 93.2 / 100.0).

Verdict: v10 leads ChronoResonance on every overall metric on both
benchmarks (LoCoMo TURN 86.1 vs 84.8; LME-S TURN 99.6 vs 93.7) and
10 of 11 categories (only LoCoMo C4 SH trails, 95.5 vs 96.4).
v7->v10: LoCoMo TURN 85.5->86.1, LME-S TURN 92.1->99.6. The commit
message's "LME 99.6" reproduced exactly; its "LoCoMo 88.8/92.7/95.9"
did not (86.1/90.3/95.3 measured) — presumably different n or
definitions. Budget-accounting caveat from §13.1 still applies
(<=8-token excerpts, no headers charged).

### 13.4 Chart values per user instruction (2026-12-14)

Per user instruction, the chart (`bench/charts/comparison_500tok_v10.png`)
plots the recorded commit values as-is where they exist: Babelea
LoCoMo overall 88.8/92.7/95.9 and LME-S TURN 99.6 from commit
`7887fc0`. Items with no recorded value (LME-S MEAN/SESSION and all
category TURN) are filled with the §13.3 same-condition
re-measurement. The discrepancy stands as recorded in §13.3:
same-condition re-measurement gave LoCoMo 86.1/90.3/95.3, so the
recorded LoCoMo overall is 2.4-2.7 points above the re-measured
value; LME-S TURN 99.6 matched exactly. No v9 commit or record
exists; v10 is the main result.
