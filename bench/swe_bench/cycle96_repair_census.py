#!/usr/bin/env python3
"""Cycle 96 repair4-failure re-census (SPEC 12.96).

repair4 applies 34/143 scored at 158/160 rows (cycle 95).
Cycle 84 censused repair3 failures at 126 scored and found
the remainder quote old/minus lines absent from the target.
This re-censuses repair4 failures at the larger n, first
failing hunk per row, for any meaning-preserving mechanical
shape not yet priced:
  no_diff / refusal shapes
  target_missing (path absent; minus locates elsewhere?)
  minus_absent: some '-' line absent verbatim from target
  minus_present_scattered: all '-' lines present, not contiguous
  context_only_mismatch: '-' block contiguous unique, context bad
  ambiguous: old occurs >1
  malformed_body: classify_body error / unprefixed lines
  multi_hunk_partial: some hunks locate, one fails
Also records per-condition counts. Reader diff + base tree
only; no gold/test material read.
"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body
from cycle83_repair3 import occurrences
from cycle84_repair4 import repair4_diff
TMP = HERE / ".tmp_eval"

rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
best = {}
for r in rows:
    if r.get("answer"):
        best[(r["id"], r["condition"])] = r

census = collections.Counter()
per_cond = collections.defaultdict(collections.Counter)
examples = collections.defaultdict(list)

for (iid, cond), r in sorted(best.items()):
    diff = extract_diff(r["answer"])
    if not diff:
        census["no_diff"] += 1
        per_cond[cond]["no_diff"] += 1
        examples["no_diff"].append((iid, cond, r["answer"][:80].replace("\n", " ")))
        continue
    ok, shapes, _ = repair4_diff(diff, TMP / iid)
    if ok:
        census["repair4_ok"] += 1
        per_cond[cond]["repair4_ok"] += 1
        continue
    lines = diff.splitlines()
    hunks = parse_hunks(lines)
    shape = "unclassified"
    detail = ""
    located = 0
    for h_idx, b0, b1, cur, prev in hunks:
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        if err:
            shape, detail = "malformed_body", err
            break
        if not cur or cur == "/dev/null" or prev == "/dev/null":
            shape = "create_or_delete"
            break
        path = cur[2:] if cur.startswith(("a/", "b/")) else cur
        target = TMP / iid / path
        if not target.is_file():
            shape, detail = "target_missing", path
            break
        if not old:
            shape = "pure_addition_no_anchor"
            break
        text = target.read_text(errors="replace").splitlines()
        occ = occurrences(text, old)
        if len(occ) == 1:
            located += 1
            continue
        if len(occ) > 1:
            shape, detail = "ambiguous_old", f"occ={len(occ)}"
            break
        # old not found: why?
        minus_missing = [m for m in minus if m not in text]
        if minus and minus_missing:
            shape = "minus_absent"
            detail = f"{len(minus_missing)}/{len(minus)} minus absent"
        elif minus:
            mocc = occurrences(text, minus)
            if len(mocc) == 1:
                shape = "context_only_mismatch"
            elif len(mocc) > 1:
                shape, detail = "minus_ambiguous", f"occ={len(mocc)}"
            else:
                shape = "minus_present_scattered"
        else:
            shape = "context_absent_no_minus"
        break
    else:
        shape = "all_hunks_locate_but_repair4_fail"
    if located and shape != "all_hunks_locate_but_repair4_fail":
        shape = "multi_hunk_partial:" + shape
    census[shape] += 1
    per_cond[cond][shape] += 1
    if len(examples[shape]) < 3:
        examples[shape].append((iid, cond, detail))

print(f"scored rows={len(best)}")
for shape, n in census.most_common():
    print(f"{shape:45s} {n}")
print("\n== per condition (failures only)")
for cond in sorted(per_cond):
    fails = {k: v for k, v in per_cond[cond].items() if k != "repair4_ok"}
    print(cond, "ok=", per_cond[cond]["repair4_ok"], dict(sorted(fails.items())))
print("\n== examples")
for shape in census:
    if shape == "repair4_ok":
        continue
    for ex in examples[shape]:
        print(shape, ex)
