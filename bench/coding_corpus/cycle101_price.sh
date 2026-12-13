#!/bin/bash
# Cycle 101 gloss pricing: c time 38 (fresh62),
# c netinet/ip6 37 (fresh63, chained on time all form), in-set
# each, base vs gloss forms. SPEC 12.101.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh62.tsv cycle101_c_fresh62_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101tall queries_c_fresh62.tsv cycle101_c_fresh62_gloss101tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101tclock queries_c_fresh62.tsv cycle101_c_fresh62_gloss101tclock.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101trest queries_c_fresh62.tsv cycle101_c_fresh62_gloss101trest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle101_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101tall queries_c.tsv cycle101_c_inset_gloss101tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101tall queries_c_fresh63.tsv cycle101_c_fresh63_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101iall queries_c_fresh63.tsv cycle101_c_fresh63_gloss101iall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101ihdr queries_c_fresh63.tsv cycle101_c_fresh63_gloss101ihdr.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101irest queries_c_fresh63.tsv cycle101_c_fresh63_gloss101irest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss101iall queries_c.tsv cycle101_c_inset_gloss101iall.log
echo ALL_DONE
