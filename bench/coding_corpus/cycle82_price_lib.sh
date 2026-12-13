#!/bin/bash
# Cycle 82 library pricing: seed-side title inheritance
# alpha 0.65/0.8 (code-shaped gated, default off) against
# default, sealed fresh43/c30/cpp23 over adopted gloss82
# patches; fresh32 java diagnostic only. SPEC 12.82.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"; grep -E "gold reach" "$C/$5" | head -3
}
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh43.tsv cycle82_java_fresh43_base_adopted.log
run1 "X=1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh30.tsv cycle82_c_fresh30_base_adopted.log
run1 "X=1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh23.tsv cycle82_cpp_fresh23_base_adopted.log
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle82_java_fresh32_base_diag.log
for form in "BABELEA_SEED_TITLE_ALPHA=0.65 stitle065" "BABELEA_SEED_TITLE_ALPHA=0.8 stitle080"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh43.tsv cycle82_java_fresh43_$2.log
  run1 "$1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh30.tsv cycle82_c_fresh30_$2.log
  run1 "$1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh23.tsv cycle82_cpp_fresh23_$2.log
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle82_java_fresh32_$2_diag.log
done
echo ALL_DONE
