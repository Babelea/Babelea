#!/bin/bash
# Cycle 42 diag runner: 7 adopted patches, old fresh = cycle-41
# sealed sets (diagnosis/selection), new fresh = cycle-42 sealed
# sets (confirmation read for the one chosen bridge variant).
cd "$(dirname "$0")/../.." || exit 1
exec ./target/release/examples/cycle42_diag coding bench/production3/statements.txt \
 "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts.tsv=bench/coding_corpus/queries_ts_fresh3.tsv=bench/coding_corpus/queries_ts_fresh4.tsv" \
 "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom.tsv=bench/coding_corpus/queries_dom_fresh4.tsv=bench/coding_corpus/queries_dom_fresh5.tsv" \
 "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust.tsv=bench/coding_corpus/queries_rust_fresh6.tsv=bench/coding_corpus/queries_rust_fresh7.tsv" \
 "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python.tsv=bench/coding_corpus/queries_python_fresh6.tsv=bench/coding_corpus/queries_python_fresh7.tsv" \
 "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go.tsv=bench/coding_corpus/queries_go_fresh6.tsv=bench/coding_corpus/queries_go_fresh7.tsv" \
 "coding-java-std-v21-ga=bench/coding_corpus/out-java-std/facts.tsv=bench/coding_corpus/queries_java.tsv=bench/coding_corpus/queries_java_fresh4.tsv=bench/coding_corpus/queries_java_fresh5.tsv" \
 "coding-cpp-stdlib-v20.1.0=bench/coding_corpus/out-cpp-stdlib/facts.tsv=bench/coding_corpus/queries_cpp.tsv=bench/coding_corpus/queries_cpp_fresh3.tsv=bench/coding_corpus/queries_cpp_fresh4.tsv"
