#!/usr/bin/env python3
"""Cycle 83 cross-file location diagnosis (SPEC 12.83).

For repair3-failing rows, does a failing hunk's old side
occur exactly once across the whole base tree (.py, tests
excluded)? If so the reader quoted exact lines but named
the wrong/missing file, and retargeting is deterministic
content location, not target guessing. Also counts
duplicate hunks and blank-context-drop locations.
"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body
from cycle83_repair3 import occurrences, strip_noop
TMP = HERE / ".tmp_eval"

def is_test(p):
    parts = p.split("/")
    return any(x in ("tests", "test") for x in parts) or \
        parts[-1].startswith("test_") or parts[-1].endswith("_test.py") or \
        parts[-1] == "conftest.py"

_cache = {}
def tree_texts(iid):
    if iid not in _cache:
        src = TMP / iid
        texts = {}
        for p in src.rglob("*.py"):
            rel = str(p.relative_to(src))
            if is_test(rel):
                continue
            texts[rel] = p.read_text(errors="replace").splitlines()
        _cache.clear(); _cache[iid] = texts
    return _cache[iid]

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {(r["id"], r["condition"]): r for r in rows if r.get("answer")}
    res = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
           for l in open(HERE / "cycle83_repair3_results.jsonl")}
    counts = collections.Counter()
    for (iid, cond), r in sorted(best.items()):
        if res[(iid, cond)]["repair3"]:
            continue
        diff = extract_diff(r["answer"])
        if not diff:
            counts["no_diff_refusal_or_other"] += 1
            continue
        lines = [l for l in diff.splitlines()
                 if l.strip() not in ("*** End of File ***", "*** End of File", "*** End Patch")]
        lines, _ = strip_noop(lines)
        hunks = parse_hunks(lines)
        seen = collections.Counter()
        for h_idx, b0, b1, cur, prev in hunks:
            seen[tuple(lines[b0:b1])] += 1
        if any(v > 1 for v in seen.values()):
            counts["rows_with_duplicate_hunk"] += 1
        # first failing hunk
        label = "other"
        for h_idx, b0, b1, cur, prev in hunks:
            body = lines[b0:b1]
            old, new, plus, minus, flags, err = classify_body(body)
            if err or not cur or not old:
                label = "malformed_or_no_anchor"; break
            path = cur[2:] if cur.startswith(("a/", "b/")) else cur
            target = TMP / iid / path
            if target.is_file():
                text = target.read_text(errors="replace").splitlines()
                occ = occurrences(text, old)
                if len(occ) == 1:
                    continue
                if len(occ) > 1:
                    label = "ambiguous_in_file"; break
            # cross-file unique?
            if sum(1 for s in old if s.strip()) >= 2:
                hits = []
                for rel, text in tree_texts(iid).items():
                    o = occurrences(text, old)
                    if o:
                        hits.extend((rel, k) for k in o)
                        if len(hits) > 1:
                            break
                if len(hits) == 1:
                    label = f"crossfile_unique:{hits[0][0]}"
                    break
                if len(hits) > 1:
                    label = "crossfile_ambiguous"; break
            label = "old_absent_everywhere"
            break
        counts[label.split(":")[0]] += 1
        if label.startswith("crossfile_unique"):
            print(iid, cond, label)
    print(counts)

if __name__ == "__main__":
    main()
