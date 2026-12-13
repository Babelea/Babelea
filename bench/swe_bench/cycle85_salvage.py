#!/usr/bin/env python3
"""Cycle 85 partial-hunk salvage pricing (SPEC 12.85).

Diagnosis (cycle85_diag.py): of 102 repair4-failing scored
rows, fuzzy-one-line 0, multiset-window 0, already-applied
hunk 0, basename-unique retarget 0, stuck-all-hunks-locate
0; the only new shape is partial salvage: 5 rows where >=1
hunk old-side locates uniquely and >=1 hunk is not_found
(same file). Dropping the failing hunks is NOT
meaning-preserving (the kept subset is reader-authored and
byte-identical, but the patch is incomplete), so it is
priced as a separate stage, never merged into the repair4
applies headline: subset strict + git apply --check, gold
contact of kept vs dropped hunks (scoring side), and
FAIL_TO_PASS resolved on the salvaged rows (PASS_TO_PASS
unchecked, same contract as cycle84_resolved.py; test_patch
read only here, after generation). Adoption requires a
resolved gain; applies-only inflation is not adopted.
Guard: >=1 kept hunk with non-empty +/- , every dropped
hunk not_found, kept hunks byte-identical, identical for
every condition, reader diff + base tree only.
"""
import collections, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, strict_repair, git_apply_check
from cycle85_diag import stuck_lines, hunk_info
TMP = HERE / ".tmp_eval"
OUT = HERE / "cycle85_salvage_results.jsonl"

def salvage_diff(diff, src):
    lines = stuck_lines(diff, src)
    if lines is None or not lines:
        return None, []
    infos = hunk_info(lines, src)
    ok = [i for i in infos if i["status"] == "ok_unique"
          and (i["plus"] or i["minus"])]
    bad = [i for i in infos if i["status"] != "ok_unique"]
    if not ok or not bad or any(b["status"] != "not_found" for b in bad):
        return None, infos
    out = []
    for i in ok:
        p = i["path"]
        out += [f"diff --git a/{p} b/{p}", f"--- a/{p}", f"+++ b/{p}", "@@"]
        out += i["body"]
    cand = "\n".join(out) + "\n"
    strict, _ = strict_repair(cand, src)
    if strict is not None and git_apply_check(strict, src)[0]:
        return strict, infos
    return None, infos

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {(r["id"], r["condition"]): r for r in rows if r.get("answer")}
    gold = json.load(open(HERE / "gold.json"))
    results = []
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        if not diff:
            continue
        strict, infos = salvage_diff(diff, TMP / iid)
        if strict is None:
            continue
        kept = [i["path"] for i in infos if i["status"] == "ok_unique"]
        dropped = [i["path"] for i in infos if i["status"] != "ok_unique"]
        rec = {"id": iid, "condition": cond, "salvage_applies": True,
               "kept_files": kept, "dropped_files": dropped,
               "kept_gold": bool(set(gold[iid]) & set(kept)),
               "dropped_gold": bool(set(gold[iid]) & set(dropped)),
               "f2p_pass": None, "env_ok": False, "note": ""}
        results.append((rec, strict))
        print("SALVAGE", iid, cond, "kept", kept, "dropped", dropped,
              "kept_gold", rec["kept_gold"], "dropped_gold",
              rec["dropped_gold"], flush=True)
    print(f"salvage applying rows: {len(results)}")
    # resolved (scoring side only)
    import pyarrow.parquet as pq
    from eval_resolved import ensure_venv, extract, apply_patch, run_f2p, TMP as ETMP
    subset = {s["instance_id"]: s for s in
              (json.loads(l) for l in open(HERE / "subset.jsonl"))}
    table = pq.read_table(HERE / "data" / "verified.parquet",
                          columns=["instance_id", "test_patch", "FAIL_TO_PASS"])
    scoring = {r["instance_id"]: r for r in table.to_pylist()}
    for rec, strict in results:
        iid, cond = rec["id"], rec["condition"]
        inst = subset[iid]
        python, err = ensure_venv(inst["repo"])
        if python is None:
            rec["note"] = err[:200]
            print(iid, cond, "ENV-FAIL", err[:100], flush=True)
            continue
        dest = ETMP / "work" / f"{iid}__{cond}__salvage85"
        extract(inst, dest)
        # recompute salvage on the extracted tree (same base)
        diff = extract_diff(best[(iid, cond)]["answer"])
        strict2, _ = salvage_diff(diff, dest)
        applied = bool(strict2 and apply_patch(dest, strict2))
        rec["model_patch_applies"] = applied
        if applied and apply_patch(dest, scoring[iid]["test_patch"]):
            rec["test_patch_applies"] = True
            f2p = json.loads(scoring[iid]["FAIL_TO_PASS"])
            ok2, tail = run_f2p(inst, dest, python, f2p)
            rec["env_ok"] = ok2 is not None
            rec["f2p_pass"] = ok2
            rec["note"] = tail[-300:] if not ok2 else ""
        print(iid, cond, "apply", applied, "f2p", rec["f2p_pass"], flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    with open(OUT, "w") as f:
        for rec, _ in results:
            f.write(json.dumps(rec) + "\n")
    print("resolved salvage:",
          sum(1 for rec, _ in results if rec["f2p_pass"]), "/",
          sum(1 for rec, _ in results if rec["env_ok"]),
          "env-ok of", len(results))

if __name__ == "__main__":
    main()
