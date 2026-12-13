#!/usr/bin/env python3
"""Cycle 90 SWE re-score verification (SPEC 12.90): the Pi
runner answered one new raw1000 row this cycle
(sphinx-9258 EMPTY retained, 148 -> 149/160 at 2026-12-13
21:04 JST, next row django-11292 in 429 patient sleep), so
scored counts must reproduce the cycle-89 numbers exactly
with raw total/empty +1. Recomputes
strict / repair3 / repair4 / gold-contact for every scored
row from patch_results_next.jsonl + patch_scores_next.jsonl
(strict) with the frozen cycle-83/84 repair functions;
gold contact uses scoring-side diff-header file paths only.
No gold/test patch material is read.
"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, diff_files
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
    with open(HERE / "cycle90_repair4_results.jsonl", "w") as f:
        for (iid, cond), v in sorted(results.items()):
            f.write(json.dumps({"id": iid, "condition": cond, **v}) + "\n")

if __name__ == "__main__":
    main()
