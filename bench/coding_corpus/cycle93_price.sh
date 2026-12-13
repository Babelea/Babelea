#!/bin/bash
# Cycle 93 gloss pricing: c stdio 65 (fresh46),
# c scsi/sg 63 (fresh47, chained on stdio form), in-set
# each, base vs gloss forms. SPEC 12.93.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh46.tsv cycle93_c_fresh46_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93all queries_c_fresh46.tsv cycle93_c_fresh46_gloss93all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93fn queries_c_fresh46.tsv cycle93_c_fresh46_gloss93fn.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93rest queries_c_fresh46.tsv cycle93_c_fresh46_gloss93rest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle93_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93all queries_c.tsv cycle93_c_inset_gloss93all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93all queries_c_fresh47.tsv cycle93_c_fresh47_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93sall queries_c_fresh47.tsv cycle93_c_fresh47_gloss93sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93scmd queries_c_fresh47.tsv cycle93_c_fresh47_gloss93scmd.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93srest queries_c_fresh47.tsv cycle93_c_fresh47_gloss93srest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss93sall queries_c.tsv cycle93_c_inset_gloss93sall.log
echo ALL_DONE
