#!/bin/bash
# Cycle 80 base pricing: sealed fresh38 (java temporal+crypto.spec),
# c fresh25 (scsi), library fresh39/c26/cpp21 at default subject
# saturation 0.7, plus java/c in-set on adopted patches. SPEC 12.80.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh38.tsv cycle80_java_fresh38_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle80_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh25.tsv cycle80_c_fresh25_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle80_c_inset_base.log
run1 coding-java-std-v21-ga out-java-std queries_java_fresh39.tsv cycle80_java_fresh39_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh26.tsv cycle80_c_fresh26_base.log
run1 coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh21.tsv cycle80_cpp_fresh21_base.log
echo ALL_DONE
