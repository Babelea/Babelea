"""Cycle 19 scoring: official HotpotQA EM/F1 per condition, paired EM
for the headline contrasts, EM given both-supporting-covered.
Usage: cycle19_score.py <results.jsonl> [more results...]
Pass ONE reader's files only (conditions merge across files).
Reused frozen rows of that reader can be passed as extra files."""
import json, re, string, collections, sys
from pathlib import Path

HERE = Path(__file__).parent


def normalize(s):
    s = s.lower()
    s = "".join(c for c in s if c not in set(string.punctuation))
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def em_f1(pred, gold):
    p, g = normalize(pred), normalize(gold)
    em = float(p == g)
    pt, gt = p.split(), g.split()
    if not pt or not gt:
        return em, float(pt == gt)
    n = sum((collections.Counter(pt) & collections.Counter(gt)).values())
    if n == 0:
        return em, 0.0
    prec, rec = n / len(pt), n / len(gt)
    return em, 2 * prec * rec / (prec + rec)


sample = {r["id"]: r for r in map(json.loads, open(HERE / "sample.jsonl"))}
tok_re = re.compile(r"[a-z0-9]+")


def coverage(pack_texts, sentence):
    need = collections.Counter(tok_re.findall(sentence.lower()))
    have = collections.Counter(tok_re.findall(" ".join(pack_texts).lower()))
    return sum(min(n, have[t]) for t, n in need.items()) / max(1, sum(need.values()))


# pack texts for every condition, for both-covered joins
packs = {}
for name, rename in [
    ("raw_packs.jsonl", {}),
    ("raw_packs_cycle19.jsonl", {}),
    ("raw_packs_cycle19_large.jsonl", {}),
    ("babelea_packs.jsonl", {}),
    ("babelea_packs_cycle17.jsonl", {}),
    ("babelea_packs_cycle19.jsonl", {}),
    ("babelea_packs_cycle19_c15config.jsonl",
     {**{f"babelea{b}-notitle": f"babelea-c15{b}" for b in (100, 250, 500)},
      **{f"babelea{b}": f"babelea-c15titled{b}" for b in (100, 250, 500)}}),
    ("babelea_packs_cycle19_large.jsonl",
     {f"babelea{b}": f"babelea{b}-large" for b in (100, 250, 500)}),
    ("babelea_packs_cycle19_large_c15config.jsonl",
     {**{f"babelea{b}-notitle": f"babelea-c15{b}-large" for b in (100, 250, 500)},
      **{f"babelea{b}": f"babelea-c15titled{b}-large" for b in (100, 250, 500)}}),
]:
    p = HERE / name
    if not p.exists():
        continue
    for r in map(json.loads, open(p)):
        c = rename.get(r["condition"], r["condition"])
        packs[(r["id"], c)] = r


def both_covered(rid, cond):
    r = packs.get((rid, cond))
    if r is None:
        return None
    return all(coverage(r["pack_texts"], s["sentence"]) >= 0.8
               for s in sample[rid]["supporting"])


results = []
for name in sys.argv[1:]:
    for l in open(HERE / name):
        if l.strip():
            results.append(json.loads(l))
by_cond = collections.defaultdict(list)
for r in results:
    em, f1 = em_f1(r["answer"], r["gold"]) if not r["error"] else (0.0, 0.0)
    r["_em"], r["_f1"] = em, f1
    by_cond[r["condition"]].append(r)

print(f"{'condition':24} {'n':>4} {'EM':>6} {'F1':>6} {'err':>4} "
      f"{'bridgeEM':>9} {'compEM':>7} {'EM|both':>9}")
for cond in sorted(by_cond):
    sel = by_cond[cond]
    n = len(sel)
    br = [r for r in sel if r["category"] == "bridge"]
    co = [r for r in sel if r["category"] == "comparison"]
    both = [r for r in sel if both_covered(r["id"], cond)]
    emb = (f"{sum(r['_em'] for r in both):.0f}/{len(both)}" if both else "-")
    print(f"{cond:24} {n:4d} {sum(r['_em'] for r in sel)/n:6.3f} "
          f"{sum(r['_f1'] for r in sel)/n:6.3f} "
          f"{sum(bool(r['error']) for r in sel):4d} "
          f"{sum(r['_em'] for r in br):.0f}/{len(br):<7d} "
          f"{sum(r['_em'] for r in co):.0f}/{len(co):<5d} {emb:>9}")

em = {(r["id"], r["condition"]): r["_em"] for r in results}
pairs = []
for suffix in ("", "-large"):
    for b in (100, 250, 500):
        pairs.append((f"babelea{b}{suffix}", f"raw{b}{suffix}"))
    pairs.append((f"babelea-c15250{suffix}", f"raw250{suffix}"))
    pairs.append((f"babelea250{suffix}", f"babelea-c15250{suffix}"))
for a, b in pairs:
    ids = [i for i in sample if (i, a) in em and (i, b) in em]
    if len(ids) < 50:
        continue
    win = sum(em[(i, a)] > em[(i, b)] for i in ids)
    loss = sum(em[(i, a)] < em[(i, b)] for i in ids)
    print(f"paired EM {a} vs {b}: n={len(ids)} win={win} loss={loss} "
          f"tie={len(ids)-win-loss}")
