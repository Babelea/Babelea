#!/bin/bash
# Cycle 76 gloss pricing: util/conc/both anchored, channels-
# crypto, inttypes; sealed fresh + in-set each. SPEC 12.76.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss76util-anchored queries_java_fresh28.tsv cycle76_java_fresh28_util-anchored.log
run1 coding-java-std-v21-ga out-java-std-gloss76util-anchored queries_java.tsv cycle76_java_inset_util-anchored.log
run1 coding-java-std-v21-ga out-java-std-gloss76conc-anchored queries_java_fresh29.tsv cycle76_java_fresh29_conc-anchored.log
run1 coding-java-std-v21-ga out-java-std-gloss76conc-anchored queries_java.tsv cycle76_java_inset_conc-anchored.log
run1 coding-java-std-v21-ga out-java-std-gloss76both-anchored queries_java.tsv cycle76_java_inset_both-anchored.log
run1 coding-java-std-v21-ga out-java-std-gloss76channels-crypto queries_java_fresh30.tsv cycle76_java_fresh30_channels-crypto.log
run1 coding-java-std-v21-ga out-java-std-gloss76channels-crypto queries_java.tsv cycle76_java_inset_channels-crypto.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76 queries_c_fresh17.tsv cycle76_c_fresh17_gloss76.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76 queries_c.tsv cycle76_c_inset_gloss76.log
echo ALL_DONE
