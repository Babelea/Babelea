"""Cycle 28 (SPEC §12.28): prose-regime components priced
individually on code corpora, subset 2 only (subset 1 is the
tuning set for earlier rules and is not re-priced here).

Cycle 27 found the prose regime already triggers on code
corpora (seed median length 36-67 vs the 22 threshold) and the
bundle (anchor weight 1.25 vs typed 3.0, word hybrid 0.75,
bridge gamma ramp 1->~1.6 at repo scale) is load-bearing
@500. Here each component is priced both ways on the adopted
stack (mentions corpus + named-symbol pin, code config,
500/1000), via RegimeParams in one process per instance
(env-gated pilot validated pack-identical):

  base        adopted bundle
  noanchor    anchor weight back to typed 3.0   (leave-one-out)
  noword      word hybrid weight 0              (leave-one-out)
  nogamma     bridge gamma fixed 1.0            (leave-one-out)
  typedall    regime disabled (anchor 3, no word, gamma 1)
  anchoronly  typed + anchor 1.25 only          (leave-one-in)
  wordonly    typed + word 0.75 only            (leave-one-in)
  gammaonly   typed + gamma ramp only           (leave-one-in)

Leave-one-in forces the regime trigger (PROSE_ANCHOR_LEN=1)
with the other components neutralised; gammaonly leaves the
gamma env unset so the store-scale ramp itself is priced.
Pack-side prose regime is inert under code config (saturation
1.0, floors 0), so only the three retrieve-side components
vary. Leakage discipline unchanged: gold2.json is
scoring-side only.

Usage:
  cargo build --release --example cycle28_export
  bench/external/.venv/bin/python bench/swe_bench/cycle28.py run
  bench/external/.venv/bin/python bench/swe_bench/cycle28.py score
Outputs under bench/swe_bench/cycle28/sub2/<instance_id>/.
"""
import collections
import concurrent.futures
import json
import math
import os
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
OUT = HERE / "cycle28"

VARIANTS = {
    "base": {},
    "noanchor": {"BABELEA_PROSE_ANCHOR_WEIGHT": "3.0"},
    "noword": {"BABELEA_WORD_HYBRID_WEIGHT": "0"},
    "nogamma": {"BABELEA_PROSE_BRIDGE_GAMMA": "1.0"},
    "typedall": {"BABELEA_PROSE_ANCHOR_LEN": "0"},
    "anchoronly": {"BABELEA_PROSE_ANCHOR_LEN": "1",
                   "BABELEA_WORD_HYBRID_WEIGHT": "0",
                   "BABELEA_PROSE_BRIDGE_GAMMA": "1.0"},
    "wordonly": {"BABELEA_PROSE_ANCHOR_LEN": "1",
                 "BABELEA_PROSE_ANCHOR_WEIGHT": "3.0",
                 "BABELEA_PROSE_BRIDGE_GAMMA": "1.0"},
    "gammaonly": {"BABELEA_PROSE_ANCHOR_LEN": "1",
                  "BABELEA_PROSE_ANCHOR_WEIGHT": "3.0",
                  "BABELEA_WORD_HYBRID_WEIGHT": "0"},
}


def export_one(iid):
    d = HERE / "instances2" / iid
    o = OUT / "sub2" / iid
    o.mkdir(parents=True, exist_ok=True)
    outname = o / "packs_all.jsonl"
    if outname.exists():
        return f"{iid} skip"
    exe = str(ROOT / "target" / "release" / "examples" / "cycle28_export")
    r = subprocess.run(
        [exe, str(d / "facts.tsv"), str(d / "query.tsv"),
         str(d / "pin.tsv"), "sub2", str(outname)],
        capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{iid} rc={r.returncode} "
                           + r.stderr.strip()[-400:])
    return f"{iid} " + r.stderr.strip().replace("\n", " | ")


def run():
    # Serial: one ingest prices all 8 variants in-process
    # (RegimeParams); parallel ingests are CPU-throttle-bound
    # on this machine and slower in aggregate (measured).
    subset = [json.loads(l) for l in open(HERE / "subset2.jsonl")]
    for inst in subset:
        print(export_one(inst["instance_id"]), flush=True)

def load():
    subset = [json.loads(l) for l in open(HERE / "subset2.jsonl")]
    gold = json.load(open(HERE / "gold2.json"))
    results = collections.defaultdict(dict)
    diag = collections.defaultdict(list)
    for inst in subset:
        iid, gf = inst["instance_id"], gold[inst["instance_id"]]
        p = OUT / "sub2" / iid / "packs_all.jsonl"
        if True:
            for l in open(p):
                row = json.loads(l)
                m = re.match(r"sub2(\d+)-code-pin-(\w+)$", row["condition"])
                budget, cond = int(m.group(1)), m.group(2)
                assert cond in VARIANTS
                results[(budget, cond)][iid] = (
                    any(f in row["pack_text"] for f in gf),
                    all(f in row["pack_text"] for f in gf),
                    row["pack_tokens"], row["pack_facts"])
                diag[(budget, cond)].append(row)
    return subset, results, diag


def paired(subset, results, budget, cond, parent):
    rows, base = results[(budget, cond)], results[(budget, parent)]
    win = [s["instance_id"] for s in subset
           if rows[s["instance_id"]][0] and not base[s["instance_id"]][0]]
    loss = [s["instance_id"] for s in subset
            if base[s["instance_id"]][0] and not rows[s["instance_id"]][0]]
    return win, loss


