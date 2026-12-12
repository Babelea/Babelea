"""Cycle 29: hybrid fill shape priced pack-level (SPEC §12.29).

Context: strict-repair audit (§12.28) left context_not_found
11/25 as the largest patch failure; complete gold unit in the
hybrid pack is 20/40 (§12.24). Before any prompt change, price
the pack-side fill levers on hybrid-pin construction (the
headline condition): unit cap, fill order (anchors / call
neighbors / BM25 units), complete-first two-pass fill,
skip-truncated, contained-unit dedupe, pin facts-part size,
anchor beam width, anchor ranking, rank-dependent cap.

Subset 1 is the tuning set (hybrid was tuned there, §12.24);
subset 2 is the out-of-set check. Subset-2 hybrid-pin is
constructed identically: pin facts (cap 250) as facts part,
anchor beam from a babelea2000-code pack over base facts
(mentions lines filtered out, as hybrid keeps base packs per
§12.25; exported to cycle29/sub2/<iid>/packs.jsonl), source
fill anchors -> neighbors -> BM25 anchored-file units, cap 150
head truncation. Gold files (gold.json / gold2.json) are
scoring-side only; no gold/test patch material is read.

Base replication gate: subset-1 base evidence must be
byte-identical to hybrid_pin_packs.jsonl on all 40.
"""
import collections, json, re, statistics, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from hybrid import load, ntok  # noqa: E402
from score import bm25_rank  # noqa: E402

sym_re = re.compile(r"[A-Za-z_][\w]*(?:::[A-Za-z_][\w]*)+")
TOTAL = 1000


def load_sub(sub, iid):
    """Return packs(beam), units, edges, pin_lines{budget}, title."""
    if sub == 1:
        packs, units, edges, _ = load(iid)
        d = HERE / "instances" / iid
        pin_path = HERE / "cycle25" / iid / "pin.tsv"
    else:
        d = HERE / "instances2" / iid
        packs = {}
        for l in open(HERE / "cycle29" / "sub2" / iid / "packs.jsonl"):
            p = json.loads(l)
            packs[p["condition"]] = p
        units = [json.loads(l) for l in open(d / "units.jsonl")]
        for u in units:
            u["_tok"] = ntok(f"{u['file']}: {u['text']}")
        edges = []
        for l in open(d / "edges.tsv"):
            a, b = l.rstrip("\n").split("\t")[:2]
            edges.append((a, b))
        pin_path = d / "pin.tsv"
    title = {}
    for l in open(d / "facts.tsv"):
        f = l.rstrip("\n").split("\t")
        if len(f) >= 3:
            title.setdefault(f[2], f[1])
    pin = collections.defaultdict(list)
    for l in open(pin_path):
        budget, stmt = l.rstrip("\n").split("\t", 1)
        if stmt in title:
            pin[int(budget)].append(f"{title[stmt]}: {stmt}")
    return packs, units, edges, pin


