#!/bin/bash
# Cycle 79 gloss pricing: java invoke+interfaces (38), c prctl
# (136); sealed fresh + in-set each. SPEC 12.79.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss79all queries_java_fresh36.tsv cycle79_java_fresh36_gloss79.log
run1 coding-java-std-v21-ga out-java-std-gloss79all queries_java.tsv cycle79_java_inset_gloss79.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss79all queries_c_fresh23.tsv cycle79_c_fresh23_gloss79.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss79all queries_c.tsv cycle79_c_inset_gloss79.log
echo ALL_DONE
