#!/bin/bash
# Cycle 78 library pricing (coding-mix tax, pack budget
# allocation axis): per-subject / per-title pack caps
# BABELEA_PACK_SUBJECT_CAP / BABELEA_PACK_TITLE_CAP,
# code-shaped gated, on sealed fresh35/c22/cpp19 over
# adopted gloss78 patches; adopted base re-measured for
# java35/c22. Fresh32 runs are diagnostic only (already
# used in cycle 77: SimpleDateFormat/Collator miss).
# SPEC 12.78.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"
  grep -E "gold reach" "$C/$5" | head -3
}
run1 "X=1" coding-java-std-v21-ga out-java-std queries_java_fresh35.tsv cycle78_java_fresh35_base_adopted.log
run1 "X=1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh22.tsv cycle78_c_fresh22_base_adopted.log
for form in "BABELEA_PACK_SUBJECT_CAP=2 subj2" "BABELEA_PACK_TITLE_CAP=2 title2" "BABELEA_PACK_TITLE_CAP=3 title3"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh35.tsv cycle78_java_fresh35_$2.log
  run1 "$1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh22.tsv cycle78_c_fresh22_$2.log
  run1 "$1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh19.tsv cycle78_cpp_fresh19_$2.log
done
run1 "BABELEA_PACK_SUBJECT_CAP=2" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle78_java_fresh32_subj2_diag.log
run1 "BABELEA_PACK_TITLE_CAP=2" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle78_java_fresh32_title2_diag.log
echo ALL_DONE
