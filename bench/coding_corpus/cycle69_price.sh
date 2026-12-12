#!/bin/bash
# Cycle 69 pricing: C++ bare-deprecated template (fresh13 sealed,
# fresh12 recheck, in-set), Java time/stream class gloss 27
# (fresh15, in-set), Java io class gloss 81 incremental
# (fresh16, in-set). SPEC 12.69.
cd "$(dirname "$0")/../.." || exit 1
B=./target/release/examples/coding_corpus_bench
P=bench/production3/statements.txt
C=bench/coding_corpus
run1() { # $1 name $2 factsdir $3 queries $4 log
  $B $P "$1=$C/$2/facts.tsv=$C/$3" > "$C/$4" 2>&1
  echo "done $4"
}
CPP="coding-cpp-stdlib-v20.1.0"
JAVA="coding-java-std-v21-ga"
run1 $CPP out-cpp-stdlib-dep69 queries_cpp_fresh13.tsv cycle69_cpp_fresh13_dep69.log
run1 $CPP out-cpp-stdlib-dep69 queries_cpp_fresh12.tsv cycle69_cpp_fresh12_dep69.log
run1 $CPP out-cpp-stdlib-dep69 queries_cpp.tsv cycle69_cpp_inset_dep69.log
run1 $JAVA out-java-std-gloss69ts queries_java_fresh15.tsv cycle69_java_fresh15_gloss69.log
run1 $JAVA out-java-std-gloss69ts queries_java.tsv cycle69_java_inset_gloss69ts.log
run1 $JAVA out-java-std-gloss69 queries_java_fresh16.tsv cycle69_java_fresh16_gloss69.log
run1 $JAVA out-java-std-gloss69 queries_java.tsv cycle69_java_inset_gloss69.log
echo ALL_DONE
