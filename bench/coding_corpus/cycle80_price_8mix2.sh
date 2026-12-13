#!/bin/bash
# Cycle 80 eight-patch pricing, remaining forms after a runtime
# restart interrupted cycle80_price_8mix.sh during the
# subjsat06 full-mix (base complete: alone 172, coding-mix
# 152, full-mix 153). SPEC 12.80.
cd "$(dirname "$0")/../.." || exit 1
BABELEA_PACK_SUBJECT_SAT=0.6 bash bench/coding_corpus/cycle80_run.sh > bench/coding_corpus/cycle80_8mix_subjsat06.log 2>&1
echo done subjsat06
BABELEA_PACK_OWNER_COMPANION=1.5 bash bench/coding_corpus/cycle80_run.sh > bench/coding_corpus/cycle80_8mix_companion15c.log 2>&1
echo done companion15c
echo ALL_DONE
