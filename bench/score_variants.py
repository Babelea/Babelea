#!/usr/bin/env python3
"""Score container-variant results and break down the failures.

Usage: python3 bench/score_variants.py <results.jsonl> [more.jsonl ...]

Rows carry id/category/condition(=variant)/gold/answer/error.
Correct = gold appears in the answer after normalization (same rule
as score.py). Every incorrect row is classified into exactly one
failure class, in this priority order:

  error        non-empty error field (incl. final empty_answer)
  abstention   answer says none / unknown / not mentioned ...
  distractor   answer picks a Snack* hard distractor
  placeholder  answer contains a template token (CityB6, BookS3, ...)
  echo         long-form answer (>= 6 words): sentence echo / ramble
  other        any other wrong short answer
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


def normalize(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", " ", (text or "").lower())
    return " " + re.sub(r"\s+", " ", text).strip() + " "


PLACEHOLDER = re.compile(
    r"\b(?:City|Town|Sport|Book|Car|Lang|Pet|Hat|Meal|Art|Song|Plant|"
    r"Tool|Bike|Coin|Film|Poem|Model|Boat)[A-Z]?\d+\b"
)
ABSTAIN = (" none ", " unknown ", " not mentioned ", " not stated ",
           " no information ", " not given ", " not provided ")


def classify(row, gold_norm):
    if row.get("error"):
        return "error"
    ans = row.get("answer", "") or ""
    n = normalize(ans)
    if any(p in n for p in ABSTAIN):
        return "abstention"
    if " snack" in n:
        return "distractor"
    if PLACEHOLDER.search(ans):
        return "placeholder"
    if len([w for w in n.split() if w]) >= 6:
        return "echo"
    return "other"


def main() -> int:
    cells = defaultdict(lambda: {"n": 0, "correct": 0,
                                 "fails": defaultdict(int)})
    for path in sys.argv[1:]:
        for line in Path(path).read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            cell = cells[(row["model"], row["condition"], row["category"])]
            cell["n"] += 1
            gold = row.get("gold", "")
            if not row.get("error") and gold and \
                    (" " + normalize(gold).strip() + " ") in normalize(row.get("answer", "")):
                cell["correct"] += 1
            else:
                cell["fails"][classify(row, normalize(gold))] += 1

    models = sorted({m for m, _, _ in cells})
    variants = ["V0", "V1", "V2", "V3"]
    cats = ["direct", "supersession", "bridge", "ALL"]
    for model in models:
        print(f"== {model} ==")
        print(f"{'variant':<8}{'category':<14}{'n':>4}{'correct':>9}{'acc':>7}  failures")
        for v in variants:
            for cat in cats:
                if cat == "ALL":
                    agg = {"n": 0, "correct": 0, "fails": defaultdict(int)}
                    for (m, vv, c), cell in cells.items():
                        if m == model and vv == v:
                            agg["n"] += cell["n"]
                            agg["correct"] += cell["correct"]
                            for k, x in cell["fails"].items():
                                agg["fails"][k] += x
                    cell = agg
                else:
                    cell = cells.get((model, v, cat),
                                      {"n": 0, "correct": 0, "fails": defaultdict(int)})
                if cell["n"] == 0:
                    continue
                acc = cell["correct"] / cell["n"]
                fails = ", ".join(f"{k}:{x}" for k, x in sorted(cell["fails"].items()))
                print(f"{v:<8}{cat:<14}{cell['n']:>4}{cell['correct']:>9}{acc:>7.3f}  {fails}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
