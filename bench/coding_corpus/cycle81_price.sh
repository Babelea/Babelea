#!/bin/bash
# Cycle 81 gloss pricing: java foreign+login+annotation+
# constant (50), c unistd (117); sealed fresh + in-set each.
# SPEC 12.81.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss81all queries_java_fresh40.tsv cycle81_java_fresh40_gloss81.log
run1 coding-java-std-v21-ga out-java-std-gloss81all queries_java.tsv cycle81_java_inset_gloss81.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss81all queries_c_fresh27.tsv cycle81_c_fresh27_gloss81.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss81all queries_c.tsv cycle81_c_inset_gloss81.log
echo ALL_DONE
