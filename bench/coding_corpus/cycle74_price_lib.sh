#!/bin/bash
# Cycle 74 library pricing: floor-scale forms (BABELEA_FLOOR_SCALE
# 0.9 / 0.8 vs base 1.0) on sealed fresh java24/c14/cpp15, then
# eight-patch mixes at scale 1.0 and 0.9 on the adopted gloss74
# Java + gloss74-modern C forms. SPEC 12.74.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() { # scale patchname dir queries log
  BABELEA_FLOOR_SCALE=$1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"
  grep -E "gold reach" "$C/$5" | head -3
}
for scale in 0.9 0.8; do
  run1 $scale coding-java-std-v21-ga out-java-std queries_java_fresh24.tsv cycle74_java_fresh24_floor$scale.log
  run1 $scale coding-c-musl-v1.2.5 out-c-musl queries_c_fresh14.tsv cycle74_c_fresh14_floor$scale.log
  run1 $scale coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh15.tsv cycle74_cpp_fresh15_floor$scale.log
done
bash $C/cycle74_run.sh > $C/cycle74_8mix_base.log 2>&1
echo "done cycle74_8mix_base.log"
grep -E "gold reach" $C/cycle74_8mix_base.log | tail -20
BABELEA_FLOOR_SCALE=0.9 bash $C/cycle74_run.sh > $C/cycle74_8mix_floor0.9.log 2>&1
echo "done cycle74_8mix_floor0.9.log"
grep -E "gold reach" $C/cycle74_8mix_floor0.9.log | tail -20
echo ALL_DONE
