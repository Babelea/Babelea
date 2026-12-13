#!/bin/bash
# Cycle 83 gloss pricing: java 43 (fresh44), c if_ether 112
# (fresh31), in-set each, base vs gloss. SPEC 12.83.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh44.tsv cycle83_java_fresh44_base.log
run1 coding-java-std-v21-ga out-java-std-gloss83all queries_java_fresh44.tsv cycle83_java_fresh44_gloss83.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle83_java_inset_base.log
run1 coding-java-std-v21-ga out-java-std-gloss83all queries_java.tsv cycle83_java_inset_gloss83.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh31.tsv cycle83_c_fresh31_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss83all queries_c_fresh31.tsv cycle83_c_fresh31_gloss83.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle83_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss83all queries_c.tsv cycle83_c_inset_gloss83.log
echo ALL_DONE
