"""Cycle-14 pack-level sweep (SPEC §12.14): shape-fact retention,
measured on recorded repack jobs with no reader calls.

Population: every repack job the cycle-12/13 trajectories ran
(all sets, all conditions), deduplicated by (task, stage, prev
code), rebuilt under the cycle-13 c protocol (multi: repack-spec
with stage-1 spec names; fix: repack-fix), plus each fix task's
stage-1 repack-error job. Variants toggle shape-fact retention
(env overrides in examples/coding_bench_packs.rs) on top of the
cycle-13 defaults.

Metrics per variant: gold functions present / signature facts /
shape facts (gold functions that have a "returns" fact in the
spec) / seal pair fact, over all jobs and retry jobs (stage>=3);
pack facts/tokens; distractor facts; packs byte-identical to
base. Per-job detail for multi3-rank-seal-list, the residual
the rule targets.

Usage: python3 sweep_cycle14.py
"""
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from cycle11_tasks import CYCLE11_TASKS  # noqa: E402
from cycle12_tasks import CYCLE12_TASKS  # noqa: E402
from fix_extension_tasks import FIX_EXTENSION_TASKS  # noqa: E402
from run_coding_bench import build_packs, judge  # noqa: E402
from run_cycle13 import spec_names  # noqa: E402

DISTRACTORS = ["orvane", "sunder", "nexal", "mirel", "quillon",
               "braskel", "pellucid", "tessellate", "talvorn",
               "halvorn", "velmora"]
SPEC_LINES = (HERE / "spec_facts.txt").read_text().splitlines()
SHAPE_GOLD = sorted({g for t in TASKS + FIX_EXTENSION_TASKS
                     + CYCLE11_TASKS + CYCLE12_TASKS
                     for g in t.gold_stage1 + t.gold_stage2
                     if any(g in line and re.search(r"\breturns\b", line)
                            for line in SPEC_LINES)})
ENV_KEYS = ("BABELEA_SHAPE_RETENTION", "BABELEA_SHAPE_FLOOR",
            "BABELEA_SHAPE_NEXT", "BABELEA_RETENTION_FLOOR",
            "BABELEA_RESERVE_AT_RISK")


def jobs():
    tasks = {t.id: t for t in TASKS + FIX_EXTENSION_TASKS
             + CYCLE11_TASKS + CYCLE12_TASKS}
    seen, out = set(), []
    for t in tasks.values():
        if t.category == "fix":
            _, err = judge(t.broken_code, t.final_ref, t.final_inputs)
            out.append({"task": t, "stage": 1, "prev": t.broken_code,
                        "err": err, "spec": ""})
            seen.add((t.id, 1, t.broken_code))
    for fname in ("results_cycle13.jsonl", "results_cycle12.jsonl"):
        for line in (HERE / fname).read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            t = tasks[r["task"]]
            for stage in range(2, 5):
                if not r.get(f"stage{stage}_ran"):
                    continue
                prev = r[f"stage{stage - 1}_code"]
                key = (t.id, stage, prev)
                if key in seen:
                    continue
                seen.add(key)
                if stage == 2 and t.category == "multi":
                    err = r["stage1_error"]
                else:
                    _, err = judge(prev, t.final_ref, t.final_inputs)
                out.append({"task": t, "stage": stage, "prev": prev,
                            "err": err, "spec": spec_names(r["stage1_code"])})
    return out


def requests(js):
    reqs = []
    for i, j in enumerate(js):
        t = j["task"]
        if j["stage"] == 1:  # fix stage 1: repack-error
            reqs.append([str(i), "repack-error", t.stage1_request,
                         t.stage2_request, t.broken_code, j["err"]])
        elif t.category == "fix":
            reqs.append([str(i), "repack-fix", t.stage1_request,
                         t.stage2_request, t.broken_code,
                         j["prev"], j["err"]])
        else:
            reqs.append([str(i), "repack-spec", t.stage1_request,
                         t.stage2_request, j["spec"],
                         j["prev"], j["err"]])
    return reqs


