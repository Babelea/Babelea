"""Cycle 22 Python SWE localization scoring (SPEC §12.22).

Compares, at equal o200k evidence budgets (250/500/1000), with no
reader calls:
- raw BM25 (k1=1.5, b=0.75, the cycle-15 baseline form) over
  file-prefixed code units (one item's doc+signature+body),
  greedily packed to budget;
- BM25 over the AST fact statements themselves (title-prefixed),
  which isolates fact representation from Babelea packing;
- Babelea packs from examples/swe_py_export.rs (full + ablations),
  over facts from tools/py_atomize.py on the stdlib email package.

Localization recall per task: gold file present in the packed
evidence text, and gold qualified symbol present. For BM25 units
the symbol test is the unit's symbol or the qualified name in its
text; file test is the unit's file (the prefix carries it).

Run with the external bench venv (tiktoken):
  bench/external/.venv/bin/python bench/swe/score.py
"""
import csv, json, math, re, collections, sys
from pathlib import Path

import tiktoken

HERE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
enc = tiktoken.get_encoding("o200k_base")
BUDGETS = [250, 500, 1000]

tasks = list(csv.DictReader(open(HERE / "tasks.tsv"), delimiter="\t"))
# Leakage guards: symptom issues name neither gold symbol nor file.
for t in tasks:
    assert t["gold_file"] not in t["issue"], t["id"]
    if t["category"] == "symptom":
        name = t["gold_symbol"].split("::")[-1]
        assert name.lower() not in t["issue"].lower(), (t["id"], name)

units = [json.loads(l) for l in open(HERE / "units.jsonl")]
facts = [f"{f[1]}: {f[2]}" for f in
         (l.rstrip("\n").split("\t") for l in open(HERE / "facts.tsv"))]
packs = [json.loads(l) for l in open(HERE / "packs.jsonl")]

tok_re = re.compile(r"[a-z0-9]+")
def toks(s):
    return tok_re.findall(s.lower())

def bm25_packs(texts, budget):
    """Greedy BM25 pack per task; returns {task_id: [unit indices]}."""
    unit_toks = [toks(t) for t in texts]
    df = collections.Counter()
    for ts in unit_toks:
        df.update(set(ts))
    n = len(texts)
    avgdl = sum(len(ts) for ts in unit_toks) / n
    idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
    tf_list = [collections.Counter(ts) for ts in unit_toks]
    ntok = [len(enc.encode(t, disallowed_special=())) + 1 for t in texts]  # +1 separator
    out = {}
    for task in tasks:
        q = set(toks(task["issue"]))
        scores = []
        for i, tf in enumerate(tf_list):
            dl = len(unit_toks[i])
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += idf.get(t, 0.0) * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * dl / avgdl))
            if s > 0:
                scores.append((-s, i))
        scores.sort()
        picked, used = [], 0
        for _, i in scores:
            if used + ntok[i] <= budget:
                picked.append(i)
                used += ntok[i]
        out[task["id"]] = (picked, used)
    return out

# condition -> {task_id: (file_hit, symbol_hit, tokens, items)}
results = collections.defaultdict(dict)

unit_texts = [f"{u['file']}: {u['text']}" for u in units]
for budget in BUDGETS:
    for name, texts in [("bm25-units", unit_texts), ("bm25-facts", facts)]:
        for tid, (picked, used) in bm25_packs(texts, budget).items():
            task = next(t for t in tasks if t["id"] == tid)
            if name == "bm25-units":
                file_hit = any(units[i]["file"] == task["gold_file"] for i in picked)
                sym_hit = any(
                    units[i]["symbol"] == task["gold_symbol"]
                    or task["gold_symbol"] in unit_texts[i]
                    for i in picked
                )
            else:
                joined = "\n".join(texts[i] for i in picked)
                file_hit = task["gold_file"] in joined
                sym_hit = task["gold_symbol"] in joined
            results[f"{name}{budget}"][tid] = (file_hit, sym_hit, used, len(picked))

for p in packs:
    task = next(t for t in tasks if t["id"] == p["id"])
    results[p["condition"]][p["id"]] = (
        task["gold_file"] in p["pack_text"],
        task["gold_symbol"] in p["pack_text"],
        p["pack_tokens"],
        p["pack_facts"],
    )

cats = ["symptom", "named", "caller"]
def agg(cond, cat=None):
    rows = [t for t in tasks if cat is None or t["category"] == cat]
    fh = sum(results[cond][t["id"]][0] for t in rows)
    sh = sum(results[cond][t["id"]][1] for t in rows)
    tok = sum(results[cond][t["id"]][2] for t in rows) / len(rows)
    items = sum(results[cond][t["id"]][3] for t in rows) / len(rows)
    return fh, sh, len(rows), tok, items

order = []
for budget in BUDGETS:
    order += [
        f"bm25-units{budget}", f"bm25-facts{budget}", f"babelea{budget}",
        f"babelea{budget}-code", f"babelea{budget}-nosat",
        f"babelea{budget}-nobridge", f"babelea{budget}-code-nobridge",
        f"babelea{budget}-notitle",
        f"babelea-nodoc{budget}", f"babelea-nodoc{budget}-code",
        f"babelea-nocalls{budget}", f"babelea-nocalls{budget}-code",
    ]
print(f"tasks={len(tasks)} units={len(units)} facts={len(facts)}")
print(f"{'condition':26s} {'file':>8s} {'symbol':>8s} {'avg_tok':>8s} {'avg_items':>9s}  per-category symbol (sym/named/caller)")
for cond in order:
    fh, sh, n, tok, items = agg(cond)
    per = "/".join(f"{agg(cond, c)[1]}/{agg(cond, c)[2]}" for c in cats)
    perf = "/".join(f"{agg(cond, c)[0]}/{agg(cond, c)[2]}" for c in cats)
    print(f"{cond:26s} {fh:3d}/{n:<4d} {sh:3d}/{n:<4d} {tok:8.0f} {items:9.1f}  sym {per}  file {perf}")

# Paired recall, babelea (default and code config) vs baselines.
for budget in BUDGETS:
    for metric, idx in [("file", 0), ("symbol", 1)]:
        win = loss = tie = 0
        for t in tasks:
            a = results[f"babelea{budget}-code"][t["id"]][idx]
            b = results[f"bm25-units{budget}"][t["id"]][idx]
            if a and not b:
                win += 1
            elif b and not a:
                loss += 1
            else:
                tie += 1
        print(f"paired babelea-code{budget} vs bm25-units{budget} {metric}: win {win} loss {loss} tie {tie}")

# Miss list for the headline condition.
for budget in BUDGETS:
    miss = [t["id"] for t in tasks if not results[f"babelea{budget}-code"][t["id"]][1]]
    miss_b = [t["id"] for t in tasks if not results[f"bm25-units{budget}"][t["id"]][1]]
    print(f"symbol misses @{budget}: babelea-code {miss} bm25-units {miss_b}")
