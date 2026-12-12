#!/bin/bash
# Cycle 74 pricing: java gloss74 (all/function/ssl), c gloss74
# (all/modern/legacy); sealed fresh + in-set each. SPEC 12.74.
# Note: cycle74_c_fresh13_base.log is re-run here because one
# fresh13 target (ns_t_mx) was already glossed in an earlier
# cycle; it was replaced with ns_t_dnskey and re-sealed before
# any variant was built.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh13.tsv cycle74_c_fresh13_base.log
run1 coding-java-std-v21-ga out-java-std-gloss74 queries_java_fresh23.tsv cycle74_java_fresh23_gloss74.log
run1 coding-java-std-v21-ga out-java-std-gloss74 queries_java.tsv cycle74_java_inset_gloss74.log
run1 coding-java-std-v21-ga out-java-std-gloss74function queries_java_fresh23.tsv cycle74_java_fresh23_gloss74function.log
run1 coding-java-std-v21-ga out-java-std-gloss74function queries_java.tsv cycle74_java_inset_gloss74function.log
run1 coding-java-std-v21-ga out-java-std-gloss74ssl queries_java_fresh23.tsv cycle74_java_fresh23_gloss74ssl.log
run1 coding-java-std-v21-ga out-java-std-gloss74ssl queries_java.tsv cycle74_java_inset_gloss74ssl.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss74 queries_c_fresh13.tsv cycle74_c_fresh13_gloss74.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss74 queries_c.tsv cycle74_c_inset_gloss74.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss74modern queries_c_fresh13.tsv cycle74_c_fresh13_gloss74modern.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss74modern queries_c.tsv cycle74_c_inset_gloss74modern.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss74legacy queries_c_fresh13.tsv cycle74_c_fresh13_gloss74legacy.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss74legacy queries_c.tsv cycle74_c_inset_gloss74legacy.log
echo ALL_DONE
