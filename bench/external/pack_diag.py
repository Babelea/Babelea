"""Pack-level diagnosis (no reader calls): supporting-fact coverage
per condition. A supporting sentence counts as covered when >=80%
of its normalized tokens appear in the pack's concatenated texts
(atomizer may split a sentence into fragments; raw units are whole
sentences). Also reports pack size and empty-pack rate."""
import json, re, collections
from pathlib import Path

HERE = Path(__file__).parent
sample = {json.loads(l)["id"]: json.loads(l)
          for l in open(HERE / "sample.jsonl")}
tok_re = re.compile(r"[a-z0-9]+")

def coverage(pack_texts, sentence):
    need = collections.Counter(tok_re.findall(sentence.lower()))
    have = collections.Counter(tok_re.findall(" ".join(pack_texts).lower()))
    if not need:
        return 1.0
    return sum(min(n, have[t]) for t, n in need.items()) / sum(need.values())

rows = []
for name in ["raw_packs.jsonl", "babelea_packs.jsonl"]:
    rows += [json.loads(l) for l in open(HERE / name)]

conds = ["raw250", "raw500", "babelea250", "babelea500",
         "babelea250-nobridge", "babelea250-nogate"]
for cond in conds:
    sel = [r for r in rows if r["condition"] == cond]
    covs, both, empty = [], 0, 0
    for r in sel:
        sup = sample[r["id"]]["supporting"]
        cs = [coverage(r["pack_texts"], s["sentence"]) for s in sup]
        covs += cs
        both += all(c >= 0.8 for c in cs)
        empty += r["pack_facts"] == 0
    n = len(sel)
    print(f"{cond:22} n={n} avg_facts={sum(r['pack_facts'] for r in sel)/n:5.1f} "
          f"avg_tok={sum(r['pack_tokens'] for r in sel)/n:6.0f} "
          f"sup_cov={sum(covs)/len(covs):.3f} both_covered={both}/{n} empty={empty}")
    for qtype in ["bridge", "comparison"]:
        sub = [r for r in sel if r["category"] == qtype]
        b = sum(all(coverage(r["pack_texts"], s["sentence"]) >= 0.8
                    for s in sample[r["id"]]["supporting"]) for r in sub)
        print(f"    {qtype:10} both_covered={b}/{len(sub)}")
