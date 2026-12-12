"""Cycle 44 resolved evaluation of the strict-applied rows.

SCORING SIDE ONLY (same boundary as eval_resolved.py): reads
test_patch / FAIL_TO_PASS from the verified parquet after patch
generation, applies model patch (strict repair, §12.28) then
test patch, runs FAIL_TO_PASS in a per-repo venv. PASS_TO_PASS
is not run (§12.23 deviation, stated wherever reported).
Only rows whose strict-repaired patch applies
(patch_scores_next.jsonl applies_strict) are evaluated; the
other rows cannot resolve by construction. Output appends to
resolved_strict_next.jsonl, resumable by (id, condition).
"""
import json
import shutil
import sys
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from eval_resolved import TMP, apply_patch, ensure_venv, extract, run_f2p
from score_patches import extract_diff, strict_repair


def main():
    subset = {s["instance_id"]: s for s in
              (json.loads(l) for l in open(HERE / "subset.jsonl"))}
    table = pq.read_table(HERE / "data" / "verified.parquet",
                          columns=["instance_id", "test_patch",
                                   "FAIL_TO_PASS", "PASS_TO_PASS"])
    scoring = {r["instance_id"]: r for r in table.to_pylist()}
    strict = {(r["id"], r["condition"]) for r in
              (json.loads(l) for l in open(HERE / "patch_scores_next.jsonl"))
              if r.get("applies_strict")}
    best = {}
    for l in open(HERE / "patch_results_next.jsonl"):
        r = json.loads(l)
        if r.get("answer") and (r["id"], r["condition"]) in strict:
            best[(r["id"], r["condition"])] = r
    out_path = HERE / "resolved_strict_next.jsonl"
    done = set()
    if out_path.exists():
        for l in open(out_path):
            d = json.loads(l)
            done.add((d["id"], d["condition"]))
    print(f"strict rows={len(strict)} with answer={len(best)} done={len(done)}",
          flush=True)
    out = open(out_path, "a")
    for (iid, cond), r in sorted(best.items()):
        if (iid, cond) in done:
            continue
        inst = subset[iid]
        rec = {"id": iid, "condition": cond, "repo": inst["repo"],
               "version": inst["version"], "env_ok": False,
               "model_patch_applies": False, "test_patch_applies": False,
               "f2p_pass": None, "note": "", "repair_reason": None}
        python, err = ensure_venv(inst["repo"])
        if python is None:
            rec["note"] = err
            out.write(json.dumps(rec) + "\n"); out.flush()
            print(iid, cond, "ENV-FAIL", err[:120], flush=True)
            continue
        dest = TMP / "work" / f"{iid}__{cond}"
        extract(inst, dest)
        diff = extract_diff(r["answer"])
        if diff:
            repaired, diag = strict_repair(diff, dest)
            rec["repair_reason"] = diag["reason"]
            if repaired is not None:
                diff = repaired
        rec["model_patch_applies"] = apply_patch(dest, diff) if diff else False
        if rec["model_patch_applies"]:
            rec["test_patch_applies"] = apply_patch(
                dest, scoring[iid]["test_patch"])
        if rec["model_patch_applies"] and rec["test_patch_applies"]:
            f2p = json.loads(scoring[iid]["FAIL_TO_PASS"])
            ok, tail = run_f2p(inst, dest, python, f2p)
            rec["env_ok"] = ok is not None
            rec["f2p_pass"] = ok
            rec["note"] = tail[-300:] if not ok else ""
        else:
            rec["note"] = "patch did not apply in resolved harness"
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(iid, cond, "apply", rec["model_patch_applies"],
              "testapply", rec["test_patch_applies"],
              "f2p", rec["f2p_pass"], flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    out.close()


if __name__ == "__main__":
    main()