def build(inst, packs, units, edges, pin, cache=None, *, cap=150, order="anb",
          complete_first=False, skip_truncated=False, dedupe=False,
          pin_budget=1000, beam=2000, anchor_rank="count",
          cap_top=None, facts_native=False, anchor_k=None, reserve=0):
    """Parameterized hybrid-pin evidence. Defaults = frozen §12.25."""
    if facts_native:
        fp = packs["babelea250-code"]
        ftext, used = fp["pack_text"], fp["pack_tokens"]
    else:
        lines = pin[pin_budget]
        ftext = "\n".join(lines)
        used = sum(ntok(x) for x in lines)
    atext = packs[f"babelea{beam}-code"]["pack_text"]
    by = {}
    for u in units:
        by.setdefault(u["symbol"], u)
    cnt, pos = collections.Counter(), {}
    for s in sym_re.findall(atext):
        if s in by:
            cnt[s] += 1
            if s not in pos:
                pos[s] = len(pos)
    if anchor_rank == "count":
        anchors = sorted(pos, key=lambda s: (-cnt[s], pos[s]))
    elif anchor_rank == "pos":
        anchors = sorted(pos, key=lambda s: pos[s])
    elif anchor_rank == "bm25":
        cand = [by[s] for s in pos]
        key = ("anchor_bm25", beam)
        if cache is not None and key in cache:
            anchors = cache[key]
        else:
            ranked = bm25_rank([f"{u['file']}: {u['text']}" for u in cand],
                               inst["problem_statement"])
            anchors = [cand[i]["symbol"] for i, _ in ranked]
            if cache is not None:
                cache[key] = anchors
    else:
        raise ValueError(anchor_rank)
    picked, psym, stage_of = [], set(), {}

    def render(u, ucap):
        if u["_tok"] <= ucap:
            return u
        lines, t = [], ntok(u["file"] + ": ")
        for line in u["text"].split("\n"):
            lt = ntok(line)
            if t + lt > ucap:
                break
            lines.append(line)
            t += lt
        if not lines:
            return None
        return {"file": u["file"], "symbol": u["symbol"],
                "text": "\n".join(lines), "_tok": t}

    def try_add(u, stage, complete_only=False, ucap=None, limit=TOTAL):
        nonlocal used
        if u["symbol"] in psym:
            return False
        ucap = cap if ucap is None else ucap
        if skip_truncated and u["_tok"] > ucap:
            return False
        if complete_only and u["_tok"] > ucap:
            return False
        if dedupe and any(u["text"] in p["text"] or p["text"] in u["text"]
                          for p in picked):
            return False
        r = render(u, ucap)
        if r is None or used + r["_tok"] > limit:
            return False
        picked.append(r)
        psym.add(u["symbol"])
        stage_of[u["symbol"]] = stage
        used += r["_tok"]
        return True

    def stage_units(stage):
        if stage == "a":
            for i, s in enumerate(anchors[:anchor_k] if anchor_k else anchors):
                ucap = cap_top[1] if cap_top and i < cap_top[0] else cap
                yield by[s], ucap
        elif stage == "n":
            aset = set(anchors)
            ncnt = collections.Counter()
            for a, b in edges:
                if a in aset and b in by and b not in aset:
                    ncnt[b] += 1
                if b in aset and a in by and a not in aset:
                    ncnt[a] += 1
            for s, _ in ncnt.most_common():
                yield by[s], cap
        elif stage in ("b", "B"):
            if stage == "b":
                afiles = {by[s]["file"] for s in anchors}
                cand = [u for u in units if u["file"] in afiles
                        and u["symbol"] not in psym]
            else:
                cand = [u for u in units if u["symbol"] not in psym]
            key = ("bm25", stage, beam, anchor_rank, frozenset(psym))
            if cache is not None and key in cache:
                ranked_units = cache[key]
            else:
                ranked = bm25_rank(
                    [f"{u['file']}: {u['text']}" for u in cand],
                    inst["problem_statement"])
                ranked_units = [cand[i] for i, _ in ranked]
                if cache is not None:
                    cache[key] = ranked_units
            for u in ranked_units:
                yield u, cap
        else:
            raise ValueError(stage)

    if complete_first == "a":
        passes = [(True, "a"), (False, order)]
    elif complete_first:
        passes = [(True, order), (False, order)]
    else:
        passes = [(False, order)]
    for complete_only, stages in passes:
        limit = TOTAL - reserve if complete_only else TOTAL
        for stage in stages:
            for u, ucap in stage_units(stage):
                try_add(u, stage, complete_only=complete_only, ucap=ucap,
                        limit=limit)
    evidence = ftext + "\n" + "\n".join(f"{u['file']}: {u['text']}"
                                       for u in picked)
    return evidence, picked, used, anchors, stage_of


def score_row(evidence, picked, used, gf, orig):
    gu = [u for u in picked if u["file"] in gf]
    return {
        "any": any(f in evidence for f in gf),
        "all": all(f in evidence for f in gf),
        "src_any": bool(gu),
        "src_all": all(any(u["file"] == f for u in picked) for f in gf),
        "complete": any(u["text"] == orig.get(u["symbol"]) for u in gu),
        "complete_all": all(
            any(u["file"] == f and u["text"] == orig.get(u["symbol"])
                for u in picked) for f in gf),
        "gold_src_tok": sum(u["_tok"] for u in gu),
        "tok": used,
        "n_units": len(picked),
        "n_trunc": sum(1 for u in picked
                       if u["text"] != orig.get(u["symbol"])),
    }


