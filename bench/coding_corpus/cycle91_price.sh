#!/bin/bash
# Cycle 91 gloss pricing: c stropts 73 (fresh42),
# c sys/fanotify 69 (fresh43, chained on stropts form), in-set
# each, base vs gloss forms. SPEC 12.91.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh42.tsv cycle91_c_fresh42_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91all queries_c_fresh42.tsv cycle91_c_fresh42_gloss91all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91cmd queries_c_fresh42.tsv cycle91_c_fresh42_gloss91cmd.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91rest queries_c_fresh42.tsv cycle91_c_fresh42_gloss91rest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle91_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91all queries_c.tsv cycle91_c_inset_gloss91all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91all queries_c_fresh43.tsv cycle91_c_fresh43_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91fall queries_c_fresh43.tsv cycle91_c_fresh43_gloss91fall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91fev queries_c_fresh43.tsv cycle91_c_fresh43_gloss91fev.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91frest queries_c_fresh43.tsv cycle91_c_fresh43_gloss91frest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss91fall queries_c.tsv cycle91_c_inset_gloss91fall.log
echo ALL_DONE
