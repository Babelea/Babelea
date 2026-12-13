#!/bin/bash
# Cycle 104 gloss pricing: c threads 33 (fresh68),
# c dirent 29 (fresh69, chained on threads all form),
# in-set each, base vs gloss forms. SPEC 12.104.
# Run before adopting into out-c-musl (base = pre-adoption).
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh68.tsv cycle104_c_fresh68_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104tall queries_c_fresh68.tsv cycle104_c_fresh68_gloss104tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104tthrd queries_c_fresh68.tsv cycle104_c_fresh68_gloss104tthrd.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104trest queries_c_fresh68.tsv cycle104_c_fresh68_gloss104trest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle104_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104tall queries_c.tsv cycle104_c_inset_gloss104tall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104tall queries_c_fresh69.tsv cycle104_c_fresh69_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104dall queries_c_fresh69.tsv cycle104_c_fresh69_gloss104dall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104dtypes queries_c_fresh69.tsv cycle104_c_fresh69_gloss104dtypes.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104drest queries_c_fresh69.tsv cycle104_c_fresh69_gloss104drest.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss104dall queries_c.tsv cycle104_c_inset_gloss104dall.log
echo ALL_DONE
