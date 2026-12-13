#!/bin/bash
# Cycle 81 library pricing 2: purpose-score boost with
# signature-token purpose detection (prefix form missed
# dotted-package Java subjects, identical on Java sets).
# Sealed fresh41/c28/cpp22, fresh32 diagnostic. SPEC 12.81.
cd "$(dirname "$0")/../.." || exit 1
export PATH=$HOME/.cargo/bin:$PATH
cargo build --release --example coding_corpus_bench 2>&1 | tail -1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"; grep -E "gold reach" "$C/$5" | head -3
}
for form in "BABELEA_PURPOSE_SCORE_BOOST=1.15 pboost115t" "BABELEA_PURPOSE_SCORE_BOOST=1.3 pboost130t"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh41.tsv cycle81_java_fresh41_$2.log
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle81_java_fresh32_$2_diag.log
done
run1 "BABELEA_PURPOSE_SCORE_BOOST=1.3" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh28.tsv cycle81_c_fresh28_pboost130t.log
run1 "BABELEA_PURPOSE_SCORE_BOOST=1.3" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh22.tsv cycle81_cpp_fresh22_pboost130t.log
echo ALL_DONE
