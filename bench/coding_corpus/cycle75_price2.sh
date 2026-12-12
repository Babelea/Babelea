#!/bin/bash
# Cycle 75 pricing round 2: reflect bounded forms on sealed
# fresh27 + in-set (base = spec-adopted Java), adopted C
# combine check (telnet + legacy NS_*) on fresh13/15 + in-set.
# SPEC 12.75.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-java-std-v21-ga out-java-std queries_java_fresh27.tsv cycle75_java_fresh27_base.log
run1 coding-java-std-v21-ga out-java-std-gloss75reflect-compound queries_java_fresh27.tsv cycle75_java_fresh27_reflect-compound.log
run1 coding-java-std-v21-ga out-java-std-gloss75reflect-compound queries_java.tsv cycle75_java_inset_reflect-compound.log
run1 coding-java-std-v21-ga out-java-std-gloss75reflect-anchored queries_java_fresh27.tsv cycle75_java_fresh27_reflect-anchored.log
run1 coding-java-std-v21-ga out-java-std-gloss75reflect-anchored queries_java.tsv cycle75_java_inset_reflect-anchored.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh13.tsv cycle75_c_fresh13_adopted.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh15.tsv cycle75_c_fresh15_adopted.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle75_c_inset_adopted.log
echo ALL_DONE
