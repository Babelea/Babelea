#!/bin/bash
# Cycle 100 gloss pricing: c sched 41 (fresh60),
# c netinet/icmp6 39 (fresh61, chained on sched all form), in-set
# each, base vs gloss forms. SPEC 12.100.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh60.tsv cycle100_c_fresh60_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100call queries_c_fresh60.tsv cycle100_c_fresh60_gloss100call.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100cclone queries_c_fresh60.tsv cycle100_c_fresh60_gloss100cclone.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100crest queries_c_fresh60.tsv cycle100_c_fresh60_gloss100crest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle100_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100call queries_c.tsv cycle100_c_inset_gloss100call.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100call queries_c_fresh61.tsv cycle100_c_fresh61_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100iall queries_c_fresh61.tsv cycle100_c_fresh61_gloss100iall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100ind queries_c_fresh61.tsv cycle100_c_fresh61_gloss100ind.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100irest queries_c_fresh61.tsv cycle100_c_fresh61_gloss100irest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss100iall queries_c.tsv cycle100_c_inset_gloss100iall.log
echo ALL_DONE
