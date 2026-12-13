#!/bin/bash
# Cycle 77 gloss pricing: java text+attribute (49), c fcntl
# (130); sealed fresh + in-set each. SPEC 12.77.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss77all queries_java_fresh32.tsv cycle77_java_fresh32_gloss77.log
run1 coding-java-std-v21-ga out-java-std-gloss77all queries_java.tsv cycle77_java_inset_gloss77.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss77all queries_c_fresh19.tsv cycle77_c_fresh19_gloss77.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss77all queries_c.tsv cycle77_c_inset_gloss77.log
echo ALL_DONE
