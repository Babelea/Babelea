"""Cycle 19 pack-level diagnosis: budget sweep x corpus scale.

Conditions (n=100 sampled HotpotQA questions, 241 supporting
sentences; covered = >=80% of supporting tokens in pack texts):
  small corpus (996 paragraphs) / large corpus (66,635 paragraphs)
  raw{100,250,500}          BM25 sentence units
  babelea{100,250,500}      current pipeline, titled serialization
  babelea-c15{100,250,500}  cycle-15 configuration reproduced on the
                            current binary via env off-switches
                            (alpha=1, no surface fold, no bridge-max,
                            no prose floor/anchor/hybrid, untitled;
                            cycle-18 entity fixes retained, no switch)
Large-corpus conditions carry a -large suffix.
"""
import json, re, collections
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


def load(name, rename):
    rows = []
    for r in map(json.loads, open(HERE / name)):
        c = rename.get(r["condition"])
        if c:
            r = dict(r, condition=c)
            rows.append(r)
    return rows


rows = []
rows += load("raw_packs_cycle19.jsonl",
             {f"raw{b}": f"raw{b}" for b in (100, 250, 500)})
rows += load("raw_packs_cycle19_large.jsonl",
             {f"raw{b}-large": f"raw{b}-large" for b in (100, 250, 500)})
rows += load("babelea_packs_cycle19.jsonl",
             {f"babelea{b}": f"babelea{b}" for b in (100, 250, 500)})
rows += load("babelea_packs_cycle19_c15config.jsonl",
             {f"babelea{b}-notitle": f"babelea-c15{b}" for b in (100, 250, 500)})
rows += load("babelea_packs_cycle19_large.jsonl",
             {f"babelea{b}": f"babelea{b}-large" for b in (100, 250, 500)})
rows += load("babelea_packs_cycle19_large_c15config.jsonl",
             {f"babelea{b}-notitle": f"babelea-c15{b}-large"
              for b in (100, 250, 500)})

order = []
for suffix in ("", "-large"):
    for fam in ("raw", "babelea", "babelea-c15"):
        for b in (100, 250, 500):
            order.append(f"{fam}{b}{suffix}")

print(f"{'condition':24} {'n':>4} {'facts':>6} {'tok':>6} {'sup_cov':>8} "
      f"{'both':>7} {'bridge':>8} {'comp':>7} {'empty':>6}")
summary = {}
for cond in order:
    sel = [r for r in rows if r["condition"] == cond]
    if not sel:
        print(f"{cond:24} missing")
        continue
    covs, both, empty = [], 0, 0
    per_type = collections.Counter()
    per_type_n = collections.Counter()
    for r in sel:
        sup = sample[r["id"]]["supporting"]
        cs = [coverage(r["pack_texts"], s["sentence"]) for s in sup]
        covs += cs
        ok = all(c >= 0.8 for c in cs)
        both += ok
        per_type[r["category"]] += ok
        per_type_n[r["category"]] += 1
        empty += r["pack_facts"] == 0
    n = len(sel)
    summary[cond] = {
        "n": n, "avg_facts": sum(r["pack_facts"] for r in sel) / n,
        "avg_tok": sum(r["pack_tokens"] for r in sel) / n,
        "sup_cov": sum(covs) / len(covs), "both": both,
        "bridge_both": per_type["bridge"], "comp_both": per_type["comparison"],
        "empty": empty,
    }
    s = summary[cond]
    print(f"{cond:24} {n:4d} {s['avg_facts']:6.1f} {s['avg_tok']:6.0f} "
          f"{s['sup_cov']:8.3f} {both:4d}/{n} "
          f"{per_type['bridge']:4d}/{per_type_n['bridge']:<3d} "
          f"{per_type['comparison']:3d}/{per_type_n['comparison']:<3d} "
          f"{empty:6d}")

with open(HERE / "pack_summary_cycle19.json", "w") as f:
    json.dump(summary, f, indent=1)
