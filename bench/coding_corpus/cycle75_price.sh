#!/bin/bash
# Cycle 75 pricing: java gloss75 (all/spec/reflect), c gloss75
# telnet, nameser legacy split forms (t/ns/plain + unions);
# sealed fresh + in-set each. SPEC 12.75.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std-gloss75 queries_java_fresh25.tsv cycle75_java_fresh25_gloss75.log
run1 coding-java-std-v21-ga out-java-std-gloss75 queries_java.tsv cycle75_java_inset_gloss75.log
run1 coding-java-std-v21-ga out-java-std-gloss75spec queries_java_fresh25.tsv cycle75_java_fresh25_gloss75spec.log
run1 coding-java-std-v21-ga out-java-std-gloss75spec queries_java.tsv cycle75_java_inset_gloss75spec.log
run1 coding-java-std-v21-ga out-java-std-gloss75reflect queries_java_fresh25.tsv cycle75_java_fresh25_gloss75reflect.log
run1 coding-java-std-v21-ga out-java-std-gloss75reflect queries_java.tsv cycle75_java_inset_gloss75reflect.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss75 queries_c_fresh15.tsv cycle75_c_fresh15_gloss75.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss75 queries_c.tsv cycle75_c_inset_gloss75.log
for form in t ns plain t-ns t-plain ns-plain; do
  run1 coding-c-musl-v1.2.5 out-c-musl-gloss75legacy-$form queries_c_fresh13.tsv cycle75_c_fresh13_legacy-$form.log
  run1 coding-c-musl-v1.2.5 out-c-musl-gloss75legacy-$form queries_c.tsv cycle75_c_inset_legacy-$form.log
done
echo ALL_DONE
