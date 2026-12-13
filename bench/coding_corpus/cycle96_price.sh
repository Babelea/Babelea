#!/bin/bash
# Cycle 96 gloss pricing: c net/route 57 (fresh52),
# c sys/mount 55 (fresh53, chained on route form), in-set
# each, base vs gloss forms. SPEC 12.96.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh52.tsv cycle96_c_fresh52_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96rall queries_c_fresh52.tsv cycle96_c_fresh52_gloss96rall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96rflag queries_c_fresh52.tsv cycle96_c_fresh52_gloss96rflag.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96rrest queries_c_fresh52.tsv cycle96_c_fresh52_gloss96rrest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle96_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96rall queries_c.tsv cycle96_c_inset_gloss96rall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96rall queries_c_fresh53.tsv cycle96_c_fresh53_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96mall queries_c_fresh53.tsv cycle96_c_fresh53_gloss96mall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96mms queries_c_fresh53.tsv cycle96_c_fresh53_gloss96mms.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96mrest queries_c_fresh53.tsv cycle96_c_fresh53_gloss96mrest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss96mall queries_c.tsv cycle96_c_inset_gloss96mall.log
echo ALL_DONE
