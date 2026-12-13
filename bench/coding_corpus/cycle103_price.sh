#!/bin/bash
# Cycle 103 gloss pricing: c math 34 (fresh66),
# c sys/shm 34 (fresh67, chained on math all form),
# in-set each, base vs gloss forms. SPEC 12.103.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh66.tsv cycle103_c_fresh66_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103mall queries_c_fresh66.tsv cycle103_c_fresh66_gloss103mall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103mconst queries_c_fresh66.tsv cycle103_c_fresh66_gloss103mconst.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103mrest queries_c_fresh66.tsv cycle103_c_fresh66_gloss103mrest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle103_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103mall queries_c.tsv cycle103_c_inset_gloss103mall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103mall queries_c_fresh67.tsv cycle103_c_fresh67_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103sall queries_c_fresh67.tsv cycle103_c_fresh67_gloss103sall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103sops queries_c_fresh67.tsv cycle103_c_fresh67_gloss103sops.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103srest queries_c_fresh67.tsv cycle103_c_fresh67_gloss103srest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss103sall queries_c.tsv cycle103_c_inset_gloss103sall.log
echo ALL_DONE
