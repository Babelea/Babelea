#!/bin/bash
# Cycle 84 gloss pricing: java foreign 14 (fresh45), c mtio 105
# (fresh32), in-set each, base vs gloss forms. SPEC 12.84.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh45.tsv cycle84_java_fresh45_base.log
run1 coding-java-std-v21-ga out-java-std-gloss84all queries_java_fresh45.tsv cycle84_java_fresh45_gloss84all.log
run1 coding-java-std-v21-ga out-java-std-gloss84core queries_java_fresh45.tsv cycle84_java_fresh45_gloss84core.log
run1 coding-java-std-v21-ga out-java-std-gloss84layout queries_java_fresh45.tsv cycle84_java_fresh45_gloss84layout.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle84_java_inset_base.log
run1 coding-java-std-v21-ga out-java-std-gloss84all queries_java.tsv cycle84_java_inset_gloss84all.log
run1 coding-java-std-v21-ga out-java-std-gloss84core queries_java.tsv cycle84_java_inset_gloss84core.log
run1 coding-java-std-v21-ga out-java-std-gloss84layout queries_java.tsv cycle84_java_inset_gloss84layout.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh32.tsv cycle84_c_fresh32_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss84all queries_c_fresh32.tsv cycle84_c_fresh32_gloss84all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss84ops queries_c_fresh32.tsv cycle84_c_fresh32_gloss84ops.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle84_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss84all queries_c.tsv cycle84_c_inset_gloss84all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss84ops queries_c.tsv cycle84_c_inset_gloss84ops.log
echo ALL_DONE
# Follow-up forms priced interactively (logs alongside):
# java inset gloss84Arena / gloss84Linker (single-subject;
# Linker alone flips in-set 23/24 -> 19/24), fresh45+inset
# gloss84nolinker (13 of 14), fresh45+inset gloss84all2
# (anchored Linker wording, adopted form).
