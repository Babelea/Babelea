#!/bin/bash
# Cycle 46 C purpose-surface pricing: eight-patch full mix with
# the adopted C patch (base8) or the purpose46 variant
# (purpose46); C queries in-set by default, fresh2 as second arg.
# Usage: cycle46_run.sh [base8|purpose46] [inset|fresh2]
cd "$(dirname "$0")/../.." || exit 1
variant="${1:-base8}"
cq="bench/coding_corpus/queries_c.tsv"
if [ "${2:-inset}" = "fresh2" ]; then
  cq="bench/coding_corpus/queries_c_fresh2.tsv"
fi
cfacts="bench/coding_corpus/out-c-musl/facts.tsv"
if [ "$variant" = "purpose46" ]; then
  cfacts="bench/coding_corpus/out-c-musl-purpose46/facts.tsv"
elif [ "$variant" != "base8" ]; then
  echo "unknown variant $variant" >&2; exit 2
fi
exec ./target/release/examples/coding_corpus_bench \
  bench/production3/statements.txt \
  "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts.tsv" \
  "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom.tsv" \
  "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust.tsv" \
  "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python.tsv" \
  "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go.tsv" \
  "coding-java-std-v21-ga=bench/coding_corpus/out-java-std/facts.tsv=bench/coding_corpus/queries_java.tsv" \
  "coding-cpp-stdlib-v20.1.0=bench/coding_corpus/out-cpp-stdlib/facts.tsv=bench/coding_corpus/queries_cpp.tsv" \
  "coding-c-musl-v1.2.5=$cfacts=$cq"
