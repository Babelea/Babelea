"""Score hotpot_export pack files: both-covered / coverage / tok."""
import json, re, collections, sys
from pathlib import Path

HERE = Path(__file__).parent
sample = {r["id"]: r for r in map(json.loads, open(HERE / "sample.jsonl"))}
tok_re = re.compile(r"[a-z0-9]+")


def cov(texts, sent):
    need = collections.Counter(tok_re.findall(sent.lower()))
    have = collections.Counter(tok_re.findall(" ".join(texts).lower()))
    return sum(min(n, have[t]) for t, n in need.items()) / sum(need.values())


for name in sys.argv[1:]:
    rows = [json.loads(l) for l in open(name)]
    print(f"== {name}")
    for cond in sorted({r["condition"] for r in rows}):
        sel = [r for r in rows if r["condition"] == cond]
        covs, both, pt = [], 0, collections.Counter()
        for r in sel:
            cs = [cov(r["pack_texts"], s["sentence"])
                  for s in sample[r["id"]]["supporting"]]
            covs += cs
            ok = all(c >= 0.8 for c in cs)
            both += ok
            pt[r["category"]] += ok
        print(f"{cond:24} both {both:3d} cov {sum(covs)/len(covs):.3f} "
              f"tok {sum(r['pack_tokens'] for r in sel)/len(sel):.0f} "
              f"br {pt['bridge']} cp {pt['comparison']} "
              f"cand {sum(r['candidates'] for r in sel)/len(sel):.0f}")
