"""Cycle-14 audit: false-flag rate of the return-element-shape
and rival-name flags (harness_checks, SPEC §12.14) on recorded
attempts, before connecting them to note/retry.

Populations:
1. Every unique recorded attempt in results_*.jsonl across all
   five task sets (main, fix-extension, cycle-11, cycle-12,
   cycle-14 fresh),
   checked against the full spec corpus as pack — a superset of
   any real pack, so return-component extraction, dominant-
   prefix derivation and rival suffix sharing all see the most
   they could ever see.
2. Recorded attempts against their real packs, extracted from
   every prompts_*.jsonl (prompt -> code via the recorded
   result/cache pairing, as run_cycle12.load_cache).

Pass/fail per attempt is the bench judge semantics
(audit_cycle10.fast_pass). The report separates the two new
kinds: a passing attempt flagged by either is a false flag;
the existing kinds' counts are printed for continuity.

Usage: python3 audit_cycle14.py
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import quorvex  # noqa: E402,F401
from audit_cycle10 import fast_pass  # noqa: E402
from coding_tasks import TASKS  # noqa: E402
from cycle11_tasks import CYCLE11_TASKS  # noqa: E402
from cycle12_tasks import CYCLE12_TASKS  # noqa: E402
from cycle14_tasks import CYCLE14_TASKS  # noqa: E402
from fix_extension_tasks import FIX_EXTENSION_TASKS  # noqa: E402
from harness_checks import literal_shape_flags  # noqa: E402
from run_coding_bench import extract_code  # noqa: E402
from run_cycle9 import spec_texts  # noqa: E402

ALL = {t.id: t for t in TASKS + FIX_EXTENSION_TASKS
       + CYCLE11_TASKS + CYCLE12_TASKS + CYCLE14_TASKS}
NEW_KINDS = ("return-element-shape", "rival-fn")


def report(label, rows):
    """rows: (task_id, stage, passed, flags)"""
    passed = [r for r in rows if r[2]]
    failed = [r for r in rows if not r[2]]
    print(f"\n== {label}")
    print(f"attempts={len(rows)} pass={len(passed)} "
          f"fail={len(failed)}")
    for kind in NEW_KINDS:
        p = sum(1 for r in passed
                if any(f["kind"] == kind for f in r[3]))
        f = sum(1 for r in failed
                if any(fl["kind"] == kind for fl in r[3]))
        only = sum(1 for r in failed
                   if r[3] and all(fl["kind"] in NEW_KINDS
                                   for fl in r[3])
                   and any(fl["kind"] == kind for fl in r[3]))
        print(f"  {kind}: pass flagged {p}/{len(passed)}, "
              f"fail flagged {f}/{len(failed)} "
              f"(sole-flag failures {only})")
    any_p = sum(1 for r in passed if r[3])
    any_f = sum(1 for r in failed if r[3])
    print(f"  any kind: pass flagged {any_p}/{len(passed)}, "
          f"fail flagged {any_f}/{len(failed)}")
    for tid, stage, ok, flags in rows:
        new = [f for f in flags if f["kind"] in NEW_KINDS]
        if new:
            print(f"  {tid} s{stage} {'P' if ok else 'F'} "
                  f"{[(f['kind'], f['fn']) for f in new]}"
                  f" all={[f['kind'] for f in flags]}")


def main():
    spec = (HERE / "spec_facts.txt").read_text()
    attempts = {}
    for path in sorted(HERE.glob("results_*.jsonl")):
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("task") not in ALL:
                continue
            for s in (1, 2, 3, 4):
                code = r.get(f"stage{s}_code")
                if code:
                    attempts.setdefault((r["task"], s, code),
                                        path.name)
    rows = []
    for (tid, s, code) in attempts:
        t = ALL[tid]
        rows.append((tid, s, fast_pass(code, t, s),
                     literal_shape_flags(
                         code, spec_texts(t), spec,
                         return_text=(t.stage1_request if s == 1
                                      else t.stage2_request))))
    report("all unique recorded attempts, full-spec superset",
           rows)

    # Real packs from recorded prompts.
    answers = {}
    for path in sorted(HERE.glob("results_*.jsonl")):
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("id") and r.get("answer"):
                    answers[r["id"]] = extract_code(r["answer"])
    cache = {}
    prompts = []
    for path in sorted(HERE.glob("prompts_*.jsonl")):
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("id") in answers:
                cache[r["prompt"]] = answers[r["id"]]
            elif r.get("prompt") and r.get("code") is not None:
                cache[r["prompt"]] = r["code"]
            if r.get("id") and r.get("prompt"):
                prompts.append((r["id"], r["prompt"]))
    rows, seen = [], set()
    task_ids = sorted(ALL, key=len, reverse=True)
    for rid, prompt in prompts:
        code = cache.get(prompt)
        if not code or "Library notes:\n" not in prompt:
            continue
        tid = next((t for t in task_ids
                    if rid.startswith(t + "-")), None)
        m = re.search(r"-s(\d)-[0-9a-f]{8}$", rid)
        if tid is None or m is None:
            continue
        stage = int(m.group(1))
        start = prompt.index("Library notes:\n") + 15
        end = prompt.index("\n\nTask: ", start)
        pack = prompt[start:end]
        key = (tid, stage, code, pack)
        if key in seen:
            continue
        seen.add(key)
        t = ALL[tid]
        rows.append((tid, stage, fast_pass(code, t, stage),
                     literal_shape_flags(
                         code, spec_texts(t), pack,
                         return_text=(t.stage1_request
                                      if stage == 1
                                      else t.stage2_request))))
    report("recorded attempts, real packs", rows)


if __name__ == "__main__":
    main()
