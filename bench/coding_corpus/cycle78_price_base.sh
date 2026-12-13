#!/bin/bash
# Cycle 78 base pricing: sealed fresh34 (java chrono+zip),
# c fresh21 (signal), library fresh35/c22/cpp19, plus java/c
# in-set on adopted patches. SPEC 12.78.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh34.tsv cycle78_java_fresh34_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle78_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh21.tsv cycle78_c_fresh21_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle78_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh35.tsv cycle78_java_fresh35_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh22.tsv cycle78_c_fresh22_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh19.tsv cycle78_cpp_fresh19_base.log
echo ALL_DONE
