"""Cycle-9 coding bench (SPEC §12.9): err-repack-fresh plus the
three cycle-8 residual-failure measures, on the main 15 tasks and
the fix-extension 10, same reader/settings/scoring (gpt-oss-20b
via Groq on the Pi, reasoning_effort=low, temperature 0).

Measures:
1. Harness constant-preservation check (harness_checks.py): a
   failed attempt whose numeric literals invent constants absent
   from {broken code, task, pack} gates a mechanical note into
   the next fresh prompt (no invented value, no reader code —
   fresh form preserved), and a flagged final attempt earns one
   extra fresh retry (stage 3) with an escalated note naming the
   invention and the given constants, skipped if its prompt
   would be identical to the previous attempt's (temperature 0
   would repeat the answer).
2. Stage-boundary budget reserve (library default, swept in
   sweep_cycle9.py): multi stage-2 repacks reserve 20% of the
   budget for next-task-anchored candidates above 0.50x top.
3. Spec-source retention: fix stage-2 repacks pass the broken
   code as spec text (repack-fix), so its identifiers anchor the
   pack even when the reader's attempt dropped the vocabulary.

Reuse: stage-1 packs/prompts are constructed exactly as cycle 8 /
fix-extension err and asserted prompt-identical to the recorded
ones, so recorded stage-1 attempts are reused verbatim (exact
counterfactual at temperature 0). A stage-2 prompt that comes
out identical to the recorded cycle-8/fixext prompt likewise
reuses its recorded attempt. Only changed prompts cost new
reader calls; logical call counts count every stage once.

Usage: python3 run_cycle9.py [--dry-run]
  --dry-run builds packs/prompts, reports reuse vs new calls and
  constant flags, makes no reader calls.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from fix_extension_tasks import FIX_EXTENSION_TASKS  # noqa: E402
from harness_checks import (CONSTANT_NOTE, constant_note_escalated,  # noqa: E402
                            invented_constants, text_numbers)
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              prompt_stage1, row_id, run_reader)
from run_cycle1 import prompt_fresh  # noqa: E402

COND = "err-repack-fresh-cycle9"
ALL_TASKS = TASKS + FIX_EXTENSION_TASKS


def load(name):
    return [json.loads(l) for l in (HERE / name).read_text().splitlines()
            if l.strip()]


def recorded_prompts():
    """{(task, stage): prompt} for the err-fresh lineage:
    cycle-8 main set + fix-extension err stage 1 / err-fresh
    stage 2."""
    out = {}
    for name, conds in [("prompts_cycle8_stage1.jsonl",
                         {"err-repack-fresh-cycle8"}),
                        ("prompts_cycle8_stage2.jsonl",
                         {"err-repack-fresh-cycle8"}),
                        ("prompts_fixext_stage1.jsonl", {"fixext-err"}),
                        ("prompts_fixext_stage2.jsonl",
                         {"fixext-err-fresh"})]:
        for row in load(name):
            for cond in conds:
                marker = f"-{cond}-s"
                if marker in row["id"]:
                    task, rest = row["id"].split(marker)
                    out[(task, int(rest[0]))] = row["prompt"]
    return out


def spec_texts(task):
    return [task.broken_code or "", task.stage1_request,
            task.stage2_request]


def fresh_prompt(task, pack_text, summary, broken_error, note):
    prompt = prompt_fresh(task, pack_text, summary, broken_error)
    if note:
        prompt = prompt.replace(
            "Reply with only a Python code block",
            note + "\n\nReply with only a Python code block")
    return prompt


def main():
    dry = "--dry-run" in sys.argv
    recorded = recorded_prompts()
    cycle8 = {r["task"]: r for r in load("results_cycle8.jsonl")}
    fixext = {r["task"]: r for r in load("results_fixext.jsonl")
              if r["condition"] == "err-fresh"}
    prior = {**cycle8, **fixext}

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
        code = prior[t.id]["stage1_code"]
        s1_pass, s1_err = judge(code, t.stage1_ref, t.stage1_inputs)
        fin_pass, fin_err = judge(code, t.final_ref, t.final_inputs)
        assert (s1_pass, fin_pass) == (prior[t.id]["stage1_pass"],
                                       prior[t.id]["final_pass"]
                                       if not prior[t.id]["stage2_ran"]
                                       else fin_pass), t.id
        flagged = invented_constants(code, spec_texts(t),
                                     packs1[t.id]["pack_text"])
        records[t.id] = {
            "task": t.id, "category": t.category, "condition": COND,
            "set": "main" if t in TASKS else "fixext",
            "stage1_pass": s1_pass, "stage1_error": s1_err,
            "stage1_code": code, "stage1_reused": True,
            "stage1_invented": flagged,
            "stage1_pack_facts": packs1[t.id]["fact_count"],
            "stage1_pack_tokens": packs1[t.id]["pack_tokens"],
            "calls": 1, "stage2_ran": False, "stage3_ran": False,
            "final_pass": fin_pass, "final_error": fin_err}
    print("stage-1 prompts identical to recorded: "
          f"{len(ALL_TASKS)}/{len(ALL_TASKS)} (attempts reused)")

    # ---- stage 2 ----
    jobs = []
    for t in ALL_TASKS:
        rec = records[t.id]
        if t.category == "multi" or not rec["final_pass"]:
            err = rec["stage1_error"] if t.category == "multi" \
                else rec["final_error"]
            jobs.append((t, rec["stage1_code"], err,
                         CONSTANT_NOTE if rec["stage1_invented"]
                         else ""))
    new_calls = 0
    stage2_prompts = {}

    def run_stage(jobs, stage, tag):
        """jobs: (task, prev_code, err, note). Builds packs and
        fresh prompts; reuses recorded stage-2 attempts on prompt
        identity; runs the reader for the rest."""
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
            if stage == 3 and stage2_prompts.get(t.id) == prompt:
                # Temperature 0: an identical prompt repeats the
                # identical answer; the retry would buy nothing.
                print(f"stage3 {t.id:26s} prompt identical to "
                      "stage 2, retry skipped")
                continue
            rec = records[t.id]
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
            if stage == 2:
                stage2_prompts[t.id] = prompt
                if recorded.get((t.id, 2)) == prompt:
                    rec["stage2_code"] = prior[t.id]["stage2_code"]
                    rec["stage2_reused"] = True
                    print(f"stage2 {t.id:26s} prompt identical, "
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
        results = {}
        if rows and not dry:
            results = run_reader(rows, tag)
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
        # Judge + flag every attempt of this stage.
        for t, code, err, note in jobs:
            rec = records[t.id]
            if not rec.get(f"stage{stage}_ran"):
                continue
            attempt = rec.get(f"stage{stage}_code", "")
            pack_text = packs[f"{t.id}@{stage}"]["pack_text"]
            rec[f"stage{stage}_invented"] = invented_constants(
                attempt, spec_texts(t), pack_text)
            if attempt:
                rec["final_pass"], rec["final_error"] = judge(
                    attempt, t.final_ref, t.final_inputs)
            elif not dry:
                rec["final_pass"] = False
        return packs

    if jobs:
        run_stage(jobs, 2, "cycle9_stage2")

    # ---- stage 3: one extra fresh retry for flagged failures ----
    jobs3 = []
    for t in ALL_TASKS:
        rec = records[t.id]
        if (rec["stage2_ran"] and not rec["final_pass"]
                and rec.get("stage2_invented")):
            given = sorted(text_numbers(t.broken_code or "")
                           | text_numbers(t.stage1_request)
                           | text_numbers(t.stage2_request))
            jobs3.append((t, rec["stage2_code"], rec["final_error"],
                          constant_note_escalated(
                              rec["stage2_invented"], given)))
    if jobs3 and not dry:
        for t, *_ in jobs3:
            print(f"stage3 candidate {t.id}: stage-2 invented "
                  f"{records[t.id]['stage2_invented']}")
        run_stage(jobs3, 3, "cycle9_stage3")
    elif jobs3:
        print(f"stage3 candidates (dry): {[t.id for t, *_ in jobs3]}")

    out = [records[t.id] for t in ALL_TASKS]
    if not dry:
        (HERE / "results_cycle9.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in out)
            + "\n")
    summary = {}
    print("\n== cycle9 err-repack-fresh + measures ==")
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
        (HERE / "summary_cycle9.json").write_text(
            json.dumps(summary, indent=2))
    print("\n== per-task ==")
    for r in out:
        print(f"{r['task']:26s} {r['set']:6s} {r['category']:7s} "
              f"s1={'P' if r['stage1_pass'] else 'F'}"
              f"{'/flag' + str(r['stage1_invented']) if r['stage1_invented'] else ''} "
              f"final={'P' if r['final_pass'] else 'F'} "
              f"calls={r['calls']}"
              f"{' s3' if r['stage3_ran'] else ''}")


if __name__ == "__main__":
    main()
