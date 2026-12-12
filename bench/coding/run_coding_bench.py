"""Coding-bench orchestrator (runs on this VM).

Protocol, identical call structure for every condition:

- Stage 1: the reader writes solve() from the stage-1 request.
  Conditions: ``none`` gets no pack; ``initial`` and ``repack``
  both get the initial pack (built from the stage-1 request alone).
- The harness executes the stage-1 code against the stage-1 tests
  (for ``multi`` tasks: the partial tests; otherwise the final
  tests) and records the real result / error.
- Stage 2 (skipped for single/fix tasks whose stage-1 code already
  passes the final tests — a harness stops when tests pass;
  ``multi`` tasks always continue to the extension): the reader
  revises with the previous code and the test result. ``none``
  still gets no pack, ``initial`` gets the same initial pack again,
  ``repack`` gets a checkpoint repack whose query is built
  mechanically from the stage-1 code identifiers, the test error,
  and the stage-2 request (src/repack.rs).
- Final scoring executes the final code against the final tests
  and compares to the reference solution's output. Deterministic.

Packs are built by the Rust library (examples/coding_bench_packs.rs)
at a 250-token budget, saturation off, gate at the library default.
Reader calls run on the Pi (run_groq_coding_on_pi.py).

Usage: python3 run_coding_bench.py [--dry-run]
  --dry-run builds packs and prints gold-presence diagnostics only.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402

BUDGET = 250
CONDITIONS = ["none", "initial", "repack"]
SSH = ["ssh", "-o", "IdentitiesOnly=yes", "-i", str(Path.home() / ".ssh/id_ed25519"),
       "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
       "-o", "ProxyCommand=nc -X connect -x hatch-egress-proxy:3130 %h %p",
       "luna@raspberrypi"]
SCP = ["scp", "-o", "IdentitiesOnly=yes", "-i", str(Path.home() / ".ssh/id_ed25519"),
       "-o", "UserKnownHostsFile=/home/hatch/.ssh/known_hosts",
       "-o", "ProxyCommand=nc -X connect -x hatch-egress-proxy:3130 %h %p"]


def build_packs(requests):
    """requests: list of field-lists. Returns {id: pack row}."""
    req_path = HERE / "pack_requests.tmp"
    out_path = HERE / "packs.tmp.jsonl"
    req_path.write_text("\x1e".join("\x1f".join(r) for r in requests))
    subprocess.run(
        [str(Path.home() / ".cargo/bin/cargo"), "run", "--release", "--quiet",
         "--example", "coding_bench_packs",
         "--", str(HERE / "spec_facts.txt"), str(req_path), str(out_path), str(BUDGET)],
        cwd=REPO, check=True)
    packs = {}
    for line in out_path.read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            packs[row["id"]] = row
    return packs


def extract_code(answer):
    m = re.search(r"```(?:python)?\s*\n(.*?)```", answer, re.S)
    return (m.group(1) if m else answer).strip()


def normalize(v):
    if isinstance(v, tuple):
        return [normalize(x) for x in v]
    if isinstance(v, list):
        return [normalize(x) for x in v]
    return v


DRIVER = """
import json, sys
sys.path.insert(0, {here!r})
code = open(sys.argv[1]).read()
cases = json.loads(open(sys.argv[2]).read())
ns = {{}}
try:
    exec(code, ns)
    solve = ns["solve"]
except Exception as e:
    print(json.dumps({{"load_error": f"{{type(e).__name__}}: {{e}}"}}))
    sys.exit(0)
results = []
for args in cases:
    try:
        results.append({{"ok": solve(*args)}})
    except Exception as e:
        results.append({{"error": f"{{type(e).__name__}}: {{e}}"}})
