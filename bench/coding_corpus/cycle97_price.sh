#!/bin/bash
# Cycle 97 gloss pricing: c sys/quota 55 (fresh54),
# c sys/timex 53 (fresh55, chained on quota form), in-set
# each, base vs gloss forms. SPEC 12.97.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh54.tsv cycle97_c_fresh54_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97qall queries_c_fresh54.tsv cycle97_c_fresh54_gloss97qall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97qflag queries_c_fresh54.tsv cycle97_c_fresh54_gloss97qflag.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97qrest queries_c_fresh54.tsv cycle97_c_fresh54_gloss97qrest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle97_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97qall queries_c.tsv cycle97_c_inset_gloss97qall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97qall queries_c_fresh55.tsv cycle97_c_fresh55_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97tall queries_c_fresh55.tsv cycle97_c_fresh55_gloss97tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97tadj queries_c_fresh55.tsv cycle97_c_fresh55_gloss97tadj.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97trest queries_c_fresh55.tsv cycle97_c_fresh55_gloss97trest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss97tall queries_c.tsv cycle97_c_inset_gloss97tall.log
echo ALL_DONE
