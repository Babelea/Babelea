#!/bin/bash
# Cycle 99 gloss pricing: c sys/resource 46 (fresh58),
# c scsi/scsi 45 (fresh59, chained on resource all form), in-set
# each, base vs gloss forms. SPEC 12.99.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh58.tsv cycle99_c_fresh58_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99rall queries_c_fresh58.tsv cycle99_c_fresh58_gloss99rall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99rlim queries_c_fresh58.tsv cycle99_c_fresh58_gloss99rlim.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99rrest queries_c_fresh58.tsv cycle99_c_fresh58_gloss99rrest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle99_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99rall queries_c.tsv cycle99_c_inset_gloss99rall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99rall queries_c_fresh59.tsv cycle99_c_fresh59_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99sall queries_c_fresh59.tsv cycle99_c_fresh59_gloss99sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99sstat queries_c_fresh59.tsv cycle99_c_fresh59_gloss99sstat.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99srest queries_c_fresh59.tsv cycle99_c_fresh59_gloss99srest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss99sall queries_c.tsv cycle99_c_inset_gloss99sall.log
echo ALL_DONE
