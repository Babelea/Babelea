#!/usr/bin/env python3
"""Cycle 94 SWE re-score after syncing 2 new raw1000 rows
(155 -> 157/160; pylint-4551 refusal (no diff) and
django-17029 answered) from the Pi runner (SPEC 12.94).
Recomputes strict / repair3 / repair4 / gold-contact for
every scored row from patch_results_next.jsonl +
patch_scores_next.jsonl (strict) with the frozen
cycle-83/84 repair functions; gold contact uses
scoring-side diff-header file paths only. No gold/test
patch material is read.
"""
import collections, json, os, subprocess, sys, tarfile
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import (extract_diff, diff_files, repair_diff,
                           strict_repair, git_apply_check)
from cycle83_repair3 import repair3_diff
from cycle84_repair4 import repair4_diff
TMP = HERE / ".tmp_eval"

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {}; empty = collections.Counter(); total = collections.Counter()
    for r in rows:
        total[r["condition"]] += 1
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
        else:
            empty[r["condition"]] += 1
    scores = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
              for l in open(HERE / "patch_scores_next.jsonl")}
    # Append strict score rows for newly synced answered rows
    # without one, replicating score_patches.main per row
    # (raw applies, loose repair, adopted strict repair; gold
    # contact from scoring-side diff-header paths only).
    subset = {json.loads(l)["instance_id"]: json.loads(l)
              for l in open(HERE / "subset.jsonl")}
    gold_all = json.load(open(HERE / "gold.json"))
    for (iid, cond), r in sorted(best.items()):
        if (iid, cond) in scores:
            continue
        inst = subset[iid]
        diff = extract_diff(r["answer"])
        rec = {"id": iid, "condition": cond, "repo": inst["repo"],
               "has_diff": diff is not None, "applies": False,
               "applies_repaired": False, "applies_strict": False,
               "strict_reason": None, "touches_gold": False,
               "only_gold": False, "files": []}
        if diff:
            rec["files"] = diff_files(diff)
            gf = set(gold_all[iid])
            rec["touches_gold"] = bool(gf & set(rec["files"]))
            rec["only_gold"] = bool(rec["files"]) and set(rec["files"]) <= gf
            src = TMP / iid
            if not (src / ".extracted").exists():
                src.mkdir(parents=True, exist_ok=True)
                repo_dir = HERE / "repos" / inst["repo"].replace("/", "_")
                arc = subprocess.Popen(
                    ["git", "-C", str(repo_dir), "archive",
                     inst["base_commit"]], stdout=subprocess.PIPE)
                with tarfile.open(fileobj=arc.stdout, mode="r|") as tf:
                    tf.extractall(src)
                arc.wait()
                (src / ".extracted").write_text("ok")
            env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(TMP))
            p = subprocess.run(["git", "apply", "--check", "-v", "-"],
                               input=diff, capture_output=True,
                               text=True, cwd=src, env=env)
            rec["applies"] = (p.returncode == 0
                              and "Skipped patch" not in p.stderr)
            if not rec["applies"]:
                rec["apply_err"] = p.stderr.strip()[:200]
                repaired = repair_diff(diff, src)
                if repaired is not None:
                    p2 = subprocess.run(
                        ["git", "apply", "--check", "-v", "-"],
                        input=repaired, capture_output=True,
                        text=True, cwd=src, env=env)
                    rec["applies_repaired"] = (
                        p2.returncode == 0
                        and "Skipped patch" not in p2.stderr)
            else:
                rec["applies_repaired"] = True
            strict, diag = strict_repair(diff, src)
            rec["strict_diag"] = diag
            if strict is not None:
                rec["applies_strict"] = git_apply_check(strict, src)[0]
                rec["strict_reason"] = (
                    None if rec["applies_strict"]
                    else "strict_repaired_apply_fail")
            else:
                rec["strict_reason"] = diag["reason"]
        with open(HERE / "patch_scores_next.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        scores[(iid, cond)] = rec
        print(f"appended score row {iid} {cond} "
              f"has_diff={rec['has_diff']} applies={rec['applies']} "
              f"strict={rec['applies_strict']} "
              f"reason={rec['strict_reason']} "
              f"touches_gold={rec['touches_gold']} "
              f"only_gold={rec['only_gold']} files={rec['files']}")
    gold = json.load(open(HERE / "gold.json"))
    results = {}
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        rec = {"strict": bool(scores.get((iid, cond), {}).get("applies_strict")),
               "repair3": False, "repair4": False, "shapes4": [],
               "gold": False}
        if diff:
            rec["gold"] = bool(set(gold[iid]) & set(diff_files(diff)))
            rec["repair3"] = repair3_diff(diff, TMP / iid)[0]
            ok, shapes, _ = repair4_diff(diff, TMP / iid)
            rec["repair4"] = ok; rec["shapes4"] = shapes
        results[(iid, cond)] = rec
    conds = sorted({c for _, c in results})
    print("== per condition (scored; EMPTY in total)")
    for cond in conds:
        rs = [v for (_, c), v in results.items() if c == cond]
        print(f"{cond:22s} scored={len(rs)} total={total[cond]} empty={empty[cond]} "
              f"strict={sum(r['strict'] for r in rs)} repair3={sum(r['repair3'] for r in rs)} "
              f"repair4={sum(r['repair4'] for r in rs)} gold={sum(r['gold'] for r in rs)} "
              f"repair4+gold={sum(r['repair4'] and r['gold'] for r in rs)}")
    by_id = collections.defaultdict(dict)
    for (iid, cond), v in results.items():
        by_id[iid][cond] = v
    paired = {i: d for i, d in by_id.items() if len(d) == len(conds)}
    print(f"\n== paired-complete instances={len(paired)}")
    for cond in conds:
        rs = [d[cond] for d in paired.values()]
        print(f"{cond:22s} n={len(rs)} strict={sum(r['strict'] for r in rs)} "
              f"repair3={sum(r['repair3'] for r in rs)} repair4={sum(r['repair4'] for r in rs)} "
              f"gold={sum(r['gold'] for r in rs)}")
    print("paired ids:", " ".join(sorted(paired)))
    print("\n== headline denominators (EMPTY as failure, /40)")
    for cond in ("hybrid-pin1000", "babelea1000-code-pin"):
        rs = [v for (_, c), v in results.items() if c == cond]
        print(f"{cond:22s} strict={sum(r['strict'] for r in rs)}/40 "
              f"repair3={sum(r['repair3'] for r in rs)}/40 repair4={sum(r['repair4'] for r in rs)}/40 "
              f"gold={sum(r['gold'] for r in rs)}/40")
    print(f"\nTOTAL rows={len(rows)} scored={len(results)} "
          f"repair3={sum(r['repair3'] for r in results.values())} "
          f"repair4={sum(r['repair4'] for r in results.values())}")
    with open(HERE / "cycle94_repair4_results.jsonl", "w") as f:
        for (iid, cond), v in sorted(results.items()):
            f.write(json.dumps({"id": iid, "condition": cond, **v}) + "\n")

if __name__ == "__main__":
    main()