def score():
    subset, results, diag = load()
    n = len(subset)
    print(f"== subset2 n={n} ==")
    for budget in (500, 1000):
        for cond in VARIANTS:
            rows = results[(budget, cond)]
            assert len(rows) == n
            print(f"{cond:12s} @{budget} any "
                  f"{sum(r[0] for r in rows.values()):3d}/{n} all "
                  f"{sum(r[1] for r in rows.values()):3d}/{n} "
                  f"avg_tok {statistics.mean(r[2] for r in rows.values()):.0f} "
                  f"avg_facts {statistics.mean(r[3] for r in rows.values()):.1f}")
    print("\nleave-one-out (vs base) and leave-one-in (vs typedall), any:")
    for budget in (500, 1000):
        for cond, parent in (("noanchor", "base"), ("noword", "base"),
                             ("nogamma", "base"), ("typedall", "base"),
                             ("anchoronly", "typedall"),
                             ("wordonly", "typedall"),
                             ("gammaonly", "typedall"),
                             ("base", "typedall")):
            win, loss = paired(subset, results, budget, cond, parent)
            print(f"{cond:12s} vs {parent:9s} @{budget}: "
                  f"win {len(win)} {win} loss {len(loss)} {loss}")
    # Component price summary: any delta of removing (LOO) and
    # of adding alone (LOI), per budget.
    print("\ncomponent prices (any delta):")
    for name, loo, loi in (("anchor1.25", "noanchor", "anchoronly"),
                           ("word0.75", "noword", "wordonly"),
                           ("gamma-ramp", "nogamma", "gammaonly")):
        for budget in (500, 1000):
            base = sum(r[0] for r in results[(budget, "base")].values())
            typed = sum(r[0] for r in results[(budget, "typedall")].values())
            loo_v = sum(r[0] for r in results[(budget, loo)].values())
            loi_v = sum(r[0] for r in results[(budget, loi)].values())
            print(f"{name:12s} @{budget}: removal {loo_v - base:+d} "
                  f"(base {base} -> {loo} {loo_v}), "
                  f"addition {loi_v - typed:+d} "
                  f"(typedall {typed} -> {loi} {loi_v})")
    for repo in ("django/django", "sympy/sympy", "sphinx-doc/sphinx"):
        ids = [s["instance_id"] for s in subset if s["repo"] == repo]
        cells = " ".join(
            f"{c}={sum(results[(1000, c)][i][0] for i in ids)}/{len(ids)}"
            for c in VARIANTS)
        print(f"{repo:22s} @1000 {cells}")
    misses = [s["instance_id"] for s in subset
              if not results[(1000, "base")][s["instance_id"]][0]]
    print("base misses @1000:", misses)
    rows = diag[(1000, "base")]
    gammas = [1.0 + min(1.0, max(0.0, math.log2(r["store_len"] / 8192) / 5))
              if r["store_len"] > 8192 else 1.0 for r in rows]
    print(f"base diag: seed_len_median min/med/max "
          f"{min(r['seed_len_median'] for r in rows)}/"
          f"{statistics.median(r['seed_len_median'] for r in rows):.0f}/"
          f"{max(r['seed_len_median'] for r in rows)}, "
          f"store_len med {statistics.median(r['store_len'] for r in rows):.0f}, "
          f"gamma ramp min/med/max {min(gammas):.2f}/"
          f"{statistics.median(gammas):.2f}/{max(gammas):.2f}, "
          f"cand med {statistics.median(r['cand'] for r in rows):.0f}")
    for cond in VARIANTS:
        rows = diag[(1000, cond)]
        print(f"{cond:12s} @1000 cand med "
              f"{statistics.median(r['cand'] for r in rows):.0f} "
              f"bridge med {statistics.median(r['bridge1'] for r in rows):.0f}")
    # Replication: base vs cycle-27 base, typedall vs cycle-27
    # typed (manual typed pipeline), wordonly vs cycle-27 word
    # (env-forced anchor 3 / gamma 1 / word 0.75) — all should
    # be pack-identical; plus pilot instance vs env-gated
    # per-variant processes (astropy-7166, packs_<variant>.jsonl).
    for ours, theirs, fname in (("base", "base", "packs_main.jsonl"),
                                ("typedall", "typed", "packs_main.jsonl"),
                                ("wordonly", "word", "packs_word.jsonl")):
        same = diff = 0
        for inst in subset:
            iid = inst["instance_id"]
            old = {}
            for l in open(HERE / "cycle27" / "sub2" / iid / fname):
                row = json.loads(l)
                if row["condition"].endswith("-" + theirs):
                    old[row["condition"].split("-code-pin-")[0]] = row["pack_text"]
            for l in open(OUT / "sub2" / iid / "packs_all.jsonl"):
                row = json.loads(l)
                if row["condition"].endswith("-" + ours):
                    key = row["condition"].split("-code-pin-")[0]
                    if old.get(key) == row["pack_text"]:
                        same += 1
                    else:
                        diff += 1
        print(f"replication {ours} vs cycle27 {theirs}: "
              f"identical {same}, differ {diff}")
    pilot = "astropy__astropy-7166"
    new_packs = {}
    for l in open(OUT / "sub2" / pilot / "packs_all.jsonl"):
        row = json.loads(l)
        new_packs[row["condition"]] = row["pack_text"]
    same = diff = 0
    for variant in VARIANTS:
        for l in open(OUT / "sub2" / pilot / f"packs_{variant}.jsonl"):
            row = json.loads(l)
            if new_packs.get(row["condition"]) == row["pack_text"]:
                same += 1
            else:
                diff += 1
    print(f"replication pilot vs env-gated processes: "
          f"identical {same}, differ {diff}")


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]]()
