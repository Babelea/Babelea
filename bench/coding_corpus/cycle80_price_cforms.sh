#!/bin/bash
# Cycle 80 C scsi bounded forms after all-form in-set flip
# (24/24 -> 23/24 alone): cmd / typeioctl, fresh25 + in-set.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl-gloss80cmd queries_c_fresh25.tsv cycle80_c_fresh25_cmd.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss80cmd queries_c.tsv cycle80_c_inset_cmd.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss80typeioctl queries_c_fresh25.tsv cycle80_c_fresh25_typeioctl.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss80typeioctl queries_c.tsv cycle80_c_inset_typeioctl.log
echo ALL_DONE
