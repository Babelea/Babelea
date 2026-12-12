"""Cycle-10 diagnostic (SPEC §12.10): pack-composition variant for
the multi-seal composition failure, measured on all five multi
tasks before choosing between it and a harness shape check.

Variant (general rule, no case text): in the stage-2 pack
presentation, facts about the next task's new functions
(gold_stage2) that carry a signature or a shape/type statement
(list/packet/sequence/string/must-be/returns) come first, in
their original relative order; the remaining facts follow in
their original order. Fact set, budget, task text, test result
and any constant note are exactly the cycle-9 stage-2 prompt;
only presentation order changes.

Cycle 9 already measured presentation-order volatility: a
reserve-first ordering changed no fact set on multi-window/
clamp/seal yet flipped multi-window from keep='first' to
keep=True. This diagnostic prices that risk on the whole multi
group: 5 new reader calls, results recorded separately, nothing
adopted from this script alone.

Usage: python3 run_cycle10_packvariant.py [--dry-run]
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coding_tasks import TASKS  # noqa: E402
from harness_checks import CONSTANT_NOTE, invented_constants  # noqa: E402
from run_coding_bench import (build_packs, extract_code, judge,  # noqa: E402
                              row_id, run_reader)
from run_cycle1 import prompt_fresh  # noqa: E402
from run_cycle9 import fresh_prompt, spec_texts  # noqa: E402

COND = "err-repack-fresh-cycle10-packvariant"
SHAPE_WORDS = re.compile(
    r"\b(lists?|packet|sequence|records|string|must be|returns)\b")


def reorder(pack_text, gold_stage2):
    lines = [l for l in pack_text.splitlines() if l.strip()]
    def is_shape_fact(line):
        return any(g in line for g in gold_stage2) and (
            any(line.startswith(g + "(") for g in gold_stage2)
            or SHAPE_WORDS.search(line))
    front = [l for l in lines if is_shape_fact(l)]
    rest = [l for l in lines if not is_shape_fact(l)]
    return "\n".join(front + rest), len(front)


def main():
    dry = "--dry-run" in sys.argv
    cycle9 = {r["task"]: r for r in
              (json.loads(l) for l in
               (HERE / "results_cycle9.jsonl").read_text().splitlines()
               if l.strip())}
    multi = [t for t in TASKS if t.category == "multi"]
    # Stage-2 packs exactly as cycle 9 built them (stage-1 code and
    # error from the recorded cycle-9 records).
    packs = build_packs([[t.id, "repack", t.stage1_request,
                          t.stage2_request,
                          cycle9[t.id]["stage1_code"],
                          cycle9[t.id]["stage1_error"]]
                         for t in multi])
    rows, meta = [], {}
    for t in multi:
        pack_text = packs[t.id]["pack_text"]
        # Constant note exactly as cycle 9 gated it (stage-1 flag).
        stage1_pack = None  # flag recomputed below needs stage-1 pack
        note = CONSTANT_NOTE if cycle9[t.id]["stage1_invented"] else ""
        summary = ("all stage tests passed"
                   if not cycle9[t.id]["stage1_error"]
                   else cycle9[t.id]["stage1_error"])
        base_prompt = fresh_prompt(t, pack_text, summary, "", note)
        new_pack, n_front = reorder(pack_text, t.gold_stage2)
        prompt = fresh_prompt(t, new_pack, summary, "", note)
        changed = prompt != base_prompt
        print(f"{t.id:16s} facts={packs[t.id]['fact_count']} "
              f"front={n_front} prompt_changed={changed} "
              f"cycle9_final={'P' if cycle9[t.id]['final_pass'] else 'F'}")
        if dry:
            print("  pack order:")
            for l in new_pack.splitlines():
                print("   ", l)
            continue
        if not changed:
            # Temperature 0: identical prompt, recorded attempt is
            # the exact counterfactual; spend no call.
            meta[f"reuse:{t.id}"] = t
            continue
        rid = row_id(t, COND, 2, prompt)
        rows.append({"id": rid, "prompt": prompt})
        meta[rid] = t
    if dry:
        return
    results = run_reader(rows, "cycle10_packvariant") if rows else {}
    out = []
    for rid, t in meta.items():
        if rid.startswith("reuse:"):
            code = cycle9[t.id]["stage2_code"]
            passed, err = judge(code, t.final_ref, t.final_inputs)
        else:
            res = results[rid]
            code = extract_code(res["answer"]) if res["answer"] else ""
            passed, err = judge(code, t.final_ref, t.final_inputs) \
                if code else (False, res["error"] or "empty")
        out.append({"task": t.id, "condition": COND,
                    "final_pass": passed, "final_error": err,
                    "stage2_code": code,
                    "cycle9_final_pass": cycle9[t.id]["final_pass"]})
        print(f"{t.id:16s} variant={'P' if passed else 'F'} "
              f"cycle9={'P' if cycle9[t.id]['final_pass'] else 'F'}")
        if not passed:
            print("  ", err)
            print("  ", code.replace("\n", "\n   "))
    (HERE / "results_cycle10_packvariant.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n")
    print(f"pack variant multi: "
          f"{sum(r['final_pass'] for r in out)}/{len(out)} "
          f"(cycle 9: {sum(r['cycle9_final_pass'] for r in out)}/"
          f"{len(out)}), new reader calls: {len(rows)}")


if __name__ == "__main__":
    main()
