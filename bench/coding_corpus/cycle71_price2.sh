#!/bin/bash
# Cycle 71 pricing part 2: Java gloss71 bounded forms (lang-only,
# util-only) after the full 217 priced in-set -1. SPEC 12.71.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss71lang queries_java_fresh19.tsv cycle71_java_fresh19_gloss71lang.log
run1 coding-java-std-v21-ga out-java-std-gloss71lang queries_java.tsv cycle71_java_inset_gloss71lang.log
run1 coding-java-std-v21-ga out-java-std-gloss71util queries_java_fresh19.tsv cycle71_java_fresh19_gloss71util.log
run1 coding-java-std-v21-ga out-java-std-gloss71util queries_java.tsv cycle71_java_inset_gloss71util.log
echo ALL_DONE
