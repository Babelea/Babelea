"""Official HotpotQA answer scoring: EM and token F1 after the
official normalize_answer (lowercase, strip punctuation and
articles, collapse whitespace), as in hotpot_evaluate_v1.py.
Also: per-type breakdown, paired win/loss vs a reference condition,
and failure classification joined with pack supporting coverage."""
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
    common = collections.Counter(pt) & collections.Counter(gt)
    n = sum(common.values())
    if n == 0:
        return em, 0.0
    prec, rec = n / len(pt), n / len(gt)
    return em, 2 * prec * rec / (prec + rec)

def main(results_name="results_cycle15.jsonl"):
    results = [json.loads(l) for l in open(HERE / results_name) if l.strip()]
    sample = {json.loads(l)["id"]: json.loads(l)
              for l in open(HERE / "sample.jsonl")}
    prompts = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
               for l in open(HERE / "prompts.jsonl")}
    by_cond = collections.defaultdict(list)
    for r in results:
        em, f1 = em_f1(r["answer"], r["gold"]) if not r["error"] else (0.0, 0.0)
        r["_em"], r["_f1"] = em, f1
        by_cond[r["condition"]].append(r)
    conds = ["none", "raw250", "raw500", "babelea250", "babelea500",
             "babelea250-nobridge"]
    print(f"{'condition':22} {'n':>4} {'EM':>6} {'F1':>6} {'err':>4} "
          f"{'avg_tok':>8} {'bridgeEM':>9} {'compEM':>7}")
    for cond in conds:
        sel = by_cond.get(cond, [])
        if not sel:
            continue
        n = len(sel)
        avg_tok = sum(prompts[(r["id"], cond)]["pack_tokens"] for r in sel) / n
        br = [r for r in sel if r["category"] == "bridge"]
        co = [r for r in sel if r["category"] == "comparison"]
        print(f"{cond:22} {n:4d} {sum(r['_em'] for r in sel)/n:6.3f} "
              f"{sum(r['_f1'] for r in sel)/n:6.3f} "
              f"{sum(bool(r['error']) for r in sel):4d} {avg_tok:8.0f} "
              f"{sum(r['_em'] for r in br)}/{len(br):<7d} "
              f"{sum(r['_em'] for r in co)}/{len(co)}")
    # paired comparisons on EM
    em = {(r["id"], r["condition"]): r["_em"] for r in results}
    for a, b in [("babelea250", "raw250"), ("babelea500", "raw500"),
                 ("babelea250", "babelea250-nobridge"),
                 ("babelea250", "none"), ("raw250", "none")]:
        ids = [i for i in sample if (i, a) in em and (i, b) in em]
        if not ids:
            continue
        win = sum(em[(i, a)] > em[(i, b)] for i in ids)
        loss = sum(em[(i, a)] < em[(i, b)] for i in ids)
        print(f"paired EM {a} vs {b}: n={len(ids)} win={win} loss={loss} "
              f"tie={len(ids)-win-loss}")
    # failures of the headline condition, with pack coverage
    tok_re = re.compile(r"[a-z0-9]+")
    def coverage(pack_texts, sentence):
        need = collections.Counter(tok_re.findall(sentence.lower()))
        have = collections.Counter(tok_re.findall(" ".join(pack_texts).lower()))
        return sum(min(v, have[t]) for t, v in need.items()) / max(1, sum(need.values()))
    for cond in ["babelea250", "raw250"]:
        fails = [r for r in by_cond.get(cond, []) if r["_em"] == 0]
        both = sum(all(coverage(prompts[(r["id"], cond)]["pack_texts"],
                                 s["sentence"]) >= 0.8
                       for s in sample[r["id"]]["supporting"]) for r in fails)
        print(f"{cond} EM failures={len(fails)} of which both supporting "
              f"covered={both} (reader-side), missing evidence={len(fails)-both}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results_cycle15.jsonl")
