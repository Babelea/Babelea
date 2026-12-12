"""Cycle 19: budget sweep + large-corpus A/B preparation.

Small corpus = cycle-15 shared closed corpus (996 paragraphs, the 100
sampled questions' distractor union). Large corpus = union of ALL
7,405 validation questions' distractor paragraphs, deduplicated by
(title, text): the same paragraph distribution at ~two orders of
magnitude more candidates, still containing every sampled question's
supporting paragraphs (full-wiki-style candidate flood without a
separate download; not the official fullwiki setting).

Outputs:
  corpus_large.tsv             title \t paragraph text
  raw_packs_cycle19.jsonl      small-corpus raw100/250/500 (BM25 sentences)
  raw_packs_cycle19_large.jsonl large-corpus raw100/250/500
Raw BM25 is byte-for-byte the cycle-15 recipe (k1=1.5, b=0.75,
title-prefixed sentence units, greedy skip-and-continue to budget,
o200k evidence tokens). Ranking uses an inverted index; the greedy
scan checks exact o200k length for every candidate that could fit
by unit token count, scanning at most the top 5000 ranked units.
"""
import json, math, re, collections
from pathlib import Path

import pyarrow.parquet as pq
import tiktoken

HERE = Path(__file__).parent
BUDGETS = [100, 250, 500]
enc = tiktoken.get_encoding("o200k_base")
tok_re = re.compile(r"[a-z0-9]+")
INSTR = ("Answer using only the evidence below. "
         "Reply with only the answer, nothing else.")


def toks(s):
    return tok_re.findall(s.lower())


def clean(s):
    return re.sub(r"[\t\r\n]+", " ", s).strip()


table = pq.read_table(HERE / "validation.parquet").to_pylist()
sample = [json.loads(l) for l in open(HERE / "sample.jsonl")]

# --- large corpus: union of every question's context paragraphs ---
paras = {}
units = []
seen_unit = set()
for r in table:
    for title, sents in zip(r["context"]["title"], r["context"]["sentences"]):
        text = " ".join(s.strip() for s in sents)
        paras.setdefault((title, text), None)
        for s in sents:
            s = s.strip()
            if s and (title, s) not in seen_unit:
                seen_unit.add((title, s))
                units.append((title, s, f"{title}: {s}"))
with open(HERE / "corpus_large.tsv", "w") as f:
    for title, text in paras:
        f.write(f"{clean(title)}\t{clean(text)}\n")
print(f"large corpus paragraphs={len(paras)} sentence units={len(units)}")

# --- small corpus units: exactly the cycle-15 set (from raw_packs
# provenance: sampled rows' contexts). Rebuild from sample ids. ---
by_id = {r["id"]: r for r in table}
small_units, seen = [], set()
for s in sample:
    r = by_id[s["id"]]
    for title, sents in zip(r["context"]["title"], r["context"]["sentences"]):
        for sent in sents:
            sent = sent.strip()
            if sent and (title, sent) not in seen:
                seen.add((title, sent))
                small_units.append((title, sent, f"{title}: {sent}"))
print(f"small sentence units={len(small_units)}")


def raw_packs(units, suffix):
    unit_toks = [toks(u[2]) for u in units]
    df = collections.Counter()
    for ts in unit_toks:
        df.update(set(ts))
    n_doc = len(units)
    avgdl = sum(len(ts) for ts in unit_toks) / n_doc
    idf = {t: math.log(1 + (n_doc - n + 0.5) / (n + 0.5))
           for t, n in df.items()}
    postings = collections.defaultdict(list)
    tf_list = []
    for i, ts in enumerate(unit_toks):
        tf = collections.Counter(ts)
        tf_list.append(tf)
        for t in tf:
            postings[t].append(i)
    unit_ntok = [len(enc.encode(u[2])) for u in units]
    k1, b = 1.5, 0.75

    def rank(question):
        scores = collections.defaultdict(float)
        for t in set(toks(question)):
            if t not in idf:
                continue
            for i in postings[t]:
                f = tf_list[i][t]
                dl = len(unit_toks[i])
                scores[i] += idf[t] * f * (k1 + 1) / (
                    f + k1 * (1 - b + b * dl / avgdl))
        return [i for i, _ in sorted(scores.items(),
                                      key=lambda kv: (-kv[1], kv[0]))]

    out = []
    for s in sample:
        ranked = rank(s["question"])
        for budget in BUDGETS:
            picked, evidence, ev_tok = [], "", 0
            for i in ranked[:5000]:
                if unit_ntok[i] + 1 > budget - ev_tok + 2:
                    continue
                cand = units[i][2] if not evidence else \
                    evidence + "\n" + units[i][2]
                n = len(enc.encode(cand))
                if n <= budget:
                    picked.append(i)
                    evidence, ev_tok = cand, n
            out.append({
                "id": s["id"], "category": s["type"],
                "condition": f"raw{budget}{suffix}", "gold": s["answer"],
                "pack_facts": len(picked), "pack_tokens": ev_tok,
                "pack_texts": [units[i][1] for i in picked],
                "pack_titles": [units[i][0] for i in picked],
                "prompt": (f"{INSTR}\n\nEvidence:\n{evidence}\n\n"
                           f"Question: {s['question']}\nAnswer:"),
            })
    return out


for units, suffix, name in [(small_units, "", "raw_packs_cycle19.jsonl"),
                            (units, "-large",
                             "raw_packs_cycle19_large.jsonl")]:
    rows = raw_packs(units, suffix)
    with open(HERE / name, "w") as f:
        for o in rows:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    for budget in BUDGETS:
        sel = [o for o in rows if o["condition"] == f"raw{budget}{suffix}"]
        print(f"{name} raw{budget}{suffix}: avg facts="
              f"{sum(o['pack_facts'] for o in sel)/len(sel):.1f} avg tok="
              f"{sum(o['pack_tokens'] for o in sel)/len(sel):.0f}")