VARIANTS = {
    "base": {},
    "cap100": {"cap": 100},
    "cap200": {"cap": 200},
    "cap250": {"cap": 250},
    "cap300": {"cap": 300},
    "nocap": {"cap": 10 ** 9},
    "order_abn": {"order": "abn"},
    "order_anB": {"order": "anB"},
    "order_aB": {"order": "aB"},
    "order_an": {"order": "an"},
    "order_ab": {"order": "ab"},
    "complete_first": {"complete_first": True},
    "skip_truncated": {"skip_truncated": True},
    "dedupe": {"dedupe": True},
    "pin500": {"pin_budget": 500},
    "beam1000": {"beam": 1000},
    "anchor_pos": {"anchor_rank": "pos"},
    "anchor_bm25": {"anchor_rank": "bm25"},
    "cap_top2_300": {"cap_top": (2, 300)},
    "cap_top3_250_rest100": {"cap_top": (3, 250), "cap": 100},
    "cf_cap200": {"complete_first": True, "cap": 200},
    "cf_pin500": {"complete_first": True, "pin_budget": 500},
    "dedupe_cf": {"dedupe": True, "complete_first": True},
    "cap60": {"cap": 60},
    "cap75": {"cap": 75},
    "cap125": {"cap": 125},
    "cf_a": {"complete_first": "a"},
    "cf_cap100": {"complete_first": True, "cap": 100},
    "cf_a_cap100": {"complete_first": "a", "cap": 100},
    "ak3_anb": {"anchor_k": 3},
    "ak3_ab": {"anchor_k": 3, "order": "ab"},
    "ak5_anb": {"anchor_k": 5},
    "ak3_cap100": {"anchor_k": 3, "cap": 100},
    "cf_r300": {"complete_first": True, "reserve": 300},
    "cf_r450": {"complete_first": True, "reserve": 450},
    "cf_a_r300": {"complete_first": "a", "reserve": 300},
    "cf_a_cap100_r300": {"complete_first": "a", "cap": 100, "reserve": 300},
    "dedupe_beam1000": {"dedupe": True, "beam": 1000},
    "dedupe_pin500": {"dedupe": True, "pin_budget": 500},
    "dedupe_beam1000_pin500": {"dedupe": True, "beam": 1000,
                               "pin_budget": 500},
    "cf_a_cap100_dedupe": {"complete_first": "a", "cap": 100,
                           "dedupe": True},
    "cf_r375": {"complete_first": True, "reserve": 375},
    "cf_r525": {"complete_first": True, "reserve": 525},
    "cf_r450_beam1000": {"complete_first": True, "reserve": 450,
                         "beam": 1000},
    "cf_r450_beam1000_dedupe": {"complete_first": True, "reserve": 450,
                                "beam": 1000, "dedupe": True},
    "cf_r450_dedupe": {"complete_first": True, "reserve": 450,
                       "dedupe": True},
}


def _one(args):
    sub, inst, gf, variants, frozen_ev = args
    iid = inst["instance_id"]
    packs, units, edges, pin = load_sub(sub, iid)
    orig = {u["symbol"]: u["text"] for u in units}
    cache = {}
    out, diag, identical = {}, None, 0
    for v, kw in variants.items():
        ev, picked, used, anchors, stage_of = build(
            inst, packs, units, edges, pin, cache=cache, **kw)
        out[v] = score_row(ev, picked, used, gf, orig)
        if v == "base" and frozen_ev is not None:
            identical = int(ev == frozen_ev)
            by = {}
            for u in units:
                by.setdefault(u["symbol"], u)
            gu = [u for u in picked if u["file"] in gf]
            gold_anchors = [i for i, s_ in enumerate(anchors)
                            if by[s_]["file"] in gf]
            diag = {
                "id": iid,
                "cat": ("complete" if out[v]["complete"] else
                        "src_trunc_only" if gu else "no_src"),
                "gold_anchor_rank": gold_anchors[0] if gold_anchors else None,
                "n_anchors": len(anchors),
                "stage_tok": {st: sum(u["_tok"] for u in picked
                                      if stage_of[u["symbol"]] == st)
                              for st in "anb"},
                "picked_gold": [(u["symbol"].split("::")[-1], u["_tok"],
                                 u["text"] == orig[u["symbol"]],
                                 stage_of[u["symbol"]]) for u in gu],
                "n_units": len(picked),
                "n_trunc": out[v]["n_trunc"],
                "dup_pairs": sum(
                    1 for i, p in enumerate(picked) for q in picked[:i]
                    if p["text"] in q["text"] or q["text"] in p["text"]),
            }
    return out, diag, identical


