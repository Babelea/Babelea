# Coding corpus — first wave (cycles 30–38, SPEC §12.30–§12.38)

Patches (language × surface × source version, Apache-2.0,
microsoft/TypeScript `src/lib/*.d.ts` at pinned tag v7.0.2; MDN
prose CC-BY-SA not used, held decision):

- `coding-ts-es-v7.0.2` — ECMAScript core, 63 leaf files
  (es5 + es2015..es2025; esnext excluded as unstable) →
  6,145 facts / 140,102 statement tokens.
- `coding-ts-dom-v7.0.2` — DOM surface, `dom.generated.d.ts`
  (2,348,669 bytes; the iterable/asynciterable files are
  comment-only stubs, contents included in the main file) →
  30,229 facts / 633,501 statement tokens. Scripthost /
  decorators remain separate future patches. Cycle 50 (§12.50):
  inherited-member emission under child owners was priced and
  rejected (pack flooding); instead the adopted form registers
  direct-base child-owner dotted/spaced forms as aliases of the
  declaring member facts (`cycle50_dom_inherit.py`, 8,744
  child-member pairs / 17,488 alias entries, facts unchanged;
  written-owner fresh declaring reach 4/8 → 6/8 alone, in-set
  and eight-patch full-mix unchanged). Pipeline:
  `ts_atomize.py` → `alias_expand.py` → `cycle50_dom_inherit.py`
  (idempotent on the adopted form).
- `coding-ts-webworker-v7.0.2` — WebWorker surface,
  `webworker.generated.d.ts` (786,262 bytes, same atomizer) →
  11,890 facts / 262,912 statement tokens (§12.32). Overlaps
  the DOM surface; co-ingesting both taxes both (DOM 21/24
  unchanged, WebWorker 10/12 alone → 8/12 in DOM mix).
- `coding-core-v1` — language-independent common core
  (algorithms, data structures, design patterns, generic
  error causes, systems concepts), self-authored
  deterministic fact set, no external text: 68 topics,
  272 facts / 4,559 statement tokens (§12.33). Alone 21/24,
  fresh symptom 8/8; in the full language mix reach 22/24
  at precision 0.298 (drowned at budget 500), co-ingest is
  not a default.
- `coding-rust-std-v1.100.1` — Rust standard library
  (rustup `rust-src` component, core+alloc+std, MIT OR
  Apache-2.0; per-file sha256 manifest in
  `out-rust-std/manifest.json`, source not copied) → 17,585
  facts / 338,663 statement tokens (§12.32). Alias expansion
  measured neutral-negative on this patch and is not applied;
  `out-rust-std/facts.tsv` is the patch as adopted.
- `coding-python-stdlib-v3.12` — Python standard library
  (typeshed stubs at pinned commit `6bdc5e9f`, Apache-2.0, for
  structure/signatures/deprecations; CPython 3.12.3 docstrings,
  PSF, for purpose facts — typeshed stubs carry none; version
  guards and the typeshed VERSIONS ranges evaluated for
  3.12/linux, public re-exports followed) → 49,156 facts /
  1,041,415 statement tokens (§12.34). Alone 16/24 (named 7/8,
  symptom 2/8, constraint 7/8), fresh symptom 4/8; alias
  expansion measured neutral and is not applied. Co-ingesting
  with the full language set taxes production precision
  (0.985 → 0.932), so it is an available patch, not a default
  co-ingest. Pipeline: `fetch_python_typeshed.py` →
  `python_atomize.py typeshed-src/stdlib out-python-stdlib`
  (needs a CPython 3.12 interpreter for docstrings).
  Cycle 51 (§12.51): direct-base child-owner alias
  registration adopted in module-base bounded form
  (`cycle51_python_inherit.py` reads
  `out-python-stdlib-preinh51/`, 11,327 child-member pairs,
  facts unchanged; written-owner fresh9 declaring reach
  4/8 → 6/8, in-set/full-mix unchanged; the unbounded form
  including builtin bases floods class-name packs and was
  rejected).
- `coding-go-std-v1.27.5` — Go standard library (golang/go
  `src/` at pinned tag go1.27.5, BSD-3-Clause; build
  constraints evaluated for linux/amd64, internal/vendored/
  test code excluded) → 23,017 facts / 522,980 statement
  tokens (§12.35). Alone 17/24 (named 8/8, symptom 1/8,
  constraint 8/8), fresh symptom 3/8; gloss alias expansion
  measured neutral and is not applied. The atomizer
  registers the dotted surface Go users write
  (`strings.Contains`) as an alias: without it the relevance
  gate empties named-query packs (`.Contains` is one o200k
  token, sharing only one content token with the gold fact)
  and alone reach is 11/24. Available patch, not a default
  co-ingest. Pipeline: `fetch_go_std.py` →
  `go_atomize.py go-src/src out-go-std v1.27.5`.

