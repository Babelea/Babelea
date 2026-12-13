#!/bin/bash
# Cycle 110 gloss pricing: c regex 23 (fresh80),
# c sys/epoll 23 (fresh81, chained on regex all form),
# in-set each, base vs gloss forms. SPEC 12.110.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh80.tsv cycle110_c_fresh80_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110rall queries_c_fresh80.tsv cycle110_c_fresh80_gloss110rall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110rerrs queries_c_fresh80.tsv cycle110_c_fresh80_gloss110rerrs.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110rrest queries_c_fresh80.tsv cycle110_c_fresh80_gloss110rrest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle110_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110rall queries_c.tsv cycle110_c_inset_gloss110rall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110rerrs queries_c.tsv cycle110_c_inset_gloss110rerrs.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110rrest queries_c.tsv cycle110_c_inset_gloss110rrest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110rall queries_c_fresh81.tsv cycle110_c_fresh81_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110eall queries_c_fresh81.tsv cycle110_c_fresh81_gloss110eall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110eev queries_c_fresh81.tsv cycle110_c_fresh81_gloss110eev.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110erest queries_c_fresh81.tsv cycle110_c_fresh81_gloss110erest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110eall queries_c.tsv cycle110_c_inset_gloss110eall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110eev queries_c.tsv cycle110_c_inset_gloss110eev.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss110erest queries_c.tsv cycle110_c_inset_gloss110erest.log
echo ALL_DONE