def metrics(js, packs, base=None):
    def agg(sel):
        gold = sig = tot = shape = shape_tot = 0
        facts = tok = distr = pair = pair_tot = 0
        for i in sel:
            t, p = js[i]["task"], packs[str(i)]
            lines = p["pack_text"].splitlines()
            for g in t.gold_stage1 + t.gold_stage2:
                tot += 1
                gold += g in p["pack_text"]
                sig += any(line.startswith(g + "(") for line in lines)
                if g in SHAPE_GOLD:
                    shape_tot += 1
                    shape += any(g in line
                                 and re.search(r"\breturns\b", line)
                                 for line in lines)
            facts += p["fact_count"]
            tok += p["pack_tokens"]
            distr += sum(any(d in line for d in DISTRACTORS)
                         for line in lines)
            if "qv_seal" in t.gold_stage1 + t.gold_stage2:
                pair_tot += 1
                pair += "returns a pair" in p["pack_text"]
        return (gold, sig, tot, shape, shape_tot, pair, pair_tot,
                facts, tok, distr)
    all_i = list(range(len(js)))
    retry_i = [i for i, j in enumerate(js) if j["stage"] >= 3]
    ident = (sum(packs[str(i)]["pack_text"] == base[str(i)]["pack_text"]
                 for i in all_i) if base else len(all_i))
    return agg(all_i), agg(retry_i), ident


def main():
    js = jobs()
    print(f"jobs: {len(js)} (fix s1: "
          f"{sum(j['stage'] == 1 for j in js)}, stage2: "
          f"{sum(j['stage'] == 2 for j in js)}, retry stage>=3: "
          f"{sum(j['stage'] >= 3 for j in js)}); "
          f"shape gold fns: {SHAPE_GOLD}")
    variants = [
        ("base (cycle13)", {"BABELEA_SHAPE_RETENTION": "0"}),
        ("shape floor.35", {"BABELEA_SHAPE_RETENTION": "1",
                            "BABELEA_SHAPE_FLOOR": "0.35"}),
        ("shape floor.25", {"BABELEA_SHAPE_RETENTION": "1",
                            "BABELEA_SHAPE_FLOOR": "0.25"}),
        ("shape floor.20 adopted", {"BABELEA_SHAPE_RETENTION": "1",
                            "BABELEA_SHAPE_FLOOR": "0.20"}),
        ("shape floor.15", {"BABELEA_SHAPE_RETENTION": "1",
                            "BABELEA_SHAPE_FLOOR": "0.15"}),
        ("shape floor0", {"BABELEA_SHAPE_RETENTION": "1",
                          "BABELEA_SHAPE_FLOOR": "0"}),
        ("shape.25+next", {"BABELEA_SHAPE_RETENTION": "1",
                           "BABELEA_SHAPE_FLOOR": "0.25",
                           "BABELEA_SHAPE_NEXT": "1"}),
        ("shape.25 no-band-ret", {"BABELEA_SHAPE_RETENTION": "1",
                                  "BABELEA_SHAPE_FLOOR": "0.25",
                                  "BABELEA_RETENTION_FLOOR": "0"}),
    ]
    base = None
    for name, env in variants:
        for k in ENV_KEYS:
            os.environ.pop(k, None)
        os.environ.update(env)
        packs = build_packs(requests(js))
        if base is None:
            base = packs
        (g, s, tot, sh, sht, pair, ptot, f, tok, d), \
            (rg, rs, rtot, rsh, rsht, rpair, rptot, rf, rtok, rd), \
            ident = metrics(js, packs, base)
        print(f"{name:24s} gold {g}/{tot} sig {s}/{tot} "
              f"shape {sh}/{sht} pair {pair}/{ptot} "
              f"facts {f} tok {tok} distr {d} ident {ident}/{len(js)}"
              f" | retry gold {rg}/{rtot} shape {rsh}/{rsht} "
              f"pair {rpair}/{rptot} tok {rtok} distr {rd}")
        if name in ("base (cycle13)", "shape floor.25"):
            for i, j in enumerate(js):
                if j["task"].id == "multi3-rank-seal-list":
                    p = packs[str(i)]
                    print(f"  rank-seal s{j['stage']} {name}: "
                          f"{p['fact_count']}f/{p['pack_tokens']}t "
                          f"pair={'returns a pair' in p['pack_text']}")


if __name__ == "__main__":
    main()
