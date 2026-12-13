#!/bin/bash
# Cycle 85 Pi-side generation queue (SPEC 12.85): wait for the
# raw1000 runner (patch_prompts_next_tiered.jsonl ->
# patch_results_next.jsonl, 160 rows) to finish, then launch
# the frozen validator-retry generation (54 rows, sha256 in
# cycle84_retry_prep.log) with the identical reader contract
# (run_patch_reader_on_pi.py: gpt-oss-20b, reasoning_effort
# low, temperature 0, patient 429 sleep, EMPTY retained).
# Never runs concurrently with raw (quota competition); if raw
# ends short of 160 rows, logs and does not launch.
set -u
cd /home/luna/babelea-bench/swe27 || exit 1
LOG=patch_run_retry84_queue.log
echo "$(date -Is) queue watcher start" >> "$LOG"
while pgrep -f "run_patch_reader_on_pi.py patch_prompts_next_tiered.jsonl" > /dev/null; do
  sleep 60
done
rows=$(wc -l < patch_results_next.jsonl)
echo "$(date -Is) raw runner exited, results rows=$rows" >> "$LOG"
if [ "$rows" -ne 160 ]; then
  echo "$(date -Is) ABORT retry launch: raw rows != 160" >> "$LOG"
  exit 1
fi
sha=$(sha256sum patch_prompts_retry84.jsonl | cut -d' ' -f1)
echo "$(date -Is) retry prompts sha256=$sha" >> "$LOG"
if [ "$sha" != "037d90b96fab2d3c99aef3ca382163450211b8329d6aa31f0f80be4befb178fe" ]; then
  echo "$(date -Is) ABORT retry launch: prompts sha mismatch" >> "$LOG"
  exit 1
fi
echo "$(date -Is) launching validator-retry 54 rows" >> "$LOG"
exec /home/luna/BOT/venv/bin/python run_patch_reader_on_pi.py \
  patch_prompts_retry84.jsonl patch_results_retry84.jsonl \
  >> patch_run_retry84.log 2>&1
