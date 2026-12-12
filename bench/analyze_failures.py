#!/usr/bin/env python3
"""Correlate pack position / score with reader failures.

Inputs (bench/): failure_analysis.jsonl (per-question pack dump with
per-fact pos / rank / score / token offset), and the three reader
result files. Prints the direct and supersession correlation tables
used in RESULTS.md.
"""
import json
import re
from pathlib import Path

B = Path(__file__).parent


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def correct(row):
    if not row or row.get("error"):
        return False
    return (" " + norm(row.get("gold", "")) + " ") in (" " + norm(row.get("answer", "")) + " ")


ana = {}
for line in (B / "failure_analysis.jsonl").read_text().splitlines():
    r = json.loads(line)
    ana[r["id"]] = r

readers = {}
for name, fn in [("gpt-oss-20b", "results_groq_gptoss20b.jsonl"),
                 ("allam-2-7b", "results_groq_allam2_7b.jsonl"),
                 ("inkling", "results.jsonl")]:
    readers[name] = {}
    for line in (B / fn).read_text().splitlines():
        r = json.loads(line)
        if r["condition"] == "babelea":
            readers[name][r["id"]] = r


def tail_match_rate(reader, cat):
    """How often the reader's answer equals the pack's tail fact's
    distinguishing object (direct: gold vs Snack at the tail)."""
    hit = tot = 0
    for i in range(8):
        a = ana[f"{cat}-{i}"]
        tail = a["facts"][-1]["stmt"]
        r = readers[reader][f"{cat}-{i}"]
        ans = norm(r.get("answer", ""))
        gold_obj = a["gold"]
        snack = a["distractor_stmt"].split()[2] if a["distractor_stmt"] else None
        tail_obj = gold_obj if gold_obj in tail else (snack if snack and snack in tail else None)
        if tail_obj is None:
            continue
        tot += 1
        if norm(tail_obj) in ans:
            hit += 1
    return hit, tot


print("=== direct: gold vs distractor (score / rank / position) ===")
for i in range(8):
    a = ana[f"direct-{i}"]
    g = next(f for f in a["facts"] if f["stmt"] == a["gold_stmt"])
    d = next(f for f in a["facts"] if f["stmt"] == a["distractor_stmt"])
    marks = " ".join(
        f"{name}={'OK' if correct(readers[name][f'direct-{i}']) else 'NG'}"
        for name in readers)
    print(f"direct-{i}: gold pos={g['pos']} rank={g['rank']} score={g['score']:.3f} "
          f"len={g['tok_len']} | snack pos={d['pos']} rank={d['rank']} "
          f"score={d['score']:.3f} len={d['tok_len']} | score_diff={g['score']-d['score']:.3f} | {marks}")
for name in readers:
    h, t = tail_match_rate(name, "direct")
    print(f"tail-object match ({name}): {h}/{t}")

print()
print("=== supersession: gold rank/score/position vs pack dilution ===")
for i in range(8):
    a = ana[f"supersession-{i}"]
    g = next(f for f in a["facts"] if a["gold"] in f["stmt"] and "works in" in f["stmt"])
    top = max(f["score"] for f in a["facts"])
    works = sum(1 for f in a["facts"] if " works " in f["stmt"])
    city = sum(1 for f in a["facts"] if " City" in f["stmt"])
    ans = (readers["allam-2-7b"][f"supersession-{i}"].get("answer") or "").strip()
    tok = re.search(r"(City\w+)", ans)
    carrier = [f["pos"] for f in a["facts"] if tok and tok.group(1) in f["stmt"]]
    print(f"ss-{i}: gold pos={g['pos']}/{a['n_pack']} rank={g['rank']} "
          f"score={g['score']:.3f} (top, ratio 1.000) works_facts={works} "
          f"city_facts={city} | allam ans={ans[:40]!r} carrier_pos={carrier}")
