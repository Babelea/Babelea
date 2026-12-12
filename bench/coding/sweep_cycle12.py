"""Cycle-12 pack-level sweep (SPEC §12.12): gold retention across
retries, measured on recorded cycle-11 jobs with no reader calls.

Population: every stage>=2 job the cycle-11 b-ladder condition
actually ran (prev attempt + its real error are recorded), plus
the same for a-nocheck/d-nocheck-retry trajectories where they
differ — deduplicated by (task, stage, prev code). Variants:

- before: repack as cycle 11 (multi: state = prev attempt only).
- spec: repack-spec — stage-1 attempt passed as spec text
  (cycle-9 fix retention, applied to multi retries).
- spec + reserve floor/fraction overrides (env, swept).

Metrics per variant: gold functions present (any fact naming
them) / signature facts present, over all jobs and over retry
jobs (stage>=3) separately; pack facts/tokens; distractor facts
(other-library names); packs byte-identical to before.

Usage: python3 sweep_cycle12.py
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cycle11_tasks import CYCLE11_TASKS  # noqa: E402
from run_coding_bench import build_packs, judge  # noqa: E402

DISTRACTORS = ["orvane", "sunder", "nexal", "mirel", "quillon",
               "braskel", "pellucid", "tessellate"]


def jobs():
    tasks = {t.id: t for t in CYCLE11_TASKS}
    seen, out = set(), []
    for line in (HERE / "results_cycle11.jsonl").read_text().splitlines():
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
                        "err": err, "spec": r["stage1_code"]})
    return out


def requests(js, kind):
    reqs = []
    for i, j in enumerate(js):
        t = j["task"]
        if t.category == "fix":
            reqs.append([str(i), "repack-fix", t.stage1_request,
                         t.stage2_request, t.broken_code,
                         j["prev"], j["err"]])
        elif kind == "spec":
            reqs.append([str(i), "repack-spec", t.stage1_request,
                         t.stage2_request, j["spec"],
                         j["prev"], j["err"]])
        else:
            reqs.append([str(i), "repack", t.stage1_request,
                         t.stage2_request, j["prev"], j["err"]])
    return reqs


def metrics(js, packs, before=None):
    def agg(sel):
        gold = sig = tot = facts = tok = distr = 0
        for i in sel:
            t, p = js[i]["task"], packs[str(i)]
            for g in t.gold_stage1 + t.gold_stage2:
                tot += 1
                gold += g in p["pack_text"]
                sig += any(line.startswith(g + "(")
                           for line in p["pack_text"].splitlines())
            facts += p["fact_count"]
            tok += p["pack_tokens"]
            distr += sum(any(d in line for d in DISTRACTORS)
                         for line in p["pack_text"].splitlines())
        pair = sum("returns a pair" in packs[str(i)]["pack_text"]
                   for i in sel
                   if "qv_seal" in js[i]["task"].gold_stage1
                   + js[i]["task"].gold_stage2)
        pair_tot = sum("qv_seal" in js[i]["task"].gold_stage1
                       + js[i]["task"].gold_stage2 for i in sel)
        return gold, sig, tot, facts, tok, distr, pair, pair_tot
    all_i = list(range(len(js)))
    retry_i = [i for i, j in enumerate(js) if j["stage"] >= 3]
    ident = (sum(packs[str(i)]["pack_text"]
                 == before[str(i)]["pack_text"] for i in all_i)
             if before else len(all_i))
    return agg(all_i), agg(retry_i), ident


def main():
    js = jobs()
    print(f"jobs: {len(js)} "
          f"(retry stage>=3: {sum(j['stage'] >= 3 for j in js)})")
    off = {"BABELEA_RESERVE_AT_RISK": "0",
           "BABELEA_RETENTION_FLOOR": "0"}
    variants = [("before", "repack", off),
                ("spec", "spec", off),
                ("spec+resfloor.45", "spec",
                 {"BABELEA_RESERVE_FLOOR": "0.45", **off}),
                ("spec+resfloor.40", "spec",
                 {"BABELEA_RESERVE_FLOOR": "0.40", **off}),
                ("spec+resfloor.35", "spec",
                 {"BABELEA_RESERVE_FLOOR": "0.35", **off}),
                ("spec+resfrac.35/floor.40", "spec",
                 {"BABELEA_RESERVE_FRACTION": "0.35",
                  "BABELEA_RESERVE_FLOOR": "0.40", **off}),
                ("spec+resfrac.50/floor.35", "spec",
                 {"BABELEA_RESERVE_FRACTION": "0.50",
                  "BABELEA_RESERVE_FLOOR": "0.35", **off}),
                ("spec+atrisk", "spec",
                 {"BABELEA_RESERVE_AT_RISK": "1",
                  "BABELEA_RETENTION_FLOOR": "0"}),
                ("spec+ret.35-named", "spec",
                 {"BABELEA_RETENTION_FLOOR": "0.35",
                  "BABELEA_RETENTION_NEXT": "0",
                  "BABELEA_RESERVE_AT_RISK": "0"}),
                ("spec+ret.30", "spec",
                 {"BABELEA_RETENTION_FLOOR": "0.30",
                  "BABELEA_RESERVE_AT_RISK": "0"}),
                ("spec+ret.35", "spec",
                 {"BABELEA_RETENTION_FLOOR": "0.35",
                  "BABELEA_RESERVE_AT_RISK": "0"}),
                ("spec+ret.40", "spec",
                 {"BABELEA_RETENTION_FLOOR": "0.40",
                  "BABELEA_RESERVE_AT_RISK": "0"}),
                ("spec+atrisk+ret.30", "spec",
                 {"BABELEA_RESERVE_AT_RISK": "1",
                  "BABELEA_RETENTION_FLOOR": "0.30"}),
                ("spec+atrisk+ret.35", "spec",
                 {"BABELEA_RESERVE_AT_RISK": "1",
                  "BABELEA_RETENTION_FLOOR": "0.35"}),
                ("spec+atrisk+ret.40", "spec",
                 {"BABELEA_RESERVE_AT_RISK": "1",
                  "BABELEA_RETENTION_FLOOR": "0.40"})]
    before = None
    for name, kind, env in variants:
        for k in ("BABELEA_RESERVE_FLOOR", "BABELEA_RESERVE_FRACTION",
                  "BABELEA_RESERVE_AT_RISK", "BABELEA_RETENTION_FLOOR",
                  "BABELEA_RETENTION_NEXT"):
            os.environ.pop(k, None)
        os.environ.update(env)
        packs = build_packs(requests(js, kind))
        if name == "before":
            before = packs
        (g, s, tot, f, tok, d, pair, ptot), \
            (rg, rs, rtot, rf, rtok, rd, rpair, rptot), ident = \
            metrics(js, packs, before)
        print(f"{name:28s} gold {g}/{tot} sig {s}/{tot} "
              f"pair {pair}/{ptot} "
              f"retry gold {rg}/{rtot} sig {rs}/{rtot} "
              f"facts {f} tok {tok} distr {d} ident {ident}/{len(js)}")
    # Per-job gold misses under before vs spec.
    for name, kind in [("before", "repack"), ("spec", "spec")]:
        for k in ("BABELEA_RESERVE_FLOOR", "BABELEA_RESERVE_FRACTION",
                  "BABELEA_RETENTION_NEXT"):
            os.environ.pop(k, None)
        os.environ.update(off)
        packs = build_packs(requests(js, kind))
        print(f"\n{name} gold misses:")
        for i, j in enumerate(js):
            t = j["task"]
            miss = [g for g in t.gold_stage1 + t.gold_stage2
                    if g not in packs[str(i)]["pack_text"]]
            if miss:
                print(f"  {t.id} s{j['stage']} miss {miss} "
                      f"({packs[str(i)]['fact_count']}f/"
                      f"{packs[str(i)]['pack_tokens']}t)")


if __name__ == "__main__":
    main()
