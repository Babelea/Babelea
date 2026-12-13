#!/bin/bash
# Cycle 76 base pricing: sealed fresh28/29/30 (java util /
# concurrent / channels+crypto), c fresh17 (inttypes), library
# fresh31/c18/cpp17, plus java/c in-set on adopted patches.
# SPEC 12.76.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh28.tsv cycle76_java_fresh28_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh29.tsv cycle76_java_fresh29_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh30.tsv cycle76_java_fresh30_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle76_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh17.tsv cycle76_c_fresh17_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle76_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh31.tsv cycle76_java_fresh31_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh18.tsv cycle76_c_fresh18_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh17.tsv cycle76_cpp_fresh17_base.log
echo ALL_DONE
