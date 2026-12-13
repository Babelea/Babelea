#!/usr/bin/env python3
"""Cycle 84 repair4 shape diagnosis (SPEC 12.84).

repair3 applies 22/126 scored (138/160 rows synced; raw1000
22 rows still missing on the Pi runner). This censuses the
104 repair3-failing rows at their stuck state (after trailer
strip, no-op drop, and every repair3 transform that fires),
first failing hunk per row, for further meaning-preserving
shapes using only reader diff + base tree:
  create_file: --- /dev/null hunk, target absent (strict
    repair rejects create/delete wholesale)
  drop_big_k: old locates uniquely after dropping k>4 context
    lines (incl. all-but-one anchor), location-agreement guard
  drop_k_1line: drop k<=4 leaving >=1 non-empty line (guard
    loosening from >=2)
  ws_norm_old / ws_norm_minus: whitespace-collapsed old/minus
    locates uniquely (file-exact form for -/context, + kept)
  quote_norm_old: quote-style-normalized old locates uniquely
  minus_ambig_ctx: minus occurs >1, minus+context-subset
    contiguous unique (subset of drop_big_k, counted apart)
  minus_subseq_wide: minus subsequence unique start, window
    200 / whole file (repair2 window is 40)
  old_subseq_wide: old subsequence unique start, window 200
  ambig_proximity: old occurs >1; another hunk in same file
    locates uniquely and one occurrence is strictly nearest
  ambig_new_present: old occurs >1; new side already present
    at exactly all-but-one occurrence
  target_missing variants: minus_unique_tree,
    drop1ctx_old_unique_tree, indent_old_unique_tree,
    path_variant (./, .py add/strip, -/_ swap) exists
  no_diff answer shapes.
"""
import collections, itertools, json, re, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, strict_repair, git_apply_check
from cycle82_repair2 import try_transform
from cycle83_repair3 import try_drop_k, try_retarget, strip_noop, occurrences, _tree_texts
TMP = HERE / ".tmp_eval"

def stuck_lines(diff, src):
    lines = [l for l in diff.splitlines()
             if l.strip() not in ("*** End of File ***", "*** End of File", "*** End Patch")]
    lines, _ = strip_noop(lines)
    for _ in range(8):
        cand = "\n".join(lines) + "\n"
        strict, _ = strict_repair(cand, src)
        if strict is not None and git_apply_check(strict, src)[0]:
            return None  # applies
        new_lines, shape = try_transform(lines, src, True)
        if new_lines is None:
            new_lines, shape = try_drop_k(lines, src)
        if new_lines is None:
            new_lines, shape = try_retarget(lines, src)
        if new_lines is None:
            return lines
        lines = new_lines
    return lines

def ws(s):
    return re.sub(r"\s+", " ", s.strip())

