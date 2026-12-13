#!/usr/bin/env python3
"""Cycle 83 repair3 pricing (SPEC 12.83).

Diagnosis (cycle83_repair3_diag.py): of 106 repair2i-failing
scored rows, first-hunk shapes include drop-2-context 4,
drop-3-context 2, drop-4-context 2; suffix-path completion
0 unique, ambiguous-header 0 (all bare), old-subsequence /
strip / trailing-ws 0 beyond drop-k. The rest quote old
lines absent from the file or name missing targets.

repair3 = repair2i + drop_noop_hunk (old==new hunks, 44 in
36 rows) + drop_k_context (k=2..4) + retarget_crossfile
(old side unique in whole tree, tests excluded; 1 row): drop k
context lines so the remaining old side (every '-' line
kept, +/- byte-identical) occurs exactly once contiguously.
Guard against chance location: at the minimal k that
locates, all locating subsets must agree on one location,
and the remaining old side must keep >=2 non-empty lines.
Applied identically to every condition, reader diff + base
tree only, strict repair + git apply --check required.
"""
import collections, itertools, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, strict_repair, git_apply_check, diff_files
from cycle82_repair2 import rebuild, try_transform
TMP = HERE / ".tmp_eval"
_IDX = {}
def occurrences(text, seq):
    if not seq:
        return []
    key = id(text)
    if key not in _IDX:
        d = {}
        for i, l in enumerate(text):
            d.setdefault(l, []).append(i)
        _IDX.clear(); _IDX[key] = d
    return [k for k in _IDX[key].get(seq[0], [])
            if text[k:k + len(seq)] == seq]

def try_drop_k(lines, src):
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
        if len(occurrences(text, old)) == 1:
            continue
        if len(occurrences(text, old)) > 1:
            return None, None
        ctx_idx = [i for i, b in enumerate(body) if b[:1] == " "]
        old_pos = {}; oi = 0
        for i, b in enumerate(body):
            if b[:1] in (" ", "-") or b == "":
                old_pos[i] = oi; oi += 1
        for k in (2, 3, 4):
            if len(ctx_idx) < k or (len(ctx_idx) > 14 and k > 2):
                continue
            locations = {}
            for drop in itertools.combinations(ctx_idx, k):
                drop_old = {old_pos[i] for i in drop}
                cand = [s for j, s in enumerate(old) if j not in drop_old]
                if sum(1 for s in cand if s.strip()) < 2:
                    continue
                occ = occurrences(text, cand)
                if len(occ) == 1:
                    locations.setdefault(occ[0], drop)
            if len(locations) == 1:
                drop = next(iter(locations.values()))
                new_body = [b for i, b in enumerate(body) if i not in drop]
                return rebuild(lines, hunks, idx, new_body), f"drop_{k}_context"
            if len(locations) > 1:
                return None, None  # ambiguous location, reject
        return None, None
    return None, None

def strip_noop(lines):
    """Drop hunks whose old side equals new side (context-only
    or identical +/-): zero net change, meaning-preserving.
    Also drop file-header blocks left without hunks."""
    hunks = parse_hunks(lines)
    drop = set()
    shapes = []
    for h_idx, b0, b1, cur, prev in hunks:
        old, new, plus, minus, flags, err = classify_body(lines[b0:b1])
        if not err and old == new:
            drop.update(range(h_idx, b1))
            shapes.append("drop_noop_hunk")
    if not drop:
        return lines, []
    kept = [l for i, l in enumerate(lines) if i not in drop]
    # remove orphan file headers: ---/+++/diff --git blocks
    # with no @@ before the next diff --git
    out = []
    i = 0
    while i < len(kept):
        if kept[i].startswith("diff --git "):
            j = i + 1
            block = [kept[i]]
            while j < len(kept) and not kept[j].startswith("diff --git "):
                block.append(kept[j]); j += 1
            if any(b.startswith("@@") for b in block):
                out.extend(block)
            i = j
        else:
            out.append(kept[i]); i += 1
    return out, shapes

_TREE = {}
def _tree_texts(src):
    key = str(src)
    if key not in _TREE:
        texts = {}
        for p in Path(src).rglob("*.py"):
            rel = str(p.relative_to(src))
            parts = rel.split("/")
            if any(x in ("tests", "test") for x in parts) or \
                    parts[-1].startswith("test_") or \
                    parts[-1].endswith("_test.py") or \
                    parts[-1] == "conftest.py":
                continue
            texts[rel] = p.read_text(errors="replace").splitlines()
        _TREE.clear(); _TREE[key] = texts
    return _TREE[key]

