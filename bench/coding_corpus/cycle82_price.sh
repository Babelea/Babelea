#!/bin/bash
# Cycle 82 gloss pricing: java spi+callback+module (29),
# c icmp6 (124); sealed fresh + in-set each. SPEC 12.82.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss82all queries_java_fresh42.tsv cycle82_java_fresh42_gloss82.log
run1 coding-java-std-v21-ga out-java-std-gloss82all queries_java.tsv cycle82_java_inset_gloss82.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss82all queries_c_fresh29.tsv cycle82_c_fresh29_gloss82.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss82all queries_c.tsv cycle82_c_inset_gloss82.log
echo ALL_DONE
