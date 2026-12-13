#!/bin/bash
# Cycle 77 library pricing (coding-mix tax, seed-diversity
# axis): per-subject seed cap BABELEA_SEED_SUBJECT_CAP at
# 2/4/8, code-shaped gated (ungated cap2 destroyed
# production 15/16 -> 7/16, log kept), on sealed
# fresh33/c20/cpp18 over adopted gloss77 patches; adopted
# base re-measured for java33/c20.
# SPEC 12.77.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"
  grep -E "gold reach" "$C/$5" | head -3
}
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh33.tsv cycle77_java_fresh33_base_adopted.log
run1 "X=1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh20.tsv cycle77_c_fresh20_base_adopted.log
for a in 2 4 8; do
  run1 "BABELEA_SEED_SUBJECT_CAP=$a" coding-java-std-v21-ga out-java-std queries_java_fresh33.tsv cycle77_java_fresh33_cap$a.log
  run1 "BABELEA_SEED_SUBJECT_CAP=$a" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh20.tsv cycle77_c_fresh20_cap$a.log
  run1 "BABELEA_SEED_SUBJECT_CAP=$a" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh18.tsv cycle77_cpp_fresh18_cap$a.log
done
echo ALL_DONE