- `coding-java-std-v21-ga` — Java standard library, java.base
  only (openjdk/jdk `src/java.base` at pinned tag `jdk-21-ga`,
  commit 890adb64, GPL-2.0 WITH Classpath-exception-2.0) →
  28,180 facts / 602,908 statement tokens (§12.37, §12.47).
  License-safe split: factual structure/signatures/deprecated
  only; javadoc purpose prose is NOT extracted (held license
  decision, same status as MDN CC-BY-SA). Purpose surface is a
  self-authored gloss for 246 common APIs (lang/util/io/
  nio.file/time/stream/regex, no external text, §12.47):
  alone 15/24 -> 22/24, sealed fresh7 symptom 1/8 -> 7/8,
  eight-patch full-mix 13/24 -> 20/24, production unchanged.
  Available patch, not a default co-ingest. Pipeline:
  `fetch_java_std.py` → `java_atomize.py jdk-src <out> v21-ga`
  → `cycle41_split_alias.py` → `cycle47_java_purpose.py`
  (pre-purpose form kept in `out-java-std-prepurpose47/`).

- `coding-cpp-stdlib-v20.1.0` — C++ standard library
  (llvm/llvm-project `libcxx/include` synopsis blocks at
  pinned tag `llvmorg-20.1.0`, commit 24a30daa,
  Apache-2.0 WITH LLVM-exception) → 13,510 facts / 281,513 statement tokens
  (§12.38, §12.48, §12.49). License split: libc++ structure
  and doc prose may both be atomized; libstdc++ (GPL-3.0 WITH
  GCC-exception-3.1) not used. Public headers carry almost
  no purpose prose, so the purpose surface is a self-authored
  gloss (351 common APIs §12.48 + 34 recovered stream/iterator
  helpers §12.49, no external text): alone 19/24, sealed
  fresh6 6/8, fresh7 7/8. Cycle 49 fixed atomizer scope loss
  (namespace-less stream synopses; `ranges::inline
  unspecified` frame) recovering std::endl/flush and the
  iterator helpers. Available patch, not a default co-ingest.
  Pipeline: `fetch_cpp_std.py` → `cpp_atomize.py libcxx-src
  out-cpp-stdlib-cov49 v20.1.0` → `cycle48_cpp_purpose.py` →
  `cycle49_cpp_gloss.py` → `out-cpp-stdlib/facts.tsv`.
- `coding-c-musl-v1.2.5` — C standard library (musl
  `include/**/*.h` at pinned tag v1.2.5, commit 0784374d, MIT;
  glibc LGPL headers not used) → 10,823 facts (cycle 56; 10,807 before) / 188,645
  statement tokens (§12.44–§12.47). Structure/signature from
  headers (musl carries almost no purpose prose) plus a
  self-authored purpose gloss for 377 functions (ISO C +
  POSIX basics, no external text, §12.46–§12.47; cycle 47
  fixed struct-pointer/function-pointer-return, trailing
  attribute-macro and public _Capital declaration coverage,
  recovering 52 subjects, all glossed). Subject convention is header-derived
  qualified owner (`stdlib::malloc`); bare subjects reached
  1/24 (§12.44), qualified alone 17/24, with purpose gloss
  alone 23/24 (named 8/8, symptom 8/8, constraint 7/8),
  sealed fresh2 symptom 8/8, eight-patch full-mix 18/24 with
  production unchanged (15/16, 0.981, foreign 0/203).
  Available patch, not a default co-ingest. Pipeline:
  `fetch_c_musl.py` → `c_atomize.py musl-src out-c-musl
  v1.2.5`.

Patch production pipeline: `fetch_ts_lib.py <tag> [es|dom]` →
`ts_atomize.py <lib_dir> <out_dir>` → `alias_expand.py`
(symptom-vocabulary alias registrations, §12.31; statements
unchanged, index surface only). The `out-ts-*/facts.tsv` are
atomizer output; `out-ts-*-alias/facts.tsv` are the patch facts
as measured/adopted. Rust: `fetch_rust_std.py` →
`rust_atomize.py <library_dir> <out_dir> <version>` (stable/
deprecated items only; macro-generated items not expanded).

## Patch-unit design (coding corpus)

- One patch per language × surface × source version:
  `coding-<lang>-<surface>-v<version>`. A version bump replaces
  the patch (`remove_patch` + ingest; verified exact,
  §12.30–§12.31); deprecated APIs stay in-patch as `deprecated`
  facts (supersession material), they are not deleted.
- Language-independent common core (algorithms, design patterns,
  generic error causes) is a separate patch (`coding-core-*`),
  never mixed into a language patch, so a language patch can be
  replaced or dropped without touching the core.
- Every patch ships with its own gold query set and is measured
  alone and mixed into the production store before adoption
  (reach / precision / foreign contamination), because corpus
  growth measurably adds noise. Symptom reach is the weak
  surface at DOM scale even after alias expansion (fresh
  held-out symptom 4/8, §12.31).

## Files

- `fetch_ts_lib.py` — pinned-tag fetch + manifest (es/dom).
- `ts_atomize.py` — deterministic .d.ts atomizer → `facts.tsv`
  (kind / title / statement / aliases). DOM constructor-object
  vars (`declare var X: { new(): X; ... }`) file as statics of
  X; MDN purpose boilerplate and `**` bold are stripped.
- `alias_expand.py` — curated API-English gloss table applied
  by deterministic subject-word trigger rule (§12.31).
- `cycle31_variants.py` — priced DOM variants (v1–v4 records).
- `queries_ts.tsv` / `queries_dom.tsv` — 24 gold queries each
  (named/symptom/constraint) + 4 unrelated.
