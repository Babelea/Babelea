#!/bin/bash
# Cycle 98 gloss pricing: c syslog 52 (fresh56),
# c net/if 50 (fresh57, chained on syslog all form), in-set
# each, base vs gloss forms. SPEC 12.98.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh56.tsv cycle98_c_fresh56_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98sall queries_c_fresh56.tsv cycle98_c_fresh56_gloss98sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98spri queries_c_fresh56.tsv cycle98_c_fresh56_gloss98spri.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98srest queries_c_fresh56.tsv cycle98_c_fresh56_gloss98srest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle98_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98sall queries_c.tsv cycle98_c_inset_gloss98sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98sall queries_c_fresh57.tsv cycle98_c_fresh57_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98nall queries_c_fresh57.tsv cycle98_c_fresh57_gloss98nall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98nflag queries_c_fresh57.tsv cycle98_c_fresh57_gloss98nflag.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98nrest queries_c_fresh57.tsv cycle98_c_fresh57_gloss98nrest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss98nall queries_c.tsv cycle98_c_inset_gloss98nall.log
echo ALL_DONE
