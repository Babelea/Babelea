#!/bin/bash
# Cycle 79 library pricing, remaining forms after a runtime
# restart interrupted cycle79_price_lib.sh mid-run (subjsat05
# rows complete; java subjsat07 partial, rerun here).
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
for form in "BABELEA_PACK_SUBJECT_SAT=0.7 subjsat07" "BABELEA_PACK_PKG_SAT=0.9 pkgsat09"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh37.tsv cycle79_java_fresh37_$2.log
  run1 "$1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh24.tsv cycle79_c_fresh24_$2.log
  run1 "$1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh20.tsv cycle79_cpp_fresh20_$2.log
done
run1 "BABELEA_PACK_SUBJECT_SAT=0.5" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle79_java_fresh32_subjsat05_diag.log
run1 "BABELEA_PACK_PKG_SAT=0.9" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle79_java_fresh32_pkgsat09_diag.log
echo ALL_DONE