- `queries_ts_fresh.tsv` / `queries_dom_fresh.tsv` — 8 held-out
  symptom queries each, sealed before the alias table was
  written; the alias variant's held-out read.
  `queries_dom_fresh2.tsv` — 8 more, sealed cycle 32 before
  the owner-cap pricing. `queries_rust.tsv` (24+4) /
  `queries_rust_fresh.tsv` (8) / `queries_webworker.tsv`
  (12+2) — cycle-32 gold sets.
- `core_atomize.py` — coding-core-v1 generator (topics table
  + deterministic spaced-form alias rule) →
  `out-coding-core/facts.tsv` + manifest.
  `queries_core.tsv` (24+4) / `queries_core_fresh.tsv` (8),
  sealed before the facts were written.
- `queries_go.tsv` (24+4) / `queries_go_fresh.tsv` (8) —
  cycle-35 gold sets, sealed before atomizer work
  (`cycle35_go_seal.log`). `cycle35_go_variants.py` — the
  dotted-alias pricing transform (rule since folded into
  `go_atomize.py`).
- `cycle30_base.log`, `cycle31_*.log`, `cycle32_*.log`,
  `cycle33_*.log`, `cycle34_*.log`, `cycle35_*.log` —
  measurement outputs and variant pricing records.
- Harness: `examples/coding_corpus_bench.rs`
  (`<statements.txt> <name=facts.tsv=queries.tsv> [...]`;
  `BUDGET=` / `DUMP=` env overrides).
- `queries_go_fresh2.tsv` / `queries_python_fresh2.tsv` /
  `queries_rust_fresh3.tsv` — cycle-36 sealed held-out symptom
  sets (8 each, sha256 in `cycle36_fresh_seal.log`; harder
  paraphrases, base alone reach 0/8, 0/8, 1/8). The cycle-34
  `queries_rust_fresh2.tsv` was overwritten during cycle-36
  authoring and is unrecoverable beyond its seal sha256 and
  the MISS lines in the cycle-34 logs.
- `cycle36_symptom.py` — priced symptom variants (purpose-text
  gloss triggers; owner-purpose inheritance), both rejected
  (SPEC §12.36): gloss fresh1+fresh2/3 exactly neutral
  14/48 → 14/48, owner inert on Go (no package purpose facts)
  and precision-negative on Rust. Variant outputs in
  `out-*-gloss/` and `out-*-owner/` are pricing artifacts, not
  adopted patches; the adopted `out-*/facts.tsv` are unchanged.
- Cycle 36 also adopted the retrieval-side typed-evidence veto
  (`retrieve::typed_evidence_veto`, SPEC §12.36): full-mix
  production precision 0.933 → 0.982, foreign 13/223 → 0/204,
  coding reach and HotpotQA small packs unchanged. Default
  co-ingest remains a separate, untaken decision.

- `queries_go_fresh3.tsv` / `queries_python_fresh3.tsv` —
  cycle-37 sealed held-out symptom sets (8 each, sha256 in
  `cycle37_fresh_seal.log`; base alone reach Go 0/8, Python
  1/8). Package/module purpose facts (Go +147, Python +366)
  plus owner-purpose inheritance (65,097 / 114,834 alias
  regs) priced exactly neutral on fresh1+fresh2+fresh3
  (Go 3/24, Python 5/24 before and after) and rejected;
  atomizer changes reverted, regeneration byte-identical.
  Variant outputs in `out-*-pkgpurpose/` and `out-*-pkgowner/`
  are pricing artifacts, not adopted patches.
- `queries_java.tsv` (24+4) / `queries_java_fresh.tsv` (8) —
  cycle-37 Java gold sets, sealed before atomizer work
  (`cycle37_java_seal.log`). `fetch_java_std.py` /
  `java_atomize.py` — Java pipeline above;
  `out-java-std-alias/` is the rejected gloss pricing
  artifact. Six-patch full mix (174,932 facts): production
  precision 0.981, foreign 0/203, Python reach 13/24.

- `queries_go_fresh4.tsv` / `queries_python_fresh4.tsv` /
  `queries_rust_fresh4.tsv` / `queries_java_fresh2.tsv` —
  cycle-38 sealed held-out symptom sets (8 each, sha256 in
  `cycle38_fresh_seal.log`; base alone reach Go 1/8, Python
  0/8, Rust 1/8, Java 0/8). Candidate-pool widening
  (seed k 64→512) and pack-floor lowering (0.55→0.15) priced
  exactly flat on fresh (2/32) and rejected (SPEC §12.38);
  logs `cycle38_candk.log`, `cycle38_floor.log`,
  `cycle38_fullmix_k64.log`, `cycle38_fullmix_k128.log`.
  Harness: `examples/cycle38_diag.rs`.
- `queries_cpp.tsv` (24+4) / `queries_cpp_fresh.tsv` (8) —
  cycle-38 C++ gold sets, sealed before atomizer work
  (`cycle38_cpp_seal.log`; two gold subjects corrected to
  the canonical convention pre-measurement,
  `cycle38_cpp_seal2.log`). Seven-patch full mix (187,847
  facts): production precision 0.981, foreign 0/203,
  Python reach 13/24, C++ reach 12/24.
- Cycle 39: pack gain/budget allocation variants (template
  saturation, entity saturation, gain length exponent) priced
  on sealed fresh sets + HotpotQA small and rejected
  (`cycle39_gain.log`, `cycle39_hotpot.log`, SPEC §12.39);
  base reproduces cycle 38 exactly. C library gold sealed
  (`queries_c.tsv` 24+4, `queries_c_fresh.tsv` 8,
  `cycle39_c_seal.log`; musl MIT split, glibc LGPL not used);
  `fetch_c_musl.py` / `c_atomize.py` written, musl fetch
  blocked on approval timeout — no C patch yet.
