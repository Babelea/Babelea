"""Cycle 20 pack scorer: both-covered / supporting coverage / avg tok
per variant x budget, from cycle20_sweep JSONL outputs.

Usage: cycle20_score.py <sweep.jsonl> [<sweep2.jsonl> ...]
Conditions are <variant><budget>; printed sorted by both@250 desc.
"""
import json, re, collections, sys
from pathlib import Path

HERE = Path(__file__).parent
sample = {r["id"]: r for r in map(json.loads, open(HERE / "sample.jsonl"))}
tok_re = re.compile(r"[a-z0-9]+")


def coverage(pack_texts, sentence):
    need = collections.Counter(tok_re.findall(sentence.lower()))
    have = collections.Counter(tok_re.findall(" ".join(pack_texts).lower()))
    if not need:
        return 1.0
    return sum(min(n, have[t]) for t, n in need.items()) / sum(need.values())


for path in sys.argv[1:]:
    rows = [json.loads(l) for l in open(path)]
    conds = sorted({r["condition"] for r in rows})
    stats = {}
    for cond in conds:
        sel = [r for r in rows if r["condition"] == cond]
        covs, both = [], 0
        per_type = collections.Counter()
        for r in sel:
            sup = sample[r["id"]]["supporting"]
            cs = [coverage(r["pack_texts"], s["sentence"]) for s in sup]
            covs += cs
            ok = all(c >= 0.8 for c in cs)
            both += ok
            per_type[r["category"]] += ok
        stats[cond] = dict(
            n=len(sel), both=both, cov=sum(covs) / len(covs),
            tok=sum(r["pack_tokens"] for r in sel) / len(sel),
            facts=sum(r["pack_facts"] for r in sel) / len(sel),
            bridge=per_type["bridge"], comp=per_type["comparison"],
            cand=sum(r["candidates"] for r in sel) / len(sel),
        )
    variants = sorted({re.sub(r"(100|250|500)$", "", c) for c in conds},
                      key=lambda v: -stats.get(v + "250", {}).get("both", 0))
    print(f"== {path} ==")
    print(f"{'variant':16} {'both100':>7} {'both250':>7} {'both500':>7} "
          f"{'cov250':>7} {'cov500':>7} {'tok250':>7} {'br250':>5} {'cp250':>5} {'cand':>8}")
    for v in variants:
        def g(b, k):
            return stats.get(f"{v}{b}", {}).get(k, float("nan"))
        print(f"{v:16} {g(100,'both'):7.0f} {g(250,'both'):7.0f} {g(500,'both'):7.0f} "
              f"{g(250,'cov'):7.3f} {g(500,'cov'):7.3f} {g(250,'tok'):7.0f} "
              f"{g(250,'bridge'):5.0f} {g(250,'comp'):5.0f} {g(250,'cand'):8.0f}")
