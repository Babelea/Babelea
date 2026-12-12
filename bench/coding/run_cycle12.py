"""Cycle-12 coding bench (SPEC §12.12): pack gold retention.

Design under test, three parts: (1) spec-source retention for
multi retries — the structured call names of the stage-1
attempt (its named function group) are passed as spec text on
every later repack, as fix already gets its broken code;
(2) anchor-band retention in repack (library default: every
named/next-task anchor keeps at least one packed fact, floor
0.35x top); (3) the stage-boundary reserve spent only on
at-risk candidates (below the ordinary relative floor).

Conditions (err-repack-fresh, extended cycle-11 check ladder
where notes apply, same reader/settings/scoring):
- ``a-nocheck``: before packs (retention/reserve-at-risk off
  via env), no notes, stops after stage 2.
- ``b-ladder-before``: before packs, ladder generic ->
  escalated, flagged failures retry to stage 4. This is the
  cycle-11 b-ladder protocol; on the cycle-11 set it must
  reproduce 11/14 by prompt-identity reuse.
- ``c-ladder-retention``: after packs (library defaults) +
  spec-name retention, same ladder.

Sets: ``cycle11`` (14, in-set for retention), ``cycle12``
(10 fresh, out-of-set for the extended check and retention),
``main`` (main 15 + fix-extension 10, invariant; c only by
default). Identical prompts reuse recorded attempts
(temperature-0 identity) from every recorded prompt/result
pair in this directory; logical calls count every stage run,
actual new calls count unique prompts submitted.

Usage: python3 run_cycle12.py [--sets cycle11,cycle12,main]
       [--conds a-nocheck,b-ladder-before,c-ladder-retention]
       [--dry-run]
"""
import ast
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from cycle11_tasks import CYCLE11_TASKS  # noqa: E402
from cycle12_tasks import CYCLE12_TASKS  # noqa: E402
from fix_extension_tasks import FIX_EXTENSION_TASKS  # noqa: E402
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              prompt_stage1, row_id, run_reader)
from run_cycle9 import fresh_prompt  # noqa: E402
from run_cycle10 import attempt_flags, make_note  # noqa: E402

SETS = {"cycle11": CYCLE11_TASKS, "cycle12": CYCLE12_TASKS,
        "main": TASKS + FIX_EXTENSION_TASKS}
CONDS = ["a-nocheck", "b-ladder-before", "c-ladder-retention"]
MAX_STAGE = 4
BEFORE_ENV = {"BABELEA_RESERVE_AT_RISK": "0",
              "BABELEA_RETENTION_FLOOR": "0"}


def spec_names(code):
    """Structured call names in an attempt, in first-appearance
    order, as a spec text: the named function group of the
    verified stage-1 attempt. Comments/docstrings/variables do
    not pollute the query; the identifiers anchor retention."""
    names = []
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return ""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = (func.attr if isinstance(func, ast.Attribute)
                else func.id if isinstance(func, ast.Name) else None)
        if name and ("_" in name or any(c.isdigit() for c in name)
                     or any(a.islower() and b.isupper()
                            for a, b in zip(name, name[1:]))):
            if name not in names:
                names.append(name)
    return " ".join(f"quorvex.{n}" for n in names)


def set_env(cond):
    for k in BEFORE_ENV:
        os.environ.pop(k, None)
    if cond != "c-ladder-retention":
        os.environ.update(BEFORE_ENV)


def load_cache():
    answers = {}
    for path in sorted(HERE.glob("results_*.jsonl")):
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("id") and r.get("answer"):
                    answers[r["id"]] = extract_code(r["answer"])
    cache = {}
    for path in sorted(HERE.glob("prompts_*.jsonl")):
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("id") in answers:
                    cache[r["prompt"]] = answers[r["id"]]
                elif r.get("prompt") and r.get("code") is not None:
                    cache[r["prompt"]] = r["code"]
    return cache