print(json.dumps({{"results": results}}, default=str))
"""


def run_code(code, inputs):
    """Execute candidate code on inputs; return list of result dicts."""
    with tempfile.TemporaryDirectory() as td:
        code_path = Path(td) / "candidate.py"
        cases_path = Path(td) / "cases.json"
        code_path.write_text(code)
        cases_path.write_text(json.dumps([list(a) for a in inputs]))
        try:
            proc = subprocess.run(
                [sys.executable, "-c", DRIVER.format(here=str(HERE)),
                 str(code_path), str(cases_path)],
                capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:
            return [{"error": "TimeoutError: execution timed out"}] * len(inputs)
    if proc.returncode != 0 or not proc.stdout.strip():
        err = (proc.stderr.strip().splitlines() or ["no output"])[-1]
        return [{"error": f"harness: {err}"}] * len(inputs)
    out = json.loads(proc.stdout.strip().splitlines()[-1])
    if "load_error" in out:
        return [{"error": out["load_error"]}] * len(inputs)
    return out["results"]


def judge(code, ref, inputs):
    """Return (passed, error_summary)."""
    results = run_code(code, inputs)
    for args, res in zip(inputs, results):
        expected = normalize(ref(*args))
        if "error" in res:
            return False, f"solve{tuple(args)!r} raised {res['error']}"
        if normalize(res["ok"]) != expected:
            return False, (f"solve{tuple(args)!r} returned {res['ok']!r}, "
                           f"expected {expected!r}")
    return True, ""


def prompt_stage1(task, pack_text, broken_error):
    parts = [
        f"Write Python code that defines {task.signature}.",
        "Use the quorvex library: import quorvex and call its functions.",
    ]
    if pack_text:
        parts.append("Library notes:\n" + pack_text)
    parts.append("Task: " + task.stage1_request)
    if task.broken_code:
        parts.append("Broken code:\n```python\n" + task.broken_code + "```")
        parts.append("It fails with: " + broken_error)
    parts.append("Reply with only a Python code block.")
    return "\n\n".join(parts)


def prompt_stage2(task, pack_text, prev_code, result_summary):
    parts = [
        f"Write Python code that defines {task.signature}.",
        "Use the quorvex library: import quorvex and call its functions.",
    ]
    if pack_text:
        parts.append("Library notes:\n" + pack_text)
    parts.append("Task: " + task.stage1_request)
    parts.append(task.stage2_request)
    parts.append("Your previous code:\n```python\n" + prev_code + "\n```")
    parts.append("Test result: " + result_summary)
    parts.append("Reply with only a Python code block containing the complete revised solve function.")
    return "\n\n".join(parts)


def run_reader(rows, tag):
    """rows: [{id, prompt}] -> {id: result row}. Via the Pi."""
    in_path = HERE / f"prompts_{tag}.jsonl"
    out_path = HERE / f"results_{tag}.jsonl"
    in_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    subprocess.run(SCP + [str(in_path), f"luna@raspberrypi:/tmp/coding_prompts_{tag}.jsonl"],
                   check=True)
    subprocess.run(SCP + [str(HERE / "run_groq_coding_on_pi.py"),
                          "luna@raspberrypi:/tmp/run_groq_coding_on_pi.py"], check=True)
    subprocess.run(SSH + [f"~/BOT/venv/bin/python /tmp/run_groq_coding_on_pi.py "
                          f"/tmp/coding_prompts_{tag}.jsonl /tmp/coding_results_{tag}.jsonl"],
                   check=True)
    subprocess.run(SCP + [f"luna@raspberrypi:/tmp/coding_results_{tag}.jsonl",
                          str(out_path)], check=True)
    results = {}
    for line in out_path.read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            results[row["id"]] = row
    return results


def row_id(task, cond, stage, prompt):
    h = hashlib.sha256(prompt.encode()).hexdigest()[:8]
    return f"{task.id}-{cond}-s{stage}-{h}"


def main():
    dry = "--dry-run" in sys.argv

    # Initial packs: query is the stage-1 request alone.
    initial = build_packs([[t.id, "initial", t.stage1_request] for t in TASKS])
    print("== initial pack diagnostics ==")
    for t in TASKS:
        p = initial[t.id]
        gold1 = [g for g in t.gold_stage1 if g in p["pack_text"]]
        gold2 = [g for g in t.gold_stage2 if g in p["pack_text"]]
        print(f"{t.id:22s} facts={p['fact_count']:3d} tokens={p['pack_tokens']:3d} "
              f"gold1={gold1} gold2_leak={gold2}")
    if dry:
        return

    # Real error of each broken code, for the fix prompts.
    broken_errors = {}
    for t in TASKS:
        if t.broken_code:
            _, err = judge(t.broken_code, t.final_ref, t.final_inputs)
            broken_errors[t.id] = err

    # ---- stage 1 ----
    rows, meta = [], {}
    for t in TASKS:
        for cond in CONDITIONS:
            pack_text = "" if cond == "none" else initial[t.id]["pack_text"]
            prompt = prompt_stage1(t, pack_text, broken_errors.get(t.id, ""))
            rid = row_id(t, cond, 1, prompt)
            rows.append({"id": rid, "prompt": prompt})
            meta[rid] = (t, cond)
    results1 = run_reader(rows, "stage1")

    records = {}
    stage2_needed = []
    for rid, (t, cond) in meta.items():
        res = results1[rid]
        code = extract_code(res["answer"]) if res["answer"] else ""
        stage1_pass, stage1_err = (False, res["error"] or "empty answer") if not code \
            else judge(code, t.stage1_ref, t.stage1_inputs)
        final_pass, final_err = (False, stage1_err) if not code \
            else judge(code, t.final_ref, t.final_inputs)
        rec = {"task": t.id, "category": t.category, "condition": cond,
               "stage1_pass": stage1_pass, "stage1_error": stage1_err,
               "stage1_code": code, "calls": 1,
               "initial_pack_facts": initial[t.id]["fact_count"],
               "initial_pack_tokens": initial[t.id]["pack_tokens"],
               "final_pass": final_pass, "final_error": final_err,
               "stage2_ran": False}
        records[(t.id, cond)] = rec
        if t.category == "multi" or not final_pass:
            stage2_needed.append((t, cond, code, stage1_err if t.category == "multi"
                                  else final_err))

    # ---- repacks for the repack condition ----
    repack_requests = []
    for t, cond, code, err in stage2_needed:
        if cond == "repack":
            repack_requests.append([t.id, "repack", t.stage1_request,
                                    t.stage2_request, code, err])
    repacks = build_packs(repack_requests) if repack_requests else {}
    print("== repack diagnostics ==")
    for t, cond, code, err in stage2_needed:
        if cond == "repack":
            p = repacks[t.id]
            gold = [g for g in t.gold_stage1 + t.gold_stage2 if g in p["pack_text"]]
            print(f"{t.id:22s} facts={p['fact_count']:3d} tokens={p['pack_tokens']:3d} gold={gold}")

    # ---- stage 2 ----
    rows, meta = [], {}
    for t, cond, code, err in stage2_needed:
        if cond == "none":
            pack_text = ""
        elif cond == "initial":
            pack_text = initial[t.id]["pack_text"]
        else:
            pack_text = repacks[t.id]["pack_text"]
        result_summary = "all stage tests passed" if not err else err
        prompt = prompt_stage2(t, pack_text, code, result_summary)
        rid = row_id(t, cond, 2, prompt)
        rows.append({"id": rid, "prompt": prompt})
        meta[rid] = (t, cond)
    results2 = run_reader(rows, "stage2") if rows else {}

    for rid, (t, cond) in meta.items():
        res = results2[rid]
        code = extract_code(res["answer"]) if res["answer"] else ""
        rec = records[(t.id, cond)]
        rec["calls"] += 1
        rec["stage2_ran"] = True
        rec["stage2_code"] = code
        if cond == "repack":
            rec["repack_facts"] = repacks[t.id]["fact_count"]
            rec["repack_tokens"] = repacks[t.id]["pack_tokens"]
            rec["repack_gold"] = [g for g in t.gold_stage1 + t.gold_stage2
                                  if g in repacks[t.id]["pack_text"]]
        if code:
            rec["final_pass"], rec["final_error"] = judge(code, t.final_ref, t.final_inputs)
        else:
            rec["final_pass"] = False
            rec["final_error"] = res["error"] or "empty answer"

    out = [records[k] for k in sorted(records)]
    (HERE / "results_coding.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n")

    print("\n== final pass rates ==")
    summary = {}
    for cat in ["single", "multi", "fix", "ALL"]:
        for cond in CONDITIONS:
            sel = [r for r in out if r["condition"] == cond
                   and (cat == "ALL" or r["category"] == cat)]
            passed = sum(r["final_pass"] for r in sel)
            summary[f"{cat}/{cond}"] = f"{passed}/{len(sel)}"
            print(f"{cat:7s} {cond:8s} {passed}/{len(sel)}")
    for cond in CONDITIONS:
        sel = [r for r in out if r["condition"] == cond]
        print(f"calls {cond}: {sum(r['calls'] for r in sel)}")
    (HERE / "summary_coding.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
