"""Cycle-8 coding bench re-verification (SPEC §12.8): err-repack-fresh
(immediate error repack for fix stage 1, fresh rewrite at stage 2)
rerun on all 15 tasks under the current pipeline (cycles 2-7 pack
rules: anchor weighting, specificity bridge, relative floor,
next-task anchoring, entity saturation / marginal-gain floor /
predicate-evidence exemption, subject-scoped exemption, anchor
parity, derived discount). Same reader/settings/scoring as cycles
0-2 (gpt-oss-20b via Groq on the Pi, reasoning_effort=low,
temperature 0). Comparison point: cycle-2 err-repack-fresh 14/15
(single 5/5, multi 4/5, fix 5/5); stage-1 pack fact sets were
confirmed identical at cycle 7, stage-2 packs may differ (next-task
anchoring, cycle 3, postdates the cycle-2 run).

Usage: python3 run_cycle8.py [--dry-run]
  --dry-run builds packs and prints diagnostics, no reader calls.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              prompt_stage1, row_id, run_reader)
from run_cycle1 import prompt_fresh  # noqa: E402

COND = "err-repack-fresh-cycle8"


def main():
    dry = "--dry-run" in sys.argv
    broken_errors = {}
    for t in TASKS:
        if t.broken_code:
            _, broken_errors[t.id] = judge(t.broken_code, t.final_ref,
                                           t.final_inputs)
    # Stage-1 packs: initial for single/multi, immediate error
    # repack for fix (the cycle-1 err-repack construction).
    requests = []
    for t in TASKS:
        if t.category == "fix":
            requests.append([t.id, "repack-error", t.stage1_request,
                             t.stage2_request, t.broken_code,
                             broken_errors[t.id]])
        else:
            requests.append([t.id, "initial", t.stage1_request])
    packs1 = build_packs(requests)
    print("== cycle8 stage1 pack diagnostics ==")
    for t in TASKS:
        p = packs1[t.id]
        gold = [g for g in t.gold_stage1 + t.gold_stage2
                if g in p["pack_text"]]
        print(f"{t.id:22s} facts={p['fact_count']:3d} "
              f"tokens={p['pack_tokens']:3d} gold={gold}")
    if dry:
        return

    rows, meta = [], {}
    for t in TASKS:
        prompt = prompt_stage1(t, packs1[t.id]["pack_text"],
                               broken_errors.get(t.id, ""))
        rid = row_id(t, COND, 1, prompt)
        rows.append({"id": rid, "prompt": prompt})
        meta[rid] = t
    results1 = run_reader(rows, "cycle8_stage1")

    records = {}
    stage2_jobs = []
    for rid, t in meta.items():
        res = results1[rid]
        code = extract_code(res["answer"]) if res["answer"] else ""
        if code:
            s1_pass, s1_err = judge(code, t.stage1_ref, t.stage1_inputs)
            fin_pass, fin_err = judge(code, t.final_ref, t.final_inputs)
        else:
            s1_pass = fin_pass = False
            s1_err = fin_err = res["error"] or "empty answer"
        rec = {"task": t.id, "category": t.category, "condition": COND,
               "stage1_pass": s1_pass, "stage1_error": s1_err,
               "stage1_code": code, "calls": 1, "stage2_ran": False,
               "stage1_pack_facts": packs1[t.id]["fact_count"],
               "stage1_pack_tokens": packs1[t.id]["pack_tokens"],
               "stage1_pack_gold": [g for g in t.gold_stage1 + t.gold_stage2
                                    if g in packs1[t.id]["pack_text"]],
               "final_pass": fin_pass, "final_error": fin_err}
        records[t.id] = rec
        if t.category == "multi" or not fin_pass:
            err = s1_err if t.category == "multi" else fin_err
            stage2_jobs.append((t, code, err))

    if stage2_jobs:
        packs2 = build_packs([[f"{t.id}@2", "repack", t.stage1_request,
                               t.stage2_request, code, err]
                              for t, code, err in stage2_jobs])
        rows, meta = [], {}
        for t, code, err in stage2_jobs:
            pack_text = packs2[f"{t.id}@2"]["pack_text"]
            summary = "all stage tests passed" if not err else err
            prompt = prompt_fresh(t, pack_text, summary,
                                  broken_errors.get(t.id, ""))
            if code.strip():
                assert code.strip() not in prompt, t.id
            rid = row_id(t, COND, 2, prompt)
            rows.append({"id": rid, "prompt": prompt})
            meta[rid] = t
            print(f"stage2 {t.id:22s} pack facts="
                  f"{packs2[f'{t.id}@2']['fact_count']} tokens="
                  f"{packs2[f'{t.id}@2']['pack_tokens']}")
        results2 = run_reader(rows, "cycle8_stage2")
        for rid, t in meta.items():
            res = results2[rid]
            code = extract_code(res["answer"]) if res["answer"] else ""
            rec = records[t.id]
            rec["calls"] += 1
            rec["stage2_ran"] = True
            rec["stage2_code"] = code
            rec["stage2_pack_facts"] = packs2[f"{t.id}@2"]["fact_count"]
            rec["stage2_pack_tokens"] = packs2[f"{t.id}@2"]["pack_tokens"]
            rec["stage2_pack_gold"] = [
                g for g in t.gold_stage1 + t.gold_stage2
                if g in packs2[f"{t.id}@2"]["pack_text"]]
            if code:
                rec["final_pass"], rec["final_error"] = judge(
                    code, t.final_ref, t.final_inputs)
            else:
                rec["final_pass"] = False
                rec["final_error"] = res["error"] or "empty answer"

    out = [records[t.id] for t in TASKS]
    (HERE / "results_cycle8.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n")
    summary = {}
    print("\n== cycle8 err-repack-fresh final pass rates ==")
    for cat in ["single", "multi", "fix", "ALL"]:
        sel = [r for r in out if cat == "ALL" or r["category"] == cat]
        passed = sum(r["final_pass"] for r in sel)
        summary[f"{cat}/{COND}"] = f"{passed}/{len(sel)}"
        print(f"{cat:7s} {passed}/{len(sel)}")
    summary[f"calls/{COND}"] = sum(r["calls"] for r in out)
    print(f"calls: {summary[f'calls/{COND}']}")
    (HERE / "summary_cycle8.json").write_text(json.dumps(summary, indent=2))
    print("\n== per-task ==")
    for r in out:
        print(f"{r['task']:22s} {r['category']:7s} "
              f"s1={'P' if r['stage1_pass'] else 'F'} "
              f"final={'P' if r['final_pass'] else 'F'} "
              f"calls={r['calls']}")


if __name__ == "__main__":
    main()
