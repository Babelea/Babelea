#!/usr/bin/env python3
"""Cycle 84 repair4 pricing (SPEC 12.84).

Diagnosis (cycle84_diag{,2,3}.py) of the 104 repair3-failing
scored rows (126 scored of 138/160 synced; raw1000 22 rows
still missing): target_missing 14 (no path variant, no
minus/drop1/ws-norm unique in tree), no_diff refusals 8,
noop-only patches 3, ambiguous/proximity/new-present 0,
create-file 0, ws_norm_old 0, quote_norm 0, subseq-wide 0,
blank-drop 0, dedupe 0, drop_k 1-line guard loosening 0,
context_align candidates 2 (both already covered below or
rejected by specificity). The rest quote old/minus lines
absent from the target file.

repair4 = repair3 + two shapes, identical for every
condition, reader diff + base tree only, strict repair +
git apply --check required:
  minus_indent_shift: '-' lines locate exactly once after a
    uniform indent shift (exactly one shift in -12..12
    locates); context dropped, '-' lines take the file's
    exact form, '+' lines shift equally (relative indent
    preserved, as indent_shift). Census: 2 rows.
  specific_anchor: maximal subset of context lines, each
    occurring exactly once in the target file (specificity
    guard against generic-line coincidence), which together
    with every '-' line in original order forms a contiguous
    sequence occurring exactly once; all maximal subsets
    must agree on the location; kept context >= 2; other
    context lines dropped, +/- byte-identical. This
    generalises drop_big_k (k>4) with the specificity guard:
    census drop_11 agree 1 row (kept lines all unique),
    anchor2 agree 1 row rejected (kept lines occur 3x/22x),
    anchor1 agree 1 row rejected (kept < 2).
"""
import collections, itertools, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, strict_repair, git_apply_check, diff_files
from cycle82_repair2 import rebuild, try_transform
from cycle83_repair3 import try_drop_k, try_retarget, strip_noop, occurrences
TMP = HERE / ".tmp_eval"

def _first_failing(lines, src):
    hunks = parse_hunks(lines)
    for idx, (h_idx, b0, b1, cur, prev) in enumerate(hunks):
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        if err or not cur or cur == "/dev/null":
            return None
        path = cur[2:] if cur.startswith(("a/", "b/")) else cur
        target = Path(src) / path
        if not target.is_file() or not old:
            return None
        text = target.read_text(errors="replace").splitlines()
        occ = occurrences(text, old)
        if len(occ) == 1:
            continue
        if len(occ) > 1:
            return None
        return idx, hunks, body, old, plus, minus, text
    return None

def try_minus_indent_shift(lines, src):
    f = _first_failing(lines, src)
    if not f:
        return None, None
    idx, hunks, body, old, plus, minus, text = f
    if not minus or not any(s.strip() for s in minus):
        return None, None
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
            hits.append((shift, o, cand))
    if len(hits) != 1 or len(hits[0][1]) != 1:
        return None, None
    shift, _, cand = hits[0]
    new_body = []
    mi = 0
    for b in body:
        if b[:1] == "-":
            new_body.append("-" + cand[mi]); mi += 1
        elif b[:1] == "+":
            inner = b[1:]
            if shift > 0:
                inner = " " * shift + inner if inner.strip() else inner
            elif inner.startswith(" " * (-shift)):
                inner = inner[-shift:]
            new_body.append("+" + inner)
    return rebuild(lines, hunks, idx, new_body), "minus_indent_shift"

def try_specific_anchor(lines, src):
    f = _first_failing(lines, src)
    if not f:
        return None, None
    idx, hunks, body, old, plus, minus, text = f
    counts = collections.Counter(text)
    ctx_idx = [i for i, b in enumerate(body)
               if b[:1] == " " and b[1:].strip() and counts[b[1:]] == 1]
    if len(ctx_idx) < 2 or len(ctx_idx) > 20:
        return None, None
    old_pos = {}; oi = 0
    for i, b in enumerate(body):
        if b[:1] in (" ", "-") or b == "":
            old_pos[i] = oi; oi += 1
    minus_old = {old_pos[i] for i, b in enumerate(body) if b[:1] == "-"}
    for keep in range(len(ctx_idx), 1, -1):
        locations = {}
        for subset in itertools.combinations(ctx_idx, keep):
            keep_old = minus_old | {old_pos[i] for i in subset}
            cand = [s for j, s in enumerate(old) if j in keep_old]
            if sum(1 for s in cand if s.strip()) < 2:
                continue
            o = occurrences(text, cand)
            if len(o) == 1:
                locations.setdefault(o[0], subset)
        if locations:
            if len(locations) != 1:
                return None, None  # maximal subsets disagree
            subset = next(iter(locations.values()))
            keep_body = set(subset)
            new_body = [b for i, b in enumerate(body)
                        if b[:1] in ("+", "-") or i in keep_body]
            return rebuild(lines, hunks, idx, new_body), "specific_anchor"
    return None, None

def repair4_diff(diff, src, max_passes=8):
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
            new_lines, shape = try_minus_indent_shift(lines, src)
        if new_lines is None:
            new_lines, shape = try_specific_anchor(lines, src)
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
    scores = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
              for l in open(HERE / "patch_scores_next.jsonl")}
    prev = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
            for l in open(HERE / "cycle83_repair3_results.jsonl")}
    gold = json.load(open(HERE / "gold.json"))
    results = {}
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        rec = {"strict": bool(scores.get((iid, cond), {}).get("applies_strict")),
               "repair3": prev.get((iid, cond), {}).get(
                   "repair3", bool(scores.get((iid, cond), {}).get("applies_strict"))),
               "repair4": False, "shapes4": [], "gold": False}
        if diff:
            rec["gold"] = bool(set(gold[iid]) & set(diff_files(diff)))
            ok, shapes, _ = repair4_diff(diff, TMP / iid)
            rec["repair4"] = ok; rec["shapes4"] = shapes
        results[(iid, cond)] = rec
        if rec["repair4"] != rec["repair3"]:
            print("CHANGE", iid, cond, rec["repair3"], "->", rec["repair4"],
                  shapes, flush=True)
    conds = sorted({c for _, c in results})
    print("\n== per condition (scored; EMPTY in total)")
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
    print("\n== headline denominators (EMPTY as failure, /40)")
    for cond in ("hybrid-pin1000", "babelea1000-code-pin"):
        rs = [v for (_, c), v in results.items() if c == cond]
        print(f"{cond:22s} strict={sum(r['strict'] for r in rs)}/40 "
              f"repair3={sum(r['repair3'] for r in rs)}/40 repair4={sum(r['repair4'] for r in rs)}/40 "
              f"gold={sum(r['gold'] for r in rs)}/40")
    print(f"\nTOTAL scored={len(results)} repair3={sum(r['repair3'] for r in results.values())} "
          f"repair4={sum(r['repair4'] for r in results.values())}")
    with open(HERE / "cycle84_repair4_results.jsonl", "w") as f:
        for (iid, cond), v in sorted(results.items()):
            f.write(json.dumps({"id": iid, "condition": cond, **v}) + "\n")

if __name__ == "__main__":
    main()
