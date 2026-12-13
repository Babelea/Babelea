#!/usr/bin/env python3
"""Cycle 85 repair5 shape diagnosis (SPEC 12.85).

Censuses repair4-failing scored rows at their repair4 stuck
state for shapes not covered by the cycle-84 censuses
(cycle84_diag{,2,3}.py: drop-big-k, ws/quote norm, subseq
wide, blank-drop, dedupe, indent shift, specific anchor,
context align, target-missing variants, pure-add anchors):
  partial_salvage: >=2 hunks, >=1 hunk old-side locates
    uniquely, >=1 fails; dropping the failing hunks would
    leave an applying subset (meaning question priced
    separately: subset is reader-authored, but incomplete)
  already_applied_hunk: new side occurs exactly once and
    old side absent (hunk already present in base tree)
  fuzzy_one_line: contiguous window matching old side in
    all but exactly one line, that line similar (difflib
    ratio on stripped >= 0.8), unique such window; split by
    differing line kind (context vs minus) and ratio band;
    prefix/suffix truncation flagged
  basename_retarget: target missing, exactly one tree file
    shares the basename, and minus (or old) locates
    uniquely inside it (weaker than old-unique-tree
    retarget, which repair3 already does)
  multiset_window: old side is a permutation of exactly
    one contiguous file window (order scrambled)
  stuck_all_hunks_locate: every hunk old-side locates
    uniquely yet strict/git-apply fails (overlap/order/
    duplicate diagnosis)
Reader diff + base tree only; no gold/test material.
"""
import collections, difflib, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, strict_repair, git_apply_check
from cycle82_repair2 import try_transform
from cycle83_repair3 import try_drop_k, try_retarget, strip_noop, occurrences, _tree_texts
from cycle84_repair4 import try_minus_indent_shift, try_specific_anchor
TMP = HERE / ".tmp_eval"

def stuck_lines(diff, src):
    lines = [l for l in diff.splitlines()
             if l.strip() not in ("*** End of File ***", "*** End of File", "*** End Patch")]
    lines, _ = strip_noop(lines)
    for _ in range(8):
        cand = "\n".join(lines) + "\n"
        strict, _ = strict_repair(cand, src)
        if strict is not None and git_apply_check(strict, src)[0]:
            return None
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
            return lines
        lines = new_lines
    return lines

def hunk_info(lines, src):
    infos = []
    for h_idx, b0, b1, cur, prev in parse_hunks(lines):
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        path = cur[2:] if cur and cur.startswith(("a/", "b/")) else cur
        info = {"path": path, "body": body, "old": old, "new": new,
                "plus": plus, "minus": minus, "err": err, "prev": prev,
                "status": None, "text": None}
        if err:
            info["status"] = "malformed"
        elif not cur or cur == "/dev/null":
            info["status"] = "delete_or_nocur"
        elif prev == "/dev/null":
            info["status"] = "create_file"
        elif not (Path(src) / path).is_file():
            info["status"] = "target_missing"
        elif not old:
            info["status"] = "no_anchor"
        else:
            text = (Path(src) / path).read_text(errors="replace").splitlines()
            info["text"] = text
            occ = occurrences(text, old)
            info["occ"] = occ
            info["status"] = ("ok_unique" if len(occ) == 1 else
                              "ambiguous" if len(occ) > 1 else "not_found")
        infos.append(info)
    return infos

