#!/bin/bash
# Cycle 76 bounded forms 2: java util/conc/both noexc
# (anchored wording, exception subjects excluded), C
# inttypes anchored-noptr; sealed fresh + in-set. SPEC 12.76.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss76util-noexc queries_java_fresh28.tsv cycle76_java_fresh28_util-noexc.log
run1 coding-java-std-v21-ga out-java-std-gloss76util-noexc queries_java.tsv cycle76_java_inset_util-noexc.log
run1 coding-java-std-v21-ga out-java-std-gloss76conc-noexc queries_java_fresh29.tsv cycle76_java_fresh29_conc-noexc.log
run1 coding-java-std-v21-ga out-java-std-gloss76conc-noexc queries_java.tsv cycle76_java_inset_conc-noexc.log
run1 coding-java-std-v21-ga out-java-std-gloss76both-noexc queries_java.tsv cycle76_java_inset_both-noexc.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76anchored-noptr queries_c_fresh17.tsv cycle76_c_fresh17_anchored-noptr.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76anchored-noptr queries_c.tsv cycle76_c_inset_anchored-noptr.log
echo ALL_DONE
