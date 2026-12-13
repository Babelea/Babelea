#!/usr/bin/env python3
"""Cycle 83 validator-retry + exact-replacement prompt freeze
(SPEC 12.83). Generation is quota-gated behind raw1000
(24 rows left at freeze); this freezes the exact prompts so
the run can start the moment quota frees, with no design
drift. Subset: paired-complete instances (scored in all 4
conditions) whose repair3 form does not apply. Retry prompt
= original prompt + mechanical feedback (reason code +
offending path only, no gold/test info). Exact-replacement
prompt = original evidence with the output instruction
replaced by FILE/OLD/NEW/END blocks where OLD must include
context lines (anchor) -- the cycle-82 dry run used
OLD='-' lines only and pure additions had no anchor; this
form requires >=2 exact context lines in OLD.
Reader contract unchanged: gpt-oss-20b, reasoning_effort
low, temperature 0, max 2 retries, EMPTY retained.
"""
import collections, hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, strict_repair
from cycle82_validator import REASON_FEEDBACK
TMP = HERE / ".tmp_eval"

EXACT_TAIL = """
Write a patch that fixes the issue. Output ONLY one or more
exact-replacement blocks in exactly this format:

FILE: path/to/file.py
OLD:
    unchanged context line
    old line
    unchanged context line
NEW:
    unchanged context line
    new line
    unchanged context line
END

OLD must be copied character-for-character from the evidence
and must include at least two unchanged context lines around
the changed lines so it occurs exactly once in the file.
NEW is OLD with your change applied. Do not output a unified
diff. Do not output any explanation.
"""

def reason_for(answer, src):
    if not answer:
        return "EMPTY", {}
    diff = extract_diff(answer)
    if not diff:
        return "NO_DIFF", {}
    stripped = "\n".join(
        l for l in diff.splitlines()
        if l.strip() not in ("*** End of File ***", "*** End of File",
                             "*** End Patch")) + "\n"
    _s, diag = strict_repair(stripped, src)
    code = {"no_hunk": "NO_HUNK", "malformed_body_prefix": "MALFORMED_BODY",
            "create_or_delete_file": "CREATE_OR_DELETE",
            "target_file_missing": "TARGET_MISSING",
            "no_anchor_pure_addition": "NO_ANCHOR",
            "context_not_found": "CONTEXT_NOT_FOUND",
            "context_ambiguous": "CONTEXT_AMBIGUOUS",
            "header_position_mismatch": "HEADER_POSITION_MISMATCH",
            }.get(diag.get("reason"), "APPLY_FAIL")
    detail = {"path": diag["target"]} if diag.get("target") else {}
    return code, detail

def main():
    prompts = {(r["id"], r["condition"]): r["prompt"] for r in
               (json.loads(l) for l in open(HERE / "patch_prompts_next.jsonl"))}
    best = {}
    for l in open(HERE / "patch_results_next.jsonl"):
        r = json.loads(l)
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    conds = ["raw1000", "hybrid1000", "babelea1000-code-pin", "hybrid-pin1000"]
    by_id = collections.defaultdict(set)
    for iid, cond in best:
        by_id[iid].add(cond)
    paired = sorted(i for i, cs in by_id.items() if set(conds) <= cs)
    repair3 = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
               for l in open(HERE / "cycle83_repair3_results.jsonl")}
    retry_rows, exact_rows = [], []
    reasons = collections.Counter()
    for iid in paired:
        for cond in conds:
            if repair3[(iid, cond)]["repair3"]:
                continue
            reason, detail = reason_for(best[(iid, cond)]["answer"], TMP / iid)
            reasons[(cond, reason)] += 1
            fb = REASON_FEEDBACK.get(reason, reason)
            where = f" (file: {detail['path']})" if detail.get("path") else ""
            retry_prompt = (prompts[(iid, cond)]
                            + f"\n\nYour previous patch failed mechanical "
                              f"validation: {reason}{where}. {fb} Output "
                              f"ONLY a corrected unified diff with exact "
                              f"context lines copied from the evidence.")
            retry_rows.append({"id": iid, "condition": cond,
                               "reason": reason, "prompt": retry_prompt})
            base = prompts[(iid, cond)]
            cut = base.rfind("\nWrite a patch that fixes the issue.")
            exact_rows.append({"id": iid, "condition": cond,
                               "prompt": base[:cut] + EXACT_TAIL})
    for name, rows in (("patch_prompts_retry83.jsonl", retry_rows),
                       ("patch_prompts_exact83.jsonl", exact_rows)):
        with open(HERE / name, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        sha = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        print(name, len(rows), "rows sha256", sha)
    print("paired-complete", len(paired), paired)
    for k, v in sorted(reasons.items()):
        print(k, v)
    print("est tokens retry", sum(len(r["prompt"]) // 3 + 1600 for r in retry_rows))

if __name__ == "__main__":
    main()
