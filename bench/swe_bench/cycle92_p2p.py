#!/usr/bin/env python3
"""Cycle 92 PASS_TO_PASS + baseline for the new F2P-passing
row django__django-15732 raw1000 (SPEC 12.92).

SCORING SIDE ONLY: reads test_patch / PASS_TO_PASS after
generation. Django serial runner (--parallel 1, cycle-86
environmental fix) twice in the django venv: (a) repair4
model patch + test patch, (b) baseline test patch only.
Official-definition resolved (venv environment, not official
Docker harness) needs F2P pass (cycle92_resolved.py: True)
and P2P no worse than baseline. Nothing feeds back to any
reader condition.
"""
import json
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

IID, COND = "django__django-15732", "raw1000"
OUT = HERE / "cycle92_p2p_results.jsonl"


def run_django_serial(dest, python, tests):
    labels = []
    for t in tests:
        m = re.match(r"(\S+) \(([\w.]+)\)", t)
        labels.append(f"{m.group(2)}.{m.group(1)}" if m else t)
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin",
           "PYTHONPATH": f"{dest}:{dest}/tests",
           "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(TMP)}
    p = subprocess.run(
        [str(python), "runtests.py"] + labels +
        ["-v", "1", "--parallel", "1"],
        capture_output=True, text=True, cwd=dest / "tests",
        env=env, timeout=1800)
    out = p.stdout + p.stderr
    fails = [l for l in out.splitlines()
             if l.startswith(("FAIL:", "ERROR:"))]
    m = re.search(r"Ran (\d+) tests", out)
    return p.returncode == 0, fails, (int(m.group(1)) if m else 0), out[-500:]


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
    # 62 of 125 PASS_TO_PASS entries are docstrings, not test
    # labels (dataset pollution); only label-form entries run.
    label_re = re.compile(r"\S+ \([\w.]+\)$")
    p2p_labels = [x for x in p2p if label_re.match(x)]
    rec = {"id": IID, "condition": COND, "p2p_n": len(p2p),
           "p2p_label_n": len(p2p_labels),
           "p2p_docstring_excluded": len(p2p) - len(p2p_labels)}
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
        ok2, fails, ran, tail = run_django_serial(dest, python, p2p_labels)
        rec[f"{label}_p2p_pass"] = ok2
        rec[f"{label}_p2p_ran"] = ran
        rec[f"{label}_p2p_failed_n"] = len(fails)
        rec[f"{label}_fails"] = fails[:20]
        rec[f"{label}_note"] = "" if ok2 else tail
        print(label, "p2p_pass", ok2, "ran", ran,
              "failed", len(fails), "/", len(p2p_labels), flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    rec["official_resolved_venv"] = bool(
        rec["model_p2p_failed_n"] <= rec["baseline_p2p_failed_n"]
        and rec["model_p2p_ran"] == rec["baseline_p2p_ran"])
    with open(OUT, "w") as f:
        f.write(json.dumps(rec) + "\n")
    print("official_resolved_venv", rec["official_resolved_venv"])


if __name__ == "__main__":
    main()
