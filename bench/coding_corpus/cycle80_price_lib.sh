#!/bin/bash
# Cycle 80 library pricing: subject saturation scale 0.6/0.8
# against adopted default 0.7, sealed fresh39/c26/cpp21 over
# adopted gloss80 patches. SPEC 12.80.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"; grep -E "gold reach" "$C/$5" | head -3
}
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh39.tsv cycle80_java_fresh39_base_adopted.log
run1 "X=1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh26.tsv cycle80_c_fresh26_base_adopted.log
run1 "X=1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh21.tsv cycle80_cpp_fresh21_base_adopted.log
for form in "BABELEA_PACK_SUBJECT_SAT=0.6 subjsat06" "BABELEA_PACK_SUBJECT_SAT=0.8 subjsat08"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh39.tsv cycle80_java_fresh39_$2.log
  run1 "$1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh26.tsv cycle80_c_fresh26_$2.log
  run1 "$1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh21.tsv cycle80_cpp_fresh21_$2.log
done
echo ALL_DONE
