#!/usr/bin/env python3
"""Cycle 86 PASS_TO_PASS serial re-run (SPEC 12.86).

SCORING SIDE ONLY. cycle86_p2p.py / cycle86_p2p_baseline.py
showed django runtests.py parallel pool dying with
"TypeError: cannot pickle 'traceback' object" on Python 3.12
for django-14493/16333, baseline included, so those P2P
results are environmental, not model-patch effects. This
re-runs PASS_TO_PASS with --parallel 1 for (a) baseline
(test patch only) on the 3 F2P-pass instances and (b) the 7
F2P-passing model rows (repair4 patch + test patch).
Official resolved = F2P all pass and P2P all pass.
Nothing feeds back to any reader condition. Resumable via
cycle86_p2p_serial_results.jsonl.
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
from score_patches import extract_diff
from cycle84_repair4 import repair4_diff

OUT = HERE / "cycle86_p2p_serial_results.jsonl"


def run_django_serial(dest, python, tests):
    labels = []
    for t in tests:
        m = re.match(r"(\S+) \(([\w.]+)\)", t)
        labels.append(f"{m.group(2)}.{m.group(1)}" if m else t)
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin",
           "PYTHONPATH": f"{dest}:{dest}/tests",
           "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(TMP)}
    try:
        p = subprocess.run(
            [str(python), "runtests.py"] + labels +
            ["-v", "1", "--parallel", "1"],
            capture_output=True, text=True, cwd=dest / "tests",
            env=env, timeout=1800)
    except subprocess.TimeoutExpired:
        return None, [], "timeout 1800s"
    out = p.stdout + p.stderr
    fails = [l for l in out.splitlines()
             if l.startswith(("FAIL:", "ERROR:"))]
    return p.returncode == 0, fails, out[-500:]


def main():
    subset = {s["instance_id"]: s for s in
              (json.loads(l) for l in open(HERE / "subset.jsonl"))}
    table = pq.read_table(HERE / "data" / "verified.parquet",
                          columns=["instance_id", "test_patch",
                                   "PASS_TO_PASS"])
    scoring = {r["instance_id"]: r for r in table.to_pylist()}
    best = {}
    for l in open(HERE / "patch_results_next.jsonl"):
        r = json.loads(l)
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    f2p_pass = sorted((r["id"], r["condition"]) for r in
                      (json.loads(l) for l in
                       open(HERE / "cycle84_resolved_repair4.jsonl"))
                      if r["f2p_pass"])
    jobs = [(iid, "baseline") for iid in
            sorted({i for i, _ in f2p_pass})] + f2p_pass
    done = set()
    if OUT.exists():
        done = {(json.loads(l)["id"], json.loads(l)["condition"])
                for l in open(OUT)}
    out = open(OUT, "a")
    for iid, cond in jobs:
        if (iid, cond) in done:
            continue
        inst = subset[iid]
        p2p = json.loads(scoring[iid]["PASS_TO_PASS"])
        python, err = ensure_venv(inst["repo"])
        rec = {"id": iid, "condition": cond, "p2p_n": len(p2p),
               "p2p_pass": None, "fails": [], "note": err}
        if python is not None:
            dest = TMP / "work" / f"{iid}__{cond}__p2p_serial"
            extract(inst, dest)
            applied = True
            if cond != "baseline":
                diff = extract_diff(best[(iid, cond)]["answer"])
                ok, _shapes, repaired = repair4_diff(diff, dest)
                applied = bool(ok and repaired
                               and apply_patch(dest, repaired))
            if applied and apply_patch(dest,
                                       scoring[iid]["test_patch"]):
                ok, fails, tail = run_django_serial(dest, python, p2p)
                rec["p2p_pass"] = ok
                rec["fails"] = fails
                rec["note"] = "" if ok else tail
            else:
                rec["note"] = "patch did not apply"
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(iid, cond, "p2p_n=", len(p2p), "pass=",
              rec["p2p_pass"], "fails=", len(rec["fails"]),
              flush=True)


if __name__ == "__main__":
    main()
