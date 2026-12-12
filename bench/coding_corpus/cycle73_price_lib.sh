#!/bin/bash
# Cycle 73 library pricing: purpose-saturation keying forms
# (base / BABELEA_PURPOSE_SAT=full / =subject) on sealed fresh
# cpp14/c12/java22 + in-set cpp/c/java. SPEC 12.73.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() { # form patchname dir queries log
  if [ "$1" = base ]; then
    $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  else
    BABELEA_PURPOSE_SAT=$1 $B $P "$2=$C/$3/facts.tsv=$C/$4" > "$C/$5" 2>&1
  fi
  echo "done $5"
  grep -E "gold reach" "$C/$5" | head -3
}
for form in base full subject; do
  run1 $form coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp_fresh14.tsv cycle73_cpp_fresh14_$form.log
  run1 $form coding-c-musl-v1.2.5 out-c-musl queries_c_fresh12.tsv cycle73_c_fresh12_$form.log
  run1 $form coding-java-std-v21-ga out-java-std queries_java_fresh22.tsv cycle73_java_fresh22_$form.log
done
for form in full subject; do
  run1 $form coding-cpp-stdlib-v20.1.0 out-cpp-stdlib queries_cpp.tsv cycle73_cpp_inset_$form.log
  run1 $form coding-c-musl-v1.2.5 out-c-musl queries_c.tsv cycle73_c_inset_$form.log
  run1 $form coding-java-std-v21-ga out-java-std queries_java.tsv cycle73_java_inset_$form.log
done
echo ALL_DONE
