#!/bin/bash
# Cycle 72 pricing: java gloss72 (all/security/net), c gloss72,
# ts del72/stub72; sealed fresh + in-set each. SPEC 12.72.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss72 queries_java_fresh20.tsv cycle72_java_fresh20_gloss72.log
run1 coding-java-std-v21-ga out-java-std-gloss72 queries_java.tsv cycle72_java_inset_gloss72.log
run1 coding-java-std-v21-ga out-java-std-gloss72sec queries_java_fresh20.tsv cycle72_java_fresh20_gloss72sec.log
run1 coding-java-std-v21-ga out-java-std-gloss72sec queries_java.tsv cycle72_java_inset_gloss72sec.log
run1 coding-java-std-v21-ga out-java-std-gloss72net queries_java_fresh20.tsv cycle72_java_fresh20_gloss72net.log
run1 coding-java-std-v21-ga out-java-std-gloss72net queries_java.tsv cycle72_java_inset_gloss72net.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss72 queries_c_fresh10.tsv cycle72_c_fresh10_gloss72.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss72 queries_c.tsv cycle72_c_inset_gloss72.log
run1 coding-ts-es-v7.0.2 out-ts-es-del72 queries_ts_fresh7.tsv cycle72_ts_fresh7_del72.log
run1 coding-ts-es-v7.0.2 out-ts-es-del72 queries_ts.tsv cycle72_ts_inset_del72.log
run1 coding-ts-es-v7.0.2 out-ts-es-stub72 queries_ts_fresh7.tsv cycle72_ts_fresh7_stub72.log
run1 coding-ts-es-v7.0.2 out-ts-es-stub72 queries_ts.tsv cycle72_ts_inset_stub72.log
echo ALL_DONE
