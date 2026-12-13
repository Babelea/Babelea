#!/bin/bash
# Cycle 81 eight-patch pricing: adopted gloss81 set at
# default, and purpose-score boost 1.15 (token form).
# SPEC 12.81.
cd "$(dirname "$0")/../.." || exit 1
bash bench/coding_corpus/cycle81_run.sh > bench/coding_corpus/cycle81_8mix_base.log 2>&1
echo done base; grep -E "gold reach|facts=" bench/coding_corpus/cycle81_8mix_base.log | tail -30
BABELEA_PURPOSE_SCORE_BOOST=1.15 bash bench/coding_corpus/cycle81_run.sh > bench/coding_corpus/cycle81_8mix_pboost115t.log 2>&1
echo done pboost115t; grep -E "gold reach|facts=" bench/coding_corpus/cycle81_8mix_pboost115t.log | tail -30
echo ALL_DONE