def main():
    dry = "--dry-run" in sys.argv
    sets = ["cycle11", "cycle12", "main"]
    conds = list(CONDS)
    for arg in sys.argv[1:]:
        if arg.startswith("--sets="):
            sets = arg.split("=", 1)[1].split(",")
        if arg.startswith("--conds="):
            conds = arg.split("=", 1)[1].split(",")
    cache = load_cache()
    print(f"prompt cache: {len(cache)} recorded prompts")
    new_calls = 0
    all_out = []

    def run_prompts(jobs, tag):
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
                    # Persist prompt->code: run_reader overwrites
                    # its per-tag prompt file each run, so without
                    # this a rerun resubmits known prompts.
                    with open(HERE / "prompts_cycle12_cache.jsonl",
                              "a") as fh:
                        fh.write(json.dumps(
                            {"prompt": job["prompt"],
                             "code": job["code"]}) + "\n")
        elif dry:
            for job in jobs:
                job.setdefault("code", "")
                job.setdefault("reused", False)
        return len(rows)

    for set_name in sets:
        tasks = SETS[set_name]
        broken_errors = {}
        for t in tasks:
            if t.broken_code:
                _, broken_errors[t.id] = judge(
                    t.broken_code, t.final_ref, t.final_inputs)
        for cond in conds:
            if set_name == "main" and cond != "c-ladder-retention":
                continue
            set_env(cond)
            # ---- stage 1 ----
            requests = []
            for t in tasks:
                if t.category == "fix":
                    requests.append([t.id, "repack-error",
                                     t.stage1_request,
                                     t.stage2_request, t.broken_code,
                                     broken_errors[t.id]])
                else:
                    requests.append([t.id, "initial",
                                     t.stage1_request])
            packs1 = build_packs(requests)
            jobs1 = [{"task": t, "cond": cond, "stage": 1,
                      "prompt": prompt_stage1(
                          t, packs1[t.id]["pack_text"],
                          broken_errors.get(t.id, ""))}
                     for t in tasks]
            n = run_prompts(jobs1, f"cycle12_{set_name}_{cond}_s1")
            print(f"[{set_name}/{cond}] stage1: {len(jobs1)} tasks, "
                  f"{n} unique new prompts")
            records = {}
            for t, job in zip(tasks, jobs1):
                code = job["code"]
                s1_pass, s1_err = judge(code, t.stage1_ref,
                                        t.stage1_inputs)
                fin_pass, fin_err = judge(code, t.final_ref,
                                          t.final_inputs)
                invented, flags = attempt_flags(
                    code, t, packs1[t.id]["pack_text"],
                    shown_error=broken_errors.get(t.id, ""), stage=1)
                records[t.id] = {
                    "set": set_name, "task": t.id,
                    "category": t.category, "condition": cond,
                    "stage1_pass": s1_pass, "stage1_error": s1_err,
                    "stage1_code": code, "stage1_reused": job["reused"],
                    "stage1_invented": invented,
                    "stage1_flags": flags,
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
                    "_prev_invented": invented, "_prev_flags": flags,
                    "_spec": spec_names(code)}
                for s in range(2, MAX_STAGE + 1):
                    records[t.id][f"stage{s}_ran"] = False
                print(f" s1 {t.id:30s} {'P' if s1_pass else 'F'} "
                      f"final={'P' if fin_pass else 'F'} "
                      f"inv={invented} "
                      f"flags={[f['kind'] for f in flags]}")
            # ---- stages 2..4 ----
            for stage in range(2, MAX_STAGE + 1):
                jobs = []
                for t in tasks:
                    rec = records[t.id]
                    if stage == 2:
                        run = (t.category == "multi"
                               or not rec["final_pass"])
                    elif cond == "a-nocheck":
                        run = False
                    else:
                        run = (not rec["final_pass"] and bool(
                            rec["_prev_invented"]
                            or rec["_prev_flags"]))
                    if not run:
                        continue
                    note = ""
                    if cond != "a-nocheck" and (
                            rec["_prev_invented"]
                            or rec["_prev_flags"]):
                        note = make_note(t, rec["_prev_invented"],
                                         rec["_prev_flags"],
                                         rec["_streak"])
                    jobs.append({"task": t, "cond": cond,
                                 "stage": stage, "note": note,
                                 "rec": rec})
                if not jobs:
                    break
                pack_reqs = []
                for job in jobs:
                    t, rec = job["task"], job["rec"]
                    key = f"{t.id}@{stage}"
                    job["key"] = key
                    if t.category == "fix":
                        pack_reqs.append([key, "repack-fix",
                                          t.stage1_request,
                                          t.stage2_request,
                                          t.broken_code,
                                          rec["_prev_code"],
                                          rec["_prev_err"]])
                    elif cond == "c-ladder-retention":
                        pack_reqs.append([key, "repack-spec",
                                          t.stage1_request,
                                          t.stage2_request,
                                          rec["_spec"],
                                          rec["_prev_code"],
                                          rec["_prev_err"]])
                    else:
                        pack_reqs.append([key, "repack",
                                          t.stage1_request,
                                          t.stage2_request,
                                          rec["_prev_code"],
                                          rec["_prev_err"]])
                packs = build_packs(pack_reqs)
                runnable = []
                for job in jobs:
                    t, rec = job["task"], job["rec"]
                    pack_text = packs[job["key"]]["pack_text"]
                    summary = ("all stage tests passed"
                               if not rec["_prev_err"]
                               else rec["_prev_err"])
                    prompt = fresh_prompt(
                        t, pack_text, summary,
                        broken_errors.get(t.id, ""), job["note"])
                    if rec["_prev_code"].strip():
                        assert rec["_prev_code"].strip() not in prompt, t.id
                    if stage > 2 and rec["_prev_prompt"] == prompt:
                        print(f" s{stage} {t.id:30s} prompt "
                              "identical, retry skipped")
                        rec[f"stage{stage}_skipped_identical"] = True
                        continue
                    job["prompt"] = prompt
                    job["pack_text"] = pack_text
                    job["pack_facts"] = packs[job["key"]]["fact_count"]
                    job["pack_tokens"] = packs[job["key"]]["pack_tokens"]
                    runnable.append(job)
                n = run_prompts(
                    runnable, f"cycle12_{set_name}_{cond}_s{stage}")
                print(f"[{set_name}/{cond}] stage{stage}: "
                      f"{len(runnable)} jobs, {n} unique new prompts")
                for job in runnable:
                    t, rec = job["task"], job["rec"]
                    code = job["code"]
                    rec[f"stage{stage}_ran"] = True
                    rec[f"stage{stage}_code"] = code
                    rec[f"stage{stage}_reused"] = job["reused"]
                    rec[f"stage{stage}_note"] = bool(job["note"])
                    rec[f"stage{stage}_note_text"] = job["note"]
                    rec[f"stage{stage}_pack_facts"] = job["pack_facts"]
                    rec[f"stage{stage}_pack_tokens"] = \
                        job["pack_tokens"]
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
                    print(f" s{stage} {t.id:30s} "
                          f"{'P' if rec['final_pass'] else 'F'} "
                          f"note={bool(job['note'])} "
                          f"reused={job['reused']} inv={invented} "
                          f"flags={[f['kind'] for f in flags]} "
                          f"gold={rec[f'stage{stage}_pack_gold']}")
                if dry:
                    break
            for t in tasks:
                rec = {k: v for k, v in records[t.id].items()
                       if not k.startswith("_")}
                all_out.append(rec)

    if not dry:
        (HERE / "results_cycle12.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False)
                      for r in all_out) + "\n")
    summary = {"actual_new_reader_calls": new_calls}
    print("\n== cycle12 conditions ==")
    for set_name in sets:
        for cond in conds:
            sel_all = [r for r in all_out if r["set"] == set_name
                       and r["condition"] == cond]
            if not sel_all:
                continue
            for label, sel in [
                    ("multi", [r for r in sel_all
                               if r["category"] == "multi"]),
                    ("fix", [r for r in sel_all
                             if r["category"] == "fix"]),
                    ("single", [r for r in sel_all
                                if r["category"] == "single"]),
                    ("ALL", sel_all)]:
                if not sel:
                    continue
                passed = sum(r["final_pass"] for r in sel)
                calls = sum(r["calls"] for r in sel)
                summary[f"{set_name}/{cond}/{label}"] = \
                    f"{passed}/{len(sel)}"
                summary[f"calls/{set_name}/{cond}/{label}"] = calls
                print(f"{set_name:8s} {cond:20s} {label:6s} "
                      f"{passed}/{len(sel)}  logical calls {calls}")
    print(f"actual new reader calls: {new_calls}")
    if not dry:
        (HERE / "summary_cycle12.json").write_text(
            json.dumps(summary, indent=2))
    print("\n== per-task ==")
    for set_name in sets:
        for t in SETS[set_name]:
            cells = []
            for cond in conds:
                sel = [r for r in all_out if r["set"] == set_name
                       and r["task"] == t.id
                       and r["condition"] == cond]
                if sel:
                    r = sel[0]
                    cells.append(f"{cond.split('-')[0]}:"
                                 f"{'P' if r['final_pass'] else 'F'}"
                                 f"/{r['calls']}c")
            if cells:
                print(f"{set_name:8s} {t.id:30s} {t.category:6s} "
                      + "  ".join(cells))


if __name__ == "__main__":
    main()
