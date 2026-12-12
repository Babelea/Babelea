"""Cycle-8 fix extension (SPEC §12.8): does the err-repack-fresh
advantage generalise beyond the original five fix tasks?

Ten new fix tasks (fix_extension_tasks.py, constant-role swaps
centred), three conditions, same reader/settings/scoring as
cycles 0-2/8 (gpt-oss-20b via Groq on the Pi,
reasoning_effort=low, temperature 0, execution judge):

- ``repack``: cycle-0 harness. Stage 1 gets the initial pack
  (generic fix request, gated empty), stage 2 is a revision with
  the reader's own code plus a checkpoint repack.
- ``err-revision``: immediate error repack at stage 1, revision
  stage 2. Isolates the fresh-rewrite component.
- ``err-fresh``: immediate error repack at stage 1, fresh-rewrite
  stage 2 (broken code + original error, reader's code removed).
  The cycle-1 combo / cycle-2/8 harness.

err-revision and err-fresh share their stage-1 prompt by
construction, so the recorded stage-1 attempt is reused for both
(exact counterfactual at temperature 0, as in cycle 1); logical
call counts count it once per condition, actual reader calls are
reported separately. Stage 2 runs only when stage 1 fails the
final tests.

Usage: python3 run_fix_extension.py [--dry-run]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fix_extension_tasks import FIX_EXTENSION_TASKS as TASKS  # noqa: E402
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              prompt_stage1, prompt_stage2, row_id,
                              run_reader)
from run_cycle1 import prompt_fresh  # noqa: E402

CONDITIONS = ["repack", "err-revision", "err-fresh"]


def stage2_pack(task, code, err):
    packs = build_packs([[f"{task.id}@2", "repack", task.stage1_request,
                          task.stage2_request, code, err]])
    return packs[f"{task.id}@2"]


def main():
    dry = "--dry-run" in sys.argv
    broken_errors = {}
    for t in TASKS:
        passed, broken_errors[t.id] = judge(t.broken_code, t.final_ref,
                                            t.final_inputs)
        assert not passed, f"{t.id}: broken code passes"
    packs_init = build_packs([[t.id, "initial", t.stage1_request]
                              for t in TASKS])
    packs_err = build_packs([[t.id, "repack-error", t.stage1_request,
                              t.stage2_request, t.broken_code,
                              broken_errors[t.id]] for t in TASKS])
    print("== fix-extension stage1 pack diagnostics ==")
    for t in TASKS:
        for label, packs in [("init", packs_init), ("err", packs_err)]:
            p = packs[t.id]
            gold = [g for g in t.gold_stage2 if g in p["pack_text"]]
            print(f"{t.id:26s} {label:4s} facts={p['fact_count']:3d} "
                  f"tokens={p['pack_tokens']:3d} gold={gold}")
    if dry:
        return

    # ---- stage 1: repack (initial pack) and err (shared) ----
    rows, meta = [], {}
    for t in TASKS:
        for cond, pack_text in [("repack", packs_init[t.id]["pack_text"]),
                                ("err", packs_err[t.id]["pack_text"])]:
            prompt = prompt_stage1(t, pack_text, broken_errors[t.id])
            rid = row_id(t, f"fixext-{cond}", 1, prompt)
            rows.append({"id": rid, "prompt": prompt})
            meta[rid] = (t, cond)
    results1 = run_reader(rows, "fixext_stage1")
    actual_calls = len(rows)

    records = {}
    stage2_jobs = []  # (task, condition, stage1_code, stage1_error)
    for rid, (t, cond) in meta.items():
        res = results1[rid]
        code = extract_code(res["answer"]) if res["answer"] else ""
        if code:
            fin_pass, fin_err = judge(code, t.final_ref, t.final_inputs)
        else:
            fin_pass, fin_err = False, res["error"] or "empty answer"
        conds = ["repack"] if cond == "repack" else ["err-revision", "err-fresh"]
        for c in conds:
            records[(t.id, c)] = {
                "task": t.id, "category": "fix", "condition": c,
                "stage1_pass": fin_pass, "stage1_error": fin_err,
                "stage1_code": code, "calls": 1, "stage2_ran": False,
                "stage1_pack_facts": (packs_init if cond == "repack"
                                      else packs_err)[t.id]["fact_count"],
                "stage1_pack_tokens": (packs_init if cond == "repack"
                                       else packs_err)[t.id]["pack_tokens"],
                "final_pass": fin_pass, "final_error": fin_err}
            if not fin_pass:
                stage2_jobs.append((t, c, code, fin_err))

    # ---- stage 2 ----
    if stage2_jobs:
        packs2 = build_packs([[f"{t.id}@{c}", "repack", t.stage1_request,
                               t.stage2_request, code, err]
                              for t, c, code, err in stage2_jobs])
        rows, meta = [], {}
        for t, c, code, err in stage2_jobs:
            pack_text = packs2[f"{t.id}@{c}"]["pack_text"]
            if c == "err-fresh":
                prompt = prompt_fresh(t, pack_text, err, broken_errors[t.id])
                if code.strip():
                    assert code.strip() not in prompt, t.id
            else:
                prompt = prompt_stage2(t, pack_text, code, err)
            rid = row_id(t, f"fixext-{c}", 2, prompt)
            rows.append({"id": rid, "prompt": prompt})
            meta[rid] = (t, c)
            print(f"stage2 {t.id:26s} {c:12s} pack "
                  f"facts={packs2[f'{t.id}@{c}']['fact_count']} "
                  f"tokens={packs2[f'{t.id}@{c}']['pack_tokens']}")
        results2 = run_reader(rows, "fixext_stage2")
        actual_calls += len(rows)
        for rid, (t, c) in meta.items():
            res = results2[rid]
            code = extract_code(res["answer"]) if res["answer"] else ""
            rec = records[(t.id, c)]
            rec["calls"] += 1
            rec["stage2_ran"] = True
            rec["stage2_code"] = code
            rec["stage2_pack_facts"] = packs2[f"{t.id}@{c}"]["fact_count"]
            rec["stage2_pack_tokens"] = packs2[f"{t.id}@{c}"]["pack_tokens"]
            rec["stage2_pack_gold"] = [g for g in t.gold_stage2
                                       if g in packs2[f"{t.id}@{c}"]["pack_text"]]
            if code:
                rec["final_pass"], rec["final_error"] = judge(
                    code, t.final_ref, t.final_inputs)
            else:
                rec["final_pass"] = False
                rec["final_error"] = res["error"] or "empty answer"

    out = [records[(t.id, c)] for t in TASKS for c in CONDITIONS]
    (HERE / "results_fixext.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n")
    summary = {}
    print("\n== fix-extension final pass rates (n=10) ==")
    for c in CONDITIONS:
        sel = [r for r in out if r["condition"] == c]
        passed = sum(r["final_pass"] for r in sel)
        s1 = sum(r["stage1_pass"] for r in sel)
        summary[f"fixext/{c}"] = f"{passed}/{len(sel)}"
        summary[f"fixext-stage1/{c}"] = f"{s1}/{len(sel)}"
        summary[f"calls/{c}"] = sum(r["calls"] for r in sel)
        print(f"{c:12s} stage1 {s1}/{len(sel)}  final {passed}/{len(sel)}  "
              f"logical calls {summary[f'calls/{c}']}")
    summary["actual_reader_calls"] = actual_calls
    print(f"actual reader calls: {actual_calls}")
    (HERE / "summary_fixext.json").write_text(json.dumps(summary, indent=2))
    print("\n== per-task (repack / err-revision / err-fresh) ==")
    for t in TASKS:
        cells = []
        for c in CONDITIONS:
            r = records[(t.id, c)]
            cells.append(f"s1={'P' if r['stage1_pass'] else 'F'}"
                         f"->final={'P' if r['final_pass'] else 'F'}")
        print(f"{t.id:26s} " + "  ".join(cells))


if __name__ == "__main__":
    main()
