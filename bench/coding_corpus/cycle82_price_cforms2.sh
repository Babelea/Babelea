#!/bin/bash
# Cycle 82 C icmp6 bounded forms 2: upper/lower/upperstruct.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
for f in upper lower upperstruct; do
  run1 coding-c-musl-v1.2.5 out-c-musl-gloss82$f queries_c_fresh29.tsv cycle82_c_fresh29_$f.log
  run1 coding-c-musl-v1.2.5 out-c-musl-gloss82$f queries_c.tsv cycle82_c_inset_$f.log
done
echo ALL_DONE