- Cycle 40: code-shaped word-channel weight adopted
  (`retrieve::CODE_WORD_HYBRID_WEIGHT = 1.25` when at least
  half of the typed seeds carry the `::` qualified-name
  convention; prose weight 0.75 elsewhere — global raise
  rejected on HotpotQA small, forced regime rejected on
  precision, fact-kind candidate weight rejected). Fresh
  alone (old + cycle-40 sealed sets, 112 queries) 28 -> 35,
  full-mix 19 -> 30, production/HotpotQA unchanged
  (SPEC §12.40). New sealed fresh sets:
  `queries_ts_fresh2` / `queries_dom_fresh3` /
  `queries_rust_fresh5` / `queries_python_fresh5` /
  `queries_go_fresh5` / `queries_java_fresh3` /
  `queries_cpp_fresh2` (sha256 in `cycle40_fresh_seal.log`).
  Harness: `examples/cycle40_diag.rs` (+ `cycle40_run.sh`,
  `cycle40_agg.py`), shape diagnostic
  `examples/cycle40_shape.rs`. C patch still blocked: musl
  fetch timed out awaiting approval again, not retried.
- Cycle 41: code-shaped word weight confirmed on a newly
  sealed fresh set (56 symptom queries, sha256 in
  `cycle41_fresh_seal.log`): alone 11/56 at weight 1.25 vs
  8/56 at 0.75, full-mix 8/56 vs 7/56, production unchanged
  — weight kept (SPEC §12.41). Name-split alias variant
  (`cycle41_split_alias.py`: camelCase/snake_case subject
  components split into plain words, index surface only)
  adopted for the Java patch (`out-java-std/facts.tsv` now
  carries it; pipeline `java_atomize.py` then
  `cycle41_split_alias.py`; Java alone 14/24 -> 15/24, new
  fresh alone/full-mix 0/8 -> 1/8) and rejected for C++
  (alone identical, in-set full-mix 12/24 -> 11/24;
  `out-cpp-stdlib-split/` is a pricing artifact,
  `out-java-std-split/` is the pre-adoption copy of the
  adopted facts). Harness: `examples/cycle41_diag.rs`
  (+ `cycle41_run.sh`). C patch still blocked: musl fetch
  timed out awaiting approval again, not retried.
- Cycle 42: bridge-tail diagnosis + suppression adopted
  (`retrieve::PROSE_CODE_BRIDGE_DISCOUNT = 0.50`, bridge tail
  rescaled 0.50/0.65 in the prose regime or on code-shaped
  seeds; typed non-code keeps 0.65, bridge-max keeps the 0.65
  path score). Diagnosis on the cycle-41 sealed set: bridge-
  only gold 27/56, 0 packed, 25 below the 0.35 floor.
  Raising the discount and specificity sharpening both
  lowered reach monotonically and were rejected; suppression
  to 0.50 was chosen on that set and confirmed on the
  cycle-42 sealed fresh set (56 symptom queries, sha256 in
  `cycle42_fresh_seal.log`): fresh alone 19/56 and full-mix
  10/56 unchanged, in-set full-mix 115 -> 116/168, mean pack
  tokens -29/-32 on fresh, production unchanged in adopted
  form (15/16, 0.981, foreign 0/203), HotpotQA small
  both-covered 20/46/64 -> 20/48/67 (SPEC §12.42). Harness:
  `examples/cycle42_diag.rs` (+ `cycle42_run.sh`); logs
  `cycle42_diag_old_alone.log`, `cycle42_gamma_old_alone.log`,
  `cycle42_suppress_old_alone.log`, `cycle42_bd050_new.log`,
  `cycle42_adopted_new.log`, `cycle42_hotpot*.log`. C patch
  still blocked: musl fetch produced no `musl-src`, not
  retried.
- Cycle 43: bridge-candidate query-relevant rescoring priced
  on the cycle-41 sealed set (selection) and confirmed on
  the cycle-42 set. Own word/BPE/fused content, boost,
  replace, geometric, length-norm, idf-squared, and bridge
  path-aggregation (sum/max capped) variants all flat or
  flood-negative and rejected; subject-name word overlap
  discriminates (alpha 0.65: fresh alone 12 -> 14/56,
  in-set 122 -> 125/168). Adopted gated form
  (`retrieve::BRIDGE_SUBJECT_ALPHA = 0.65`,
  `BRIDGE_SUBJECT_TOPK = 16`, code-shaped seeds only):
  cycle-42 fresh alone 19 -> 20/56, full-mix 10 -> 10/56,
  in-set alone 125/168, full-mix 117/168, production and
  HotpotQA small unchanged in adopted form (15/16, 0.981,
  foreign 0/203; both-covered 20/48/67) (SPEC §12.43).
  Harness: `examples/cycle43_diag.rs` (+ `cycle43_run.sh`);
  logs `cycle43_select*_old_alone.log`,
  `cycle43_confirm*_new.log`, `cycle43_adopted.log`,
  `cycle43_hotpot*.log`. C patch still blocked: musl clone
  approved but did not complete in 120 s, not retried.
