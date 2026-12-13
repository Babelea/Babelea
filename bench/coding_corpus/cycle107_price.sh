#!/bin/bash
# Cycle 107 gloss pricing: c arpa/ftp 26 (fresh74),
# c fmtmsg 26 (fresh75, chained on ftp all form),
# in-set each, base vs gloss forms. SPEC 12.107.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh74.tsv cycle107_c_fresh74_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107aall queries_c_fresh74.tsv cycle107_c_fresh74_gloss107aall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107acodes queries_c_fresh74.tsv cycle107_c_fresh74_gloss107acodes.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107arest queries_c_fresh74.tsv cycle107_c_fresh74_gloss107arest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle107_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107aall queries_c.tsv cycle107_c_inset_gloss107aall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107aall queries_c_fresh75.tsv cycle107_c_fresh75_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107fall queries_c_fresh75.tsv cycle107_c_fresh75_gloss107fall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107fclass queries_c_fresh75.tsv cycle107_c_fresh75_gloss107fclass.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107frest queries_c_fresh75.tsv cycle107_c_fresh75_gloss107frest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107fall queries_c.tsv cycle107_c_inset_gloss107fall.log
# fmtmsg all form dropped in-set reach (null crowding); price partial forms in-set
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107fclass queries_c.tsv cycle107_c_inset_gloss107fclass.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss107frest queries_c.tsv cycle107_c_inset_gloss107frest.log
echo ALL_DONE
