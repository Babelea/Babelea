#!/bin/bash
# Cycle 82 C icmp6 bounded forms: macro (106) / struct (18).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl-gloss82macro queries_c_fresh29.tsv cycle82_c_fresh29_macro.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss82macro queries_c.tsv cycle82_c_inset_macro.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss82struct queries_c_fresh29.tsv cycle82_c_fresh29_struct.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss82struct queries_c.tsv cycle82_c_inset_struct.log
echo ALL_DONE
