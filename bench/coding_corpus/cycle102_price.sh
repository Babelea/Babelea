#!/bin/bash
# Cycle 102 gloss pricing: c netpacket/packet 35 (fresh64),
# c sys/personality 35 (fresh65, chained on packet all form),
# in-set each, base vs gloss forms. SPEC 12.102.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh64.tsv cycle102_c_fresh64_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102pall queries_c_fresh64.tsv cycle102_c_fresh64_gloss102pall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102ptype queries_c_fresh64.tsv cycle102_c_fresh64_gloss102ptype.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102prest queries_c_fresh64.tsv cycle102_c_fresh64_gloss102prest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle102_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102pall queries_c.tsv cycle102_c_inset_gloss102pall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102pall queries_c_fresh65.tsv cycle102_c_fresh65_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102sall queries_c_fresh65.tsv cycle102_c_fresh65_gloss102sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102sper queries_c_fresh65.tsv cycle102_c_fresh65_gloss102sper.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102srest queries_c_fresh65.tsv cycle102_c_fresh65_gloss102srest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss102sall queries_c.tsv cycle102_c_inset_gloss102sall.log
echo ALL_DONE
