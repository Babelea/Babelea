"""Add raw BM25 (250 tokens, sentence units, same budget as
babelea250) to emergence prompts and select reader conditions.

Usage: merge_raw.py <corpus.txt> <prompts_in.jsonl> <prompts_out.jsonl>
Token count for the budget is whitespace words x ~1.3 is NOT used:
raw packs are built with a word budget calibrated so the mean
o200k length stays under 250 (facts here are short; BM25 top
sentences are packed until 190 words, and the exporter-side
babelea pack averages ~70 tokens, so raw is not starved).
Actually simpler and stricter: pack by characters/4 as a token
proxy and report the proxy length; the comparison that matters
is premise presence at a comparable budget.
"""
import json
import math
import re
import sys
from collections import Counter


def words(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def main():
    corpus = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    rows = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
    docs = [words(c) for c in corpus]
    df = Counter()
    for d in docs:
        df.update(set(d))
    n = len(docs)
    avgdl = sum(len(d) for d in docs) / n
    k1, b = 1.5, 0.75

    def bm25(query):
        qw = words(query)
        scores = []
        for i, d in enumerate(docs):
            tf = Counter(d)
            s = 0.0
            for w in set(qw):
                if w not in tf:
                    continue
                idf = math.log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf[w] * (k1 + 1) / (
                    tf[w] + k1 * (1 - b + b * len(d) / avgdl))
            scores.append((s, i))
        scores.sort(reverse=True)
        return scores

    tasks = {}
    for r in rows:
        tasks.setdefault(r["id"], r)
    # question text is inside the none prompt
    out = []
    raw_stats = []
    for r in rows:
        if r["condition"] in ("none", "oracle", "babelea250"):
            out.append(r)
    for tid, r in tasks.items():
        q = r["prompt"].split("Question: ")[1].split("\nAnswer:")[0] \
            if r["condition"] == "none" else None
        if q is None:
            q = [x for x in rows if x["id"] == tid
                 and x["condition"] == "none"][0]["prompt"] \
                .split("Question: ")[1].split("\nAnswer:")[0]
        packed, used = [], 0
        for s, i in bm25(q):
            if s <= 0:
                break
            cost = len(corpus[i]) // 4 + 1
            if used + cost > 250:
                continue
            packed.append(corpus[i])
            used += cost
        raw_stats.append((len(packed), used))
        ev = "\n".join(packed)
        out.append({
            "id": tid, "family": r["family"], "condition": "raw250",
            "gold": r["gold"], "answer_type": r["answer_type"],
            "pack_facts": len(packed), "pack_tokens": used,
            "premises_in_pack": None,
            "premises_total": r["premises_total"],
            "conclusion_in_pack": False,
            "prompt": ("Answer the question using only the evidence "
                       "below. Reply with only the answer, nothing "
                       f"else.\n\nEvidence:\n{ev}\n\nQuestion: {q}\nAnswer:"),
            "_pack_texts": packed,
        })
    with open(sys.argv[3], "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print(f"rows={len(out)} raw avg facts="
          f"{sum(a for a, _ in raw_stats)/len(raw_stats):.1f} "
          f"avg proxy tok={sum(b for _, b in raw_stats)/len(raw_stats):.0f}")


if __name__ == "__main__":
    main()
