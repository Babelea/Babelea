#!/bin/bash
# Cycle 81 base pricing: sealed fresh40 (java foreign/login/
# annotation/constant), c fresh27 (unistd), library
# fresh41/c28/cpp22 at defaults, plus java/c in-set on adopted
# patches. SPEC 12.81.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh40.tsv cycle81_java_fresh40_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle81_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh27.tsv cycle81_c_fresh27_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle81_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh41.tsv cycle81_java_fresh41_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh28.tsv cycle81_c_fresh28_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh22.tsv cycle81_cpp_fresh22_base.log
echo ALL_DONE
