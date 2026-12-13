#!/bin/bash
# Cycle 88 gloss pricing: c net/if_arp 89 (fresh36),
# c sys/mman 84 (fresh37, chained on if_arp form), in-set
# each, base vs gloss forms. SPEC 12.88.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh36.tsv cycle88_c_fresh36_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88all queries_c_fresh36.tsv cycle88_c_fresh36_gloss88all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88hw queries_c_fresh36.tsv cycle88_c_fresh36_gloss88hw.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88rest queries_c_fresh36.tsv cycle88_c_fresh36_gloss88rest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle88_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88all queries_c.tsv cycle88_c_inset_gloss88all.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88all queries_c_fresh37.tsv cycle88_c_fresh37_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88mall queries_c_fresh37.tsv cycle88_c_fresh37_gloss88mall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88mmap queries_c_fresh37.tsv cycle88_c_fresh37_gloss88mmap.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88mrest queries_c_fresh37.tsv cycle88_c_fresh37_gloss88mrest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss88mall queries_c.tsv cycle88_c_inset_gloss88mall.log
echo ALL_DONE
