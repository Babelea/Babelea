#!/bin/bash
# Cycle 82 base pricing: sealed fresh42 (java spi/callback/
# module), c fresh29 (icmp6), library fresh43/c30/cpp23 at
# defaults, plus java/c in-set on adopted patches. SPEC 12.82.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh42.tsv cycle82_java_fresh42_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle82_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh29.tsv cycle82_c_fresh29_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle82_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh43.tsv cycle82_java_fresh43_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh30.tsv cycle82_c_fresh30_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh23.tsv cycle82_cpp_fresh23_base.log
echo ALL_DONE
