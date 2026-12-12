#!/bin/bash
# Cycle 72 base pricing: sealed fresh + in-set on adopted patches
# (java fresh20, c fresh10, ts fresh7). SPEC 12.72.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh20.tsv cycle72_java_fresh20_base.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle72_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh10.tsv cycle72_c_fresh10_base.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle72_c_inset_base.log
run1 coding-ts-es-v7.0.2 out-ts-es-alias queries_ts_fresh7.tsv cycle72_ts_fresh7_base.log
run1 coding-ts-es-v7.0.2 out-ts-es-alias queries_ts.tsv cycle72_ts_inset_base.log
echo ALL_DONE
