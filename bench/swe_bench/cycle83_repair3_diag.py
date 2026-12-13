#!/usr/bin/env python3
"""Cycle 83 repair3 shape diagnosis (SPEC 12.83).

repair2i applies 18/124 scored. This enumerates, on the
remaining failing rows, further candidate shapes that keep
every +/- line byte-identical (except indent forms) and use
only the reader diff + base tree:
  suffix_path: reader target path is a component-suffix of
    exactly one tree path, or vice versa (path completion,
    not guessing among candidates)
  drop_k_context: old side locates uniquely after dropping
    k context lines (k=2..4; k=1 is repair2)
  old_subsequence: old side (context+minus) occurs once as
    ordered subsequence in a 60-line window
  minus_ambiguous_context: minus occurs >1 but a context
    subset disambiguates contiguously (subset of drop_k)
  ambiguous_header: old occurs >1 and the @@ header line
    number equals exactly one occurrence start
  strip_match: old locates uniquely after stripping leading
    whitespace from every old line (per-line indent form)
  trailing_ws: old locates uniquely after rstrip
First failing hunk per row decides, as in cycle82 diag.
"""
import collections, itertools, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, HEADER_RE
_IDX={}
def occurrences(text, seq):
    if not seq: return []
    key=id(text)
    if key not in _IDX:
        d={}
        for i,l in enumerate(text): d.setdefault(l,[]).append(i)
        _IDX.clear(); _IDX[key]=d
    return [k for k in _IDX[key].get(seq[0],[]) if text[k:k+len(seq)]==seq]
from cycle82_repair2 import repair2
TMP = HERE / ".tmp_eval"

def subseq_starts(text, seq, window=60):
    starts = []
    for s in range(len(text)):
        if text[s] != seq[0]:
            continue
        j = s; ok = True
        for m in seq[1:]:
            j += 1
            while j < len(text) and j - s < window and text[j] != m:
                j += 1
            if j >= len(text) or j - s >= window:
                ok = False; break
        if ok:
            starts.append(s)
    return starts

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {}
    for r in rows:
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    global OKSET
    OKSET = {(json.loads(l)["id"], json.loads(l)["condition"])
             for l in open(HERE / "cycle82_repair2_results.jsonl")
             if json.loads(l)["repair2i"]}
    shapes = collections.Counter()
    examples = {}
    tree_cache = {}
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        if not diff:
            shapes["no_diff"] += 1; continue
        src = TMP / iid
        if (iid, cond) in OKSET:
            shapes["repair2i_ok"] += 1; continue
        lines = [l for l in diff.splitlines()
                 if l.strip() not in ("*** End of File ***", "*** End of File", "*** End Patch")]
        hunks = parse_hunks(lines)
        label = "other"
        for h_idx, b0, b1, cur_file, prev_file in hunks:
            body = lines[b0:b1]
            old, new, plus, minus, flags, err = classify_body(body)
            if err or not cur_file:
                label = "malformed"; break
            path = cur_file[2:] if cur_file.startswith(("a/", "b/")) else cur_file
            target = src / path
            if not target.is_file():
                if iid not in tree_cache:
                    tree_cache[iid] = [str(p.relative_to(src)) for p in src.rglob("*.py")]
                tree = tree_cache[iid]
                pc = path.split("/")
                suffix = [t for t in tree if t.split("/")[-len(pc):] == pc]
                rev = [t for t in tree if pc[-len(t.split("/")):] == t.split("/")]
                if len(suffix) == 1:
                    label = "suffix_path_unique"
                elif len(rev) == 1:
                    label = "rev_suffix_path_unique"
                elif suffix or rev:
                    label = f"suffix_path_ambig_{len(suffix)}_{len(rev)}"
                else:
                    label = "target_missing_no_suffix"
                break
            if not old:
                label = "no_anchor"; break
            text = target.read_text(errors="replace").splitlines()
            occ = occurrences(text, old)
            if len(occ) == 1:
                continue
            if len(occ) > 1:
                m = HEADER_RE.match(lines[h_idx])
                if m and (int(m.group(1)) - 1) in occ:
                    label = "ambiguous_header_exact"
                else:
                    label = f"ambiguous_{len(occ)}_header_{m.group(1) if m else 'bare'}"
                break
            # context_not_found: try shapes
            ctx_idx = [i for i, b in enumerate(body) if b[:1] == " "]
            old_pos = {}; oi = 0
            for i, b in enumerate(body):
                if b[:1] in (" ", "-") or b == "":
                    old_pos[i] = oi; oi += 1
            found = None
            for k in (2, 3, 4):
                if len(ctx_idx) > 14 and k > 2: break
                if len(ctx_idx) < k:
                    break
                for drop in itertools.combinations(ctx_idx, k):
                    drop_old = {old_pos[i] for i in drop}
                    cand = [s for j, s in enumerate(old) if j not in drop_old]
                    if cand and len(occurrences(text, cand)) == 1:
                        found = f"drop_{k}_context"; break
                if found:
                    break
            if not found and minus and len(occurrences(text, minus)) > 1:
                found = "minus_ambiguous"
            if not found:
                st = subseq_starts(text, old)
                if len(st) == 1:
                    found = "old_subsequence_unique"
            if not found:
                stripped = [s.strip() for s in old]
                text_stripped = [s.strip() for s in text]
                if len(occurrences(text_stripped, stripped)) == 1:
                    found = "strip_match_unique"
            if not found:
                if len(occurrences([s.rstrip() for s in text],
                                   [s.rstrip() for s in old])) == 1:
                    found = "trailing_ws_unique"
            if not found:
                present = sum(1 for s in old if s.strip() and s in text)
                found = f"context_not_found_present_{present}_of_{len(old)}"
            label = found
            break
        shapes[label] += 1
        examples.setdefault(label, []).append((iid, cond))
    for label, n in shapes.most_common():
        print(f"{n:4d} {label}  e.g. {examples.get(label, [])[:3]}")

if __name__ == "__main__":
    main()
