"""Cycle-9 pack-level sweep (SPEC §12.9), no reader calls.

Two measurements on the recorded cycle-8 / fix-extension attempts:

1. Stage-boundary reserve sweep: the five multi stage-2 repack
   jobs exactly as cycle 8 built them (recorded stage-1 code +
   stage-1 error), under BABELEA_RESERVE_FRACTION x
   BABELEA_RESERVE_FLOOR. Reported per setting: stage-2 gold
   functions present (of 7 across the 5 tasks), stage-1 gold
   retained, pack facts/tokens, and noise facts (mentioning a
   qv_* function outside the task's gold set).

2. Spec-source retention: every fix-extension err stage-1 attempt
   (10) plus the cycle-8 fix stage-1 attempts (5, all passing)
   repacked as a hypothetical stage 2, old form (state = reader
   code + error) vs cycle-9 form (repack-fix: broken code as
   spec text). Reported: pack identity, gold presence, size.

Usage: python3 sweep_cycle9.py
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from fix_extension_tasks import FIX_EXTENSION_TASKS  # noqa: E402
from run_coding_bench import build_packs  # noqa: E402

ALL = {t.id: t for t in TASKS + FIX_EXTENSION_TASKS}


def load(name):
    return [json.loads(l) for l in (HERE / name).read_text().splitlines()
            if l.strip()]


def noise_facts(task, pack_text):
    gold = set(task.gold_stage1 + task.gold_stage2)
    n = 0
    for line in pack_text.splitlines():
        names = set(re.findall(r"qv_[a-z_]+", line))
        if names and not names & gold:
            n += 1
    return n


def gold_present(task, names, pack_text):
    return [g for g in names if g in pack_text]


def main():
    cycle8 = {r["task"]: r for r in load("results_cycle8.jsonl")}
    multi = [t for t in TASKS if t.category == "multi"]
    requests = []
    for t in multi:
        r = cycle8[t.id]
        requests.append([t.id, "repack", t.stage1_request,
                         t.stage2_request, r["stage1_code"],
                         r["stage1_error"]])

    print("== reserve sweep: multi stage-2 jobs (recorded cycle-8 state) ==")
    print(f"{'frac':>5} {'floor':>5} {'gold2':>6} {'gold1':>6} "
          f"{'facts':>6} {'tok':>5} {'noise':>6}  per-task gold2")
    for frac in [0.0, 0.15, 0.20, 0.25, 0.35, 0.5]:
        for floor in [0.55, 0.50, 0.45, 0.40, 0.35, 0.25]:
            if frac == 0.0 and floor != 0.55:
                continue
            os.environ["BABELEA_RESERVE_FRACTION"] = str(frac)
            os.environ["BABELEA_RESERVE_FLOOR"] = str(floor)
            packs = build_packs(requests)
            g2 = sum(len(gold_present(t, t.gold_stage2,
                                      packs[t.id]["pack_text"]))
                     for t in multi)
            g2_tot = sum(len(t.gold_stage2) for t in multi)
            g1 = sum(len(gold_present(t, t.gold_stage1,
                                      packs[t.id]["pack_text"]))
                     for t in multi)
            g1_tot = sum(len(t.gold_stage1) for t in multi)
            facts = sum(packs[t.id]["fact_count"] for t in multi)
            tok = sum(packs[t.id]["pack_tokens"] for t in multi)
            noise = sum(noise_facts(t, packs[t.id]["pack_text"])
                        for t in multi)
            per = " ".join(
                f"{t.id.split('-')[1]}:"
                f"{len(gold_present(t, t.gold_stage2, packs[t.id]['pack_text']))}"
                f"/{len(t.gold_stage2)}" for t in multi)
            print(f"{frac:5.2f} {floor:5.2f} {g2:3d}/{g2_tot:<3d} "
                  f"{g1:3d}/{g1_tot:<3d} {facts:6d} {tok:5d} {noise:6d}  {per}")
    os.environ.pop("BABELEA_RESERVE_FRACTION", None)
    os.environ.pop("BABELEA_RESERVE_FLOOR", None)

    print("\n== spec-source retention: hypothetical fix stage-2 packs ==")
    fixext = {r["task"]: r for r in load("results_fixext.jsonl")
              if r["condition"] == "err-fresh"}
    jobs = []
    for t in FIX_EXTENSION_TASKS:
        r = fixext[t.id]
        jobs.append((t, r["stage1_code"], r["stage1_error"]))
    for t in TASKS:
        if t.category == "fix":
            r = cycle8[t.id]
            jobs.append((t, r["stage1_code"], r["stage1_error"]))
    old = build_packs([[f"{t.id}@old", "repack", t.stage1_request,
                        t.stage2_request, code, err]
                       for t, code, err in jobs])
    new = build_packs([[f"{t.id}@new", "repack-fix", t.stage1_request,
                        t.stage2_request, t.broken_code, code, err]
                       for t, code, err in jobs])
    identical = 0
    for t, code, err in jobs:
        o, n = old[f"{t.id}@old"], new[f"{t.id}@new"]
        same = o["pack_text"] == n["pack_text"]
        identical += same
        print(f"{t.id:26s} identical={same} "
              f"old {o['fact_count']}f/{o['pack_tokens']}t "
              f"gold={gold_present(t, t.gold_stage2, o['pack_text'])} "
              f"new {n['fact_count']}f/{n['pack_tokens']}t "
              f"gold={gold_present(t, t.gold_stage2, n['pack_text'])}")
    print(f"identical packs: {identical}/{len(jobs)}")


if __name__ == "__main__":
    main()