- Cycle 44: name-split aliases (cycle-41 form) priced one
  language at a time for TS/DOM/Rust/Python/Go/C++ on a newly
  sealed fresh set (56 symptom queries, sha256 in
  `cycle44_fresh_seal.log`; base fresh alone 27/56, full-mix
  20/56 — an easier set, within-set deltas only) plus the
  cycle-42 set, in-set, and production. No language gained
  fresh reach; DOM/Rust/Python/Go each lost an in-set or
  old-fresh point, TS was reach-flat with precision down, and
  C++ was exactly neutral under the §12.42/§12.43 defaults
  (its split file is byte-identical to the cycle-41 artifact).
  All rejected; adopted patches unchanged, `out-*-split44/`
  are pricing artifacts. All-swap: old-fresh 20 -> 19/56
  alone, in-set alone 125 -> 122/168, production unchanged
  (15/16, 0.981, foreign 0/203) (SPEC §12.44). Harness:
  `cycle44_run.sh` (+ `cycle44_agg.py`); logs
  `cycle44_base/ts/dom/rust/python/go/cpp/all.log`.
  C patch: musl v1.2.5 fetched in a background window
  (~80 s); `c_atomize.py` fixed for the `extern "C"` wrapper
  (131 headers) -> 10,326 facts. Sealed-gold alone 1/24,
  fresh 0/8, prod+C full-mix 1/24, production unchanged,
  removal exact; descriptor-alias variant rejected (full-mix
  0/24). Not adopted as available: bare lowercase subjects
  extract no entity and packs stay empty. `out-c-musl/` and
  `out-c-musl-desc44/` are pricing artifacts; logs
  `cycle44_c_*.log`.
- Cycle 45: C subject convention priced three ways on the
  sealed C gold (24+4, fresh 8): header-derived qualified
  owner (`stdlib::malloc`) alone 17/24, prod mix 14/24,
  eight-patch full mix (198,173 facts) 11/24 with the other
  seven patches' full-mix reach unchanged (117/168) and
  production unchanged (15/16, 0.981, foreign 0/203) —
  adopted as an available patch; `c_atomize.py` emits it and
  `out-c-musl/facts.tsv` is the adopted form (regeneration
  byte-identical). Uniform `c::` owner alone 16/24, prod mix
  15/24, and bare-identifier alias entity attach (library,
  env-gated pricing) alone 16/24, prod mix 15/24 with foreign
  183/288, eight-patch C 10/24 — both rejected, library change
  reverted. Existing gloss alias expansion on the qualified
  form: alone flat 17/24, prod mix 14 -> 15/24, fresh 0/8 —
  not adopted on a single prod-mix point. Fresh symptom stays
  0/8 in every form: the patch has no purpose surface.
  `out-c-musl-bare44/`, `out-c-musl-qual45/`,
  `out-c-musl-cowner45/`, `out-c-musl-qual45-alias/` are
  pricing artifacts; logs `cycle45_*.log`, harness
  `cycle45_run.sh` + `cycle45_c_variants.py` (SPEC §12.45).
- Cycle 46: C purpose surface adopted. Self-authored gloss
  table (326 names, ISO C + POSIX basics, no external text;
  `cycle46_c_purpose.py`, folded into `c_atomize.py`,
  regeneration byte-identical) priced against newly sealed
  `queries_c_fresh2.tsv` (sha256 in `cycle46_fresh_seal.log`,
  sealed before gloss authoring): fresh2 0/8 -> 8/8 alone
  and prod+C, alone 17/24 -> 23/24 (symptom 1/8 -> 8/8,
  constraint 8/8 -> 7/8, rand pack gates empty), prod+C
  14/24 -> 22/24, eight-patch full mix (198,499 facts) C
  11/24 -> 18/24, totals alone 142 -> 148/192, full-mix
  128 -> 136/192, other patches' full-mix reach unchanged
  except Python 16 -> 17/24, production unchanged (15/16,
  0.981, foreign 0/203), removal exact. `out-c-musl/facts.tsv`
  is the adopted form; `out-c-musl-purpose46/` is the pricing
  artifact. Seven drafted gloss names have no patch subject
  (atomizer gaps; 43 struct-pointer-return declarations
  counted absent) — recorded, not fixed this cycle.
  WebWorker re-evaluated at current defaults: alone 11/12,
  DOM coding-mix 11/12 with DOM 21/24 (cycle-32 tax 8/12
  gone on this 12-query authored set), prod+DOM+WebWorker
  12/12, production 15/16 at 0.985, foreign 0/200. Logs
  `cycle46_*.log`, harness `cycle46_run.sh` (SPEC §12.46).
