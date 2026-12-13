#!/bin/bash
# Cycle 85 gloss pricing: java spi+zone 17 (fresh46), c ip 104
# (fresh33), in-set each, base vs gloss forms. SPEC 12.85.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh46.tsv cycle85_java_fresh46_base.log
run1 coding-java-std-v21-ga out-java-std-gloss85all queries_java_fresh46.tsv cycle85_java_fresh46_gloss85all.log
run1 coding-java-std-v21-ga out-java-std-gloss85spi queries_java_fresh46.tsv cycle85_java_fresh46_gloss85spi.log
run1 coding-java-std-v21-ga out-java-std-gloss85zone queries_java_fresh46.tsv cycle85_java_fresh46_gloss85zone.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle85_java_inset_base.log
run1 coding-java-std-v21-ga out-java-std-gloss85all queries_java.tsv cycle85_java_inset_gloss85all.log
run1 coding-java-std-v21-ga out-java-std-gloss85spi queries_java.tsv cycle85_java_inset_gloss85spi.log
run1 coding-java-std-v21-ga out-java-std-gloss85zone queries_java.tsv cycle85_java_inset_gloss85zone.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh33.tsv cycle85_c_fresh33_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85all queries_c_fresh33.tsv cycle85_c_fresh33_gloss85all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85opt queries_c_fresh33.tsv cycle85_c_fresh33_gloss85opt.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85tos queries_c_fresh33.tsv cycle85_c_fresh33_gloss85tos.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85core queries_c_fresh33.tsv cycle85_c_fresh33_gloss85core.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle85_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85all queries_c.tsv cycle85_c_inset_gloss85all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85opt queries_c.tsv cycle85_c_inset_gloss85opt.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85tos queries_c.tsv cycle85_c_inset_gloss85tos.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss85core queries_c.tsv cycle85_c_inset_gloss85core.log
echo ALL_DONE
# Follow-up form priced interactively (logs alongside):
# java fresh46+inset gloss85all2 (anchored factory wording
# for SelectorProvider/AsynchronousChannelProvider, adopted
# form; first wording fresh46 6/8, all2 7/8, in-set flat).
