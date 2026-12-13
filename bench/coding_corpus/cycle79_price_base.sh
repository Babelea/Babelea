#!/bin/bash
# Cycle 79 base pricing: sealed fresh36 (java invoke+interfaces),
# c fresh23 (prctl), library fresh37/c24/cpp20, plus java/c
# in-set on adopted patches. SPEC 12.79.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh36.tsv cycle79_java_fresh36_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle79_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh23.tsv cycle79_c_fresh23_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle79_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh37.tsv cycle79_java_fresh37_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh24.tsv cycle79_c_fresh24_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh20.tsv cycle79_cpp_fresh20_base.log
echo ALL_DONE
