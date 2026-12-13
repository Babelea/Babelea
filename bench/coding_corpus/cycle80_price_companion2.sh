#!/bin/bash
# Cycle 80 owner-companion floor-exempt form pricing:
# BABELEA_PACK_OWNER_COMPANION=1.5 with the relative-floor
# exemption (gain-only form priced identical, see
# cycle80_price_companion.sh logs). Sealed fresh39/c26/cpp21;
# fresh32 java diagnostic only. SPEC 12.80.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() {
  env $1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  echo "done $5"; grep -E "gold reach" "$C/$5" | head -3
}
run1 "BABELEA_PACK_OWNER_COMPANION=1.5" coding-java-std-v21-ga out-java-std queries_java_fresh39.tsv cycle80_java_fresh39_companion15x.log
run1 "BABELEA_PACK_OWNER_COMPANION=1.5" coding-c-musl-v1.2.5 out-c-musl queries_c_fresh26.tsv cycle80_c_fresh26_companion15x.log
run1 "BABELEA_PACK_OWNER_COMPANION=1.5" coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh21.tsv cycle80_cpp_fresh21_companion15x.log
run1 "BABELEA_PACK_OWNER_COMPANION=1.5" coding-java-std-v21-ga out-java-std queries_java_fresh32.tsv cycle80_java_fresh32_companion15x_diag.log
echo ALL_DONE
