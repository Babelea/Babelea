#!/bin/bash
# Cycle 86 gloss pricing: java small-package 21 (fresh47),
# c ip_icmp 99 (fresh34), in-set each, base vs gloss forms.
# SPEC 12.86.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh47.tsv cycle86_java_fresh47_base.log
run1 coding-java-std-v21-ga out-java-std-gloss86all queries_java_fresh47.tsv cycle86_java_fresh47_gloss86all.log
run1 coding-java-std-v21-ga out-java-std-gloss86math queries_java_fresh47.tsv cycle86_java_fresh47_gloss86math.log
run1 coding-java-std-v21-ga out-java-std-gloss86regex queries_java_fresh47.tsv cycle86_java_fresh47_gloss86regex.log
run1 coding-java-std-v21-ga out-java-std-gloss86crypto queries_java_fresh47.tsv cycle86_java_fresh47_gloss86crypto.log
run1 coding-java-std-v21-ga out-java-std-gloss86rest queries_java_fresh47.tsv cycle86_java_fresh47_gloss86rest.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle86_java_inset_base.log
run1 coding-java-std-v21-ga out-java-std-gloss86all queries_java.tsv cycle86_java_inset_gloss86all.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh34.tsv cycle86_c_fresh34_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss86all queries_c_fresh34.tsv cycle86_c_fresh34_gloss86all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss86types queries_c_fresh34.tsv cycle86_c_fresh34_gloss86types.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss86codes queries_c_fresh34.tsv cycle86_c_fresh34_gloss86codes.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss86fields queries_c_fresh34.tsv cycle86_c_fresh34_gloss86fields.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle86_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss86all queries_c.tsv cycle86_c_inset_gloss86all.log
echo ALL_DONE
