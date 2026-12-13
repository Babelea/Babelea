#!/bin/bash
# Cycle 76 bounded forms: java util/conc/both compound
# (anchored wording), C inttypes pri/scn split + anchored
# wording; sealed fresh + in-set each. SPEC 12.76.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss76util-compound queries_java_fresh28.tsv cycle76_java_fresh28_util-compound.log
run1 coding-java-std-v21-ga out-java-std-gloss76util-compound queries_java.tsv cycle76_java_inset_util-compound.log
run1 coding-java-std-v21-ga out-java-std-gloss76conc-compound queries_java_fresh29.tsv cycle76_java_fresh29_conc-compound.log
run1 coding-java-std-v21-ga out-java-std-gloss76conc-compound queries_java.tsv cycle76_java_inset_conc-compound.log
run1 coding-java-std-v21-ga out-java-std-gloss76both-compound queries_java.tsv cycle76_java_inset_both-compound.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76pri queries_c_fresh17.tsv cycle76_c_fresh17_pri.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76pri queries_c.tsv cycle76_c_inset_pri.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76scn queries_c_fresh17.tsv cycle76_c_fresh17_scn.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76scn queries_c.tsv cycle76_c_inset_scn.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76anchored queries_c_fresh17.tsv cycle76_c_fresh17_anchored.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss76anchored queries_c.tsv cycle76_c_inset_anchored.log
echo ALL_DONE
