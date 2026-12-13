#!/bin/bash
# Cycle 95 gloss pricing: c netdb 60 (fresh50),
# c limits 58 (fresh51, chained on netdb form), in-set
# each, base vs gloss forms. SPEC 12.95.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"; grep -E "gold reach" "$C/$4" | head -3
}
run1 coding-c-musl-v1.2.5 out-c-musl queries_c_fresh50.tsv cycle95_c_fresh50_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95nall queries_c_fresh50.tsv cycle95_c_fresh50_gloss95nall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95nmacro queries_c_fresh50.tsv cycle95_c_fresh50_gloss95nmacro.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95nrest queries_c_fresh50.tsv cycle95_c_fresh50_gloss95nrest.log
run1 coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle95_c_inset_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95nall queries_c.tsv cycle95_c_inset_gloss95nall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95nall queries_c_fresh51.tsv cycle95_c_fresh51_base.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95lall queries_c_fresh51.tsv cycle95_c_fresh51_gloss95lall.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95ltype queries_c_fresh51.tsv cycle95_c_fresh51_gloss95ltype.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95lsys queries_c_fresh51.tsv cycle95_c_fresh51_gloss95lsys.log
run1 coding-c-musl-v1.2.5 out-c-musl-gloss95lall queries_c.tsv cycle95_c_inset_gloss95lall.log
echo ALL_DONE
