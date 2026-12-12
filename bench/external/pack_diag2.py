"""Deeper pack diagnosis: per-hop supporting coverage, bridge
ablation deltas, and a paragraph-level raw BM25 reference (pack
level only) to check the sentence-level raw baseline is not a
strawman in either direction."""
import json, re, collections, math
from pathlib import Path

HERE = Path(__file__).parent
sample = [json.loads(l) for l in open(HERE / "sample.jsonl")]
by_id = {r["id"]: r for r in sample}
tok_re = re.compile(r"[a-z0-9]+")

def coverage(pack_texts, sentence):
    need = collections.Counter(tok_re.findall(sentence.lower()))
    have = collections.Counter(tok_re.findall(" ".join(pack_texts).lower()))
    return sum(min(n, have[t]) for t, n in need.items()) / max(1, sum(need.values()))

rows = []
for name in ["raw_packs.jsonl", "babelea_packs.jsonl"]:
    rows += [json.loads(l) for l in open(HERE / name)]
pack = {(r["id"], r["condition"]): r for r in rows}

for cond in ["raw250", "babelea250", "babelea250-nobridge", "babelea500"]:
    hop = [0, 0]
    for r in sample:
        cs = [coverage(pack[(r["id"], cond)]["pack_texts"], s["sentence"]) >= 0.8
              for s in r["supporting"][:2]]
        for i, c in enumerate(cs):
            hop[i] += c
    print(f"{cond:22} supporting[0] covered {hop[0]}/100  supporting[1] {hop[1]}/100")

# bridge delta per question
gain = loss = 0
for r in sample:
    a = all(coverage(pack[(r["id"], "babelea250")]["pack_texts"], s["sentence"]) >= 0.8
            for s in r["supporting"])
    b = all(coverage(pack[(r["id"], "babelea250-nobridge")]["pack_texts"], s["sentence"]) >= 0.8
            for s in r["supporting"])
    gain += a and not b
    loss += b and not a
print(f"bridge both-covered gain={gain} loss={loss}")

seeds = [pack[(r["id"], "babelea250")]["seeds"] for r in sample]
cands = [pack[(r["id"], "babelea250")]["candidates"] for r in sample]
print(f"babelea seeds avg={sum(seeds)/len(seeds):.1f} candidates avg={sum(cands)/len(cands):.1f}")

# paragraph-level raw BM25 reference
import tiktoken
enc = tiktoken.get_encoding("o200k_base")
paras = []
for line in open(HERE / "corpus.tsv"):
    title, text = line.rstrip("\n").split("\t", 1)
    paras.append((title, text, f"{title}: {text}"))
def toks(s):
    return tok_re.findall(s.lower())
unit_toks = [toks(p[2]) for p in paras]
df = collections.Counter()
for ts in unit_toks:
    df.update(set(ts))
N = len(paras)
avgdl = sum(len(ts) for ts in unit_toks) / N
idf = {t: math.log(1 + (N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
tf_list = [collections.Counter(ts) for ts in unit_toks]
for budget in [250, 500]:
    both = 0
    covs = []
    for r in sample:
        q = set(toks(r["question"]))
        scored = []
        for i, tf in enumerate(tf_list):
            dl = len(unit_toks[i])
            s = sum(idf[t] * tf[t] * 2.5 / (tf[t] + 1.5 * (0.25 + 0.75 * dl / avgdl))
                    for t in q if tf.get(t))
            if s > 0:
                scored.append((-s, i))
        scored.sort()
        picked, used = [], 0
        for _, i in scored:
            n = len(enc.encode(paras[i][2])) + 1
            if used + n <= budget:
                picked.append(paras[i][1])
                used += n
        cs = [coverage(picked, s["sentence"]) for s in r["supporting"]]
        covs += cs
        both += all(c >= 0.8 for c in cs)
    print(f"raw-para{budget}: sup_cov={sum(covs)/len(covs):.3f} both_covered={both}/100")
