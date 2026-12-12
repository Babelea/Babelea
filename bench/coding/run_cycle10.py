"""Cycle-10 coding bench (SPEC §12.10): err-repack-fresh plus the
cycle-9 measures, with the harness check extended from numeric
constants to string/boolean literals, argument names and
argument shapes (harness_checks.literal_shape_flags), on the
main 15 + fix-extension 10, same reader/settings/scoring.

Diagnosis that chose this route (run_cycle10_packvariant.py):
the pack-composition variant (next-task signature/shape facts
first in stage-2 pack presentation) measured multi 3/5 vs
cycle-9 4/5 — multi-seal still sealed a scalar (in a loop),
multi-window flipped to keep=True again. The shape evidence was
already second in multi-seal's pack; presentation order is
reader-volatile. The harness check instead flags the misapplied
attempt mechanically (audit_cycle10.py: 0/69 passing attempts
flagged on the full-spec superset, 0/28 on real cycle-9 packs)
and gates a note / extra fresh retry on flagged failures only,
so passing tasks' prompts are byte-identical by construction.

Ladder, unified with the cycle-9 constant check: an attempt
flagged by either check gates generic notes (kinds only, no
values, no reader code) into the next fresh prompt; a second
consecutive flagged attempt earns escalated notes naming each
flagged argument/constant, and flagged failures keep earning
one extra fresh retry up to stage 4 (skipped on prompt
identity). Stage 2 always runs for multi / failed stage 1, as
before; stages 3-4 run only for flagged failures.

Reuse: stage-1 prompts asserted identical to recorded (25/25),
stage-1 attempts reused; a later prompt identical to a recorded
cycle-8/fixext/cycle-9 prompt reuses its attempt. Only changed
prompts cost new reader calls; logical calls count every stage.

Usage: python3 run_cycle10.py [--dry-run]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from fix_extension_tasks import FIX_EXTENSION_TASKS  # noqa: E402
from harness_checks import (CONSTANT_NOTE, constant_note_escalated,  # noqa: E402
                            invented_constants, literal_shape_flags,
                            literal_shape_note,
                            literal_shape_note_escalated, text_numbers)
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              prompt_stage1, row_id, run_reader)
from run_cycle9 import fresh_prompt, load, recorded_prompts, spec_texts  # noqa: E402

COND = "err-repack-fresh-cycle10"
ALL_TASKS = TASKS + FIX_EXTENSION_TASKS
MAX_STAGE = 4


def attempt_flags(code, task, pack_text, shown_error="",
                  stage=1):
    # Constants/words in a raised-error message the harness
    # itself showed the reader are given, not invented (cycle-10
    # stage-3 seal attempt reused 0/255 from the ZV-302 test
    # result). Returned/expected values in the summary are not
    # spec constants and stay unallowed.
    shown = (shown_error.split(" raised ", 1)[1]
             if " raised " in shown_error else "")
    texts = spec_texts(task) + [shown]
    return (invented_constants(code, texts, pack_text),
            literal_shape_flags(
                code, texts, pack_text,
                return_text=(task.stage1_request if stage == 1
                             else task.stage2_request)))


def make_note(task, invented, flags, streak):
    """Generic notes on a first flag, escalated on a consecutive
    second flag. Constant note first (cycle-9 prompt identity
    when it is the only note)."""
    notes = []
    if invented:
        if streak >= 2:
            given = sorted(text_numbers(task.broken_code or "")
                           | text_numbers(task.stage1_request)
                           | text_numbers(task.stage2_request))
            notes.append(constant_note_escalated(invented, given))
        else:
            notes.append(CONSTANT_NOTE)
    if flags:
        notes.append(literal_shape_note_escalated(flags)
                     if streak >= 2 else literal_shape_note(flags))
    return "\n\n".join(notes)


def main():
    dry = "--dry-run" in sys.argv
    recorded = recorded_prompts()
    # Cycle-9 stage-2/3 prompts (only new-call prompts were
    # recorded there; reused ones are in the cycle-8/fixext map).
    for name, stage in [("prompts_cycle9_stage2.jsonl", 2),
                        ("prompts_cycle9_stage3.jsonl", 3)]:
        for row in load(name):
            marker = "-err-repack-fresh-cycle9-s"
            if marker in row["id"]:
                task = row["id"].split(marker)[0]
                recorded[(task, stage)] = row["prompt"]
    cycle9 = {r["task"]: r for r in load("results_cycle9.jsonl")}
    # A rerun after a check refinement reuses cycle-10 attempts
    # whose prompts are unchanged (temperature 0 identity).
    prior10 = {}
    try:
        prior10 = {r["task"]: r
                   for r in load("results_cycle10.jsonl")}
    except FileNotFoundError:
        pass
    for stage in (3, 4):
        try:
            rows = load(f"prompts_cycle10_stage{stage}.jsonl")
        except FileNotFoundError:
            continue
        for row in rows:
            marker = "-err-repack-fresh-cycle10-s"
            if marker in row["id"]:
                recorded[(row["id"].split(marker)[0], stage)] = \
                    row["prompt"]

    broken_errors = {}
    for t in ALL_TASKS:
        if t.broken_code:
            _, broken_errors[t.id] = judge(t.broken_code, t.final_ref,
                                           t.final_inputs)

    # ---- stage 1: identical construction, asserted, reused ----
    requests = []
    for t in ALL_TASKS:
        if t.category == "fix":
            requests.append([t.id, "repack-error", t.stage1_request,
                             t.stage2_request, t.broken_code,
                             broken_errors[t.id]])
        else:
            requests.append([t.id, "initial", t.stage1_request])
    packs1 = build_packs(requests)
    records = {}
    for t in ALL_TASKS:
        prompt = prompt_stage1(t, packs1[t.id]["pack_text"],
                               broken_errors.get(t.id, ""))
        assert prompt == recorded[(t.id, 1)], \
            f"{t.id}: stage-1 prompt differs from recorded"
        code = cycle9[t.id]["stage1_code"]
        s1_pass, s1_err = judge(code, t.stage1_ref, t.stage1_inputs)
        fin_pass, fin_err = judge(code, t.final_ref, t.final_inputs)
        invented, flags = attempt_flags(
            code, t, packs1[t.id]["pack_text"],
            shown_error=broken_errors.get(t.id, ""), stage=1)
        records[t.id] = {
            "task": t.id, "category": t.category, "condition": COND,
            "set": "main" if t in TASKS else "fixext",
            "stage1_pass": s1_pass, "stage1_error": s1_err,
            "stage1_code": code, "stage1_reused": True,
            "stage1_invented": invented, "stage1_flags": flags,
            "stage1_pack_facts": packs1[t.id]["fact_count"],
            "stage1_pack_tokens": packs1[t.id]["pack_tokens"],
            "calls": 1, "final_pass": fin_pass,
            "final_error": fin_err,
            "_streak": 1 if (invented or flags) else 0,
            "_prev_prompt": prompt}
        for s in range(2, MAX_STAGE + 1):
            records[t.id][f"stage{s}_ran"] = False
    print("stage-1 prompts identical to recorded: "
          f"{len(ALL_TASKS)}/{len(ALL_TASKS)} (attempts reused)")
    flagged1 = [t.id for t in ALL_TASKS
                if records[t.id]["stage1_flags"]]
    print(f"stage-1 literal/shape flags: {flagged1}")

    new_calls = 0

    def run_stage(jobs, stage):
        """jobs: (task, prev_code, err, note)."""
        nonlocal new_calls
        pack_reqs = []
        for t, code, err, _ in jobs:
            if t.category == "fix":
                pack_reqs.append([f"{t.id}@{stage}", "repack-fix",
                                  t.stage1_request, t.stage2_request,
                                  t.broken_code, code, err])
            else:
                pack_reqs.append([f"{t.id}@{stage}", "repack",
                                  t.stage1_request, t.stage2_request,
                                  code, err])
        packs = build_packs(pack_reqs)
        rows, meta = [], {}
        for t, code, err, note in jobs:
            pack_text = packs[f"{t.id}@{stage}"]["pack_text"]
            summary = "all stage tests passed" if not err else err
            prompt = fresh_prompt(t, pack_text, summary,
                                  broken_errors.get(t.id, ""), note)
            if code.strip():
                assert code.strip() not in prompt, t.id
            rec = records[t.id]
            if stage > 2 and rec["_prev_prompt"] == prompt:
                print(f"stage{stage} {t.id:26s} prompt identical "
                      "to previous stage, retry skipped")
                continue
            rec[f"stage{stage}_ran"] = True
            rec[f"stage{stage}_pack_facts"] = \
                packs[f"{t.id}@{stage}"]["fact_count"]
            rec[f"stage{stage}_pack_tokens"] = \
                packs[f"{t.id}@{stage}"]["pack_tokens"]
            rec[f"stage{stage}_pack_gold"] = [
                g for g in t.gold_stage1 + t.gold_stage2
                if g in pack_text]
            rec[f"stage{stage}_note"] = bool(note)
            rec["calls"] += 1
            rec["_prev_prompt"] = prompt
            prior_code = (cycle9[t.id].get(f"stage{stage}_code")
                          or prior10.get(t.id, {}).get(
                              f"stage{stage}_code"))
            if recorded.get((t.id, stage)) == prompt and prior_code:
                rec[f"stage{stage}_code"] = prior_code
                rec[f"stage{stage}_reused"] = True
                print(f"stage{stage} {t.id:26s} prompt identical, "
                      "attempt reused")
                continue
            rec[f"stage{stage}_reused"] = False
            rid = row_id(t, COND, stage, prompt)
            rows.append({"id": rid, "prompt": prompt})
            meta[rid] = t
            print(f"stage{stage} {t.id:26s} pack "
                  f"{packs[f'{t.id}@{stage}']['fact_count']}f/"
                  f"{packs[f'{t.id}@{stage}']['pack_tokens']}t "
                  f"gold={rec[f'stage{stage}_pack_gold']} "
                  f"note={bool(note)} NEW CALL")
            if dry:
                print("  note:", note.replace("\n", "\n  ")
                      if note else "(none)")
        results = {}
        if rows and not dry:
            results = run_reader(rows, f"cycle10_stage{stage}")
            new_calls += len(rows)
        for rid, t in meta.items():
            if dry:
                records[t.id][f"stage{stage}_code"] = ""
                continue
            res = results[rid]
            records[t.id][f"stage{stage}_code"] = \
                extract_code(res["answer"]) if res["answer"] else ""
            if not res["answer"]:
                records[t.id]["final_error"] = res["error"] or "empty"
        for t, code, err, note in jobs:
            rec = records[t.id]
            if not rec.get(f"stage{stage}_ran"):
                continue
            attempt = rec.get(f"stage{stage}_code", "")
            pack_text = packs[f"{t.id}@{stage}"]["pack_text"]
            invented, flags = attempt_flags(attempt, t, pack_text,
                                            shown_error=err,
                                            stage=stage)
            rec[f"stage{stage}_invented"] = invented
            rec[f"stage{stage}_flags"] = flags
            rec["_streak"] = (rec["_streak"] + 1
                              if (invented or flags) else 0)
            if attempt:
                rec["final_pass"], rec["final_error"] = judge(
                    attempt, t.final_ref, t.final_inputs)
            elif not dry:
                rec["final_pass"] = False

    # ---- stage 2: multi always, others on stage-1 failure ----
    jobs = []
    for t in ALL_TASKS:
        rec = records[t.id]
        if t.category == "multi" or not rec["final_pass"]:
            err = rec["stage1_error"] if t.category == "multi" \
                else rec["final_error"]
            note = make_note(t, rec["stage1_invented"],
                             rec["stage1_flags"], rec["_streak"])
            jobs.append((t, rec["stage1_code"], err, note))
    run_stage(jobs, 2)

    # ---- stages 3..4: flagged failures earn a fresh retry ----
    for stage in range(3, MAX_STAGE + 1):
        jobs = []
        for t in ALL_TASKS:
            rec = records[t.id]
            prev = stage - 1
            if (rec.get(f"stage{prev}_ran") and not rec["final_pass"]
                    and (rec.get(f"stage{prev}_invented")
                         or rec.get(f"stage{prev}_flags"))):
                note = make_note(
                    t, rec[f"stage{prev}_invented"],
                    rec[f"stage{prev}_flags"], rec["_streak"])
                jobs.append((t, rec[f"stage{prev}_code"],
                             rec["final_error"], note))
        if not jobs:
            break
        print(f"stage{stage} candidates: "
              f"{[t.id for t, *_ in jobs]}")
        run_stage(jobs, stage)
        if dry:
            break

    out = []
    for t in ALL_TASKS:
        rec = {k: v for k, v in records[t.id].items()
               if not k.startswith("_")}
        out.append(rec)
    if not dry:
        (HERE / "results_cycle10.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in out)
            + "\n")
    summary = {}
    print("\n== cycle10 err-repack-fresh + measures ==")
    for label, sel in [
            ("main-single", [r for r in out if r["set"] == "main"
                             and r["category"] == "single"]),
            ("main-multi", [r for r in out if r["set"] == "main"
                            and r["category"] == "multi"]),
            ("main-fix", [r for r in out if r["set"] == "main"
                          and r["category"] == "fix"]),
            ("main-ALL", [r for r in out if r["set"] == "main"]),
            ("fixext", [r for r in out if r["set"] == "fixext"]),
            ("fix-combined", [r for r in out
                              if r["category"] == "fix"])]:
        passed = sum(r["final_pass"] for r in sel)
        summary[label] = f"{passed}/{len(sel)}"
        summary[f"calls/{label}"] = sum(r["calls"] for r in sel)
        print(f"{label:14s} {passed}/{len(sel)}  "
              f"logical calls {summary[f'calls/{label}']}")
    summary["actual_new_reader_calls"] = new_calls
    print(f"actual new reader calls: {new_calls}")
    if not dry:
        (HERE / "summary_cycle10.json").write_text(
            json.dumps(summary, indent=2))
    print("\n== per-task ==")
    for r in out:
        flags = [f["kind"] for s in range(1, MAX_STAGE + 1)
                 for f in r.get(f"stage{s}_flags", [])]
        print(f"{r['task']:26s} {r['set']:6s} {r['category']:7s} "
              f"s1={'P' if r['stage1_pass'] else 'F'} "
              f"final={'P' if r['final_pass'] else 'F'} "
              f"calls={r['calls']}"
              f"{' flags=' + str(flags) if flags else ''}"
              f"{' s3' if r.get('stage3_ran') else ''}"
              f"{' s4' if r.get('stage4_ran') else ''}")


if __name__ == "__main__":
    main()