def run_sub(sub, variants):
    import multiprocessing as mp
    subset = [json.loads(l) for l in
              open(HERE / ("subset.jsonl" if sub == 1 else "subset2.jsonl"))]
    gold = json.load(open(HERE / ("gold.json" if sub == 1 else "gold2.json")))
    frozen = {}
    if sub == 1:
        frozen = {json.loads(l)["id"]: json.loads(l)["evidence"]
                  for l in open(HERE / "hybrid_pin_packs.jsonl")}
    jobs = [(sub, inst, gold[inst["instance_id"]], variants,
             frozen.get(inst["instance_id"])) for inst in subset]
    with mp.Pool(6) as pool:
        results = pool.map(_one, jobs)
    rows = {v: [r[0][v] for r in results] for v in variants}
    diag = [r[1] for r in results if r[1]]
    identical = sum(r[2] for r in results)
    if sub == 1:
        print(f"replication: base evidence byte-identical "
              f"{identical}/40 vs hybrid_pin_packs.jsonl")
    n = len(subset)
    print(f"--- subset {sub} (n={n}) ---")
    print(f"{'variant':24s} {'any':>5s} {'all':>5s} {'srcAny':>7s} "
          f"{'srcAll':>7s} {'compl':>6s} {'complAll':>9s} {'avgTok':>7s} "
          f"{'goldTokMed':>11s} {'goldTokMean':>12s} {'units':>6s} "
          f"{'trunc':>6s}  paired compl/srcAny vs base")
    for v in variants:
        r = rows[v]
        paired = ""
        if v != "base":
            for m in ("complete", "src_any", "any"):
                w = sum(1 for a, b in zip(r, rows["base"])
                        if a[m] and not b[m])
                l = sum(1 for a, b in zip(r, rows["base"])
                        if b[m] and not a[m])
                paired += f" {m} {w}/{l}"
        print(f"{v:24s} {sum(x['any'] for x in r):3d}   "
              f"{sum(x['all'] for x in r):3d}   "
              f"{sum(x['src_any'] for x in r):4d}    "
              f"{sum(x['src_all'] for x in r):4d}    "
              f"{sum(x['complete'] for x in r):4d}   "
              f"{sum(x['complete_all'] for x in r):5d}     "
              f"{statistics.mean(x['tok'] for x in r):7.0f} "
              f"{statistics.median(x['gold_src_tok'] for x in r):11.0f} "
              f"{statistics.mean(x['gold_src_tok'] for x in r):12.0f} "
              f"{statistics.mean(x['n_units'] for x in r):6.1f} "
              f"{statistics.mean(x['n_trunc'] for x in r):6.1f} {paired}")
    return rows, diag


def export2():
    """Subset-2 anchor-beam packs: babelea{250..2000}-code over base
    facts (mentions-kind lines filtered; hybrid keeps base packs,
    §12.25), via the cycle-23 swe_bench_export example."""
    import subprocess
    exe = HERE.parent.parent / "target" / "release" / "examples" / \
        "swe_bench_export"
    import concurrent.futures
    subset = [json.loads(l) for l in open(HERE / "subset2.jsonl")]
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        list(ex.map(_export2_one, subset))


def _export2_one(inst):
    import subprocess
    exe = HERE.parent.parent / "target" / "release" / "examples" / \
        "swe_bench_export"
    if True:
        iid = inst["instance_id"]
        d = HERE / "instances2" / iid
        o = HERE / "cycle29" / "sub2" / iid
        o.mkdir(parents=True, exist_ok=True)
        if (o / "packs.jsonl").exists():
            print(iid, "skip", flush=True)
            return
        base = [l for l in open(d / "facts.tsv")
                if not l.startswith("mentions\t")]
        (o / "facts_base.tsv").write_text("".join(base))
        r = subprocess.run([str(exe), str(o / "facts_base.tsv"),
                            str(d / "query.tsv"), str(o / "packs.jsonl")],
                           capture_output=True, text=True)
        print(iid, r.returncode, r.stderr.strip().splitlines()[-1:]
              if r.stderr.strip() else "", flush=True)
        assert r.returncode == 0, r.stderr


def _packs_one(args):
    variant, inst = args
    iid = inst["instance_id"]
    packs, units, edges, pin = load_sub(1, iid)
    ev, picked, used, anchors, stage_of = build(
        inst, packs, units, edges, pin, **VARIANTS[variant])
    return {"id": iid, "condition": f"hybrid-{variant}1000",
            "evidence": ev, "tokens": used}


def export_packs(variant, outfile):
    """Subset-1 evidence packs for one variant (next-freeze prep;
    not run against the reader this cycle)."""
    import multiprocessing as mp
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    with mp.Pool(6) as pool:
        rows = pool.map(_packs_one, [(variant, inst) for inst in subset])
    with open(HERE / outfile, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"{variant}: {len(rows)} packs -> {outfile} "
          f"avg_tok={statistics.mean(r['tokens'] for r in rows):.0f}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "packs":
        export_packs(sys.argv[2], sys.argv[3])
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "export2":
        export2()
        sys.exit(0)
    subs = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [1]
    names = sys.argv[2].split(",") if len(sys.argv) > 2 else list(VARIANTS)
    variants = {k: VARIANTS[k] for k in names}
    for sub in subs:
        rows, diag = run_sub(sub, variants)
        if sub == 1 and diag:
            cats = collections.Counter(d["cat"] for d in diag)
            print("base diagnosis categories:", dict(cats))
            for d in diag:
                if d["cat"] != "complete":
                    print(" ", d)
            print("dup contained pairs total:",
                  sum(d["dup_pairs"] for d in diag),
                  "packs with dup:",
                  sum(1 for d in diag if d["dup_pairs"]))
            print("stage tok mean:",
                  {st: round(statistics.mean(d["stage_tok"][st]
                                              for d in diag))
                   for st in "anb"})
