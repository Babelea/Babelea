#!/bin/bash
# Cycle 87 gloss pricing: java small-package 10 (fresh48),
# c sys/ioctl 92 (fresh35), in-set each, base vs gloss forms.
# SPEC 12.87.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh48.tsv cycle87_java_fresh48_base.log
run1 coding-java-std-v21-ga out-java-std-gloss87all queries_java_fresh48.tsv cycle87_java_fresh48_gloss87all.log
run1 coding-java-std-v21-ga out-java-std-gloss87spi queries_java_fresh48.tsv cycle87_java_fresh48_gloss87spi.log
run1 coding-java-std-v21-ga out-java-std-gloss87rest queries_java_fresh48.tsv cycle87_java_fresh48_gloss87rest.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle87_java_inset_base.log
run1 coding-java-std-v21-ga out-java-std-gloss87all queries_java.tsv cycle87_java_inset_gloss87all.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh35.tsv cycle87_c_fresh35_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss87all queries_c_fresh35.tsv cycle87_c_fresh35_gloss87all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss87sioc queries_c_fresh35.tsv cycle87_c_fresh35_gloss87sioc.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss87rest queries_c_fresh35.tsv cycle87_c_fresh35_gloss87rest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle87_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss87all queries_c.tsv cycle87_c_inset_gloss87all.log
echo ALL_DONE
