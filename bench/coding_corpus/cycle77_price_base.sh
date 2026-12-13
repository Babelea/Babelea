#!/bin/bash
# Cycle 77 base pricing: sealed fresh32 (java text+attribute),
# c fresh19 (fcntl), library fresh33/c20/cpp18, plus java/c
# in-set on adopted patches. SPEC 12.77.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle77_java_fresh32_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle77_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh19.tsv cycle77_c_fresh19_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle77_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh33.tsv cycle77_java_fresh33_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh20.tsv cycle77_c_fresh20_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh18.tsv cycle77_cpp_fresh18_base.log
echo ALL_DONE
