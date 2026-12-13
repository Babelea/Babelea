#!/bin/bash
# Cycle 105 invariants: cargo test, atomizer tests, probe,
# production gate, Japanese gate. SPEC 12.105.
cd "$(dirname "$0")/../.." || exit 1
export PATH=$HOME/.cargo/bin:$PATH
cargo test --release > bench/coding_corpus/cycle105_cargo_test.log 2>&1
echo "cargo_test exit=$?"; grep -E "test result" bench/coding_corpus/cycle105_cargo_test.log
python3 -m unittest tools.test_py_atomize -v > bench/coding_corpus/cycle105_atomizer_test.log 2>&1
echo "atomizer exit=$?"; tail -3 bench/coding_corpus/cycle105_atomizer_test.log
cargo build --release --example probe --example production_gate --example japanese_gate 2>&1 | tail -1
./target/release/examples/probe > bench/coding_corpus/cycle105_probe.log 2>&1
echo "probe exit=$?"; cat bench/coding_corpus/cycle105_probe.log
./target/release/examples/production_gate bench/production3/statements.txt > bench/coding_corpus/cycle105_production_gate.log 2>&1
echo "prod_gate exit=$?"; tail -2 bench/coding_corpus/cycle105_production_gate.log
./target/release/examples/japanese_gate bench/production3/statements.txt bench/production3/aliases.jsonl > bench/coding_corpus/cycle105_japanese_gate.log 2>&1
echo "ja_gate exit=$?"; grep -E "^== JA" bench/coding_corpus/cycle105_japanese_gate.log
for f in probe production_gate japanese_gate; do
  if cmp -s bench/coding_corpus/cycle104_$f.log bench/coding_corpus/cycle105_$f.log; then echo "$f byte-identical to cycle104"; else echo "$f DIFFERS from cycle104"; fi
done
echo ALL_DONE
