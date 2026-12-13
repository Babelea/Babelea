#!/usr/bin/env python3
"""Cycle 86 PASS_TO_PASS evaluation for F2P-passing rows
(SPEC 12.86).

SCORING SIDE ONLY, same contract as cycle84_resolved.py:
reads test_patch / PASS_TO_PASS after generation, applies
model patch (repair4 form) then test patch, runs
PASS_TO_PASS for exactly the rows already recorded
f2p_pass=True in cycle84_resolved_repair4.jsonl (7 rows,
all django). Official SWE-bench resolved = all FAIL_TO_PASS
and all PASS_TO_PASS pass; F2P-failing rows are already
unresolved and env-infeasible rows stay unknown, so this
converts the F2P-only count into an official-definition
count for the repair4-applied set. Nothing feeds back to
any reader condition. Resumable via
cycle86_p2p_results.jsonl.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import pyarrow.parquet as pq
from eval_resolved import ensure_venv, extract, apply_patch, run_f2p, TMP
from score_patches import extract_diff
from cycle84_repair4 import repair4_diff

OUT = HERE / "cycle86_p2p_results.jsonl"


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
    f2p_pass = [(r["id"], r["condition"]) for r in
                (json.loads(l) for l in
                 open(HERE / "cycle84_resolved_repair4.jsonl"))
                if r["f2p_pass"]]
    done = set()
    if OUT.exists():
        for l in open(OUT):
            d = json.loads(l)
            done.add((d["id"], d["condition"]))
    out = open(OUT, "a")
    for (iid, cond) in sorted(f2p_pass):
        if (iid, cond) in done:
            continue
        inst = subset[iid]
        p2p = json.loads(scoring[iid]["PASS_TO_PASS"])
        rec = {"id": iid, "condition": cond, "repo": inst["repo"],
               "p2p_n": len(p2p), "env_ok": False,
               "model_patch_applies": False,
               "test_patch_applies": False, "p2p_pass": None,
               "note": ""}
        python, err = ensure_venv(inst["repo"])
        if python is None:
            rec["note"] = err
            out.write(json.dumps(rec) + "\n"); out.flush()
            print(iid, cond, "ENV-FAIL", err[:100], flush=True)
            continue
        dest = TMP / "work" / f"{iid}__{cond}__p2p"
        extract(inst, dest)
        diff = extract_diff(best[(iid, cond)]["answer"])
        ok, shapes, repaired = repair4_diff(diff, dest)
        rec["model_patch_applies"] = bool(
            ok and repaired and apply_patch(dest, repaired))
        if rec["model_patch_applies"]:
            rec["test_patch_applies"] = apply_patch(
                dest, scoring[iid]["test_patch"])
        if rec["model_patch_applies"] and rec["test_patch_applies"]:
            ok2, tail = run_f2p(inst, dest, python, p2p)
            rec["env_ok"] = ok2 is not None
            rec["p2p_pass"] = ok2
            rec["note"] = tail[-300:] if not ok2 else ""
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(iid, cond, "p2p_n=", len(p2p),
              "p2p_pass=", rec["p2p_pass"], flush=True)
    rows = [json.loads(l) for l in open(OUT)]
    print(f"P2P evaluated={len(rows)} pass="
          f"{sum(1 for r in rows if r['p2p_pass'])}")


if __name__ == "__main__":
    main()