def try_retarget(lines, src):
    """First failing hunk whose old side occurs exactly once
    in the whole tree (tests excluded): rewrite its file
    headers to that path. +/- unchanged."""
    hunks = parse_hunks(lines)
    for idx, (h_idx, b0, b1, cur_file, prev_file) in enumerate(hunks):
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        if err or not cur_file or not old:
            return None, None
        path = cur_file[2:] if cur_file.startswith(("a/", "b/")) else cur_file
        target = Path(src) / path
        if target.is_file():
            text = target.read_text(errors="replace").splitlines()
            if len(occurrences(text, old)) >= 1:
                continue
        if sum(1 for s in old if s.strip()) < 2:
            return None, None
        hits = []
        for rel, text in _tree_texts(src).items():
            o = occurrences(text, old)
            if o:
                hits.extend(rel for _ in o)
                if len(hits) > 1:
                    break
        if len(hits) != 1:
            return None, None
        found = hits[0]
        out = list(lines)
        # rewrite nearest preceding diff/---/+++ headers
        for j in range(h_idx - 1, max(h_idx - 6, -1), -1):
            if out[j].startswith("diff --git "):
                out[j] = f"diff --git a/{found} b/{found}"
            elif out[j].startswith("--- "):
                out[j] = f"--- a/{found}"
            elif out[j].startswith("+++ "):
                out[j] = f"+++ b/{found}"
            elif out[j].startswith("@@"):
                break
        return out, "retarget_crossfile_unique"
    return None, None

def repair3_diff(diff, src, max_passes=8):
    strict, diag = strict_repair(diff, src)
    if strict is not None and git_apply_check(strict, src)[0]:
        return True, [], strict
    lines = [l for l in diff.splitlines()
             if l.strip() not in ("*** End of File ***", "*** End of File", "*** End Patch")]
    shapes = []
    if len(lines) != len(diff.splitlines()):
        shapes.append("trailer_strip")
    lines, noop_shapes = strip_noop(lines)
    shapes.extend(noop_shapes)
    for _ in range(max_passes):
        cand = "\n".join(lines) + "\n"
        strict, diag = strict_repair(cand, src)
        if strict is not None and git_apply_check(strict, src)[0]:
            return True, shapes, strict
        new_lines, shape = try_transform(lines, src, True)
        if new_lines is None:
            new_lines, shape = try_drop_k(lines, src)
        if new_lines is None:
            new_lines, shape = try_retarget(lines, src)
        if new_lines is None:
            break
        shapes.append(shape)
        lines = new_lines
    cand = "\n".join(lines) + "\n"
    strict, diag = strict_repair(cand, src)
    if strict is not None and git_apply_check(strict, src)[0]:
        return True, shapes, strict
    return False, shapes, None

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {}; empty = collections.Counter(); total = collections.Counter()
    for r in rows:
        total[r["condition"]] += 1
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
        else:
            empty[r["condition"]] += 1
    base = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
            for l in open(HERE / "cycle82_repair2_results.jsonl")}
    gold = json.load(open(HERE / "gold.json"))
    results = {}
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        rec = {"repair2i": base.get((iid, cond), {}).get("repair2i", False),
               "strict": base.get((iid, cond), {}).get("strict", False),
               "repair3": False, "shapes3": [], "gold": False}
        if diff:
            rec["gold"] = bool(set(gold[iid]) & set(diff_files(diff)))
            ok, shapes, _ = repair3_diff(diff, TMP / iid)
            rec["repair3"] = ok; rec["shapes3"] = shapes
        results[(iid, cond)] = rec
        if rec["repair3"] != rec["repair2i"]:
            print("CHANGE", iid, cond, rec["repair2i"], "->", rec["repair3"], shapes, flush=True)
    conds = sorted({c for _, c in results})
    print("\n== per condition (scored; EMPTY in total)")
    for cond in conds:
        rs = [v for (_, c), v in results.items() if c == cond]
        print(f"{cond:22s} scored={len(rs)} total={total[cond]} empty={empty[cond]} "
              f"strict={sum(r['strict'] for r in rs)} repair2i={sum(r['repair2i'] for r in rs)} "
              f"repair3={sum(r['repair3'] for r in rs)} gold={sum(r['gold'] for r in rs)} "
              f"repair3+gold={sum(r['repair3'] and r['gold'] for r in rs)}")
    by_id = collections.defaultdict(dict)
    for (iid, cond), v in results.items():
        by_id[iid][cond] = v
    paired = {i: d for i, d in by_id.items() if len(d) == len(conds)}
    print(f"\n== paired-complete instances={len(paired)}")
    for cond in conds:
        rs = [d[cond] for d in paired.values()]
        print(f"{cond:22s} n={len(rs)} strict={sum(r['strict'] for r in rs)} "
              f"repair2i={sum(r['repair2i'] for r in rs)} repair3={sum(r['repair3'] for r in rs)} "
              f"gold={sum(r['gold'] for r in rs)}")
    print("\n== headline denominators (EMPTY as failure, /40)")
    for cond in ("hybrid-pin1000", "babelea1000-code-pin"):
        rs = [v for (_, c), v in results.items() if c == cond]
        print(f"{cond:22s} strict={sum(r['strict'] for r in rs)}/40 "
              f"repair2i={sum(r['repair2i'] for r in rs)}/40 repair3={sum(r['repair3'] for r in rs)}/40 "
              f"gold={sum(r['gold'] for r in rs)}/40")
    print(f"\nTOTAL scored={len(results)} repair2i={sum(r['repair2i'] for r in results.values())} "
          f"repair3={sum(r['repair3'] for r in results.values())}")
    with open(HERE / "cycle83_repair3_results.jsonl", "w") as f:
        for (iid, cond), v in sorted(results.items()):
            f.write(json.dumps({"id": iid, "condition": cond, **v}) + "\n")

if __name__ == "__main__":
    main()
