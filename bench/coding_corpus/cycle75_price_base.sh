#!/bin/bash
# Cycle 75 base pricing: sealed fresh + in-set on adopted patches
# (java fresh25, c fresh15) and library fresh (java26/c16/cpp16).
# SPEC 12.75.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh25.tsv cycle75_java_fresh25_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle75_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh15.tsv cycle75_c_fresh15_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle75_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh13.tsv cycle75_c_fresh13_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh26.tsv cycle75_java_fresh26_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh16.tsv cycle75_c_fresh16_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh16.tsv cycle75_cpp_fresh16_base.log
echo ALL_DONE
