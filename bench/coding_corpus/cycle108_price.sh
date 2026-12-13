#!/bin/bash
# Cycle 108 gloss pricing: c tar 25 (fresh76),
# c net/ethernet 24 (fresh77, chained on tar all form),
# in-set each, base vs gloss forms. SPEC 12.108.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh76.tsv cycle108_c_fresh76_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108tall queries_c_fresh76.tsv cycle108_c_fresh76_gloss108tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108ttypes queries_c_fresh76.tsv cycle108_c_fresh76_gloss108ttypes.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108trest queries_c_fresh76.tsv cycle108_c_fresh76_gloss108trest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle108_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108tall queries_c.tsv cycle108_c_inset_gloss108tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108tall queries_c_fresh77.tsv cycle108_c_fresh77_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108eall queries_c_fresh77.tsv cycle108_c_fresh77_gloss108eall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108etypes queries_c_fresh77.tsv cycle108_c_fresh77_gloss108etypes.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108erest queries_c_fresh77.tsv cycle108_c_fresh77_gloss108erest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108eall queries_c.tsv cycle108_c_inset_gloss108eall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108etypes queries_c.tsv cycle108_c_inset_gloss108etypes.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss108erest queries_c.tsv cycle108_c_inset_gloss108erest.log
echo ALL_DONE
