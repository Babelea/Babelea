#!/usr/bin/env python3
"""Cycle 86 PASS_TO_PASS baseline (SPEC 12.86).

SCORING SIDE ONLY. For the instances whose F2P-passing rows
failed PASS_TO_PASS in cycle86_p2p.py (django-14493,
django-16333) plus django-12155 as control: apply ONLY the
test patch to the base tree (no model patch) and run
PASS_TO_PASS. If baseline also fails, the P2P failure is
environmental and official resolved stays unknown for those
rows; if baseline passes, the model patch breaks P2P.
Nothing feeds back to any reader condition.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import pyarrow.parquet as pq
from eval_resolved import ensure_venv, extract, apply_patch, TMP

OUT = HERE / "cycle86_p2p_baseline_results.jsonl"
INSTANCES = ["django__django-12155", "django__django-14493",
             "django__django-16333"]


def run_django(dest, python, tests):
    labels = []
    for t in tests:
        m = re.match(r"(\S+) \(([\w.]+)\)", t)
        labels.append(f"{m.group(2)}.{m.group(1)}" if m else t)
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin",
           "PYTHONPATH": f"{dest}:{dest}/tests",
           "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(TMP)}
    p = subprocess.run([str(python), "runtests.py"] + labels + ["-v", "1"],
                       capture_output=True, text=True,
                       cwd=dest / "tests", env=env, timeout=900)
    tail = (p.stdout + p.stderr)[-2000:]
    fails = [l for l in tail.splitlines()
             if l.startswith(("FAIL:", "ERROR:"))]
    return p.returncode == 0, fails, tail


def main():
    subset = {s["instance_id"]: s for s in
              (json.loads(l) for l in open(HERE / "subset.jsonl"))}
    table = pq.read_table(HERE / "data" / "verified.parquet",
                          columns=["instance_id", "test_patch",
                                   "PASS_TO_PASS"])
    scoring = {r["instance_id"]: r for r in table.to_pylist()}
    done = set()
    if OUT.exists():
        done = {json.loads(l)["id"] for l in open(OUT)}
    out = open(OUT, "a")
    for iid in INSTANCES:
        if iid in done:
            continue
        inst = subset[iid]
        p2p = json.loads(scoring[iid]["PASS_TO_PASS"])
        python, err = ensure_venv(inst["repo"])
        rec = {"id": iid, "p2p_n": len(p2p),
               "baseline_p2p_pass": None, "fails": [], "note": err}
        if python is not None:
            dest = TMP / "work" / f"{iid}__baseline__p2p"
            extract(inst, dest)
            if apply_patch(dest, scoring[iid]["test_patch"]):
                ok, fails, tail = run_django(dest, python, p2p)
                rec["baseline_p2p_pass"] = ok
                rec["fails"] = fails
                rec["note"] = "" if ok else tail[-500:]
            else:
                rec["note"] = "test patch did not apply"
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(iid, "p2p_n=", len(p2p), "baseline_pass=",
              rec["baseline_p2p_pass"], "fails=", rec["fails"],
              flush=True)


if __name__ == "__main__":
    main()
