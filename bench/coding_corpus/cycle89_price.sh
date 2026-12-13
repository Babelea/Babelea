#!/bin/bash
# Cycle 89 gloss pricing: c arpa/nameser 128 (fresh38),
# c sys/ptrace 83 (fresh39, chained on nameser form), in-set
# each, base vs gloss forms. SPEC 12.89.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh38.tsv cycle89_c_fresh38_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89all queries_c_fresh38.tsv cycle89_c_fresh38_gloss89all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89rr queries_c_fresh38.tsv cycle89_c_fresh38_gloss89rr.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89rest queries_c_fresh38.tsv cycle89_c_fresh38_gloss89rest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle89_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89all queries_c.tsv cycle89_c_inset_gloss89all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89all queries_c_fresh39.tsv cycle89_c_fresh39_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89pall queries_c_fresh39.tsv cycle89_c_fresh39_gloss89pall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89ppt queries_c_fresh39.tsv cycle89_c_fresh39_gloss89ppt.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89prest queries_c_fresh39.tsv cycle89_c_fresh39_gloss89prest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss89pall queries_c.tsv cycle89_c_inset_gloss89pall.log
echo ALL_DONE
