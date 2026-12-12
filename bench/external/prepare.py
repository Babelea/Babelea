"""Cycle 15 external bench: HotpotQA A/B preparation.

Data: hotpotqa/hotpot_qa (official org on HF), distractor config,
validation split = HotpotQA dev distractor (7,405 questions, all
level=hard). Local file validation.parquet, sha256 recorded in
README.md. The CMU host (curtis.ml.cmu.edu) returned empty replies
from this VM, so the HF mirror of the same release is used.

Sample: random.Random(15).sample(range(7405), 100), in sample order.
Corpus: union of the 10 distractor paragraphs of the 100 sampled
questions, deduplicated by (title, joined sentences) — a shared
closed corpus (~1000 paragraphs), NOT the per-question 10-paragraph
distractor setting. Both raw RAG and Babelea retrieve from this same
corpus at the same token budget.

Outputs:
  corpus.tsv    title \t paragraph text (sentences joined by space)
  questions.tsv id \t type \t answer \t question
  sample.jsonl  full sampled rows incl. supporting sentences
  raw_packs.jsonl  none + raw250/raw500 prompt rows (BM25 sentences)
"""
import json, math, random, re, collections
from pathlib import Path

import pyarrow.parquet as pq
import tiktoken

HERE = Path(__file__).parent
SEED = 15
N = 100
BUDGETS = [250, 500]
enc = tiktoken.get_encoding("o200k_base")

table = pq.read_table(HERE / "validation.parquet").to_pylist()
idx = random.Random(SEED).sample(range(len(table)), N)
rows = [table[i] for i in idx]

# --- corpus: dedup paragraphs ---
paras = {}  # (title, text) -> None, insertion order
for r in rows:
    for title, sents in zip(r["context"]["title"], r["context"]["sentences"]):
        text = " ".join(s.strip() for s in sents)
        paras.setdefault((title, text), None)
corpus = list(paras.keys())

def clean(s):
    return re.sub(r"[\t\r\n]+", " ", s).strip()

with open(HERE / "corpus.tsv", "w") as f:
    for title, text in corpus:
        f.write(f"{clean(title)}\t{clean(text)}\n")
with open(HERE / "questions.tsv", "w") as f:
    for r in rows:
        f.write("\t".join([r["id"], r["type"], clean(r["answer"]),
                           clean(r["question"])]) + "\n")

# supporting sentences resolved to text
with open(HERE / "sample.jsonl", "w") as f:
    for r in rows:
        ctx = dict()
        for title, sents in zip(r["context"]["title"], r["context"]["sentences"]):
            ctx.setdefault(title, sents)
        sup = []
        for title, sid in zip(r["supporting_facts"]["title"],
                              r["supporting_facts"]["sent_id"]):
            sup.append({"title": title, "sent_id": sid,
                        "sentence": ctx[title][sid].strip()})
        f.write(json.dumps({"id": r["id"], "type": r["type"],
                            "level": r["level"], "question": r["question"],
                            "answer": r["answer"], "supporting": sup},
                           ensure_ascii=False) + "\n")

# --- raw RAG: BM25 over title-prefixed sentences ---
units = []  # (title, sentence, display text)
seen_unit = set()
for r in rows:
    for title, sents in zip(r["context"]["title"], r["context"]["sentences"]):
        for s in sents:
            s = s.strip()
            if not s or (title, s) in seen_unit:
                continue
            seen_unit.add((title, s))
            units.append((title, s, f"{title}: {s}"))

tok_re = re.compile(r"[a-z0-9]+")
def toks(s):
    return tok_re.findall(s.lower())

unit_toks = [toks(u[2]) for u in units]
df = collections.Counter()
for ts in unit_toks:
    df.update(set(ts))
N_DOC = len(units)
avgdl = sum(len(ts) for ts in unit_toks) / N_DOC
idf = {t: math.log(1 + (N_DOC - n + 0.5) / (n + 0.5)) for t, n in df.items()}
K1, B = 1.5, 0.75
tf_list = [collections.Counter(ts) for ts in unit_toks]

def bm25_rank(question):
    q = set(toks(question))
    scores = []
    for i, tf in enumerate(tf_list):
        dl = len(unit_toks[i])
        s = 0.0
        for t in q:
            f = tf.get(t, 0)
            if f:
                s += idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * dl / avgdl))
        if s > 0:
            scores.append((-s, i))
    scores.sort()
    return [i for _, i in scores]

INSTR = ("Answer using only the evidence below. "
         "Reply with only the answer, nothing else.")

def prompt_evidence(evidence, question):
    return f"{INSTR}\n\nEvidence:\n{evidence}\n\nQuestion: {question}\nAnswer:"

out = []
for r in rows:
    out.append({"id": r["id"], "category": r["type"], "condition": "none",
                "gold": r["answer"], "pack_facts": 0, "pack_tokens": 0,
                "pack_texts": [],
                "prompt": ("Answer the question. Reply with only the "
                           f"answer, nothing else.\n\nQuestion: "
                           f"{r['question']}\nAnswer:")})
    ranked = bm25_rank(r["question"])
    for budget in BUDGETS:
        picked, evidence = [], ""
        for i in ranked:
            cand = units[i][2] if not evidence else evidence + "\n" + units[i][2]
            if len(enc.encode(cand)) <= budget:
                picked.append(i)
                evidence = cand
        out.append({"id": r["id"], "category": r["type"],
                    "condition": f"raw{budget}", "gold": r["answer"],
                    "pack_facts": len(picked),
                    "pack_tokens": len(enc.encode(evidence)) if evidence else 0,
                    "pack_texts": [units[i][1] for i in picked],
                    "pack_titles": [units[i][0] for i in picked],
                    "prompt": prompt_evidence(evidence, r["question"])})

with open(HERE / "raw_packs.jsonl", "w") as f:
    for o in out:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")

print(f"sample n={N} types={collections.Counter(r['type'] for r in rows)}")
print(f"corpus paragraphs={len(corpus)} raw sentence units={len(units)}")
for budget in BUDGETS:
    sel = [o for o in out if o["condition"] == f"raw{budget}"]
    print(f"raw{budget}: avg facts={sum(o['pack_facts'] for o in sel)/N:.1f} "
          f"avg tok={sum(o['pack_tokens'] for o in sel)/N:.0f}")
