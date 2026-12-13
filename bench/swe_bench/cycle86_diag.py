#!/usr/bin/env python3
"""Cycle 86 repair5 shape diagnosis, round 2 (SPEC 12.86).

Censuses repair4-failing scored rows at their repair4 stuck
state for shapes not covered by cycle84/85 censuses:
  minus_crossfile_unique: first failing hunk (not_found or
    target_missing) whose '-' lines occur exactly once in
    the whole tree (tests excluded, target file excluded);
    retarget + minus_only would apply with +/- unchanged.
    Tiers: >=2 nonblank minus lines; 1 nonblank minus line
    with stripped length >= 20 (specificity guard).
  minus_basename_disambig: '-' lines occur in >1 tree file
    but exactly one hit file shares the reader path basename
    and contains them exactly once.
  minus_suffix_disambig: same, reader path is a suffix of
    exactly one hit file path.
  gutter_prefix: body lines carry a line-number gutter
    (NNN| or NNN:) whose stripping makes old side locate
    uniquely in the target file.
  trailing_ws_unique: old side locates uniquely after
    rstrip on both sides.
  tab_expand_unique: old side locates uniquely after
    expandtabs(4) or expandtabs(8) on both sides.
  multi_diff_answer: answer contains a second diff block
    beyond what extract_diff returns.
Reader diff + base tree only; no gold/test material.
"""
import collections, json, re, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff
from cycle83_repair3 import occurrences, _tree_texts
from cycle85_diag import stuck_lines, hunk_info
TMP = HERE / ".tmp_eval"
GUTTER = re.compile(r"^\s*\d+\s*[|:]\s?")

def tree_hits(src, seq, exclude):
    hits = []
    for rel, text in _tree_texts(src).items():
        if rel == exclude:
            continue
        o = occurrences(text, seq)
        hits.extend(rel for _ in o)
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
            n_fail += 1; continue
        if r["answer"].count("diff --git ") > diff.count("diff --git "):
            note("multi_diff_answer", iid, cond,
                 f"answer={r['answer'].count('diff --git ')} "
                 f"extracted={diff.count('diff --git ')}")
        src = TMP / iid
        lines = stuck_lines(diff, src)
        if lines is None:
            n_ok += 1; continue
        n_fail += 1
        if not lines:
            continue
        infos = hunk_info(lines, src)
        for info in infos:
            if info["status"] == "ok_unique":
                continue
            # first failing hunk only, mirroring repair loop
            minus = info["minus"]
            nonblank = [s for s in minus if s.strip()]
            if info["status"] in ("not_found", "target_missing") and nonblank:
                hits = tree_hits(src, minus, info["path"])
                if len(hits) == 1:
                    tier = ("ge2" if len(nonblank) >= 2 else
                            "1specific" if len(nonblank[0].strip()) >= 20
                            else "1generic")
                    ctx = [b[1:] for b in info["body"]
                           if b[:1] == " " and len(b[1:].strip()) >= 20]
                    hit_text = _tree_texts(src)[hits[0]]
                    corrob = sum(1 for c in ctx if c in hit_text)
                    note(f"minus_crossfile_unique_{tier}_ctx{corrob}",
                         iid, cond,
                         f"{info['path']}->{hits[0]} minus={len(minus)}")
                elif len(hits) > 1:
                    base = Path(info["path"]).name
                    same_base = [h for h in set(hits)
                                 if Path(h).name == base
                                 and hits.count(h) == 1]
                    if len(same_base) == 1:
                        note("minus_basename_disambig", iid, cond,
                             f"{info['path']}->{same_base[0]} hits={len(hits)}")
                    suffix = [h for h in set(hits)
                              if h.endswith("/" + info["path"])
                              and hits.count(h) == 1]
                    if len(suffix) == 1:
                        note("minus_suffix_disambig", iid, cond,
                             f"{info['path']}->{suffix[0]} hits={len(hits)}")
            if info["status"] == "not_found" and info["text"] is not None:
                old, text = info["old"], info["text"]
                stripped = [GUTTER.sub("", s) for s in old]
                if stripped != old and len(occurrences(text, stripped)) == 1:
                    note("gutter_prefix_unique", iid, cond, info["path"])
                rold = [s.rstrip() for s in old]
                rtext = [s.rstrip() for s in text]
                if rold != old and len(occurrences(rtext, rold)) == 1:
                    note("trailing_ws_unique", iid, cond, info["path"])
                for w in (4, 8):
                    told = [s.expandtabs(w) for s in old]
                    ttext = [s.expandtabs(w) for s in text]
                    if told != old and len(occurrences(ttext, told)) == 1:
                        note(f"tab_expand{w}_unique", iid, cond, info["path"])
                        break
            break
    print(f"scored={len(best)} repair4_ok={n_ok} failing={n_fail}")
    for label, n in shapes.most_common():
        print(f"{n:4d} {label}")
        for e in examples.get(label, [])[:8]:
            print(f"     {e}")
    if not shapes:
        print("no new shapes")

if __name__ == "__main__":
    main()
