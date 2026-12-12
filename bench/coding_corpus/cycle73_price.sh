#!/bin/bash
# Cycle 73 pricing: java gloss73 (all/cert/nio), c gloss73;
# sealed fresh + in-set each. SPEC 12.73.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss73 queries_java_fresh21.tsv cycle73_java_fresh21_gloss73.log
run1 coding-java-std-v21-ga out-java-std-gloss73 queries_java.tsv cycle73_java_inset_gloss73.log
run1 coding-java-std-v21-ga out-java-std-gloss73cert queries_java_fresh21.tsv cycle73_java_fresh21_gloss73cert.log
run1 coding-java-std-v21-ga out-java-std-gloss73cert queries_java.tsv cycle73_java_inset_gloss73cert.log
run1 coding-java-std-v21-ga out-java-std-gloss73nio queries_java_fresh21.tsv cycle73_java_fresh21_gloss73nio.log
run1 coding-java-std-v21-ga out-java-std-gloss73nio queries_java.tsv cycle73_java_inset_gloss73nio.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss73 queries_c_fresh11.tsv cycle73_c_fresh11_gloss73.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss73 queries_c.tsv cycle73_c_inset_gloss73.log
echo ALL_DONE
