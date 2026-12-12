#!/bin/bash
# Cycle 68 pricing: C++ recovered-header coverage/gloss (fresh12 +
# in-set), CAND_K=128 sealed fresh validation (8 languages x 4,
# alone/coding-mix/full-mix/prod/removal via the 8-patch bench),
# CAND_K gates. SPEC 12.68.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
CPP="coding-cpp-stdlib-v20.1.0"
run1() { # $1 facts dir, $2 queries, $3 log
  $B $P "$CPP=bench/coding_corpus/$1/facts.tsv=bench/coding_corpus/$2" > "bench/coding_corpus/$3" 2>&1
  echo "done $3"
}
run1 out-cpp-stdlib queries_cpp_fresh12.tsv cycle68_cpp_fresh12_base.log
run1 out-cpp-stdlib-cov68 queries_cpp_fresh12.tsv cycle68_cpp_fresh12_cov68.log
run1 out-cpp-stdlib-gloss68 queries_cpp_fresh12.tsv cycle68_cpp_fresh12_gloss68.log
run1 out-cpp-stdlib-cov68 queries_cpp.tsv cycle68_cpp_inset_cov68.log
run1 out-cpp-stdlib-gloss68 queries_cpp.tsv cycle68_cpp_inset_gloss68.log

mix() { # $1 cand_k, $2 log
  CAND_K=$1 $B $P \
    "coding-ts-es-v7.0.2=bench/coding_corpus/out-ts-es-alias/facts.tsv=bench/coding_corpus/queries_ts_candk68.tsv" \
    "coding-ts-dom-v7.0.2=bench/coding_corpus/out-ts-dom-alias/facts.tsv=bench/coding_corpus/queries_dom_candk68.tsv" \
    "coding-rust-std-v1.100.1=bench/coding_corpus/out-rust-std/facts.tsv=bench/coding_corpus/queries_rust_candk68.tsv" \
    "coding-python-stdlib-v3.12=bench/coding_corpus/out-python-stdlib/facts.tsv=bench/coding_corpus/queries_python_candk68.tsv" \
    "coding-go-std-v1.27.5=bench/coding_corpus/out-go-std/facts.tsv=bench/coding_corpus/queries_go_candk68.tsv" \
    "coding-java-std-v21-ga=bench/coding_corpus/out-java-std/facts.tsv=bench/coding_corpus/queries_java_candk68.tsv" \
    "coding-cpp-stdlib-v20.1.0=bench/coding_corpus/out-cpp-stdlib/facts.tsv=bench/coding_corpus/queries_cpp_candk68.tsv" \
    "coding-c-musl-v1.2.5=bench/coding_corpus/out-c-musl/facts.tsv=bench/coding_corpus/queries_c_candk68.tsv" \
    > "bench/coding_corpus/$2" 2>&1
  echo "done $2"
}
mix 64 cycle68_candk_fresh_k64.log
mix 128 cycle68_candk_fresh_k128.log

# CAND_K gates (bench-side env, default 64) + invariants at 64.
CAND_K=128 ./target/release/examples/japanese_gate bench/production3/statements.txt bench/production3/aliases.jsonl > bench/coding_corpus/cycle68_japanese_gate_cand128.log 2>&1; echo done ja128
CAND_K=128 ./target/release/examples/production_gate bench/production3/statements.txt > bench/coding_corpus/cycle68_production_gate_cand128.log 2>&1; echo done en128
./target/release/examples/japanese_gate bench/production3/statements.txt bench/production3/aliases.jsonl > bench/coding_corpus/cycle68_japanese_gate.log 2>&1; echo done ja64
./target/release/examples/production_gate bench/production3/statements.txt > bench/coding_corpus/cycle68_production_gate.log 2>&1; echo done en64
./target/release/examples/probe > bench/coding_corpus/cycle68_probe.log 2>&1; echo done probe
echo ALL_DONE
