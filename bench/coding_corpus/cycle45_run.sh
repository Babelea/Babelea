#!/bin/bash
# Cycle 45 C subject-convention pricing: 7-patch base control and
# 8-patch full mix (7 adopted + C variant) on in-set queries.
# Usage: cycle45_run.sh [base7|qual45|cowner45|bareattach]
# bareattach runs the bare C patch with BABELEA_BARE_ALIAS_ENTITY=1.
cd "$(dirname "$0")/../.." || exit 1
variant="${1:-base7}"
specs=(
 "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts.tsv"
 "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom.tsv"
 "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust.tsv"
 "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python.tsv"
 "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go.tsv"
 "coding-java-std-v21-ga=bench/coding_corpus/out-java-std/facts.tsv=bench/coding_corpus/queries_java.tsv"
 "coding-cpp-stdlib-v20.1.0=bench/coding_corpus/out-cpp-stdlib/facts.tsv=bench/coding_corpus/queries_cpp.tsv"
)
case "$variant" in
  base7) ;;
  qual45) specs+=("coding-c-musl-v1.2.5=bench/coding_corpus/out-c-musl-qual45/facts.tsv=bench/coding_corpus/queries_c.tsv") ;;
  cowner45) specs+=("coding-c-musl-v1.2.5=bench/coding_corpus/out-c-musl-cowner45/facts.tsv=bench/coding_corpus/queries_c.tsv") ;;
  bareattach)
    specs+=("coding-c-musl-v1.2.5=bench/coding_corpus/out-c-musl-bare44/facts.tsv=bench/coding_corpus/queries_c.tsv")
    export BABELEA_BARE_ALIAS_ENTITY=1 ;;
  *) echo "unknown variant $variant" >&2; exit 2 ;;
esac
exec ./target/release/examples/coding_corpus_bench \
  bench/production3/statements.txt "${specs[@]}"
