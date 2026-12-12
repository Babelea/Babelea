#!/bin/bash
# Cycle 47 eight-patch full mix: swap Java purpose47 and/or C
# covgloss47 into the adopted eight-patch set.
# Usage: cycle47_run.sh [java|c|both]
cd "$(dirname "$0")/../.." || exit 1
javafacts="bench/coding_corpus/out-java-std/facts.tsv"
cfacts="bench/coding_corpus/out-c-musl/facts.tsv"
case "${1:-both}" in
  java) javafacts="bench/coding_corpus/out-java-std-purpose47/facts.tsv" ;;
  c) cfacts="bench/coding_corpus/out-c-musl-covgloss47/facts.tsv" ;;
  both)
    javafacts="bench/coding_corpus/out-java-std-purpose47/facts.tsv"
    cfacts="bench/coding_corpus/out-c-musl-covgloss47/facts.tsv" ;;
  *) echo "unknown variant $1" >&2; exit 2 ;;
esac
exec ./target/release/examples/coding_corpus_bench \
  bench/production3/statements.txt \
  "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts.tsv" \
  "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom.tsv" \
  "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust.tsv" \
  "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python.tsv" \
  "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go.tsv" \
  "coding-java-std-v21-ga=$javafacts=bench/coding_corpus/queries_java.tsv" \
  "coding-cpp-stdlib-v20.1.0=bench/coding_corpus/out-cpp-stdlib/facts.tsv=bench/coding_corpus/queries_cpp.tsv" \
  "coding-c-musl-v1.2.5=$cfacts=bench/coding_corpus/queries_c.tsv"
