#!/bin/bash
# Cycle 80 owner-companion pricing: BABELEA_PACK_OWNER_COMPANION
# 1.5/2.0 on sealed fresh39/c26/cpp21 (adopted gloss80 patches);
# fresh32 java runs are diagnostic only (already used cycles
# 77-79: SimpleDateFormat/Collator miss). SPEC 12.80.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"; grep -E "gold reach" "$C/$5" | head -3
}
for form in "BABELEA_PACK_OWNER_COMPANION=1.5 companion15" "BABELEA_PACK_OWNER_COMPANION=2 companion20"; do
  set -- $form
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh39.tsv cycle80_java_fresh39_$2.log
  run1 "$1" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh26.tsv cycle80_c_fresh26_$2.log
  run1 "$1" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh21.tsv cycle80_cpp_fresh21_$2.log
  run1 "$1" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle80_java_fresh32_$2_diag.log
done
echo ALL_DONE
