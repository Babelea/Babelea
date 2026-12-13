#!/usr/bin/env python3
"""Cycle 96 stuck-state census (SPEC 12.96).

Replicates the repair4 transform loop to reach each failing
row's stuck diff, then classifies the first failing hunk
there (the raw-diff census overcounts trailer lines, which
the pipeline already strips: trailer-strip pricing flips
0/109). Shapes priced at stuck state:
  minus_absent / context_absent_no_minus / ambiguous_old /
  target_missing / no_diff / malformed_other /
  minus_present_scattered / context_only_mismatch /
  pure_addition_no_anchor / create_or_delete
Reader diff + base tree only.
"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, strict_repair, git_apply_check
from cycle82_repair2 import try_transform
from cycle83_repair3 import try_drop_k, try_retarget, strip_noop, occurrences
from cycle84_repair4 import try_minus_indent_shift, try_specific_anchor
TMP = HERE / ".tmp_eval"

def stuck_lines(diff, src):
    strict, _ = strict_repair(diff, src)
    if strict is not None and git_apply_check(strict, src)[0]:
        return None
    lines = [l for l in diff.splitlines()
             if l.strip() not in ("*** End of File ***", "*** End of File", "*** End Patch")]
    lines, _ = strip_noop(lines)
    for _ in range(8):
        cand = "\n".join(lines) + "\n"
        strict, _ = strict_repair(cand, src)
        if strict is not None and git_apply_check(strict, src)[0]:
            return None  # applies
        new_lines, _ = try_transform(lines, src, True)
        if new_lines is None:
            new_lines, _ = try_drop_k(lines, src)
        if new_lines is None:
            new_lines, _ = try_retarget(lines, src)
        if new_lines is None:
            new_lines, _ = try_minus_indent_shift(lines, src)
        if new_lines is None:
            new_lines, _ = try_specific_anchor(lines, src)
        if new_lines is None:
            break
        lines = new_lines
    return lines

rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
best = {(r["id"], r["condition"]): r for r in rows if r.get("answer")}
census = collections.Counter()
per_cond = collections.defaultdict(collections.Counter)
for (iid, cond), r in sorted(best.items()):
    diff = extract_diff(r["answer"])
    if not diff:
        census["no_diff"] += 1; per_cond[cond]["no_diff"] += 1
        continue
    lines = stuck_lines(diff, TMP / iid)
    if lines is None:
        census["repair4_ok"] += 1; per_cond[cond]["repair4_ok"] += 1
        continue
    shape = "unclassified"
    for h_idx, b0, b1, cur, prev in parse_hunks(lines):
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        if err:
            shape = "malformed_other"; break
        if not cur or cur == "/dev/null" or prev == "/dev/null":
            shape = "create_or_delete"; break
        path = cur[2:] if cur.startswith(("a/", "b/")) else cur
        target = TMP / iid / path
        if not target.is_file():
            shape = "target_missing"; break
        if not old:
            shape = "pure_addition_no_anchor"; break
        text = target.read_text(errors="replace").splitlines()
        occ = occurrences(text, old)
        if len(occ) == 1:
            continue
        if len(occ) > 1:
            shape = "ambiguous_old"; break
        minus_missing = [m for m in minus if m not in text]
        if minus and minus_missing:
            shape = "minus_absent"
        elif minus:
            mocc = occurrences(text, minus)
            shape = ("context_only_mismatch" if len(mocc) == 1
                     else "minus_ambiguous" if len(mocc) > 1
                     else "minus_present_scattered")
        else:
            shape = "context_absent_no_minus"
        break
    else:
        shape = "all_locate_apply_fail"
    census[shape] += 1; per_cond[cond][shape] += 1

print(f"scored={len(best)}")
for s, n in census.most_common():
    print(f"{s:30s} {n}")
for cond in sorted(per_cond):
    fails = {k: v for k, v in per_cond[cond].items() if k != "repair4_ok"}
    print(cond, "ok=", per_cond[cond]["repair4_ok"], dict(sorted(fails.items())))