def fuzzy_one(info):
    old, text, body = info["old"], info["text"], info["body"]
    if len(old) < 2 or sum(1 for s in old if s.strip()) < 2:
        return None
    index = collections.defaultdict(list)
    for i, l in enumerate(text):
        index[l].append(i)
    votes = collections.Counter()
    for j, line in enumerate(old):
        for pos in index.get(line, []):
            if 0 <= pos - j <= len(text) - len(old):
                votes[pos - j] += 1
    hits = []
    for off, v in votes.items():
        if v < len(old) - 1:
            continue
        mism = [j for j in range(len(old)) if text[off + j] != old[j]]
        if len(mism) != 1:
            continue
        j = mism[0]
        a, b = old[j].strip(), text[off + j].strip()
        ratio = difflib.SequenceMatcher(None, a, b).ratio() if a or b else 0
        if ratio < 0.8:
            continue
        kinds = [bb[:1] for bb in body if bb[:1] in (" ", "-") or bb == ""]
        kind = "minus" if kinds[j] == "-" else "context"
        trunc = bool(a and b and (b.startswith(a) or a.startswith(b)
                                  or b.endswith(a) or a.endswith(b)))
        hits.append((off, j, kind, round(ratio, 3), trunc, a[:70], b[:70]))
    return hits

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {(r["id"], r["condition"]): r for r in rows if r.get("answer")}
    shapes = collections.Counter(); examples = {}
    def note(label, iid, cond, extra=""):
        shapes[label] += 1
        examples.setdefault(label, []).append((iid, cond, extra))
    n_ok = n_fail = 0
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        if not diff:
            note("no_diff", iid, cond); n_fail += 1; continue
        src = TMP / iid
        lines = stuck_lines(diff, src)
        if lines is None:
            n_ok += 1; continue
        n_fail += 1
        if not lines:
            note("noop_only_patch", iid, cond); continue
        infos = hunk_info(lines, src)
        statuses = [i["status"] for i in infos]
        if infos and all(s == "ok_unique" for s in statuses):
            cand = "\n".join(lines) + "\n"
            strict, diag = strict_repair(cand, src)
            note("stuck_all_hunks_locate", iid, cond,
                 f"hunks={len(infos)} files={[i['path'] for i in infos]} "
                 f"occ={[i['occ'] for i in infos]} diag={diag}")
            continue
        ok = [i for i in infos if i["status"] == "ok_unique"]
        bad = [i for i in infos if i["status"] != "ok_unique"]
        if ok and bad:
            same = any(b["path"] in {o["path"] for o in ok} for b in bad)
            note(f"partial_salvage_{'same_file' if same else 'other_file'}",
                 iid, cond,
                 f"ok={len(ok)} bad={[(b['path'], b['status']) for b in bad]}")
        for info in infos:
            if info["status"] == "not_found" and info["new"]:
                if len(occurrences(info["text"], info["new"])) == 1:
                    note("already_applied_hunk", iid, cond, info["path"])
            if info["status"] == "target_missing":
                base = Path(info["path"]).name
                tree = _tree_texts(src)
                same_base = [rel for rel in tree if Path(rel).name == base]
                if len(same_base) == 1:
                    text = tree[same_base[0]]
                    for name, seq in (("old", info["old"]), ("minus", info["minus"])):
                        if seq and sum(1 for s in seq if s.strip()) >= 2 and \
                                len(occurrences(text, seq)) == 1:
                            note(f"basename_retarget_{name}_unique", iid, cond,
                                 f"{info['path']}->{same_base[0]}")
                elif len(same_base) > 1:
                    note("basename_retarget_ambiguous_base", iid, cond,
                         f"{info['path']} cands={same_base[:4]}")
        # first failing hunk deep shapes
        for info in infos:
            if info["status"] != "not_found":
                if info["status"] == "ok_unique":
                    continue
                break
            hits = fuzzy_one(info)
            if hits and len(hits) == 1:
                off, j, kind, ratio, trunc, a, b = hits[0]
                band = "ge0.95" if ratio >= 0.95 else "0.9-0.95" if ratio >= 0.9 else "0.8-0.9"
                note(f"fuzzy_one_{kind}_{band}{'_trunc' if trunc else ''}",
                     iid, cond, f"{info['path']} ratio={ratio} old={a!r} file={b!r}")
            elif hits:
                note("fuzzy_one_multi_window", iid, cond,
                     f"{info['path']} hits={len(hits)}")
            # multiset window
            old, text = info["old"], info["text"]
            if 2 <= len(old) <= 30:
                target = collections.Counter(old)
                win = collections.Counter(text[:len(old)])
                found = []
                for s in range(len(text) - len(old) + 1):
                    if s:
                        win[text[s - 1]] -= 1
                        if win[text[s - 1]] == 0:
                            del win[text[s - 1]]
                        win[text[s + len(old) - 1]] += 1
                    if win == target and text[s:s + len(old)] != old:
                        found.append(s)
                if len(found) == 1:
                    note("multiset_window_unique", iid, cond,
                         f"{info['path']} off={found[0]}")
                elif found:
                    note("multiset_window_multi", iid, cond,
                         f"{info['path']} n={len(found)}")
            break
    print(f"scored={len(best)} repair4_ok={n_ok} failing={n_fail}")
    for label, n in shapes.most_common():
        print(f"{n:4d} {label}")
        for e in examples.get(label, [])[:6]:
            print(f"     {e}")

if __name__ == "__main__":
    main()
