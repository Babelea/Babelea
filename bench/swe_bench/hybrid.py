"""Cycle 24 hybrid facts+source pack (SPEC §12.24).

Design (equal 1000-token evidence budget, reader-side):
- facts part: native babelea250-code pack (250 tok of AST facts);
- anchor beam: symbols named in the wider babelea2000-code pack,
  ranked by mention count then first appearance — the beam is
  internal selection width, only the rendered 1000 tokens are
  shown to the reader;
- source part: anchored symbols' source units in anchor order,
  each unit head-truncated to at most 150 tokens (exact lines,
  contiguous prefix), then 1-hop call neighbors of anchors
  (by neighbor-anchor count), then BM25 units from anchored
  files, until the budget fills.

Measured pack-level on the 40-instance subset against raw1000 /
bm25-facts1000 / babelea1000-code: any/all gold file in evidence,
gold-file source presence (any/all), complete (untruncated)
gold-file unit presence, gold-file source tokens, average tokens.
Gold files (gold.json) are scoring-side only, as in score.py.
Also writes hybrid_packs.jsonl (id, evidence, tokens) for
make_prompts.py. No gold/test patch material is read.
"""
import collections, json, re, statistics, sys
from pathlib import Path

import tiktoken

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score import bm25_rank, bm25_pick

enc = tiktoken.get_encoding("o200k_base")
sym_re = re.compile(r"[A-Za-z_][\w]*(?:::[A-Za-z_][\w]*)+")
TOTAL, FACT_BUDGET, ANCHOR_BUDGET, UNIT_CAP = 1000, 250, 2000, 150


def ntok(s):
    return len(enc.encode(s, disallowed_special=())) + 1


def load(iid):
    d = HERE / "instances" / iid
    packs = {}
    for l in open(d / "packs.jsonl"):
        p = json.loads(l)
        packs[p["condition"]] = p
    units = [json.loads(l) for l in open(d / "units.jsonl")]
    for u in units:
        u["_tok"] = ntok(f"{u['file']}: {u['text']}")
    edges = []
    for l in open(d / "edges.tsv"):
        a, b = l.rstrip("\n").split("\t")[:2]
        edges.append((a, b))
    facts = [f"{f[1]}: {f[2]}" for f in
             (l.rstrip("\n").split("\t") for l in open(d / "facts.tsv"))
             if len(f) >= 3]
    return packs, units, edges, facts


def hybrid_evidence(inst, packs, units, edges):
    fp = packs[f"babelea{FACT_BUDGET}-code"]
    ftext, used = fp["pack_text"], fp["pack_tokens"]
    atext = packs[f"babelea{ANCHOR_BUDGET}-code"]["pack_text"]
    by = {}
    for u in units:
        by.setdefault(u["symbol"], u)
    cnt, pos = collections.Counter(), {}
    for s in sym_re.findall(atext):
        if s in by:
            cnt[s] += 1
            if s not in pos:
                pos[s] = len(pos)
    anchors = sorted(pos, key=lambda s: (-cnt[s], pos[s]))
    picked, psym = [], set()

    def render(u):
        if u["_tok"] <= UNIT_CAP:
            return u
        lines, t = [], ntok(u["file"] + ": ")
        for line in u["text"].split("\n"):
            lt = ntok(line)
            if t + lt > UNIT_CAP:
                break
            lines.append(line)
            t += lt
        if not lines:
            return None
        return {"file": u["file"], "symbol": u["symbol"],
                "text": "\n".join(lines), "_tok": t}

    def try_add(u):
        nonlocal used
        if u["symbol"] in psym:
            return False
        r = render(u)
        if r is None or used + r["_tok"] > TOTAL:
            return False
        picked.append(r)
        psym.add(u["symbol"])
        used += r["_tok"]
        return True

    for s in anchors:
        try_add(by[s])
    aset = set(anchors)
    ncnt = collections.Counter()
    for a, b in edges:
        if a in aset and b in by and b not in aset:
            ncnt[b] += 1
        if b in aset and a in by and a not in aset:
            ncnt[a] += 1
    for s, _ in ncnt.most_common():
        try_add(by[s])
    afiles = {by[s]["file"] for s in anchors}
    cand = [u for u in units if u["file"] in afiles and u["symbol"] not in psym]
    ranked = bm25_rank([f"{u['file']}: {u['text']}" for u in cand],
                       inst["problem_statement"])
    for i, _ in ranked:
        try_add(cand[i])
    evidence = ftext + "\n" + "\n".join(f"{u['file']}: {u['text']}" for u in picked)
    return evidence, picked, used


