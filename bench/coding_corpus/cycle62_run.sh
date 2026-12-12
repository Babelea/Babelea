#!/bin/bash
# Cycle 62 eight-patch full mix: adopted set with C gloss61 remainder and
# Java reflect62 gloss (both adopted under the code-shaped short-token
# drop, SPEC 12.62), all other patches adopted forms (cycle61).
cd "$(dirname "$0")/../.." || exit 1
exec ./target/release/examples/coding_corpus_bench \
  bench/production3/statements.txt \
  "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts.tsv" \
  "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom.tsv" \
  "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust.tsv" \
  "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python.tsv" \
  "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go.tsv" \
  "coding-java-std-v21-ga=bench/coding_corpus/out-java-std/facts.tsv=bench/coding_corpus/queries_java.tsv" \
  "coding-cpp-stdlib-v20.1.0=bench/coding_corpus/out-cpp-stdlib/facts.tsv=bench/coding_corpus/queries_cpp.tsv" \
  "coding-c-musl-v1.2.5=bench/coding_corpus/out-c-musl/facts.tsv=bench/coding_corpus/queries_c.tsv"
