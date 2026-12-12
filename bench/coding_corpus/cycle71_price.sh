#!/bin/bash
# Cycle 71 pricing: java gloss71 (fresh19, in-set), c gloss71
# (fresh9, in-set), python alias71/stub71 (fresh20, in-set),
# plus same-condition base in-set runs. SPEC 12.71.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -m2 "gold reach" "$C/$4"
}
run1 coding-java-std-v21-ga out-java-std-gloss71 queries_java_fresh19.tsv cycle71_java_fresh19_gloss71.log
run1 coding-java-std-v21-ga out-java-std-gloss71 queries_java.tsv cycle71_java_inset_gloss71.log
run1 coding-java-std-v21-ga out-java-std queries_java.tsv cycle71_java_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss71 queries_c_fresh9.tsv cycle71_c_fresh9_gloss71.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss71 queries_c.tsv cycle71_c_inset_gloss71.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle71_c_inset_base.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-alias71 queries_python_fresh20.tsv cycle71_python_fresh20_alias71.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-alias71 queries_python.tsv cycle71_python_inset_alias71.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-stub71 queries_python_fresh20.tsv cycle71_python_fresh20_stub71.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-stub71 queries_python.tsv cycle71_python_inset_stub71.log
run1 coding-python-stdlib-v3.12 out-python-stdlib queries_python.tsv cycle71_python_inset_base.log
echo ALL_DONE
