#!/usr/bin/env python3
"""Cycle 84 repair4 shape diagnosis, second census (SPEC 12.84).

On the same stuck states as cycle84_diag.py, censuses:
  minus_indent_shift: '-' lines locate uniquely after a
    uniform indent shift (context dropped, '+' shifted
    equally) -- the ws_norm_minus hits decomposed
  pure_add_anchor1/2: pure-addition hunk, keeping 1 (or 2)
    context lines locates uniquely, all maximal keep subsets
    agreeing on one location
  blank_context_drop: old locates uniquely after dropping
    blank context lines
  dedupe_context: old locates uniquely after removing
    consecutive duplicate context lines
  target_missing_ws_norm_tree: ws-collapsed old or minus
    locates uniquely in the tree (tests excluded)
  noop_only_patch: every hunk no-op (stuck state empty)
"""
import collections, itertools, json, re, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body
from cycle83_repair3 import occurrences, _tree_texts
from cycle84_diag import stuck_lines, ws
TMP = HERE / ".tmp_eval"

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {(r["id"], r["condition"]): r for r in rows if r.get("answer")}
    shapes = collections.Counter(); examples = {}
    def note(label, iid, cond, extra=""):
        shapes[label] += 1
        examples.setdefault(label, []).append((iid, cond, extra))
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        if not diff:
            continue
        src = TMP / iid
        lines = stuck_lines(diff, src)
        if lines is None:
            continue
        if not lines:
            note("noop_only_patch", iid, cond); continue
        for h_idx, b0, b1, cur, prev in parse_hunks(lines):
            body = lines[b0:b1]
            old, new, plus, minus, flags, err = classify_body(body)
            if err or not cur or cur == "/dev/null":
                break
            path = cur[2:] if cur.startswith(("a/", "b/")) else cur
            target = src / path
            if not target.is_file():
                tree = _tree_texts(src)
                for name, seq in (("old", old), ("minus", minus)):
                    if seq and sum(1 for s in seq if s.strip()) >= 2:
                        n = sum(len(occurrences([ws(s) for s in text],
                                                [ws(s) for s in seq]))
                                for text in tree.values())
                        if n == 1:
                            note(f"target_missing_ws_norm_{name}_unique_tree",
                                 iid, cond, path)
                break
            if not old:
                break
            text = target.read_text(errors="replace").splitlines()
            if len(occurrences(text, old)) == 1:
                continue
            if len(occurrences(text, old)) > 1:
                break
            # minus_indent_shift
            if minus:
                hits = []
                for shift in range(-12, 13):
                    if shift == 0:
                        continue
                    if shift > 0:
                        cand = [" " * shift + s if s.strip() else s for s in minus]
                    else:
                        cand = [s[-shift:] if s.startswith(" " * (-shift)) else None
                                for s in minus]
                        if any(c is None for c in cand):
                            continue
                    o = occurrences(text, cand)
                    if o:
                        hits.append((shift, o))
                if len(hits) == 1 and len(hits[0][1]) == 1:
                    note("minus_indent_shift_unique", iid, cond,
                         f"{path} shift={hits[0][0]}")
                elif hits:
                    note("minus_indent_shift_ambig", iid, cond, f"{path} {hits}")
            # pure addition anchors
            if not minus and plus:
                ctx = [s for s in old]
                for keep in (2, 1):
                    if len(ctx) < keep or len(ctx) > 24:
                        continue
                    locations = {}
                    for idxs in itertools.combinations(range(len(ctx)), keep):
                        cand = [ctx[i] for i in idxs]
                        if sum(1 for s in cand if s.strip()) < keep:
                            continue
                        o = occurrences(text, cand)
                        if len(o) == 1:
                            locations.setdefault(o[0], idxs)
                    if len(locations) == 1:
                        note(f"pure_add_anchor{keep}_agree", iid, cond, path)
                        break
                    if len(locations) > 1:
                        note(f"pure_add_anchor{keep}_disagree", iid, cond,
                             f"{path} locs={sorted(locations)[:5]}")
                        break
            # blank context drop
            old_pos = {}; oi = 0
            for i, b in enumerate(body):
                if b[:1] in (" ", "-") or b == "":
                    old_pos[i] = oi; oi += 1
            blank_old = {old_pos[i] for i, b in enumerate(body)
                         if (b[:1] == " " and not b[1:].strip()) or b == ""}
            if blank_old:
                cand = [s for j, s in enumerate(old) if j not in blank_old]
                if cand and len(occurrences(text, cand)) == 1:
                    note("blank_context_drop_unique", iid, cond, path)
            # dedupe consecutive duplicate context
            dedup = []
            for i, b in enumerate(body):
                if b[:1] == " " and dedup and dedup[-1] == b:
                    continue
                dedup.append(b)
            if len(dedup) != len(body):
                o2, *_rest, err2 = classify_body(dedup)[0], None, classify_body(dedup)[5]
                if not err2 and o2 and len(occurrences(text, o2)) == 1:
                    note("dedupe_context_unique", iid, cond, path)
            break
    for label, n in shapes.most_common():
        print(f"{n:4d} {label}  e.g. {examples.get(label, [])[:4]}")

if __name__ == "__main__":
    main()
