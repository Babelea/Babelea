#!/bin/bash
# Cycle 73 base pricing: sealed fresh + in-set on adopted patches
# (java fresh21, c fresh11). SPEC 12.73.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh21.tsv cycle73_java_fresh21_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle73_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh11.tsv cycle73_c_fresh11_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle73_c_inset_base.log
echo ALL_DONE
