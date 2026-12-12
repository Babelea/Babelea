"""Cycle-10 audit (SPEC §12.10): false-flag rate of the
literal/shape check (harness_checks.literal_shape_flags) on
recorded attempts, before connecting it to note/retry.

Two populations:
1. All unique attempts in the recorded result files (cycles
   0/1/2/8/9 main + fix extension), checked against the full
   spec corpus as pack — a superset of any real pack, so
   signature/enum/collection extraction sees everything it
   could ever see; allowed string words still come from the
   task/broken code only.
2. The cycle-9 lineage attempts (25 tasks, stages 1-3) checked
   against their real packs, rebuilt exactly as run_cycle9
   built them; plus the two failing pack-variant attempts
   against their reordered packs.

Pass/fail per attempt is the bench judge (stage-1 multi attempts
against stage-1 tests, everything else against final tests),
run in-process for speed with the same semantics.

Usage: python3 audit_cycle10.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import quorvex  # noqa: E402,F401  (candidate code imports it)
from coding_tasks import TASKS  # noqa: E402
from fix_extension_tasks import FIX_EXTENSION_TASKS  # noqa: E402
from harness_checks import literal_shape_flags  # noqa: E402
from run_coding_bench import build_packs, judge  # noqa: E402
from run_cycle9 import spec_texts  # noqa: E402
from run_cycle10_packvariant import reorder  # noqa: E402

ALL = {t.id: t for t in TASKS + FIX_EXTENSION_TASKS}
ALL_TASKS = TASKS + FIX_EXTENSION_TASKS


def fast_pass(code, task, stage):
    ref, inputs = ((task.stage1_ref, task.stage1_inputs)
                   if stage == 1 and task.category == "multi"
                   else (task.final_ref, task.final_inputs))
    ns = {}
    try:
        exec(code, ns)
        solve = ns["solve"]
    except Exception:
        return False
    norm = lambda v: ([norm(x) for x in v]
                      if isinstance(v, (list, tuple)) else v)
    for args in inputs:
        try:
            got = solve(*[list(a) if isinstance(a, list) else a
                          for a in args])
        except Exception:
            return False
        if norm(got) != norm(ref(*args)):
            return False
    return True


def report(label, rows):
    """rows: (task_id, stage, passed, flags)"""
    stats = {}
    bykind = {}
    for tid, stage, passed, flags in rows:
        key = ("pass" if passed else "fail", bool(flags))
        stats[key] = stats.get(key, 0) + 1
        for f in flags:
            bykind.setdefault(f["kind"], [0, 0])
            bykind[f["kind"]][passed] += 1
    print(f"\n== {label}")
    print(f"attempts={len(rows)} "
          f"pass flagged {stats.get(('pass', True), 0)}/"
          f"{stats.get(('pass', True), 0) + stats.get(('pass', False), 0)} "
          f"fail flagged {stats.get(('fail', True), 0)}/"
          f"{stats.get(('fail', True), 0) + stats.get(('fail', False), 0)}")
    print(f"by kind [fail, pass]: {bykind}")
    for tid, stage, passed, flags in rows:
        if flags:
            print(f"  {tid} s{stage} {'P' if passed else 'F'} "
                  f"{[(f['kind'], f['fn'], f['param']) for f in flags]}")
    return stats


def main():
    spec = (HERE / "spec_facts.txt").read_text()
    attempts = {}
    for name in ["results_coding.jsonl", "results_cycle1.jsonl",
                 "results_cycle2.jsonl", "results_cycle8.jsonl",
                 "results_cycle9.jsonl", "results_fixext.jsonl"]:
        for line in (HERE / name).read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            for s in (1, 2, 3):
                code = r.get(f"stage{s}_code")
                if code:
                    attempts.setdefault((r["task"], s, code), name)
    rows = []
    for (tid, s, code) in attempts:
        t = ALL[tid]
        rows.append((tid, s, fast_pass(code, t, s),
                     literal_shape_flags(
                         code, spec_texts(t), spec,
                         return_text=(t.stage1_request if s == 1
                                      else t.stage2_request))))
    report("unique recorded attempts, full-spec pack superset", rows)

    # Real packs, cycle-9 lineage.
    cycle9 = {r["task"]: r for r in
              (json.loads(l) for l in
               (HERE / "results_cycle9.jsonl").read_text().splitlines()
               if l.strip())}
    broken_errors = {}
    for t in ALL_TASKS:
        if t.broken_code:
            _, broken_errors[t.id] = judge(t.broken_code,
                                           t.final_ref,
                                           t.final_inputs)
    reqs = []
    for t in ALL_TASKS:
        if t.category == "fix":
            reqs.append([t.id, "repack-error", t.stage1_request,
                         t.stage2_request, t.broken_code,
                         broken_errors[t.id]])
        else:
            reqs.append([t.id, "initial", t.stage1_request])
    packs1 = build_packs(reqs)
    rows = []
    for t in ALL_TASKS:
        code = cycle9[t.id]["stage1_code"]
        rows.append((t.id, 1, fast_pass(code, t, 1),
                     literal_shape_flags(
                         code, spec_texts(t),
                         packs1[t.id]["pack_text"],
                         return_text=t.stage1_request)))
    # Stage-2/3 packs as run_cycle9 built them.
    for stage in (2, 3):
        jobs = [t for t in ALL_TASKS
                if cycle9[t.id].get(f"stage{stage}_ran")]
        if not jobs:
            continue
        reqs = []
        for t in jobs:
            prev = cycle9[t.id][f"stage{stage - 1}_code"]
            err = (cycle9[t.id]["stage1_error"]
                   if stage == 2 and t.category == "multi"
                   else cycle9[t.id]["final_error"]
                   if stage == 2 else
                   judge(prev, t.final_ref, t.final_inputs)[1])
            if t.category == "fix":
                reqs.append([f"{t.id}@{stage}", "repack-fix",
                             t.stage1_request, t.stage2_request,
                             t.broken_code, prev, err])
            else:
                reqs.append([f"{t.id}@{stage}", "repack",
                             t.stage1_request, t.stage2_request,
                             prev, err])
        packs = build_packs(reqs)
        for t in jobs:
            code = cycle9[t.id][f"stage{stage}_code"]
            rows.append((t.id, stage, fast_pass(code, t, stage),
                         literal_shape_flags(
                             code, spec_texts(t),
                             packs[f"{t.id}@{stage}"]["pack_text"],
                             return_text=t.stage2_request)))
    report("cycle-9 lineage attempts, real packs", rows)

    # Pack-variant failures against their reordered packs.
    variant = [json.loads(l) for l in
               (HERE / "results_cycle10_packvariant.jsonl")
               .read_text().splitlines() if l.strip()]
    multi = [t for t in TASKS if t.category == "multi"]
    packs = build_packs([[t.id, "repack", t.stage1_request,
                          t.stage2_request,
                          cycle9[t.id]["stage1_code"],
                          cycle9[t.id]["stage1_error"]]
                         for t in multi])
    rows = []
    for r in variant:
        t = ALL[r["task"]]
        new_pack, _ = reorder(packs[t.id]["pack_text"],
                              t.gold_stage2)
        rows.append((t.id, 2, r["final_pass"],
                     literal_shape_flags(
                         r["stage2_code"], spec_texts(t), new_pack,
                         return_text=t.stage2_request)))
    report("pack-variant attempts, reordered packs", rows)


if __name__ == "__main__":
    main()
