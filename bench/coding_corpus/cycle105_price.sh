#!/bin/bash
# Cycle 105 gloss pricing: c float 28 (fresh70),
# c sys/inotify 28 (fresh71, chained on float all form),
# in-set each, base vs gloss forms. SPEC 12.105.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh70.tsv cycle105_c_fresh70_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105fall queries_c_fresh70.tsv cycle105_c_fresh70_gloss105fall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105fflt queries_c_fresh70.tsv cycle105_c_fresh70_gloss105fflt.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105frest queries_c_fresh70.tsv cycle105_c_fresh70_gloss105frest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle105_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105fall queries_c.tsv cycle105_c_inset_gloss105fall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105fall queries_c_fresh71.tsv cycle105_c_fresh71_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105iall queries_c_fresh71.tsv cycle105_c_fresh71_gloss105iall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105ievents queries_c_fresh71.tsv cycle105_c_fresh71_gloss105ievents.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105irest queries_c_fresh71.tsv cycle105_c_fresh71_gloss105irest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss105iall queries_c.tsv cycle105_c_inset_gloss105iall.log
echo ALL_DONE