def subseq_starts(text, seq, window):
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
    best = {(r["id"], r["condition"]): r for r in rows if r.get("answer")}
    shapes = collections.Counter(); examples = {}
    def note(label, iid, cond, extra=""):
        shapes[label] += 1
        examples.setdefault(label, []).append((iid, cond, extra))
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        if not diff:
            a = r["answer"]
            kind = ("begin_patch" if "Begin Patch" in a else
                    "code_fence" if "```" in a else
                    "file_old_new" if re.search(r"^FILE[: ]", a, re.M) else
                    "refusal_or_prose")
            note(f"no_diff_{kind}", iid, cond, a[:80].replace("\n", " "))
            continue
        src = TMP / iid
        lines = stuck_lines(diff, src)
        if lines is None:
            note("repair3_ok", iid, cond); continue
        hunks = parse_hunks(lines)
        label = None
        # locate uniquely-placed hunks per file for proximity
        placed = {}
        for h_idx, b0, b1, cur, prev in hunks:
            old, new, plus, minus, flags, err = classify_body(lines[b0:b1])
            if err or not cur or cur == "/dev/null":
                continue
            path = cur[2:] if cur.startswith(("a/", "b/")) else cur
            t = src / path
            if t.is_file() and old:
                occ = occurrences(t.read_text(errors="replace").splitlines(), old)
                if len(occ) == 1:
                    placed.setdefault(path, []).append(occ[0])
        for h_idx, b0, b1, cur, prev in hunks:
            body = lines[b0:b1]
            old, new, plus, minus, flags, err = classify_body(body)
            if err:
                label = ("malformed", err); break
            if prev == "/dev/null" or (cur and not old and minus == [] and plus):
                path = cur[2:] if cur and cur.startswith(("a/", "b/")) else cur
                label = ("create_file_target_absent" if path and not (src / path).exists()
                         else "create_file_target_exists", str(path)); break
            if not cur or cur == "/dev/null":
                label = ("delete_or_nocur", str(cur)); break
            path = cur[2:] if cur.startswith(("a/", "b/")) else cur
            target = src / path
            if not target.is_file():
                variants = [path[2:] if path.startswith("./") else None,
                            path + ".py" if not path.endswith(".py") else path[:-3],
                            path.replace("-", "_"), path.replace("_", "-")]
                hit = [v for v in variants if v and (src / v).is_file()]
                if hit:
                    label = ("path_variant_exists", f"{path}->{hit[0]}"); break
                tree = _tree_texts(src)
                if minus and sum(1 for s in minus if s.strip()) >= 1:
                    hits = [rel for rel, text in tree.items() if occurrences(text, minus)]
                    nocc = sum(len(occurrences(text, minus)) for text in tree.values())
                    if nocc == 1:
                        label = ("target_missing_minus_unique_tree", f"{path}->{hits[0]}"); break
                # drop-1-context old unique in tree
                ctx_pos = [i for i, s in enumerate(old)
                           if i < len(body) and body[[j for j, b in enumerate(body)
                               if b[:1] in (" ", "-") or b == ""][i]][:1] == " "] \
                    if old else []
                found = None
                for i in ctx_pos:
                    cand = old[:i] + old[i + 1:]
                    if sum(1 for s in cand if s.strip()) < 2:
                        continue
                    nocc = sum(len(occurrences(text, cand)) for text in tree.values())
                    if nocc == 1:
                        found = "target_missing_drop1ctx_old_unique_tree"; break
                if found:
                    label = (found, path); break
                label = ("target_missing_other", path); break
            if not old:
                label = ("no_anchor", path); break
            text = target.read_text(errors="replace").splitlines()
            occ = occurrences(text, old)
            if len(occ) == 1:
                continue
            if len(occ) > 1:
                if placed.get(path):
                    dists = sorted((min(abs(o - p) for p in placed[path]), o) for o in occ)
                    if len(dists) > 1 and dists[0][0] < dists[1][0]:
                        label = ("ambig_proximity", f"{path} occ={occ} placed={placed[path]}"); break
                new_at = [o for o in occ if text[o:o + len(new)] == new]
                if len(new_at) == len(occ) - 1 and new != old:
                    label = ("ambig_new_present", f"{path} occ={occ}"); break
                label = (f"ambiguous_{len(occ)}", path); break
            # context_not_found at stuck state
            ctx_idx = [i for i, b in enumerate(body) if b[:1] == " "]
            old_pos = {}; oi = 0
            for i, b in enumerate(body):
                if b[:1] in (" ", "-") or b == "":
                    old_pos[i] = oi; oi += 1
            found = None
            # drop big k (5..all-but-anchor), agreement guard, >=2 nonempty
            for k in range(5, len(ctx_idx) + 1):
                if len(ctx_idx) > 16:
                    break
                locations = {}
                for drop in itertools.combinations(ctx_idx, k):
                    drop_old = {old_pos[i] for i in drop}
                    cand = [s for j, s in enumerate(old) if j not in drop_old]
                    if sum(1 for s in cand if s.strip()) < 2:
                        continue
                    o = occurrences(text, cand)
                    if len(o) == 1:
                        locations.setdefault(o[0], drop)
                if len(locations) == 1:
                    found = f"drop_{k}_context_agree"; break
                if len(locations) > 1:
                    found = f"drop_{k}_context_disagree"; break
            if not found:
                # drop k<=4 leaving >=1 nonempty (guard loosening)
                for k in (1, 2, 3, 4):
                    if len(ctx_idx) < k or len(ctx_idx) > 14:
                        continue
                    locations = {}
                    for drop in itertools.combinations(ctx_idx, k):
                        drop_old = {old_pos[i] for i in drop}
                        cand = [s for j, s in enumerate(old) if j not in drop_old]
                        if sum(1 for s in cand if s.strip()) < 1:
                            continue
                        o = occurrences(text, cand)
                        if len(o) == 1:
                            locations.setdefault(o[0], drop)
                    if len(locations) == 1:
                        found = f"drop_{k}_context_1line"; break
            if not found and minus and len(occurrences(text, minus)) > 1:
                found = "minus_ambiguous_no_ctx_subset"
            if not found:
                if len(occurrences([ws(s) for s in text], [ws(s) for s in old])) == 1:
                    found = "ws_norm_old_unique"
            if not found and minus:
                if len(occurrences([ws(s) for s in text], [ws(s) for s in minus])) == 1:
                    found = "ws_norm_minus_unique"
            if not found:
                q = lambda s: s.replace('"', "'")
                if len(occurrences([q(s) for s in text], [q(s) for s in old])) == 1:
                    found = "quote_norm_old_unique"
            if not found and minus:
                if len(subseq_starts(text, minus, 200)) == 1:
                    found = "minus_subseq_wide200"
                elif len(subseq_starts(text, minus, 10 ** 9)) == 1:
                    found = "minus_subseq_wholefile"
            if not found:
                if len(subseq_starts(text, old, 200)) == 1:
                    found = "old_subseq_wide200"
            if not found:
                present = sum(1 for s in old if s.strip() and s in text)
                mpresent = sum(1 for s in minus if s.strip() and s in text)
                found = f"context_not_found_present_{present}_of_{len(old)}_minus_{mpresent}_of_{len(minus)}"
            label = (found, path); break
        if label is None:
            label = ("stuck_no_failing_hunk", "")
        note(label[0], iid, cond, label[1])
    for label, n in shapes.most_common():
        print(f"{n:4d} {label}  e.g. {examples.get(label, [])[:3]}")

if __name__ == "__main__":
    main()