- Cycle 47: Java purpose surface and C atomizer coverage,
  priced separately, both adopted. Java self-authored gloss
  (246 common APIs, no external text; `cycle47_java_purpose.py`)
  against newly sealed `queries_java_fresh7.tsv` (sha256 in
  `cycle47_fresh_seal.log`): fresh7 1/8 -> 7/8 alone and
  0/8 -> 7/8 prod+Java, alone 15/24 -> 22/24, prod+Java
  13/24 -> 21/24, Java-swap eight-patch full mix (198,745
  facts) Java 13/24 -> 20/24, totals alone 148 -> 155/192
  (with C below), full-mix 136 -> 145/192, production
  unchanged (15/16, 0.981, foreign 0/203), removal exact.
  Five drafted gloss names have no patch subject (atomizer
  gaps: String.repeat/format/valueOf/toCharArray,
  StringBuilder.length; Collections.reverse likewise absent)
  — dropped, recorded. `out-java-std/facts.tsv` is the adopted
  form; `out-java-std-purpose47/` is the pricing artifact and
  `out-java-std-prepurpose47/` the pre-purpose form the gloss
  script reads. C coverage fix in `c_atomize.py` (strict
  struct/union/enum-return prototype form, function-pointer
  returns, trailing attribute macros, public _Capital names):
  +104 structure facts / 52 subjects, zero existing lines
  changed; structure alone leaves in-set 23/24 and sealed
  `queries_c_fresh3.tsv` 1/8 unchanged, gloss for every
  recovered subject (377 total) takes fresh3 1/8 -> 7/8 alone
  and prod+C (miss: sigsetjmp), in-set unchanged 23/24,
  prod+C 22/24, production unchanged. Both swaps together:
  eight-patch full mix 198,900 facts, full-mix 145/192,
  production 15/16 at 0.981 foreign 0/203, removal exact;
  regeneration byte-identical for both patches. Logs
  `cycle47_*.log`, harness `cycle47_run.sh` (SPEC §12.47).
- Cycle 48: C++ purpose surface and Java atomizer coverage,
  priced separately, both adopted. C++ self-authored gloss
  (351 common APIs, no external text; `cycle48_cpp_purpose.py`)
  against newly sealed `queries_cpp_fresh6.tsv` (sha256 in
  `cycle48_fresh_seal.log`): fresh6 0/8 -> 6/8 alone and
  prod+C++, alone 12/24 -> 19/24, prod+C++ 13/24 -> 20/24,
  C++-swap eight-patch full mix (199,251 facts) C++ 12/24 ->
  15/24, production unchanged (15/16, 0.981, foreign 0/203),
  removal exact. Thirteen drafted names have no patch subject
  (std::endl/flush, iterator helpers) — dropped, recorded.
  `out-cpp-stdlib/facts.tsv` is the adopted form;
  `out-cpp-stdlib-purpose48/` is the pricing artifact and
  `out-cpp-stdlib-prepurpose48/` the pre-purpose form the gloss
  script reads. Java coverage fixes in `java_atomize.py`
  (single-pass lexer replacing regex stripping — a javadoc
  triple-quote example had swallowed String.repeat/format/
  valueOf/toCharArray/transform/chars; annotation-array braces
  blanked — Collections.reverse/swap; inherited members from
  non-public supertypes — StringBuilder.length): +120 subjects
  (12,904 -> 13,024), 27,934 -> 28,229 structure facts, two
  malformed signatures replaced, none lost. Structure plus
  cycle-47 gloss leaves sealed `queries_java_fresh8.tsv` 0/8;
  gloss for 31 recovered names (`cycle48_java_gloss.py`) takes
  fresh8 0/8 -> 7/8 alone and prod+Java, in-set alone 22/24,
  prod+Java 22/24, production unchanged. Both swaps together:
  eight-patch full mix 199,577 facts, alone 162/192, full-mix
  146/192, production 15/16 at 0.981 foreign 0/203, removal
  exact; regeneration byte-identical for both patches. Logs
  `cycle48_*.log`, harness `cycle48_run.sh` (SPEC §12.48).
- Cycle 49: C++ atomizer coverage + recovered gloss adopted;
  cross-language atomizer audit recorded. Two scope-loss
  causes in `cpp_atomize.py`: stream synopses omit
  `namespace std` (free functions dropped, class subjects
  bare) and `namespace ranges::inline unspecified { ... }}`
  popped the enclosing std frame (iterator free functions
  and concepts dropped). Fix: implicit-std seed for
  namespace-less C++ synopses, inline/unspecified segments
  as empty-name frames. Subjects 4,864 -> 4,925 (355 bare
  renamed to std forms, 68 truly new incl. the 13 cycle-48
  names), structure 12,915 -> 13,125 facts. Structure +
  cycle-48 gloss leaves sealed `queries_cpp_fresh7.tsv`
  (sha256 in `cycle49_fresh_seal.log`) 0/8; gloss for 34
  recovered names (`cycle49_cpp_gloss.py`) takes fresh7
  0/8 -> 7/8 alone and prod+C++, in-set flat 19/24 alone /
  20/24 prod mix, eight-patch full mix 199,821 facts,
  alone 162/192, full-mix 146/192, production identical
  (15/16, 0.981, foreign 0/203), removal exact, regeneration
  byte-identical. Audit (`cycle49_atomizer_audit.py`): no
  lexer/annotation-splitting analogue beyond Rust attribute
  residue in 86 signatures and 2 C signature leaks;
  inherited-member absence (Java cause 3) is present in
  DOM/Go/Rust-Deref/Python/TS probes — recorded, not fixed.
  Logs `cycle49_*.log`, harness `cycle49_run.sh` (SPEC §12.49).
