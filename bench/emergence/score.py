"""Score emergence reader results with premise-presence separation.

Usage: score.py <tasks.jsonl> <prompts.jsonl> <results.jsonl> [...]
Correctness: entity = normalized exact match; set = name-set
equality; number = first integer equals gold; yesno = first
yes/no word equals gold.
"""
import json
import re
import sys
from collections import defaultdict


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def correct(answer_type, gold, answer):
    a = (answer or "").strip()
    if answer_type == "entity":
        return norm(a) == norm(gold)
    if answer_type == "set":
        got = {norm(x) for x in a.split(",") if norm(x)}
        want = {norm(x) for x in gold.split(",")}
        return got == want
    if answer_type == "number":
        m = re.search(r"-?\d+", a.replace(",", ""))
        return bool(m) and int(m.group()) == int(gold)
    if answer_type == "yesno":
        m = re.search(r"\b(yes|no)\b", a.lower())
        return bool(m) and m.group(1) == gold.lower()
    raise ValueError(answer_type)


def main():
    tasks = {json.loads(l)["id"]: json.loads(l)
             for l in open(sys.argv[1]) if l.strip()}
    prompts = {}
    for l in open(sys.argv[2]):
        if l.strip():
            r = json.loads(l)
            prompts[(r["id"], r["condition"])] = r
    # raw premise presence from pack texts
    for (tid, cond), r in prompts.items():
        if cond == "raw250" and "_pack_texts" in r:
            prem = tasks[tid]["premises"]
            r["premises_in_pack"] = sum(
                1 for p in prem if p in r["_pack_texts"])
            concl = tasks[tid]["conclusion"]
            r["conclusion_in_pack"] = bool(
                concl and concl in r["_pack_texts"])
    results = []
    for path in sys.argv[3:]:
        for l in open(path):
            if l.strip():
                results.append(json.loads(l))
    by_cond = defaultdict(list)
    by_cond_fam = defaultdict(list)
    for r in results:
        p = prompts.get((r["id"], r["condition"]))
        if p is None:
            continue
        ok = correct(p["answer_type"], p["gold"], r.get("answer", ""))
        all_prem = (p["premises_in_pack"] is not None
                    and p["premises_in_pack"] == p["premises_total"])
        reach = all_prem or p.get("conclusion_in_pack", False)
        by_cond[r["condition"]].append((ok, all_prem, reach, r))
        by_cond_fam[(r["condition"], p["family"])].append(ok)
    for cond in sorted(by_cond):
        rows = by_cond[cond]
        n = len(rows)
        acc = sum(ok for ok, *_ in rows)
        reach_rows = [ok for ok, _, reach, _ in rows if reach]
        noreach = [ok for ok, _, reach, _ in rows if not reach]
        errs = sum(1 for *_, r in rows if r.get("error"))
        print(f"{cond:12} n={n} correct={acc} acc={acc/n:.3f} "
              f"reach={len(reach_rows)}/{n} "
              f"acc|reach={sum(reach_rows)}/{len(reach_rows)}"
              f"{'=' + format(sum(reach_rows)/len(reach_rows), '.3f') if reach_rows else ''} "
              f"acc|no-reach={sum(noreach)}/{len(noreach)} errors={errs}")
    print()
    fams = sorted({f for _, f in by_cond_fam})
    conds = sorted(by_cond)
    print("family      " + " ".join(f"{c:>12}" for c in conds))
    for fam in fams:
        cells = []
        for c in conds:
            v = by_cond_fam.get((c, fam), [])
            cells.append(f"{sum(v)}/{len(v)}" if v else "-")
        print(f"{fam:12}" + " ".join(f"{x:>12}" for x in cells))


if __name__ == "__main__":
    main()
