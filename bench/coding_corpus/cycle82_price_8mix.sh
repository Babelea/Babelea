#!/bin/bash
# Cycle 82 eight-patch pricing: adopted gloss82 set at
# default, and seed title inheritance alpha 0.8.
cd "$(dirname "$0")/../.." || exit 1
bash bench/coding_corpus/cycle82_run.sh > bench/coding_corpus/cycle82_8mix_base.log 2>&1
echo done base; grep -E "gold reach|facts=" bench/coding_corpus/cycle82_8mix_base.log | tail -30
BABELEA_SEED_TITLE_ALPHA=0.8 bash bench/coding_corpus/cycle82_run.sh > bench/coding_corpus/cycle82_8mix_stitle080.log 2>&1
echo done stitle080; grep -E "gold reach|facts=" bench/coding_corpus/cycle82_8mix_stitle080.log | tail -30
echo ALL_DONE
