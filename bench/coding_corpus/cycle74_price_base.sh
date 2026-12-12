#!/bin/bash
# Cycle 74 base pricing: sealed fresh + in-set on adopted patches
# (java fresh23, c fresh13) and library fresh (java24/c14/cpp15).
# SPEC 12.74.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh23.tsv cycle74_java_fresh23_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle74_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh13.tsv cycle74_c_fresh13_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle74_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh24.tsv cycle74_java_fresh24_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh14.tsv cycle74_c_fresh14_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh15.tsv cycle74_cpp_fresh15_base.log
echo ALL_DONE
