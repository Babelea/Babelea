#!/bin/bash
# Cycle 41 diag runner: 7 adopted patches, prev fresh (cycle-40
# sealed sets) + cycle-41 sealed new fresh. SPLIT=1 swaps the
# Java/C++ facts for the name-split alias variant.
cd "$(dirname "$0")/../.." || exit 1
JAVA=bench/coding_corpus/out-java-std/facts.tsv
CPP=bench/coding_corpus/out-cpp-stdlib/facts.tsv
if [ "$SPLIT" = "1" ]; then
  JAVA=bench/coding_corpus/out-java-std-split/facts.tsv
  CPP=bench/coding_corpus/out-cpp-stdlib-split/facts.tsv
fi
if [ "$SPLIT" = "java" ]; then
  JAVA=bench/coding_corpus/out-java-std-split/facts.tsv
fi
exec ./target/release/examples/cycle41_diag coding bench/production3/statements.txt \
 "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts.tsv=bench/coding_corpus/queries_ts_fresh2.tsv=bench/coding_corpus/queries_ts_fresh3.tsv" \
 "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom.tsv=bench/coding_corpus/queries_dom_fresh3.tsv=bench/coding_corpus/queries_dom_fresh4.tsv" \
 "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust.tsv=bench/coding_corpus/queries_rust_fresh5.tsv=bench/coding_corpus/queries_rust_fresh6.tsv" \
 "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python.tsv=bench/coding_corpus/queries_python_fresh5.tsv=bench/coding_corpus/queries_python_fresh6.tsv" \
 "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go.tsv=bench/coding_corpus/queries_go_fresh5.tsv=bench/coding_corpus/queries_go_fresh6.tsv" \
 "coding-java-std-v21-ga=$JAVA=bench/coding_corpus/queries_java.tsv=bench/coding_corpus/queries_java_fresh3.tsv=bench/coding_corpus/queries_java_fresh4.tsv" \
 "coding-cpp-stdlib-v20.1.0=$CPP=bench/coding_corpus/queries_cpp.tsv=bench/coding_corpus/queries_cpp_fresh2.tsv=bench/coding_corpus/queries_cpp_fresh3.tsv"
