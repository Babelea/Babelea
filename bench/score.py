#!/usr/bin/env python3
"""Score reader-bench results.

Input: results JSONL, one row per call:
  {"id","category","condition","model","answer","error", ...}
A row is correct when the gold string (from the prompts file, or the
row itself if it carries "gold") appears in the answer after
normalization (lowercase, strip non-alphanumerics to spaces, collapse
whitespace) as a substring. Rows with a non-empty "error" count as
errors, never as correct, and are never dropped from n.

Usage: python3 bench/score.py bench/results.jsonl [bench/prompts.jsonl]
Writes bench/summary.json next to the results file and prints a table.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


def normalize(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", " ", (text or "").lower())
    return " " + re.sub(r"\s+", " ", text).strip() + " "


def main() -> int:
    results_path = Path(sys.argv[1])
    gold_by_id = {}
    if len(sys.argv) > 2:
        for line in Path(sys.argv[2]).read_text().splitlines():
            if line.strip():
                row = json.loads(line)
                gold_by_id[(row["id"], row["condition"])] = row["gold"]

    rows = [json.loads(l) for l in results_path.read_text().splitlines() if l.strip()]
    cells = defaultdict(lambda: {"n": 0, "correct": 0, "errors": 0})
    for row in rows:
        gold = row.get("gold") or gold_by_id.get((row["id"], row["condition"]), "")
        cell = cells[(row["category"], row["condition"])]
        cell["n"] += 1
        if row.get("error"):
            cell["errors"] += 1
            continue
        if gold and (" " + normalize(gold).strip() + " ") in normalize(row.get("answer", "")):
            cell["correct"] += 1

    categories = sorted({c for c, _ in cells})
    conditions = ["babelea", "raw", "none"]
    print(f"{'category':<14}{'condition':<10}{'n':>4}{'correct':>9}{'acc':>7}{'errors':>8}")
    summary = {}
    for cat in categories + ["ALL"]:
        for cond in conditions:
            if cat == "ALL":
                agg = {"n": 0, "correct": 0, "errors": 0}
                for (c, cd), v in cells.items():
                    if cd == cond:
                        for k in agg:
                            agg[k] += v[k]
                cell = agg
            else:
                cell = cells.get((cat, cond), {"n": 0, "correct": 0, "errors": 0})
            acc = cell["correct"] / cell["n"] if cell["n"] else 0.0
            summary[f"{cat}/{cond}"] = {**cell, "acc": round(acc, 4)}
            print(f"{cat:<14}{cond:<10}{cell['n']:>4}{cell['correct']:>9}{acc:>7.3f}{cell['errors']:>8}")
    out = results_path.parent / "summary.json"
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
