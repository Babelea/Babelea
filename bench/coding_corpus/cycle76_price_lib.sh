#!/bin/bash
# Cycle 76 library pricing (coding-mix tax axes beyond
# candidate generation / saturation / floor scale): bridge
# subject alpha (seed scoring, default 0.65) at 0.75/0.55 and
# pack gain length exponent (pack order, default 0.25) at
# 0/0.5, on sealed fresh31/c18/cpp17 over the adopted gloss76
# patches; adopted base re-measured for java31/c18.
# SPEC 12.76.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() { # env patchname dir queries log
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"
  grep -E "gold reach" "$C/$5" | head -3
}
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh31.tsv cycle76_java_fresh31_base_adopted.log
run1 "X=1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh18.tsv cycle76_c_fresh18_base_adopted.log
for a in 0.75 0.55; do
  run1 "BABELEA_BRIDGE_SUBJECT_ALPHA=$a" coding-java-std-v21-ga out-java-std queries_java_fresh31.tsv cycle76_java_fresh31_bsa$a.log
  run1 "BABELEA_BRIDGE_SUBJECT_ALPHA=$a" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh18.tsv cycle76_c_fresh18_bsa$a.log
  run1 "BABELEA_BRIDGE_SUBJECT_ALPHA=$a" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh17.tsv cycle76_cpp_fresh17_bsa$a.log
done
for g in 0 0.5; do
  run1 "BABELEA_GAIN_ALPHA=$g" coding-java-std-v21-ga out-java-std queries_java_fresh31.tsv cycle76_java_fresh31_gain$g.log
  run1 "BABELEA_GAIN_ALPHA=$g" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh18.tsv cycle76_c_fresh18_gain$g.log
  run1 "BABELEA_GAIN_ALPHA=$g" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh17.tsv cycle76_cpp_fresh17_gain$g.log
done
echo ALL_DONE
