#!/bin/bash
# Cycle 94 gloss pricing: c stdint 61 (fresh48),
# c langinfo 60 (fresh49, chained on stdint form), in-set
# each, base vs gloss forms. SPEC 12.94.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh48.tsv cycle94_c_fresh48_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94all queries_c_fresh48.tsv cycle94_c_fresh48_gloss94all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94type queries_c_fresh48.tsv cycle94_c_fresh48_gloss94type.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94lim queries_c_fresh48.tsv cycle94_c_fresh48_gloss94lim.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle94_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94all queries_c.tsv cycle94_c_inset_gloss94all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94all queries_c_fresh49.tsv cycle94_c_fresh49_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94lall queries_c_fresh49.tsv cycle94_c_fresh49_gloss94lall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94ldaymon queries_c_fresh49.tsv cycle94_c_fresh49_gloss94ldaymon.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94lrest queries_c_fresh49.tsv cycle94_c_fresh49_gloss94lrest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss94lall queries_c.tsv cycle94_c_inset_gloss94lall.log
echo ALL_DONE
