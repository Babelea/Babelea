#!/bin/bash
# Cycle 109 gloss pricing: c netinet/igmp 24 (fresh78),
# c values 24 (fresh79, chained on igmp all form),
# in-set each, base vs gloss forms. SPEC 12.109.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh78.tsv cycle109_c_fresh78_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109iall queries_c_fresh78.tsv cycle109_c_fresh78_gloss109iall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109imsgs queries_c_fresh78.tsv cycle109_c_fresh78_gloss109imsgs.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109irest queries_c_fresh78.tsv cycle109_c_fresh78_gloss109irest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle109_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109iall queries_c.tsv cycle109_c_inset_gloss109iall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109iall queries_c_fresh79.tsv cycle109_c_fresh79_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109vall queries_c_fresh79.tsv cycle109_c_fresh79_gloss109vall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109vbits queries_c_fresh79.tsv cycle109_c_fresh79_gloss109vbits.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109vrest queries_c_fresh79.tsv cycle109_c_fresh79_gloss109vrest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109vall queries_c.tsv cycle109_c_inset_gloss109vall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109vbits queries_c.tsv cycle109_c_inset_gloss109vbits.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss109vrest queries_c.tsv cycle109_c_inset_gloss109vrest.log
echo ALL_DONE
