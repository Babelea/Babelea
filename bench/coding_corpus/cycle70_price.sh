#!/bin/bash
# Cycle 70 pricing: rust bare70 (fresh12, in-set), ts bare70
# (fresh6, in-set), python dedup70 / dedup70all (fresh19, in-set).
# SPEC 12.70.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
  grep -m2 "gold reach" "$C/$4"
}
run1 coding-rust-std-v1.100.1 out-rust-std-bare70 queries_rust_fresh12.tsv cycle70_rust_fresh12_bare70.log
run1 coding-rust-std-v1.100.1 out-rust-std-bare70 queries_rust.tsv cycle70_rust_inset_bare70.log
run1 coding-ts-es-v7.0.2 out-ts-es-bare70 queries_ts_fresh6.tsv cycle70_ts_fresh6_bare70.log
run1 coding-ts-es-v7.0.2 out-ts-es-bare70 queries_ts.tsv cycle70_ts_inset_bare70.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-dedup70 queries_python_fresh19.tsv cycle70_python_fresh19_dedup70.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-dedup70 queries_python.tsv cycle70_python_inset_dedup70.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-dedup70all queries_python_fresh19.tsv cycle70_python_fresh19_dedup70all.log
run1 coding-python-stdlib-v3.12 out-python-stdlib-dedup70all queries_python.tsv cycle70_python_inset_dedup70all.log
echo ALL_DONE