- Cycle 52: Go embedding + Rust Deref inherited-member alias
  registration, priced separately, both adopted. Go:
  embedding edge extraction in `go_atomize.py` (174 edges,
  import-resolved; edge facts kept only in
  `out-go-std-preembed52/`) plus alias registration
  (`cycle52_go_embed.py`, 498 child-member pairs, facts
  unchanged 23,017) against sealed `queries_go_fresh9.tsv`:
  fresh9 declaring reach 5/8 -> 8/8 alone and prod+Go,
  in-set flat 17/24; edge facts in the adopted patch were
  rejected (C full-mix 17/24 -> 16/24). Rust: Deref target
  edges were already in the patch as `::Target` signature
  facts (7 of 21 impls concrete); alias registration
  (`cycle52_rust_deref.py`, 652 pairs, facts unchanged
  17,585) against sealed `queries_rust_fresh9.tsv`: reach
  already 8/8, precision 0.124 -> 0.512 alone, in-set flat
  19/24. Eight-patch full mix 199,821 facts, alone 162/192,
  full-mix 146/192, production identical (15/16, 0.981,
  foreign 0/203), removal exact, regeneration
  byte-identical. Logs `cycle52_*.log`, harness
  `cycle52_run.sh` (SPEC §12.52).
- Cycle 53: transitive (depth-2) alias registration adopted
  for Python and Go; Python builtin-base caps rejected; Rust
  signature attribute residue cleaned. Python: fanout cap
  (<=6 subclasses, +645 pairs) and pair-count cap (<=100
  pairs, +342) both lift sealed fresh10 declaring reach
  (3/8 -> 7/8 / 5/8) but drop in-set alone 17/24 -> 15/24 —
  damage scales with per-child inherited surface (dict 20
  members floods the defaultdict pack), not fanout, so
  builtin-base registration stays rejected in every priced
  form. Depth-2 module-grandbase registration
  (`cycle53_python_alias.py trans2`, +2,524 pairs, facts
  unchanged 49,156): fresh10 3/8 -> 4/8, in-set flat,
  adopted; `out-python-stdlib/facts.tsv` regenerates from
  `out-python-stdlib-preinh51/`. Go: depth-2 embedded
  grandbase (`cycle53_go_trans.py`, +59 pairs, facts
  unchanged 23,017): sealed fresh10 reach already 4/4,
  precision 0.114 -> 0.165, in-set identical, adopted.
  Rust: `rust_atomize.py` strips inline `#[...]` attribute
  residue from signature headers (86 lines changed, residue
  0); sealed fresh10 precision 0.800 -> 0.875, in-set flat
  19/24; `out-rust-std-prederef52/` is the cleaned atomizer
  output. Eight-patch full mix 199,821 facts, alone 162/192,
  full-mix 146/192, production identical (15/16, 0.981,
  foreign 0/203), removal exact. Logs `cycle53_*.log`,
  harness `cycle53_run.sh` (SPEC §12.53).
- Cycle 54: Python private-base member coverage priced;
  public-module bounded form adopted, private-module form
  rejected. The atomizer skips private classes, so members
  declared only on a private base were absent (io.BytesIO.read,
  argparse.ArgumentParser.add_argument). `cycle54_python_privbase.py`
  emits declaring facts for private classes reachable as a base
  of a public class; child-owner aliases come from the cycle-53
  trans2 registration over the augmented patch
  (`out-python-stdlib-priv54pre/`). Full form (55 classes,
  +439 facts): sealed fresh11 declaring reach 0/8 -> 8/8 but
  in-set alone 17/24 -> 16/24 (email-regex symptom displaced
  by the _io text surface; ablations isolate it). Bounded form
  (private classes in public modules only, 43 classes, +308
  facts, Python patch 49,464): fresh11 0/8 -> 4/8, in-set flat
  17/24 alone / 16/24 prod mix, adopted as
  `out-python-stdlib/facts.tsv`. io/ctypes private-module
  members stay absent. Eight-patch full mix 200,129 facts,
  alone 162/192, full-mix 146/192, production identical
  (15/16, 0.981, foreign 0/203), removal exact. Logs
  `cycle54_*.log`, harness `cycle54_run.sh` (SPEC §12.54).
- Cycle 55: per-child member selection adopted for Python
  private-module bases. Inherited-member registration was
  all-members x all-children alias fanout (cycle-54 full form:
  596 pairs, in-set 17/24 -> 16/24; noalias ablation flat, so
  the alias surface is the cost). Selection form: register only
  for public written-owner leaf children, nearest declaring
  ancestor only, one registration per (child, member).
  `cycle55_python_childsel.py leaf` = cycle-54 bounded patch +
  131 private-module declaring facts + 262 selected pairs over
  66 children (Python patch 49,595): sealed fresh12 declaring
  reach 0/8 -> 8/8 alone and prod mix, fresh11 4/8 -> 8/8,
  in-set flat 17/24 alone / 16/24 prod mix, adopted as
  `out-python-stdlib/facts.tsv`. No-leaf ablation (362 pairs)
  drops in-set to 16/24: the leaf rule is the active
  ingredient. Builtin-base and depth-3+ instances of the same
  form designed, unpriced. Eight-patch full mix 200,260 facts,
  alone 162/192, full-mix 147/192, production identical
  (15/16, 0.981, foreign 0/203), removal exact. Logs
  `cycle55_*.log`, harness `cycle55_run.sh` (SPEC §12.55).
