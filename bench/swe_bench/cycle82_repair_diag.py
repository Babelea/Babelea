#!/usr/bin/env python3
"""Cycle 82 repair-failure decomposition (SPEC 12.82).

Mechanical classification of strict-repair failures on the
existing generated patches (patch_results_next.jsonl, scored
122 non-EMPTY rows; EMPTY retained in results, excluded
here as in score_patches.py). No gold/test material is read:
only the reader diff and the base_commit tree extract that
score_patches.py already materialised under .tmp_eval/.

For each failing hunk, test meaning-preserving repair
shapes in order:
  target_missing_basename_unique: reader-named path absent,
    but its basename exists exactly once in the tree.
  ws_normalized_unique: old-side sequence matches uniquely
    after trailing-whitespace strip on both sides.
  minus_only_unique: the '-' lines alone (context dropped)
    occur exactly once as a contiguous sequence.
  minus_subsequence_unique: '-' lines occur exactly once as
    an ordered subsequence within a bounded window.
  drop_one_context_unique: old-side matches uniquely after
    dropping one context (' ') line.
  indent_shift_unique: old-side matches uniquely after a
    uniform leading-whitespace shift of every old line.
Counts are per scored row (first failing hunk decides, as
in strict_repair) and per condition.
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, occurrences

TMP = HERE / ".tmp_eval"


def norm_ws(seq):
    return [s.rstrip() for s in seq]


def occ_norm(text, seq):
    t = norm_ws(text)
    s = norm_ws(seq)
    return [k for k in range(len(t) - len(s) + 1) if t[k:k + len(s)] == s]


def subseq_windows(text, minus, window=40):
    """Start indices where minus lines occur as an ordered
    subsequence spanning at most `window` lines."""
    if not minus:
        return []
    starts = []
    for k, line in enumerate(text):
        if line != minus[0]:
            continue
        i, j = 1, k + 1
        while i < len(minus) and j < len(text) and j - k <= window:
            if text[j] == minus[i]:
                i += 1
            j += 1
        if i == len(minus):
            starts.append(k)
    return starts


def classify_row(diff, src):
    lines = diff.splitlines()
    while lines and lines[-1].strip() in (
            "*** End of File ***", "*** End of File", "*** End Patch"):
        lines.pop()
    hunks = parse_hunks(lines)
    if not hunks:
        return "no_hunk"
    for h_idx, b0, b1, cur_file, prev_file in hunks:
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        if err:
            return err
        if not cur_file or cur_file == "/dev/null" or prev_file == "/dev/null":
            return "create_or_delete_file"
        path = cur_file[2:] if cur_file.startswith(("a/", "b/")) else cur_file
        target = Path(src) / path
        if not target.is_file():
            base = Path(path).name
            hits = [p for p in Path(src).rglob(base) if p.is_file()]
            return ("target_missing_basename_unique" if len(hits) == 1
                    else f"target_missing_basename_{min(len(hits), 9)}")
        if not old:
            return "no_anchor_pure_addition"
        text = target.read_text(errors="replace").splitlines()
        occ = occurrences(text, old)
        if len(occ) == 1:
            continue  # this hunk is fine; check the next
        if len(occ) > 1:
            return "context_ambiguous"
        # context_not_found subcauses, meaning-preserving shapes
        if len(occ_norm(text, old)) == 1:
            return "ws_normalized_unique"
        if minus and len(occurrences(text, minus)) == 1:
            return "minus_only_unique"
        # drop one context line
        ctx_idx = [i for i, b in enumerate(body) if b[:1] == " "]
        # map body index to old index
        old_pos = {}
        oi = 0
        for i, b in enumerate(body):
            if b[:1] in (" ", "-") or b == "":
                old_pos[i] = oi
                oi += 1
        for i in ctx_idx:
            cand = old[:old_pos[i]] + old[old_pos[i] + 1:]
            if cand and len(occurrences(text, cand)) == 1:
                return "drop_one_context_unique"
        if minus and len(subseq_windows(text, minus)) == 1:
            return "minus_subsequence_unique"
        # uniform indent shift: try removing/adding 1-8 spaces
        for shift in range(-8, 9):
            if shift == 0:
                continue
            if shift > 0:
                cand = [" " * shift + s if s.strip() else s for s in old]
            else:
                cand = [s[-shift:] if s.startswith(" " * (-shift)) else None
                        for s in old]
                if any(c is None for c in cand):
                    continue
            if len(occurrences(text, cand)) == 1:
                return "indent_shift_unique"
        # how much of the old side exists at all?
        present = sum(1 for s in old if s.strip() and s in text)
        nonempty = sum(1 for s in old if s.strip())
        return f"context_not_found_present_{present}_of_{nonempty}"
    return "all_hunks_located"


def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {}
    for r in rows:
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    scores = {(s["id"], s["condition"]): s for s in
              (json.loads(l) for l in open(HERE / "patch_scores_next.jsonl"))}
    by_cond = collections.defaultdict(collections.Counter)
    examples = {}
    for (iid, cond), r in sorted(best.items()):
        s = scores.get((iid, cond))
        if s and s["applies_strict"]:
            by_cond[cond]["strict_applies"] += 1
            continue
        diff = extract_diff(r["answer"])
        if not diff:
            by_cond[cond]["no_diff"] += 1
            continue
        cls = classify_row(diff, TMP / iid)
        by_cond[cond][cls] += 1
        examples.setdefault(cls, (iid, cond))
    total = collections.Counter()
    for cond in sorted(by_cond):
        print(f"== {cond} (n={sum(by_cond[cond].values())})")
        for cls, n in by_cond[cond].most_common():
            print(f"   {n:3d} {cls}")
            total[cls] += n
    print(f"== ALL scored (n={sum(total.values())})")
    for cls, n in total.most_common():
        print(f"   {n:3d} {cls}  e.g. {examples.get(cls, '')}")


if __name__ == "__main__":
    main()
