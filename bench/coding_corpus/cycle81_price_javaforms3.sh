#!/bin/bash
# Cycle 81 Java gloss adopted-form pricing: annconstlogin
# (36 = annotation 12 + constant 11 + login 13; foreign 14
# flips in-set alone 23 -> 19/24 and is excluded) on sealed
# fresh40 + in-set. SPEC 12.81.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss81annconstlogin queries_java_fresh40.tsv cycle81_java_fresh40_annconstlogin.log
run1 coding-java-std-v21-ga out-java-std-gloss81annconstlogin queries_java.tsv cycle81_java_inset_annconstlogin.log
echo ALL_DONE
