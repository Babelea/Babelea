#!/bin/bash
# Cycle 78 C signal anchored form pricing. SPEC 12.78.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl-gloss78anchored queries_c_fresh21.tsv cycle78_c_fresh21_gloss78anchored.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss78anchored queries_c.tsv cycle78_c_inset_gloss78anchored.log
echo ALL_DONE