- Cycle 56: per-child selection priced on the builtin-base
  and depth-3+ instances; C signature residue cleaned.
  Builtin leaf/nearest (5,231 pairs / 355 children): sealed
  fresh13 declaring reach 3/8 -> 8/8 but in-set alone
  17/24 -> 16/24 (defaultdict pack floods with the dict
  surface; leaf selection does not shrink a leaf child's
  surface). Public-members-only (2,412 pairs) 15/24. Both
  rejected; builtin-base registration is rejected in every
  priced form. Depth-3+ leaf/nearest (8,003 pairs / 108
  children, tkinter.Misc 6,597): sealed fresh14 7/8 -> 8/8,
  precision 0.095 -> 0.150, in-set flat 17/24 alone /
  16/24 prod mix, adopted as `out-python-stdlib/facts.tsv`
  (regenerates from `out-python-stdlib-pred356/` via
  `cycle56_python_childsel.py depth3-leaf`). C: full audit
  found 18 signature residue facts (2 enum tails + 16
  preprocessor-continuation tails); `c_atomize.py` fixes
  both, residue 0, facts 10,807 -> 10,823, fresh4 4/4 with
  pack 108 -> 85 tokens, in-set flat 23/24, adopted as
  `out-c-musl/facts.tsv`. Eight-patch full mix 200,276
  facts, alone 162/192, full-mix 145/192 (-2: Python
  list.pop, C one point, both marginal non-default-mix
  packs), production identical (15/16, 0.981, foreign
  0/203), removal exact. Logs `cycle56_*.log`, harness
  `cycle56_run.sh` (SPEC §12.56).
- Cycle 57: Java long-tail purpose gloss + common-core
  tranche 2, both adopted. Java: 174 self-authored gloss
  (`cycle57_java_gloss.py`; concurrency basics, exact
  arithmetic, nio.file remainder, zip, Duration/Instant
  remainder; glossed subjects 277 -> 451 of 13,024, patch
  28,506 -> 28,680 facts) against sealed
  `queries_java_fresh9.tsv`: fresh9 2/8 -> 8/8 alone and
  prod mix, precision 0.013 -> 0.389, in-set flat 22/24;
  `out-java-std/facts.tsv` regenerates from
  `out-java-std-pregloss57/`. Core: 16 topics added to
  `core_atomize.py` (84 topics, 272 -> 351 facts, first
  272 byte-identical) against sealed
  `queries_core_fresh2.tsv`: fresh2 0/8 -> 7/8 alone and
  prod mix (optimistic-locking empty-pack miss), in-set
  flat 21/24 alone / 22/24 prod mix. Eight-patch full mix
  200,450 facts, alone 162/192, full-mix 146/192,
  production identical (15/16, 0.981, foreign 0/203),
  removal exact, regeneration byte-identical. Logs
  `cycle57_*.log`, harness `cycle57_run.sh` (SPEC §12.57).
- Cycle 58: C++ long-tail purpose gloss + common-core
  tranche 3, both adopted. C++: 200 self-authored gloss
  (`cycle58_cpp_gloss.py`; algorithms remainder, bit ops,
  container-adapter/set/list/forward_list/unordered_set
  members, atomic/condition-variable, filesystem remainder,
  span/any/variant; glossed subjects 385 -> 585 of 4,925,
  patch 13,510 -> 13,710 facts) against sealed
  `queries_cpp_fresh8.tsv`: fresh8 0/8 -> 8/8 alone and
  prod mix, precision 0.000 -> 0.239, in-set flat 19/24;
  `out-cpp-stdlib/facts.tsv` regenerates from
  `out-cpp-stdlib-pregloss58/`. Core: 16 topics added to
  `core_atomize.py` (100 topics, 351 -> 431 facts, first
  351 byte-identical) against sealed
  `queries_core_fresh3.tsv`: fresh3 0/8 -> 8/8 alone and
  prod mix, precision 1.000 alone, in-set identical
  21/24 alone / 22/24 prod mix. Eight-patch full mix
  200,650 facts, alone 162/192, full-mix 145/192,
  production identical (15/16, 0.981, foreign 0/203),
  removal exact, regeneration byte-identical. Logs
  `cycle58_*.log`, harness `cycle58_run.sh` (SPEC §12.58).
- Cycle 59: C long-tail purpose gloss + common-core
  tranche 4, both adopted. C: 209 self-authored gloss
  (`cycle59_c_gloss.py`; pthread core, sockets/netdb/inet,
  mman, poll/epoll/eventfd/timerfd/inotify, sem/mqueue, aio,
  dlfcn, signal remainder, spawn, zero-copy I/O,
  regex/search/glob/iconv; glossed subjects 377 -> 586 of
  8,855, patch 10,823 -> 11,032 facts) against sealed
  `queries_c_fresh5.tsv`: fresh5 1/8 -> 8/8 alone and prod
  mix, precision 0.030 -> 0.635, in-set reach flat 23/24
  with precision cost 0.484 -> 0.405 (bounded ablation
  0.429, rejected); `out-c-musl/facts.tsv` regenerates from
  `out-c-musl-pregloss59/`. Core: 16 topics added to
  `core_atomize.py` (116 topics, 431 -> 511 facts, first
  431 byte-identical) against sealed
  `queries_core_fresh4.tsv`: fresh4 0/8 -> 8/8 alone and
  prod mix, precision 0.938 alone, in-set reach flat
  21/24 alone / 22/24 prod mix. Eight-patch full mix
  200,859 facts, alone 162/192, full-mix 146/192,
  production identical (15/16, 0.981, foreign 0/203),
  removal exact, regeneration byte-identical. Logs
  `cycle59_*.log`, harness `cycle59_run.sh` (SPEC §12.59).
