#!/bin/bash
# Cycle 80 eight-patch pricing: adopted gloss80 set at default
# (subject saturation 0.7), subject saturation 0.6, and owner
# companion 1.5 capitalised-stem form. SPEC 12.80.
cd "$(dirname "$0")/../.." || exit 1
bash bench/coding_corpus/cycle80_run.sh > bench/coding_corpus/cycle80_8mix_base.log 2>&1
echo done base; grep -E "gold reach|facts=" bench/coding_corpus/cycle80_8mix_base.log | tail -30
BABELEA_PACK_SUBJECT_SAT=0.6 bash bench/coding_corpus/cycle80_run.sh > bench/coding_corpus/cycle80_8mix_subjsat06.log 2>&1
echo done subjsat06; grep -E "gold reach|facts=" bench/coding_corpus/cycle80_8mix_subjsat06.log | tail -30
BABELEA_PACK_OWNER_COMPANION=1.5 bash bench/coding_corpus/cycle80_run.sh > bench/coding_corpus/cycle80_8mix_companion15c.log 2>&1
echo done companion15c; grep -E "gold reach|facts=" bench/coding_corpus/cycle80_8mix_companion15c.log | tail -30
echo ALL_DONE
