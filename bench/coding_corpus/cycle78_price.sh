#!/bin/bash
# Cycle 78 gloss pricing: java chrono+zip (42), c signal
# (119); sealed fresh + in-set each. SPEC 12.78.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss78all queries_java_fresh34.tsv cycle78_java_fresh34_gloss78.log
run1 coding-java-std-v21-ga out-java-std-gloss78all queries_java.tsv cycle78_java_inset_gloss78.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss78all queries_c_fresh21.tsv cycle78_c_fresh21_gloss78.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss78all queries_c.tsv cycle78_c_inset_gloss78.log
echo ALL_DONE
