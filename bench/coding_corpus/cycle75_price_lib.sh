#!/bin/bash
# Cycle 75 library pricing: source-pack saturation forms
# (BABELEA_PACK_SAT 0.9 / 0.85 / 0.8 vs base 1.0) on sealed
# fresh java26/c16/cpp16, then eight-patch mixes at each scale
# on the adopted gloss75 forms. SPEC 12.75.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() { # scale patchname dir queries log
  BABELEA_PACK_SAT=$1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"
  grep -E "gold reach" "$C/$5" | head -3
}
for scale in 0.9 0.85 0.8; do
  run1 $scale coding-java-std-v21-ga out-java-std queries_java_fresh26.tsv cycle75_java_fresh26_packsat$scale.log
  run1 $scale coding-c-musl-v1.2.5 out-c-musl queries_c_fresh16.tsv cycle75_c_fresh16_packsat$scale.log
  run1 $scale coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh16.tsv cycle75_cpp_fresh16_packsat$scale.log
done
echo ALL_DONE
