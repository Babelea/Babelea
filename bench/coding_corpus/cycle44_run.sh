#!/bin/bash
# Cycle 44 name-split pricing runner: old fresh = cycle-42
# sealed sets, new fresh = cycle-44 sealed sets
# (cycle44_fresh_seal.log, sealed before variant generation).
# Usage: cycle44_run.sh [base|ts|dom|rust|python|go|cpp|all]
# A language argument swaps only that patch for its
# out-*-split44 pricing artifact (cycle41_split_alias.py form);
# "all" swaps every non-Java patch. Java already carries the
# split aliases (adopted cycle 41) and is the unchanged control.
# Harness is cycle43_diag with the adopted-defaults base variant
# only; the priced change is the patch file, not the library.
cd "$(dirname "$0")/../.." || exit 1
variant="${1:-base}"
ts=bench/coding_corpus/out-ts-es-alias/facts.tsv
dom=bench/coding_corpus/out-ts-dom-alias/facts.tsv
rust=bench/coding_corpus/out-rust-std/facts.tsv
python=bench/coding_corpus/out-python-stdlib/facts.tsv
go=bench/coding_corpus/out-go-std/facts.tsv
cpp=bench/coding_corpus/out-cpp-stdlib/facts.tsv
case "$variant" in
  base) ;;
  ts) ts=bench/coding_corpus/out-ts-es-split44/facts.tsv ;;
  dom) dom=bench/coding_corpus/out-ts-dom-split44/facts.tsv ;;
  rust) rust=bench/coding_corpus/out-rust-std-split44/facts.tsv ;;
  python) python=bench/coding_corpus/out-python-stdlib-split44/facts.tsv ;;
  go) go=bench/coding_corpus/out-go-std-split44/facts.tsv ;;
  cpp) cpp=bench/coding_corpus/out-cpp-stdlib-split44/facts.tsv ;;
  all)
    ts=bench/coding_corpus/out-ts-es-split44/facts.tsv
    dom=bench/coding_corpus/out-ts-dom-split44/facts.tsv
    rust=bench/coding_corpus/out-rust-std-split44/facts.tsv
    python=bench/coding_corpus/out-python-stdlib-split44/facts.tsv
    go=bench/coding_corpus/out-go-std-split44/facts.tsv
    cpp=bench/coding_corpus/out-cpp-stdlib-split44/facts.tsv
    ;;
  *) echo "unknown variant $variant" >&2; exit 2 ;;
esac
C43_VARIANTS=base exec ./target/release/examples/cycle43_diag coding bench/production3/statements.txt \
 "coding-ts-es-v7.0.2=$ts=bench/coding_corpus/queries_ts.tsv=bench/coding_corpus/queries_ts_fresh4.tsv=bench/coding_corpus/queries_ts_fresh5.tsv" \
 "coding-ts-dom-v7.0.2=$dom=bench/coding_corpus/queries_dom.tsv=bench/coding_corpus/queries_dom_fresh5.tsv=bench/coding_corpus/queries_dom_fresh6.tsv" \
 "coding-rust-std-v1.100.1=$rust=bench/coding_corpus/queries_rust.tsv=bench/coding_corpus/queries_rust_fresh7.tsv=bench/coding_corpus/queries_rust_fresh8.tsv" \
 "coding-python-stdlib-v3.12=$python=bench/coding_corpus/queries_python.tsv=bench/coding_corpus/queries_python_fresh7.tsv=bench/coding_corpus/queries_python_fresh8.tsv" \
 "coding-go-std-v1.27.5=$go=bench/coding_corpus/queries_go.tsv=bench/coding_corpus/queries_go_fresh7.tsv=bench/coding_corpus/queries_go_fresh8.tsv" \
 "coding-java-std-v21-ga=bench/coding_corpus/out-java-std/facts.tsv=bench/coding_corpus/queries_java.tsv=bench/coding_corpus/queries_java_fresh5.tsv=bench/coding_corpus/queries_java_fresh6.tsv" \
 "coding-cpp-stdlib-v20.1.0=$cpp=bench/coding_corpus/queries_cpp.tsv=bench/coding_corpus/queries_cpp_fresh4.tsv=bench/coding_corpus/queries_cpp_fresh5.tsv"
