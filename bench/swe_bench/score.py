"""Cycle 23 SWE-bench localization gate scoring (SPEC §12.23).

Per instance, at equal o200k evidence budgets (250/500/1000/2000),
no reader calls:
- bm25-units: BM25 (k1=1.5, b=0.75) over file-prefixed raw code
  units (function/method source; class header + docstring);
- bm25-facts: BM25 over the AST fact statements (title-prefixed);
- babelea / babelea-code / babelea-nosat: packs from
  examples/swe_bench_export.rs.
Corpus per instance: repository at base_commit, tests excluded.
Query: issue text only. Gold files (gold.json, diff-header paths
only) are read here, scoring side only.

Metric: any gold file present in packed evidence (primary), all
gold files present (secondary). For BM25 units the file test is
the picked unit's file; for fact/pack text it is the gold path
appearing in the title-prefixed text.
"""
import collections, json, math, re
from pathlib import Path

import tiktoken

HERE = Path(__file__).parent
enc = tiktoken.get_encoding("o200k_base")
BUDGETS = [250, 500, 1000, 2000]
tok_re = re.compile(r"[a-z0-9]+")

def toks(s):
    return tok_re.findall(s.lower())

def bm25_rank(texts, query):
    """Ranked (index, o200k tokens) list; greedy pick per budget."""
    unit_toks = [toks(t) for t in texts]
    df = collections.Counter()
    for ts in unit_toks:
        df.update(set(ts))
    n = len(texts)
    avgdl = sum(len(ts) for ts in unit_toks) / max(n, 1)
    idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
    ntok = [len(enc.encode(t, disallowed_special=())) + 1 for t in texts]
    q = set(toks(query))
    scores = []
    for i, ts in enumerate(unit_toks):
        tf = collections.Counter(ts)
        dl = len(ts)
        s = 0.0
        for t in q:
            f = tf.get(t, 0)
            if f:
                s += idf.get(t, 0.0) * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * dl / avgdl))
        if s > 0:
            scores.append((-s, i))
    scores.sort()
    return [(i, ntok[i]) for _, i in scores]

def bm25_pick(ranked, budget):
    picked, used = [], 0
    for i, nt in ranked:
        if used + nt <= budget:
            picked.append(i)
            used += nt
    return picked, used

def main():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    gold = json.load(open(HERE / "gold.json"))
    # cond -> iid -> (any_hit, all_hit, tokens)
    results = collections.defaultdict(dict)
    for inst in subset:
        iid = inst["instance_id"]
        d = HERE / "instances" / iid
        gf = gold[iid]
        units = [json.loads(l) for l in open(d / "units.jsonl")]
        unit_texts = [f"{u['file']}: {u['text']}" for u in units]
        facts = [f"{f[1]}: {f[2]}" for f in
                 (l.rstrip("\n").split("\t") for l in open(d / "facts.tsv"))
                 if len(f) >= 3]
        ranked_units = bm25_rank(unit_texts, inst["problem_statement"])
        ranked_facts = bm25_rank(facts, inst["problem_statement"])
        for budget in BUDGETS:
            picked, used = bm25_pick(ranked_units, budget)
            files = {units[i]["file"] for i in picked}
            results[f"bm25-units{budget}"][iid] = (
                any(f in files for f in gf), all(f in files for f in gf), used)
            picked, used = bm25_pick(ranked_facts, budget)
            joined = "\n".join(facts[i] for i in picked)
            results[f"bm25-facts{budget}"][iid] = (
                any(f in joined for f in gf), all(f in joined for f in gf), used)
        for l in open(d / "packs.jsonl"):
            p = json.loads(l)
            results[p["condition"]][iid] = (
                any(f in p["pack_text"] for f in gf),
                all(f in p["pack_text"] for f in gf),
                p["pack_tokens"])
    n = len(subset)
    order = []
    for b in BUDGETS:
        order += [f"bm25-units{b}", f"bm25-facts{b}", f"babelea{b}",
                  f"babelea{b}-code", f"babelea{b}-nosat"]
    print(f"instances={n}")
    print(f"{'condition':22s} {'any':>7s} {'all':>7s} {'avg_tok':>8s}")
    for cond in order:
        rows = results[cond]
        assert len(rows) == n, (cond, len(rows))
        any_h = sum(r[0] for r in rows.values())
        all_h = sum(r[1] for r in rows.values())
        tok = sum(r[2] for r in rows.values()) / n
        print(f"{cond:22s} {any_h:3d}/{n:<3d} {all_h:3d}/{n:<3d} {tok:8.0f}")
    for b in BUDGETS:
        for base in [f"bm25-units{b}", f"bm25-facts{b}"]:
            win = loss = tie = 0
            for inst in subset:
                iid = inst["instance_id"]
                a = results[f"babelea{b}-code"][iid][0]
                c = results[base][iid][0]
                if a and not c:
                    win += 1
                elif c and not a:
                    loss += 1
                else:
                    tie += 1
            print(f"paired babelea{b}-code vs {base} any-file: "
                  f"win {win} loss {loss} tie {tie}")
    # per-repo any-file at 1000 for headline conditions
    repos = collections.Counter(s["repo"] for s in subset)
    for repo in sorted(repos):
        ids = [s["instance_id"] for s in subset if s["repo"] == repo]
        cells = []
        for cond in ["bm25-units1000", "bm25-facts1000", "babelea1000-code"]:
            cells.append(f"{cond}={sum(results[cond][i][0] for i in ids)}/{len(ids)}")
        print(f"{repo:32s} " + " ".join(cells))
    for b in BUDGETS:
        miss = [s["instance_id"] for s in subset
                if not results[f"babelea{b}-code"][s["instance_id"]][0]]
        miss_raw = [s["instance_id"] for s in subset
                    if not results[f"bm25-units{b}"][s["instance_id"]][0]]
        print(f"any-file misses @{b}: babelea-code {miss}")
        print(f"any-file misses @{b}: bm25-units {miss_raw}")

if __name__ == "__main__":
    main()
