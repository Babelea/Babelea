#!/usr/bin/env python3
"""Cycle 82 mechanical patch validator + retry design (SPEC 12.82).

The reader (gpt-oss-20b) cannot be trusted to emit an
applicable diff: raw git-apply 0/122 scored, strict repair
13/122. This is the mechanical validator stage that sits
between reader output and acceptance, with coded failure
reasons and a bounded retry contract. It uses only the
reader answer and the base_commit tree; no gold/test
material, no target-file guessing.

validate_diff(answer, src) -> (ok, reason, detail):
  EMPTY / NO_DIFF / NO_HUNK / MALFORMED_BODY /
  CREATE_OR_DELETE / TARGET_MISSING / NO_ANCHOR /
  CONTEXT_NOT_FOUND / CONTEXT_AMBIGUOUS /
  HEADER_POSITION_MISMATCH / APPLY_FAIL / OK
  (OK = strict repair or repair2i applies under
  git apply --check.)

Retry contract (generation side, quota-gated, not run this
cycle): on a coded failure, re-prompt the same reader
(gpt-oss-20b, reasoning_effort low, temperature 0) with the
original prompt plus one mechanical feedback block naming
the reason code and the offending target path / hunk index,
at most 2 retries, EMPTY retained as failure, every attempt
recorded. Feedback never contains gold/test information;
for CONTEXT_NOT_FOUND it states only that the quoted old
lines do not occur in the named file.

Alternative output format priced by construction here:
exact-replacement blocks
  FILE: <path>
  OLD:
  <exact lines>
  NEW:
  <replacement lines>
  END
The harness builds the unified diff itself (exact context
copied from the file), so hunk headers and context cannot
be fabricated; validation is OLD occurring exactly once in
FILE. Dry-run below converts existing diffs to this form
(OLD = '-' lines, NEW = '+' lines) and counts how many
would have validated, per condition -- an upper bound on
format conversion alone, since a reader asked for this
format may quote differently. Generation pricing of the
format itself needs quota and is queued behind the
auxiliary tier.
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import (extract_diff, parse_hunks, classify_body,
                           occurrences, strict_repair)
from cycle82_repair2 import repair2_diff

TMP = HERE / ".tmp_eval"

REASON_FEEDBACK = {
    "EMPTY": "Your previous answer was empty.",
    "NO_DIFF": "Your previous answer contained no unified diff.",
    "NO_HUNK": "Your previous diff contained no hunk.",
    "MALFORMED_BODY": "A hunk body line did not start with ' ', '-', or '+'.",
    "CREATE_OR_DELETE": "Creating or deleting files is not allowed here.",
    "TARGET_MISSING": "The file path you named does not exist in the repository.",
    "NO_ANCHOR": "A hunk had no context or removed lines to anchor it.",
    "CONTEXT_NOT_FOUND": "The context/removed lines you quoted do not occur in the named file. Quote exact lines from the evidence only.",
    "CONTEXT_AMBIGUOUS": "The quoted lines occur more than once in the named file. Include more exact context lines.",
    "HEADER_POSITION_MISMATCH": "A hunk header line number did not match its quoted lines.",
    "APPLY_FAIL": "The diff did not apply cleanly.",
}


def validate_diff(answer, src):
    if not answer:
        return False, "EMPTY", {}
    diff = extract_diff(answer)
    if not diff:
        return False, "NO_DIFF", {}
    ok, shapes, reason, _ = repair2_diff(diff, src, allow_indent=True)
    if ok:
        return True, "OK", {"shapes": shapes}
    # Reason code from the strict-repair diagnosis of the
    # trailer-stripped diff (first failing hunk decides).
    stripped = "\n".join(
        l for l in diff.splitlines()
        if l.strip() not in ("*** End of File ***", "*** End of File",
                             "*** End Patch")) + "\n"
    _strict, diag = strict_repair(stripped, src)
    code = {
        "no_hunk": "NO_HUNK",
        "malformed_body_prefix": "MALFORMED_BODY",
        "create_or_delete_file": "CREATE_OR_DELETE",
        "target_file_missing": "TARGET_MISSING",
        "no_anchor_pure_addition": "NO_ANCHOR",
        "context_not_found": "CONTEXT_NOT_FOUND",
        "context_ambiguous": "CONTEXT_AMBIGUOUS",
        "header_position_mismatch": "HEADER_POSITION_MISMATCH",
    }.get(diag.get("reason"), "APPLY_FAIL")
    detail = {}
    if diag.get("target"):
        detail["path"] = diag["target"]
    return False, code, detail


def retry_prompt(original_prompt, reason, detail):
    fb = REASON_FEEDBACK.get(reason, reason)
    where = ""
    if detail.get("path"):
        where = f" (file: {detail['path']}, hunk: {detail.get('hunk', 0)})"
    return (original_prompt
            + f"\n\nYour previous patch failed mechanical validation: "
              f"{reason}{where}. {fb} Output ONLY a corrected unified "
              f"diff with exact context lines copied from the evidence.")


def parse_replacements(answer):
    """Exact-replacement format parser. Returns list of
    (path, old_lines, new_lines) or None."""
    blocks = []
    lines = answer.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].startswith("FILE: "):
            path = lines[i][6:].strip()
            if i + 1 >= len(lines) or lines[i + 1].strip() != "OLD:":
                return None
            j = i + 2
            old = []
            while j < len(lines) and lines[j].strip() != "NEW:":
                old.append(lines[j]); j += 1
            if j >= len(lines):
                return None
            j += 1
            new = []
            while j < len(lines) and lines[j].strip() != "END":
                new.append(lines[j]); j += 1
            if j >= len(lines):
                return None
            blocks.append((path, old, new))
            i = j + 1
        else:
            i += 1
    return blocks or None


def validate_replacements(blocks, src):
    for path, old, new in blocks:
        target = Path(src) / path
        if not target.is_file():
            return False, "TARGET_MISSING", {"path": path}
        if not old:
            return False, "NO_ANCHOR", {"path": path}
        text = target.read_text(errors="replace").splitlines()
        occ = occurrences(text, old)
        if len(occ) == 0:
            return False, "CONTEXT_NOT_FOUND", {"path": path}
        if len(occ) > 1:
            return False, "CONTEXT_AMBIGUOUS", {"path": path}
    return True, "OK", {}


def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {}
    for r in rows:
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    by_cond = collections.defaultdict(collections.Counter)
    repl_by_cond = collections.defaultdict(collections.Counter)
    for (iid, cond), r in sorted(best.items()):
        src = TMP / iid
        ok, reason, detail = validate_diff(r["answer"], src)
        by_cond[cond][reason] += 1
        # format-conversion dry run: diff -> replacements
        diff = extract_diff(r["answer"])
        if not diff:
            repl_by_cond[cond]["NO_DIFF"] += 1
            continue
        blocks = []
        bad = False
        diff = "\n".join(
            l for l in diff.splitlines()
            if l.strip() not in ("*** End of File ***",
                                 "*** End of File",
                                 "*** End Patch"))
        for h_idx, b0, b1, cur_file, prev_file in parse_hunks(
                diff.splitlines()):
            old, new, plus, minus, flags, err = classify_body(
                diff.splitlines()[b0:b1])
            if err or not cur_file:
                bad = True
                break
            path = cur_file[2:] if cur_file.startswith(
                ("a/", "b/")) else cur_file
            blocks.append((path, minus, plus))
        if bad or not blocks:
            repl_by_cond[cond]["MALFORMED"] += 1
            continue
        ok2, reason2, _ = validate_replacements(blocks, src)
        repl_by_cond[cond][reason2] += 1
    print("== validator reason codes (scored rows)")
    for cond in sorted(by_cond):
        print(cond, dict(by_cond[cond].most_common()))
    print("== exact-replacement conversion dry run (OLD='-' lines)")
    for cond in sorted(repl_by_cond):
        print(cond, dict(repl_by_cond[cond].most_common()))
    # synthetic parser check
    sample = "FILE: a/b.py\nOLD:\nx = 1\nNEW:\nx = 2\nEND\n"
    assert parse_replacements(sample) == [("a/b.py", ["x = 1"], ["x = 2"])]
    print("parser synthetic check ok")


if __name__ == "__main__":
    main()
