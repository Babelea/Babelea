#!/bin/bash
# Cycle 81 library pricing: purpose-score boost 1.15/1.3
# (code-shaped gated, pre-floor) against default off, sealed
# fresh41/c28/cpp22 over adopted gloss81 patches; fresh32
# java diagnostic only. SPEC 12.81.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"; grep -E "gold reach" "$C/$5" | head -3
}
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh41.tsv cycle81_java_fresh41_base_adopted.log
run1 "X=1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh28.tsv cycle81_c_fresh28_base_adopted.log
run1 "X=1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh22.tsv cycle81_cpp_fresh22_base_adopted.log
for form in "BABELEA_PURPOSE_SCORE_BOOST=1.15 pboost115" "BABELEA_PURPOSE_SCORE_BOOST=1.3 pboost130"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh41.tsv cycle81_java_fresh41_$2.log
  run1 "$1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh28.tsv cycle81_c_fresh28_$2.log
  run1 "$1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh22.tsv cycle81_cpp_fresh22_$2.log
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle81_java_fresh32_$2_diag.log
done
echo ALL_DONE
