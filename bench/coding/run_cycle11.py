"""Cycle-11 coding bench (SPEC §12.11): does the cycle-9/10
harness check ladder generalise to a fresh task set
(cycle11_tasks.py, 7 multi aggregation + 7 fix literal-role /
shape tasks), and is the generic first note worth its call?

Conditions, all err-repack-fresh (stage 1: initial pack for
multi, immediate error repack for fix; later stages: fresh
prompt, checkpoint repack, test result, no reader code):
- ``a-nocheck``: no harness notes, stops after stage 2
  (the pre-cycle-9 protocol).
- ``b-ladder``: current ladder — generic note on a first flag,
  escalated note on a consecutive second flag, flagged failures
  earn fresh retries up to stage 4 (prompt-identity skip).
- ``c-escalated-first``: escalated note from the first retry
  (anchoring risk taken immediately), same retry gating.
- ``d-nocheck-retry`` (diagnostic): no notes, but any failure
  earns fresh retries up to stage 4 — isolates the extra-call
  effect from the note effect.

Stage 1 is shared across conditions (identical prompt). Later
prompts identical across conditions/stages reuse the attempt
(temperature 0 identity, as in cycles 8-10); logical calls count
every stage a condition runs, actual new calls count unique
prompts submitted. Same reader/settings/scoring as cycle 10.

Usage: python3 run_cycle11.py [--dry-run]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cycle11_tasks import CYCLE11_TASKS  # noqa: E402
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              prompt_stage1, row_id, run_reader)
from run_cycle9 import fresh_prompt  # noqa: E402
from run_cycle10 import attempt_flags, make_note  # noqa: E402

CONDS = ["a-nocheck", "b-ladder", "c-escalated-first",
         "d-nocheck-retry"]
MAX_STAGE = 4


def note_for(cond, task, invented, flags, streak):
    if cond in ("a-nocheck", "d-nocheck-retry"):
        return ""
    if not (invented or flags):
        return ""
    # c: escalated from the first note; b: generic then escalated.
    return make_note(task, invented, flags,
                     2 if cond == "c-escalated-first" else streak)


def main():
    dry = "--dry-run" in sys.argv
    tasks = CYCLE11_TASKS
    broken_errors = {}
    for t in tasks:
        if t.broken_code:
            _, broken_errors[t.id] = judge(
                t.broken_code, t.final_ref, t.final_inputs)

    # prompt -> code cache (temperature-0 identity reuse),
    # preloaded from every recorded cycle-11 prompt/result pair
    # so a rerun after a check refinement reuses identical
    # prompts verbatim and only changed prompts cost calls.
    cache = {}
    answers = {}
    for path in sorted(HERE.glob("results_cycle11_stage*.jsonl")):
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("answer"):
                    answers[r["id"]] = extract_code(r["answer"])
    for path in sorted(HERE.glob("prompts_cycle11_stage*.jsonl")):
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r["id"] in answers:
                    cache[r["prompt"]] = answers[r["id"]]
    new_calls = 0

    def run_prompts(jobs, tag):
        """jobs: list of dicts with prompt; fills code, deduped."""
        nonlocal new_calls
        rows, meta = [], {}
        for job in jobs:
            if job["prompt"] in cache:
                job["code"] = cache[job["prompt"]]
                job["reused"] = True
            elif job["prompt"] not in meta:
                rid = row_id(job["task"], job["cond"], job["stage"],
                             job["prompt"])
                rows.append({"id": rid, "prompt": job["prompt"]})
                meta[job["prompt"]] = rid
        if rows and not dry:
            results = run_reader(rows, tag)
            new_calls += len(rows)
            for job in jobs:
                if "code" not in job:
                    res = results[meta[job["prompt"]]]
                    job["code"] = (extract_code(res["answer"])
                                   if res["answer"] else "")
                    job["reader_error"] = res["error"]
                    cache[job["prompt"]] = job["code"]
                    job["reused"] = False
        elif dry:
            for job in jobs:
                job.setdefault("code", "")
                job.setdefault("reused", False)
        return len(rows)

    # ---- stage 1 (shared) ----
    requests = []
    for t in tasks:
        if t.category == "fix":
            requests.append([t.id, "repack-error", t.stage1_request,
                             t.stage2_request, t.broken_code,
                             broken_errors[t.id]])
        else:
            requests.append([t.id, "initial", t.stage1_request])
    packs1 = build_packs(requests)
    jobs1 = [{"task": t, "cond": "shared", "stage": 1,
              "prompt": prompt_stage1(
                  t, packs1[t.id]["pack_text"],
                  broken_errors.get(t.id, ""))}
             for t in tasks]
    n = run_prompts(jobs1, "cycle11_stage1")
    print(f"stage1: {len(jobs1)} tasks, {n} unique prompts")

    records = {}
    for t, job in zip(tasks, jobs1):
        code = job["code"]
        s1_pass, s1_err = judge(code, t.stage1_ref, t.stage1_inputs)
        fin_pass, fin_err = judge(code, t.final_ref, t.final_inputs)
        invented, flags = attempt_flags(
            code, t, packs1[t.id]["pack_text"],
            shown_error=broken_errors.get(t.id, ""), stage=1)
        for cond in CONDS:
            records[(t.id, cond)] = {
                "task": t.id, "category": t.category,
                "condition": cond,
                "stage1_pass": s1_pass, "stage1_error": s1_err,
                "stage1_code": code,
                "stage1_invented": invented, "stage1_flags": flags,
                "stage1_pack_facts": packs1[t.id]["fact_count"],
                "stage1_pack_tokens": packs1[t.id]["pack_tokens"],
                "stage1_pack_gold": [
                    g for g in t.gold_stage1 + t.gold_stage2
                    if g in packs1[t.id]["pack_text"]],
                "calls": 1, "final_pass": fin_pass,
                "final_error": fin_err,
                "_streak": 1 if (invented or flags) else 0,
                "_prev_prompt": job["prompt"],
                "_prev_code": code,
                "_prev_err": s1_err if t.category == "multi"
                else fin_err,
                "_prev_invented": invented, "_prev_flags": flags}
            for s in range(2, MAX_STAGE + 1):
                records[(t.id, cond)][f"stage{s}_ran"] = False
        print(f"s1 {t.id:30s} {'P' if s1_pass else 'F'} "
              f"final={'P' if fin_pass else 'F'} "
              f"inv={invented} flags={[f['kind'] for f in flags]}")

    # ---- stages 2..4 ----
    for stage in range(2, MAX_STAGE + 1):
        jobs = []
        for t in tasks:
            for cond in CONDS:
                rec = records[(t.id, cond)]
                if stage == 2:
                    run = (t.category == "multi"
                           or not rec["final_pass"])
                elif cond == "a-nocheck":
                    run = False
                elif cond == "d-nocheck-retry":
                    run = not rec["final_pass"]
                else:
                    run = (not rec["final_pass"] and bool(
                        rec["_prev_invented"] or rec["_prev_flags"]))
                if not run:
                    continue
                note = note_for(cond, t, rec["_prev_invented"],
                                rec["_prev_flags"], rec["_streak"])
                jobs.append({"task": t, "cond": cond, "stage": stage,
                             "note": note, "rec": rec})
        if not jobs:
            print(f"stage{stage}: no jobs")
            break
        pack_reqs = []
        for job in jobs:
            t, rec = job["task"], job["rec"]
            key = f"{t.id}@{job['cond']}@{stage}"
            job["key"] = key
            if t.category == "fix":
                pack_reqs.append([key, "repack-fix",
                                  t.stage1_request, t.stage2_request,
                                  t.broken_code, rec["_prev_code"],
                                  rec["_prev_err"]])
            else:
                pack_reqs.append([key, "repack", t.stage1_request,
                                  t.stage2_request, rec["_prev_code"],
                                  rec["_prev_err"]])
        packs = build_packs(pack_reqs)
        runnable = []
        for job in jobs:
            t, rec = job["task"], job["rec"]
            pack_text = packs[job["key"]]["pack_text"]
            summary = ("all stage tests passed"
                       if not rec["_prev_err"] else rec["_prev_err"])
            prompt = fresh_prompt(
                t, pack_text, summary,
                broken_errors.get(t.id, ""), job["note"])
            if rec["_prev_code"].strip():
                assert rec["_prev_code"].strip() not in prompt, t.id
            if stage > 2 and rec["_prev_prompt"] == prompt:
                print(f"s{stage} {t.id:30s} {job['cond']:18s} "
                      "prompt identical, retry skipped")
                rec[f"stage{stage}_skipped_identical"] = True
                continue
            job["prompt"] = prompt
            job["pack_text"] = pack_text
            job["pack_facts"] = packs[job["key"]]["fact_count"]
            job["pack_tokens"] = packs[job["key"]]["pack_tokens"]
            runnable.append(job)
        n = run_prompts(runnable, f"cycle11_stage{stage}")
        print(f"stage{stage}: {len(runnable)} jobs, "
              f"{n} unique new prompts")
        for job in runnable:
            t, rec, cond = job["task"], job["rec"], job["cond"]
            code = job["code"]
            rec[f"stage{stage}_ran"] = True
            rec[f"stage{stage}_code"] = code
            rec[f"stage{stage}_reused"] = job["reused"]
            rec[f"stage{stage}_note"] = bool(job["note"])
            rec[f"stage{stage}_note_text"] = job["note"]
            rec[f"stage{stage}_pack_facts"] = job["pack_facts"]
            rec[f"stage{stage}_pack_tokens"] = job["pack_tokens"]
            rec[f"stage{stage}_pack_gold"] = [
                g for g in t.gold_stage1 + t.gold_stage2
                if g in job["pack_text"]]
            rec["calls"] += 1
            invented, flags = attempt_flags(
                code, t, job["pack_text"],
                shown_error=rec["_prev_err"], stage=stage)
            rec[f"stage{stage}_invented"] = invented
            rec[f"stage{stage}_flags"] = flags
            rec["_streak"] = (rec["_streak"] + 1
                              if (invented or flags) else 0)
            if code:
                rec["final_pass"], rec["final_error"] = judge(
                    code, t.final_ref, t.final_inputs)
            elif not dry:
                rec["final_pass"] = False
                rec["final_error"] = job.get("reader_error") \
                    or "empty"
            rec["_prev_prompt"] = job["prompt"]
            rec["_prev_code"] = code
            rec["_prev_err"] = rec["final_error"]
            rec["_prev_invented"] = invented
            rec["_prev_flags"] = flags
            print(f"s{stage} {t.id:30s} {cond:18s} "
                  f"{'P' if rec['final_pass'] else 'F'} "
                  f"note={bool(job['note'])} reused={job['reused']} "
                  f"inv={invented} "
                  f"flags={[f['kind'] for f in flags]} "
                  f"gold={rec[f'stage{stage}_pack_gold']}")
        if dry:
            break

    out = []
    for t in tasks:
        for cond in CONDS:
            rec = {k: v for k, v in records[(t.id, cond)].items()
                   if not k.startswith("_")}
            out.append(rec)
    if not dry:
        (HERE / "results_cycle11.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in out)
            + "\n")
    summary = {"actual_new_reader_calls": new_calls}
    print("\n== cycle11 conditions ==")
    for cond in CONDS:
        for label, sel in [
                ("multi", [r for r in out
                           if r["condition"] == cond
                           and r["category"] == "multi"]),
                ("fix", [r for r in out
                         if r["condition"] == cond
                         and r["category"] == "fix"]),
                ("ALL", [r for r in out if r["condition"] == cond])]:
            passed = sum(r["final_pass"] for r in sel)
            calls = sum(r["calls"] for r in sel)
            summary[f"{cond}/{label}"] = f"{passed}/{len(sel)}"
            summary[f"calls/{cond}/{label}"] = calls
            print(f"{cond:18s} {label:6s} {passed}/{len(sel)}  "
                  f"logical calls {calls}")
    print(f"actual new reader calls: {new_calls}")
    if not dry:
        (HERE / "summary_cycle11.json").write_text(
            json.dumps(summary, indent=2))
    print("\n== per-task ==")
    for t in tasks:
        cells = []
        for cond in CONDS:
            r = records[(t.id, cond)]
            cells.append(f"{cond.split('-')[0]}:"
                         f"{'P' if r['final_pass'] else 'F'}"
                         f"/{r['calls']}c")
        print(f"{t.id:30s} {t.category:6s} " + "  ".join(cells))


if __name__ == "__main__":
    main()