def main():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    gold = json.load(open(HERE / "gold.json"))
    conds = ["raw1000", "bm25-facts1000", "babelea1000-code", "hybrid1000"]
    rows = {c: [] for c in conds}
    hybrid_rows = []
    for inst in subset:
        iid, gf = inst["instance_id"], gold[inst["instance_id"]]
        packs, units, edges, facts = load(iid)
        orig = {u["symbol"]: u["text"] for u in units}
        # raw1000
        texts = [f"{u['file']}: {u['text']}" for u in units]
        picked_idx, used = bm25_pick(bm25_rank(texts, inst["problem_statement"]), 1000)
        ev = {"raw1000": ("\n".join(texts[i] for i in picked_idx),
                          [units[i] for i in picked_idx], used)}
        picked_idx, used = bm25_pick(bm25_rank(facts, inst["problem_statement"]), 1000)
        ev["bm25-facts1000"] = ("\n".join(facts[i] for i in picked_idx), [], used)
        p = packs["babelea1000-code"]
        ev["babelea1000-code"] = (p["pack_text"], [], p["pack_tokens"])
        evidence, picked, used = hybrid_evidence(inst, packs, units, edges)
        ev["hybrid1000"] = (evidence, picked, used)
        hybrid_rows.append({"id": iid, "condition": "hybrid1000",
                            "evidence": evidence, "tokens": used})
        for c in conds:
            text, src_units, tok = ev[c]
            gu = [u for u in src_units if u["file"] in gf]
            rows[c].append({
                "any": any(f in text for f in gf),
                "all": all(f in text for f in gf),
                "src_any": bool(gu),
                "src_all": all(any(u["file"] == f for u in src_units) for f in gf),
                "complete": any(u["text"] == orig.get(u["symbol"]) for u in gu),
                "gold_src_tok": sum(u["_tok"] for u in gu),
                "tok": tok,
            })
        print(iid, "done", flush=True)
    with open(HERE / "hybrid_packs.jsonl", "w") as f:
        for r in hybrid_rows:
            f.write(json.dumps(r) + "\n")
    n = len(subset)
    print(f"{'condition':18s} {'any':>6s} {'all':>6s} {'srcAny':>7s} {'srcAll':>7s} "
          f"{'complete':>9s} {'avgTok':>7s} {'goldSrcMed':>11s} {'goldSrcMean':>12s}")
    for c in conds:
        r = rows[c]
        print(f"{c:18s} {sum(x['any'] for x in r):3d}/{n} {sum(x['all'] for x in r):3d}/{n} "
              f"{sum(x['src_any'] for x in r):4d}/{n} {sum(x['src_all'] for x in r):4d}/{n} "
              f"{sum(x['complete'] for x in r):6d}/{n} "
              f"{statistics.mean(x['tok'] for x in r):7.0f} "
              f"{statistics.median(x['gold_src_tok'] for x in r):11.0f} "
              f"{statistics.mean(x['gold_src_tok'] for x in r):12.0f}")
    for c in ["raw1000", "babelea1000-code"]:
        for metric in ["any", "src_any"]:
            win = sum(1 for a, b in zip(rows["hybrid1000"], rows[c])
                      if a[metric] and not b[metric])
            loss = sum(1 for a, b in zip(rows["hybrid1000"], rows[c])
                       if b[metric] and not a[metric])
            print(f"paired hybrid1000 vs {c} {metric}: win {win} loss {loss}")


if __name__ == "__main__":
    main()
