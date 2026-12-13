#!/usr/bin/env python3
"""Cycle 91 PASS_TO_PASS + baseline for the new F2P-passing
row pallets__flask-5014 raw1000 (SPEC 12.91).

SCORING SIDE ONLY: reads test_patch / PASS_TO_PASS after
generation. Runs P2P twice in the flask venv (pytest<8, era
deps pinned in the venv): (a) repair4 model patch + test
patch, (b) baseline test patch only. Official-definition
resolved (venv environment, not official Docker harness)
needs F2P pass (cycle91_resolved.py: True) and P2P no worse
than baseline. Nothing feeds back to any reader condition.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import pyarrow.parquet as pq
from eval_resolved import ensure_venv, extract, apply_patch, TMP
from score_patches import extract_diff
from cycle84_repair4 import repair4_diff

IID, COND = "pallets__flask-5014", "raw1000"
OUT = HERE / "cycle91_p2p_results.jsonl"


def run_p2p(dest, python, tests):
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin",
           "PYTHONPATH": f"{dest}:{dest}/src",
           "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(TMP)}
    cmd = [str(python), "-m", "pytest", "-q", "-p",
           "no:cacheprovider", "--no-header",
           "-W", "ignore::DeprecationWarning",
           "-o", "filterwarnings="] + tests
    p = subprocess.run(cmd, capture_output=True, text=True,
                       cwd=dest, env=env, timeout=900)
    tail = (p.stdout + p.stderr)[-2000:]
    fails = [l for l in tail.splitlines()
             if l.startswith(("FAILED", "ERROR"))]
    m = re.search(r"(\d+) failed", tail)
    return p.returncode == 0, (int(m.group(1)) if m else 0), fails, tail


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
    inst = subset[IID]
    p2p = json.loads(scoring[IID]["PASS_TO_PASS"])
    python, err = ensure_venv(inst["repo"])
    assert python is not None, err
    rec = {"id": IID, "condition": COND, "p2p_n": len(p2p)}
    for label, with_model in (("model", True), ("baseline", False)):
        dest = TMP / "work" / f"{IID}__{COND}__p2p_{label}"
        extract(inst, dest)
        if with_model:
            diff = extract_diff(best[(IID, COND)]["answer"])
            ok, shapes, repaired = repair4_diff(diff, dest)
            rec["model_patch_applies"] = bool(
                ok and repaired and apply_patch(dest, repaired))
        rec[f"{label}_test_patch_applies"] = apply_patch(
            dest, scoring[IID]["test_patch"])
        ok2, nfail, fails, tail = run_p2p(dest, python, p2p)
        rec[f"{label}_p2p_pass"] = ok2
        rec[f"{label}_p2p_failed_n"] = nfail
        rec[f"{label}_fails"] = fails[:20]
        print(label, "p2p_pass", ok2, "failed", nfail, "/", len(p2p),
              flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    rec["official_resolved_venv"] = bool(
        rec["model_p2p_failed_n"] <= rec["baseline_p2p_failed_n"])
    with open(OUT, "w") as f:
        f.write(json.dumps(rec) + "\n")
    print("official_resolved_venv", rec["official_resolved_venv"])


if __name__ == "__main__":
    main()
