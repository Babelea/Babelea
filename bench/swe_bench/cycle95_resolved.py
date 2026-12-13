#!/usr/bin/env python3
"""Cycle 95 resolved evaluation under repair4 (SPEC 12.95).

SCORING SIDE ONLY, same contract as eval_resolved.py: reads
test_patch / FAIL_TO_PASS after generation, applies model
patch (repair4 form: strict + meaning-preserving extensions
incl. indent_shift) then test patch, runs FAIL_TO_PASS only;
PASS_TO_PASS not run. Only rows whose repair4 form applies
are evaluated; already-evaluated strict rows are re-run only
if absent from cycle95_resolved_repair4.jsonl (resumable).
Nothing here feeds back to any reader condition.
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import pyarrow.parquet as pq
from eval_resolved import ensure_venv, extract, apply_patch, run_f2p, TMP
from score_patches import extract_diff
from cycle84_repair4 import repair4_diff

OUT = HERE / "cycle95_resolved_repair4.jsonl"


def main():
    subset = {s["instance_id"]: s for s in
              (json.loads(l) for l in open(HERE / "subset.jsonl"))}
    table = pq.read_table(HERE / "data" / "verified.parquet",
                          columns=["instance_id", "test_patch",
                                   "FAIL_TO_PASS", "PASS_TO_PASS"])
    scoring = {r["instance_id"]: r for r in table.to_pylist()}
    best = {}
    for l in open(HERE / "patch_results_next.jsonl"):
        r = json.loads(l)
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    applied = {(r["id"], r["condition"]): r for r in
               (json.loads(l) for l in
                open(HERE / "cycle95_repair4_results.jsonl"))
               if r["repair4"]}
    done = set()
    for prev_name in ("cycle84_resolved_repair4.jsonl",
                      "cycle88_resolved_repair4.jsonl",
                      "cycle91_resolved_repair4.jsonl",
                      "cycle92_resolved_repair4.jsonl",
                      "cycle94_resolved_repair4.jsonl"):
        prev = HERE / prev_name
        if prev.exists():
            for l in open(prev):
                d = json.loads(l)
                done.add((d["id"], d["condition"]))
    if OUT.exists():
        for l in open(OUT):
            d = json.loads(l)
            done.add((d["id"], d["condition"]))
    out = open(OUT, "a")
    for (iid, cond) in sorted(applied):
        if (iid, cond) in done:
            continue
        inst = subset[iid]
        rec = {"id": iid, "condition": cond, "repo": inst["repo"],
               "version": inst["version"], "env_ok": False,
               "model_patch_applies": False,
               "test_patch_applies": False, "f2p_pass": None,
               "shapes": applied[(iid, cond)]["shapes4"],
               "strict_applied": applied[(iid, cond)]["strict"],
               "note": ""}
        python, err = ensure_venv(inst["repo"])
        if python is None:
            rec["note"] = err
            out.write(json.dumps(rec) + "\n"); out.flush()
            print(iid, cond, "ENV-FAIL", err[:100], flush=True)
            continue
        dest = TMP / "work" / f"{iid}__{cond}__repair4"
        extract(inst, dest)
        diff = extract_diff(best[(iid, cond)]["answer"])
        ok, shapes, repaired = repair4_diff(diff, dest)
        rec["model_patch_applies"] = bool(
            ok and repaired and apply_patch(dest, repaired))
        if rec["model_patch_applies"]:
            rec["test_patch_applies"] = apply_patch(
                dest, scoring[iid]["test_patch"])
        if rec["model_patch_applies"] and rec["test_patch_applies"]:
            f2p = json.loads(scoring[iid]["FAIL_TO_PASS"])
            ok2, tail = run_f2p(inst, dest, python, f2p)
            rec["env_ok"] = ok2 is not None
            rec["f2p_pass"] = ok2
            rec["note"] = tail[-300:] if not ok2 else ""
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(iid, cond, "apply", rec["model_patch_applies"],
              "testapply", rec["test_patch_applies"],
              "f2p", rec["f2p_pass"], flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    out.close()


if __name__ == "__main__":
    main()
