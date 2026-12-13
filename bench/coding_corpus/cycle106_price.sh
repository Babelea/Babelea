#!/bin/bash
# Cycle 106 gloss pricing: c spawn 27 (fresh72),
# c sys/ttydefaults 27 (fresh73, chained on spawn all form),
# in-set each, base vs gloss forms. SPEC 12.106.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh72.tsv cycle106_c_fresh72_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106sall queries_c_fresh72.tsv cycle106_c_fresh72_gloss106sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106sflags queries_c_fresh72.tsv cycle106_c_fresh72_gloss106sflags.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106srest queries_c_fresh72.tsv cycle106_c_fresh72_gloss106srest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle106_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106sall queries_c.tsv cycle106_c_inset_gloss106sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106sall queries_c_fresh73.tsv cycle106_c_fresh73_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106tall queries_c_fresh73.tsv cycle106_c_fresh73_gloss106tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106tchars queries_c_fresh73.tsv cycle106_c_fresh73_gloss106tchars.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106trest queries_c_fresh73.tsv cycle106_c_fresh73_gloss106trest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss106tall queries_c.tsv cycle106_c_inset_gloss106tall.log
echo ALL_DONE
