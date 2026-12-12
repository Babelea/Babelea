"""Cycle-1 follow-up conditions for the coding bench (SPEC §12.4).

Two harness variants the §12 failure analysis pointed at, measured
against the recorded cycle-0 conditions (none/initial/repack in
results_coding.jsonl) on identical tasks and scoring:

- ``repack-fresh``: stage 1 is the recorded ``repack`` stage 1,
  reused verbatim (same first attempt, no new call); stage 2 uses
  the *same* repack pack (extracted from the recorded stage-2
  prompt) and the same test-result line, but the reader's own
  stage-1 code is removed from the prompt. For multi tasks the
  stage-1+2 requests fully specify the task, so this is a pure
  removal. For fix tasks the requests are generic and the task
  spec (constants, call structure) lives only in the broken code,
  so the reader's code block is replaced by the original broken
  code + its original error -- the spec source, not the reader's
  misreading of it. Single tasks never reach stage 2 under a pack
  (all pass stage 1), so they are inherited unchanged.
- ``err-repack``: fix tasks only in substance. The broken code and
  its real error are known *before* the first reader call, yet
  cycle 0 waited for a failed attempt before repacking (stage-1
  pack gated empty). Here the error-checkpoint repack (query from
  broken-code identifiers + error, Checkpoint::OnError) is built
  immediately and given at stage 1; stage 2, if still needed, is
  the standard revision with a repack from the stage-1 attempt.
  Single/multi have no pre-stage-1 error, so the condition
  coincides with ``repack`` there (inherited, no calls).
- ``err-repack-fresh`` (exploratory combo): err-repack's stage 1,
  then a fresh stage 2 as above. Only costs calls where
  err-repack's stage 1 still fails.

Reuse rationale: temperature 0, and for repack-fresh the recorded
stage 1 is not merely a fairness shortcut -- it is the exact
counterfactual (same attempt, different stage-2 prompt).

Usage: python3 run_cycle1.py [--dry-run]
  --dry-run builds packs, checks gold presence, prints one sample
  fresh prompt per category, and makes no reader calls.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              prompt_stage1, prompt_stage2, row_id,
                              run_reader)

TASK = {t.id: t for t in TASKS}
NEW_CONDITIONS = ["repack-fresh", "err-repack", "err-repack-fresh"]


def load_jsonl(name):
    return [json.loads(l) for l in (HERE / name).read_text().splitlines()
            if l.strip()]


def recorded_repack_pack(task_id):
    """Pack text from the recorded cycle-0 repack stage-2 prompt."""
    for row in load_jsonl("prompts_stage2.jsonl"):
        if row["id"].startswith(f"{task_id}-repack-s2-"):
            prompt = row["prompt"]
            start = prompt.index("Library notes:\n") + len("Library notes:\n")
            end = prompt.index("\n\nTask: ", start)
            return prompt[start:end]
    raise KeyError(task_id)


def prompt_fresh(task, pack_text, result_summary, broken_error):
    parts = [
        f"Write Python code that defines {task.signature}.",
        "Use the quorvex library: import quorvex and call its functions.",
    ]
    if pack_text:
        parts.append("Library notes:\n" + pack_text)
    parts.append("Task: " + task.stage1_request)
    if task.category == "fix":
        parts.append("Broken code:\n```python\n" + task.broken_code + "```")
        parts.append("It fails with: " + broken_error)
    else:
        parts.append(task.stage2_request)
    parts.append("Test result: " + result_summary)
    parts.append("Reply with only a Python code block containing the "
                 "complete solve function.")
    return "\n\n".join(parts)


def main():
    dry = "--dry-run" in sys.argv
    cycle0 = {(r["task"], r["condition"]): r
              for r in load_jsonl("results_coding.jsonl")}
    broken_errors = {}
    for t in TASKS:
        if t.broken_code:
            _, broken_errors[t.id] = judge(t.broken_code, t.final_ref,
                                           t.final_inputs)

    # ---- immediate error repacks for fix tasks ----
    fix_tasks = [t for t in TASKS if t.category == "fix"]
    imm = build_packs([[f"{t.id}@imm", "repack-error", t.stage1_request,
                        t.stage2_request, t.broken_code,
                        broken_errors[t.id]] for t in fix_tasks])
    print("== immediate error-repack diagnostics (fix, pre-stage-1) ==")
    for t in fix_tasks:
        p = imm[f"{t.id}@imm"]
        gold = [g for g in t.gold_stage2 if g in p["pack_text"]]
        print(f"{t.id:22s} facts={p['fact_count']:3d} "
              f"tokens={p['pack_tokens']:3d} gold={gold} "
              f"(need {t.gold_stage2})")

    # ---- fresh stage-2 prompts from recorded repack attempts ----
    fresh_jobs = []  # (task, prompt, pack_text)
    for t in TASKS:
        rec = cycle0[(t.id, "repack")]
        if not rec["stage2_ran"]:
            continue
        pack_text = recorded_repack_pack(t.id)
        gold = [g for g in t.gold_stage1 + t.gold_stage2
                if g in pack_text]
        assert gold == rec["repack_gold"], (t.id, gold, rec["repack_gold"])
        err = rec["stage1_error"] if t.category == "multi" \
            else rec["final_error"]
        summary = "all stage tests passed" if not err else err
        # sanity: recorded stage-2 prompt really contains the
        # reader code we are removing
        prompt = prompt_fresh(t, pack_text, summary,
                              broken_errors.get(t.id, ""))
        assert rec["stage1_code"].strip() not in prompt, t.id
        fresh_jobs.append((t, prompt, pack_text))
    print(f"fresh stage-2 jobs: {len(fresh_jobs)} "
          f"({[t.id for t, _, _ in fresh_jobs]})")
    if dry:
        for cat in ("multi", "fix"):
            t, prompt, _ = next(j for j in fresh_jobs
                                if j[0].category == cat)
            print(f"\n----- sample fresh prompt: {t.id} -----\n{prompt}")
        return

    records = {}

    def base_record(t, cond, stage1_pass, stage1_error, stage1_code,
                    calls, provenance):
        return {"task": t.id, "category": t.category, "condition": cond,
                "stage1_pass": stage1_pass, "stage1_error": stage1_error,
                "stage1_code": stage1_code, "calls": calls,
                "provenance": provenance, "stage2_ran": False,
                "final_pass": stage1_pass, "final_error": stage1_error}

    # ---- repack-fresh ----
    rows, meta = [], {}
    for t, prompt, pack_text in fresh_jobs:
        rid = row_id(t, "repack-fresh", 2, prompt)
        rows.append({"id": rid, "prompt": prompt})
        meta[rid] = t
    fresh_results = run_reader(rows, "cycle1_fresh")
    for t in TASKS:
        rec0 = cycle0[(t.id, "repack")]
        rec = base_record(t, "repack-fresh", rec0["stage1_pass"],
                          rec0["stage1_error"], rec0["stage1_code"], 0,
                          "stage1+pack reused from cycle-0 repack")
        # final defaults to cycle-0 stage-1 outcome (single/fix pass)
        rec["final_pass"], rec["final_error"] = \
            rec0["final_pass"], rec0["final_error"]
        records[(t.id, "repack-fresh")] = rec
    for rid, t in meta.items():
        res = fresh_results[rid]
        code = extract_code(res["answer"]) if res["answer"] else ""
        rec = records[(t.id, "repack-fresh")]
        rec["calls"] += 1
        rec["stage2_ran"] = True
        rec["stage2_code"] = code
        rec["stage2_pack"] = "identical to cycle-0 repack pack"
        if code:
            rec["final_pass"], rec["final_error"] = judge(
                code, t.final_ref, t.final_inputs)
        else:
            rec["final_pass"] = False
            rec["final_error"] = res["error"] or "empty answer"

    # ---- err-repack stage 1 (fix) ----
    rows, meta = [], {}
    for t in fix_tasks:
        prompt = prompt_stage1(t, imm[f"{t.id}@imm"]["pack_text"],
                               broken_errors[t.id])
        rid = row_id(t, "err-repack", 1, prompt)
        rows.append({"id": rid, "prompt": prompt})
        meta[rid] = t
    err1_results = run_reader(rows, "cycle1_err1")

    err_stage2_jobs = []  # (task, stage1_code, final_err)
    for t in TASKS:
        if t.category != "fix":
            rec0 = cycle0[(t.id, "repack")]
            for cond in ("err-repack", "err-repack-fresh"):
                rec = base_record(t, cond, rec0["stage1_pass"],
                                  rec0["stage1_error"],
                                  rec0["stage1_code"], 0,
                                  "no pre-stage-1 error; coincides "
                                  "with cycle-0 repack")
                rec["final_pass"], rec["final_error"] = \
                    rec0["final_pass"], rec0["final_error"]
                rec["stage2_ran"] = rec0["stage2_ran"]
                if rec0.get("stage2_code"):
                    rec["stage2_code"] = rec0["stage2_code"]
                records[(t.id, cond)] = rec
    for rid, t in meta.items():
        res = err1_results[rid]
        code = extract_code(res["answer"]) if res["answer"] else ""
        if code:
            s1_pass, s1_err = judge(code, t.stage1_ref, t.stage1_inputs)
            fin_pass, fin_err = judge(code, t.final_ref, t.final_inputs)
        else:
            s1_pass = fin_pass = False
            s1_err = fin_err = res["error"] or "empty answer"
        for cond in ("err-repack", "err-repack-fresh"):
            rec = base_record(t, cond, s1_pass, s1_err, code, 1,
                              "stage1 with immediate error repack")
            rec["final_pass"], rec["final_error"] = fin_pass, fin_err
            rec["immediate_pack_facts"] = imm[f"{t.id}@imm"]["fact_count"]
            rec["immediate_pack_tokens"] = imm[f"{t.id}@imm"]["pack_tokens"]
            rec["immediate_pack_gold"] = [
                g for g in t.gold_stage2
                if g in imm[f"{t.id}@imm"]["pack_text"]]
            records[(t.id, cond)] = rec
        if not fin_pass:
            err_stage2_jobs.append((t, code, fin_err))

    # ---- err-repack stage 2: revision vs fresh, same pack ----
    if err_stage2_jobs:
        packs2 = build_packs([[f"{t.id}@err2", "repack",
                               t.stage1_request, t.stage2_request,
                               code, err]
                              for t, code, err in err_stage2_jobs])
        rows, meta = [], {}
        for t, code, err in err_stage2_jobs:
            pack_text = packs2[f"{t.id}@err2"]["pack_text"]
            p_rev = prompt_stage2(t, pack_text, code, err)
            rid = row_id(t, "err-repack", 2, p_rev)
            rows.append({"id": rid, "prompt": p_rev})
            meta[rid] = (t, "err-repack")
            p_fresh = prompt_fresh(t, pack_text, err, broken_errors[t.id])
            assert code.strip() not in p_fresh, t.id
            rid = row_id(t, "err-repack-fresh", 2, p_fresh)
            rows.append({"id": rid, "prompt": p_fresh})
            meta[rid] = (t, "err-repack-fresh")
        err2_results = run_reader(rows, "cycle1_err2")
        for rid, (t, cond) in meta.items():
            res = err2_results[rid]
            code = extract_code(res["answer"]) if res["answer"] else ""
            rec = records[(t.id, cond)]
            rec["calls"] += 1
            rec["stage2_ran"] = True
            rec["stage2_code"] = code
            rec["stage2_pack_facts"] = packs2[f"{t.id}@err2"]["fact_count"]
            rec["stage2_pack_tokens"] = \
                packs2[f"{t.id}@err2"]["pack_tokens"]
            rec["stage2_pack_gold"] = [
                g for g in t.gold_stage1 + t.gold_stage2
                if g in packs2[f"{t.id}@err2"]["pack_text"]]
            if code:
                rec["final_pass"], rec["final_error"] = judge(
                    code, t.final_ref, t.final_inputs)
            else:
                rec["final_pass"] = False
                rec["final_error"] = res["error"] or "empty answer"

    out = [records[k] for k in sorted(records)]
    (HERE / "results_cycle1.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n")

    print("\n== cycle-1 final pass rates (new calls only in calls) ==")
    summary = {}
    for cat in ["single", "multi", "fix", "ALL"]:
        for cond in NEW_CONDITIONS:
            sel = [r for r in out if r["condition"] == cond
                   and (cat == "ALL" or r["category"] == cat)]
            passed = sum(r["final_pass"] for r in sel)
            summary[f"{cat}/{cond}"] = f"{passed}/{len(sel)}"
            print(f"{cat:7s} {cond:18s} {passed}/{len(sel)}")
    for cond in NEW_CONDITIONS:
        sel = [r for r in out if r["condition"] == cond]
        summary[f"new_calls/{cond}"] = sum(r["calls"] for r in sel)
        print(f"new calls {cond}: {summary[f'new_calls/{cond}']}")
    (HERE / "summary_cycle1.json").write_text(
        json.dumps(summary, indent=2))
    print("\n== per-task (cycle0 repack -> fresh / err / err-fresh) ==")
    for t in TASKS:
        def mark(cond):
            return "P" if records[(t.id, cond)]["final_pass"] else "F"
        print(f"{t.id:22s} {t.category:7s} repack="
              f"{'P' if cycle0[(t.id,'repack')]['final_pass'] else 'F'} "
              f"fresh={mark('repack-fresh')} err={mark('err-repack')} "
              f"err-fresh={mark('err-repack-fresh')}")


if __name__ == "__main__":
    main()
