#!/bin/bash
# Cycle 40 diag runner: 7 adopted patches, old fresh (cycle39 sets;
# DOM = queries_dom_fresh2) + cycle-40 sealed new fresh.
cd "$(dirname "$0")/../.." || exit 1
exec ./target/release/examples/cycle40_diag coding bench/production3/statements.txt \
 "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts.tsv=bench/coding_corpus/queries_ts_fresh.tsv=bench/coding_corpus/queries_ts_fresh2.tsv" \
 "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom.tsv=bench/coding_corpus/queries_dom_fresh2.tsv=bench/coding_corpus/queries_dom_fresh3.tsv" \
 "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust.tsv=bench/coding_corpus/queries_rust_fresh4.tsv=bench/coding_corpus/queries_rust_fresh5.tsv" \
 "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python.tsv=bench/coding_corpus/queries_python_fresh4.tsv=bench/coding_corpus/queries_python_fresh5.tsv" \
 "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go.tsv=bench/coding_corpus/queries_go_fresh4.tsv=bench/coding_corpus/queries_go_fresh5.tsv" \
 "coding-java-std-v21-ga=bench/coding_corpus/out-java-std/facts.tsv=bench/coding_corpus/queries_java.tsv=bench/coding_corpus/queries_java_fresh2.tsv=bench/coding_corpus/queries_java_fresh3.tsv" \
 "coding-cpp-stdlib-v20.1.0=bench/coding_corpus/out-cpp-stdlib/facts.tsv=bench/coding_corpus/queries_cpp.tsv=bench/coding_corpus/queries_cpp_fresh.tsv=bench/coding_corpus/queries_cpp_fresh2.tsv"
