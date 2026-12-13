#!/bin/bash
# Cycle 92 gloss pricing: c stdlib 66 (fresh44),
# c resolv 65 (fresh45, chained on stdlib form), in-set
# each, base vs gloss forms. SPEC 12.92.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh44.tsv cycle92_c_fresh44_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92all queries_c_fresh44.tsv cycle92_c_fresh44_gloss92all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92fn queries_c_fresh44.tsv cycle92_c_fresh44_gloss92fn.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92rest queries_c_fresh44.tsv cycle92_c_fresh44_gloss92rest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle92_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92all queries_c.tsv cycle92_c_inset_gloss92all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92all queries_c_fresh45.tsv cycle92_c_fresh45_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92rall queries_c_fresh45.tsv cycle92_c_fresh45_gloss92rall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92rfn queries_c_fresh45.tsv cycle92_c_fresh45_gloss92rfn.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92ropt queries_c_fresh45.tsv cycle92_c_fresh45_gloss92ropt.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss92rall queries_c.tsv cycle92_c_inset_gloss92rall.log
echo ALL_DONE
