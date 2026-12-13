#!/bin/bash
# Cycle 81 Java gloss forms 2: annconst (23) is in-set flat,
# foreignlogin (27) flips alone 23 -> 19/24; price foreign
# (14) and login (13) separately on fresh40 + in-set.
# SPEC 12.81.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss81foreign queries_java_fresh40.tsv cycle81_java_fresh40_foreign.log
run1 coding-java-std-v21-ga out-java-std-gloss81foreign queries_java.tsv cycle81_java_inset_foreign.log
run1 coding-java-std-v21-ga out-java-std-gloss81login queries_java_fresh40.tsv cycle81_java_fresh40_login.log
run1 coding-java-std-v21-ga out-java-std-gloss81login queries_java.tsv cycle81_java_inset_login.log
echo ALL_DONE
