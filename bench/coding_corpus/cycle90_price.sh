#!/bin/bash
# Cycle 90 gloss pricing: c sys/stat 79 (fresh40),
# c pthread 78 (fresh41, chained on stat form), in-set
# each, base vs gloss forms. SPEC 12.90.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh40.tsv cycle90_c_fresh40_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90all queries_c_fresh40.tsv cycle90_c_fresh40_gloss90all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90mode queries_c_fresh40.tsv cycle90_c_fresh40_gloss90mode.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90rest queries_c_fresh40.tsv cycle90_c_fresh40_gloss90rest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle90_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90all queries_c.tsv cycle90_c_inset_gloss90all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90all queries_c_fresh41.tsv cycle90_c_fresh41_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90pall queries_c_fresh41.tsv cycle90_c_fresh41_gloss90pall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90pmac queries_c_fresh41.tsv cycle90_c_fresh41_gloss90pmac.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90prest queries_c_fresh41.tsv cycle90_c_fresh41_gloss90prest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss90pall queries_c.tsv cycle90_c_inset_gloss90pall.log
echo ALL_DONE
