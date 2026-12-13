#!/bin/bash
# Cycle 80 gloss pricing: java temporal+crypto.spec (32), c scsi
# (130); sealed fresh + in-set each. SPEC 12.80.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss80all queries_java_fresh38.tsv cycle80_java_fresh38_gloss80.log
run1 coding-java-std-v21-ga out-java-std-gloss80all queries_java.tsv cycle80_java_inset_gloss80.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss80all queries_c_fresh25.tsv cycle80_c_fresh25_gloss80.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss80all queries_c.tsv cycle80_c_inset_gloss80.log
echo ALL_DONE
