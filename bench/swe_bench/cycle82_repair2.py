#!/usr/bin/env python3
"""Cycle 82 extended patch repair pricing (SPEC 12.82).

Strict repair (cycle 28, score_patches.strict_repair) only
recomputes hunk headers / completes edge context from exact
copied lines. Failure decomposition (cycle82_repair_diag.py,
scored 122): context_not_found 80, target_file_missing 15,
context_ambiguous 5, strict_repaired_apply_fail 1, no_diff 8,
strict applies 13. Most context_not_found hunks quote old
lines that do not exist in the target file at all (reader
hallucination); those cannot be repaired without changing
+/- meaning and are left failing.

This prices four meaning-preserving extensions, applied
identically to every condition, using only the reader diff
and the base_commit tree (no gold/test material, no target
file guessing):
  minus_only: '-' lines occur exactly once contiguously;
    drop the reader's (wrong) context lines, keep every
    +/- line byte-identical, let strict repair complete
    exact edge context.
  drop_one_context: old side locates uniquely after
    dropping exactly one context line; +/- unchanged.
  minus_subsequence: '-' lines occur exactly once as an
    ordered subsequence in a 40-line window; intervening
    file lines become context, +/- unchanged.
  indent_shift: old side locates uniquely after a uniform
    leading-whitespace shift; context/'-' lines take the
    file's exact form, '+' lines shift by the same amount
    (relative indentation preserved).
Each transformed diff must still pass strict_repair and
git apply --check. Forms: strict (baseline), repair2
(minus_only+drop_one_context+minus_subsequence), repair2i
(+ indent_shift). Reported per condition on the scored set,
on paired-complete instances (all 4 conditions scored),
and with EMPTY rows retained in denominators.
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import (extract_diff, parse_hunks, classify_body,
                           occurrences, strict_repair, git_apply_check,
                           diff_files)
from cycle82_repair_diag import subseq_windows

TMP = HERE / ".tmp_eval"


def rebuild(lines, hunks, h_idx_target, new_body):
    """Replace one hunk's body; header becomes bare (strict
    repair recomputes it from the located old side)."""
    out = []
    pos = 0
    for idx, (h_idx, b0, b1, _c, _p) in enumerate(hunks):
        out.extend(lines[pos:h_idx])
        if idx == h_idx_target:
            out.append("@@")
            out.extend(new_body)
        else:
            out.extend(lines[h_idx:b1])
        pos = b1
    out.extend(lines[pos:])
    return out


def try_transform(lines, src, allow_indent):
    """One transformation pass over the first failing hunk.
    Returns (new_lines, shape) or (None, None)."""
    hunks = parse_hunks(lines)
    for idx, (h_idx, b0, b1, cur_file, prev_file) in enumerate(hunks):
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        if err or not cur_file or cur_file == "/dev/null":
            return None, None
        path = cur_file[2:] if cur_file.startswith(("a/", "b/")) else cur_file
        target = Path(src) / path
        if not target.is_file() or not old:
            return None, None
        text = target.read_text(errors="replace").splitlines()
        occ = occurrences(text, old)
        if len(occ) == 1:
            continue
        if len(occ) > 1:
            return None, None
        # minus_only
        if minus and len(occurrences(text, minus)) == 1:
            new_body = [b for b in body if b[:1] in ("+", "-")]
            return rebuild(lines, hunks, idx, new_body), "minus_only"
        # drop_one_context
        old_pos = {}
        oi = 0
        for i, b in enumerate(body):
            if b[:1] in (" ", "-") or b == "":
                old_pos[i] = oi
                oi += 1
        for i, b in enumerate(body):
            if b[:1] != " ":
                continue
            cand = old[:old_pos[i]] + old[old_pos[i] + 1:]
            if cand and len(occurrences(text, cand)) == 1:
                new_body = body[:i] + body[i + 1:]
                return (rebuild(lines, hunks, idx, new_body),
                        "drop_one_context")
        # minus_subsequence
        if minus:
            starts = subseq_windows(text, minus)
            if len(starts) == 1:
                # positions of minus lines in file
                pos_in_file = []
                j = starts[0]
                for m in minus:
                    while text[j] != m:
                        j += 1
                    pos_in_file.append(j)
                    j += 1
                # walk reader body; between consecutive '-'
                # lines insert intervening file lines as context
                new_body = []
                mi = 0
                for b in body:
                    if b[:1] == " " or b == "":
                        continue
                    if b[:1] == "-" and mi > 0:
                        for k in range(pos_in_file[mi - 1] + 1,
                                       pos_in_file[mi]):
                            new_body.append(" " + text[k])
                    if b[:1] == "-":
                        mi += 1
                    new_body.append(b)
                return (rebuild(lines, hunks, idx, new_body),
                        "minus_subsequence")
        # indent_shift
        if allow_indent:
            for shift in range(-8, 9):
                if shift == 0:
                    continue
                if shift > 0:
                    cand = [" " * shift + s if s.strip() else s
                            for s in old]
                else:
                    cand = [s[-shift:] if s.startswith(" " * (-shift))
                            else None for s in old]
                    if any(c is None for c in cand):
                        continue
                if len(occurrences(text, cand)) == 1:
                    new_body = []
                    for b in body:
                        if b == "":
                            new_body.append(b)
                        elif shift > 0:
                            new_body.append(
                                b[0] + (" " * shift + b[1:]
                                        if b[1:].strip() else b[1:]))
                        else:
                            inner = b[1:]
                            if inner.startswith(" " * (-shift)):
                                inner = inner[-shift:]
                            new_body.append(b[0] + inner)
                    return (rebuild(lines, hunks, idx, new_body),
                            "indent_shift")
        return None, None
    return None, None


def repair2(diff, src, allow_indent=False, max_passes=8):
    """Returns (applies, shapes_used, reason)."""
    ok, shapes, reason, _ = repair2_diff(diff, src, allow_indent,
                                         max_passes)
    return ok, shapes, reason


def repair2_diff(diff, src, allow_indent=False, max_passes=8):
    """Returns (applies, shapes_used, reason, repaired_diff)."""
    strict, diag = strict_repair(diff, src)
    if strict is not None and git_apply_check(strict, src)[0]:
        return True, [], None, strict
    lines = [l for l in diff.splitlines()
             if l.strip() not in ("*** End of File ***",
                                  "*** End of File",
                                  "*** End Patch")]
    shapes = []
    if len(lines) != len(diff.splitlines()):
        shapes.append("trailer_strip")
        cand = "\n".join(lines) + "\n"
        strict, diag = strict_repair(cand, src)
        if strict is not None and git_apply_check(strict, src)[0]:
            return True, shapes, None, strict
    for _ in range(max_passes):
        new_lines, shape = try_transform(lines, src, allow_indent)
        if new_lines is None:
            break
        shapes.append(shape)
        lines = new_lines
        cand = "\n".join(lines) + "\n"
        strict, diag = strict_repair(cand, src)
        if strict is not None and git_apply_check(strict, src)[0]:
            return True, shapes, None, strict
    return False, shapes, diag.get("reason"), None


def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {}
    empty = collections.Counter()
    total_rows = collections.Counter()
    for r in rows:
        total_rows[r["condition"]] += 1
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
        else:
            empty[r["condition"]] += 1
    gold = json.load(open(HERE / "gold.json"))
    results = {}
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        rec = {"strict": False, "repair2": False, "repair2i": False,
               "shapes": [], "shapes_i": [], "gold": False,
               "has_diff": diff is not None}
        if diff:
            rec["gold"] = bool(set(gold[iid]) & set(diff_files(diff)))
            src = TMP / iid
            strict, _ = strict_repair(diff, src)
            rec["strict"] = bool(strict is not None
                                 and git_apply_check(strict, src)[0])
            rec["repair2"], rec["shapes"], _ = repair2(diff, src)
            rec["repair2i"], rec["shapes_i"], _ = repair2(
                diff, src, allow_indent=True)
        results[(iid, cond)] = rec
        print(iid, cond, rec["strict"], rec["repair2"],
              rec["repair2i"], rec["shapes"], rec["shapes_i"],
              flush=True)
    conds = sorted({c for _, c in results})
    print("\n== per condition (scored n; EMPTY retained in total)")
    for cond in conds:
        rs = [v for (_, c), v in results.items() if c == cond]
        print(f"{cond:22s} scored={len(rs)} total_rows={total_rows[cond]} "
              f"empty={empty[cond]} strict={sum(r['strict'] for r in rs)} "
              f"repair2={sum(r['repair2'] for r in rs)} "
              f"repair2i={sum(r['repair2i'] for r in rs)} "
              f"gold={sum(r['gold'] for r in rs)} "
              f"repair2+gold={sum(r['repair2'] and r['gold'] for r in rs)}")
    # paired-complete: instances scored in every condition
    by_id = collections.defaultdict(dict)
    for (iid, cond), v in results.items():
        by_id[iid][cond] = v
    paired = {i: d for i, d in by_id.items() if len(d) == len(conds)}
    print(f"\n== paired-complete instances={len(paired)} "
          f"(conditions: {', '.join(conds)})")
    for cond in conds:
        rs = [d[cond] for d in paired.values()]
        print(f"{cond:22s} n={len(rs)} strict={sum(r['strict'] for r in rs)} "
              f"repair2={sum(r['repair2'] for r in rs)} "
              f"repair2i={sum(r['repair2i'] for r in rs)} "
              f"gold={sum(r['gold'] for r in rs)}")
    # headline pair, EMPTY retained: instances present in both
    # hybrid-pin1000 and babelea1000-code-pin prompt sets (40)
    print("\n== headline pair denominators (EMPTY as failure)")
    for cond in ("hybrid-pin1000", "babelea1000-code-pin"):
        rs = [v for (_, c), v in results.items() if c == cond]
        print(f"{cond:22s} strict={sum(r['strict'] for r in rs)}/40 "
              f"repair2={sum(r['repair2'] for r in rs)}/40 "
              f"repair2i={sum(r['repair2i'] for r in rs)}/40 "
              f"gold={sum(r['gold'] for r in rs)}/40")
    with open(HERE / "cycle82_repair2_results.jsonl", "w") as f:
        for (iid, cond), v in sorted(results.items()):
            f.write(json.dumps({"id": iid, "condition": cond, **v}) + "\n")


if __name__ == "__main__":
    main()
