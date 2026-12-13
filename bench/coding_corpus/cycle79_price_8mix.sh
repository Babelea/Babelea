#!/bin/bash
# Cycle 79 eight-patch pricing of subject saturation 0.7
# (sealed fresh37 java prod-mix 6/8 -> 7/8, c24/cpp20 reach
# flat): full 8mix with BABELEA_PACK_SUBJECT_SAT=0.7 against
# cycle79_8mix_base.log. SPEC 12.79.
cd "$(dirname "$0")/../.." || exit 1
BABELEA_PACK_SUBJECT_SAT=0.7 exec bash bench/coding_corpus/cycle79_run.sh
