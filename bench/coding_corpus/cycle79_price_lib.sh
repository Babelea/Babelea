#!/bin/bash
# Cycle 79 library pricing (coding-mix tax / sibling-package
# band): subject saturation BABELEA_PACK_SUBJECT_SAT and
# container/package saturation BABELEA_PACK_PKG_SAT,
# code-shaped gated, on sealed fresh37/c24/cpp20 over adopted
# gloss79 patches. Fresh32 runs are diagnostic only (already
# used in cycle 77: SimpleDateFormat/Collator miss).
# SPEC 12.79.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"
  grep -E "gold reach" "$C/$5" | head -3
}
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh37.tsv cycle79_java_fresh37_base_adopted.log
run1 "X=1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh24.tsv cycle79_c_fresh24_base_adopted.log
for form in "BABELEA_PACK_SUBJECT_SAT=0.5 subjsat05" "BABELEA_PACK_SUBJECT_SAT=0.7 subjsat07" "BABELEA_PACK_PKG_SAT=0.9 pkgsat09"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh37.tsv cycle79_java_fresh37_$2.log
  run1 "$1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh24.tsv cycle79_c_fresh24_$2.log
  run1 "$1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh20.tsv cycle79_cpp_fresh20_$2.log
done
run1 "BABELEA_PACK_SUBJECT_SAT=0.5" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle79_java_fresh32_subjsat05_diag.log
run1 "BABELEA_PACK_PKG_SAT=0.9" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle79_java_fresh32_pkgsat09_diag.log
echo ALL_DONE
