"""Cycle 28 (SPEC §12.28): mechanical hunk-header repair as a
formal harness stage — strict repair, semantic-preservation
verification, and diagnosis of patches that still do not apply.

Design (the adoption candidate):
- Applied identically to every condition, after generation,
  before `git apply --check`; the reader never sees it.
- Only `@@` header lines may change. Every other line of the
  extracted diff (file headers, context, +/- body) is carried
  byte-identically; this is verified per patch, not assumed.
- A header that already parses is left untouched when its
  counts match the body and its old-side sequence matches the
  target file at the claimed start. Wrong counts with a
  correct claimed position are recomputed (counts are a pure
  function of the body). A claimed position whose old-side
  does not match is NOT relocated: moving a hunk is a semantic
  choice, so strict repair rejects it.
- A bare/unparsable header is repaired only when the hunk's
  old-side sequence (context + deletions, exact lines) occurs
  exactly once in the target file. Zero occurrences (hallucinated
  or drifted context) and multiple occurrences (ambiguous
  location) both reject; first-match guessing is the loose
  cycle-26 metric, kept here only as a diagnostic upper bound.
- Trailing sentinel lines (`*** End of File ***`,
  `*** End of File`, `*** End Patch` — the reader's patch
  dialect, 14/19 diffs, always final) are stripped before
  parsing; a sentinel anywhere else rejects as malformed.
  This and header lines are the only lines that may differ.
- Pure-addition hunks with no context/deletion anchor reject
  (no location evidence). `\\ No newline` lines are excluded
  from counts. Body lines without a ' '/'+'/'-'/'\\' prefix
  reject (guessing a prefix guesses meaning); a truly empty
  body line is read as empty context and flagged.
- A hunk edge with no context line away from the file
  boundary gets up to 3 exact context lines copied from the
  target at the verified location (git apply anchors a
  context-free edge to BOF/EOF); +/- lines never change.
- new_start = old_start + cumulative (new-old) delta of prior
  hunks in the same file. Rejection is scored as not-applies,
  never dropped from the denominator.
- Semantic-preservation verification per repaired patch that
  applies: (a) only header lines differ from the original
  diff, (b) the +/- lines of the actually-applied change
  (original file vs patched file) equal the reader's +/-
  lines as multisets, (c) reverse-applying the repaired
  patch restores the original files byte-identically.
- Reporting: raw applies and strict-repaired applies side by
  side per condition, paired on complete instances, plus the
  rejection-reason breakdown. Resolved (FAIL_TO_PASS on the
  venv-feasible slice, PASS_TO_PASS unchecked, §12.23
  deviation) is reported for raw and repaired separately and
  only where an environment exists.

Leakage discipline unchanged: gold/test patches and
FAIL_TO_PASS lists are never read here; gold.json (file paths)
is scoring-side only, as before.

Usage:
  bench/external/.venv/bin/python bench/swe_bench/cycle28_repair.py test
  bench/external/.venv/bin/python bench/swe_bench/cycle28_repair.py audit
Outputs: cycle28_repair_audit.jsonl (one row per patch).
"""
import collections
import os
import difflib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import (extract_diff, repair_diff as loose_repair,
                          diff_files, parse_hunks, classify_body,
                          strict_repair, git_apply, git_apply_check)

HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
TMP = HERE / ".tmp_eval"


def semantic_verify(original_diff, repaired_diff, src_root):
    """(a) only @@ lines differ; (b) applied +/- multiset equals
    reader +/-; (c) reverse apply restores originals."""
    o_lines, r_lines = original_diff.splitlines(), repaired_diff.splitlines()
    while o_lines and o_lines[-1].strip() in (
            "*** End of File ***", "*** End of File", "*** End Patch"):
        o_lines.pop()
    # Original lines must appear in order in the repaired diff;
    # extra repaired lines may only be context lines, and paired
    # lines may differ only at @@ headers.
    only_headers = True
    ri = 0
    for a in o_lines:
        while ri < len(r_lines) and r_lines[ri] != a \
                and not a.startswith("@@"):
            if not r_lines[ri].startswith(" "):
                only_headers = False
            ri += 1
        if ri >= len(r_lines):
            only_headers = False
            break
        ri += 1
    if any(not x.startswith(" ") for x in r_lines[ri:]):
        only_headers = False
    files = diff_files(repaired_diff)
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        td = Path(td)
        originals = {}
        for f in files:
            src = Path(src_root) / f
            if not src.is_file():
                return {"only_headers_changed": only_headers,
                        "applied": False, "reason": "target_missing"}
            dst = td / f
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            originals[f] = src.read_bytes()
        applied, err = git_apply(repaired_diff, td)
        if not applied:
            return {"only_headers_changed": only_headers,
                    "applied": False, "err": err}
        # Reader +/- lines from the repaired (= original body).
        reader_plus, reader_minus = [], []
        for h_idx, b0, b1, _, _ in parse_hunks(r_lines):
            _, _, plus, minus, _, _ = classify_body(r_lines[b0:b1])
            reader_plus += plus
            reader_minus += minus
        applied_plus, applied_minus = [], []
        for f in files:
            before = originals[f].decode(errors="replace").splitlines()
            after = (td / f).read_text(errors="replace").splitlines()
            for line in difflib.unified_diff(before, after, lineterm=""):
                if line.startswith("+") and not line.startswith("+++"):
                    applied_plus.append(line[1:])
                elif line.startswith("-") and not line.startswith("---"):
                    applied_minus.append(line[1:])
        reversed_ok, _ = git_apply(repaired_diff, td, "-R")
        restored = reversed_ok and all(
            (td / f).read_bytes() == originals[f] for f in files)
        return {"only_headers_changed": only_headers, "applied": True,
                "reader_plus": reader_plus, "reader_minus": reader_minus,
                "applied_plus": applied_plus, "applied_minus": applied_minus,
                # Reader +/- may re-add identical lines (delete
                # + re-add); difflib cancels those. Preserved =
                # the cancelled multisets on both sides agree.
                "plus_minus_preserved":
                    (collections.Counter(reader_plus)
                     - collections.Counter(applied_plus))
                    == (collections.Counter(reader_minus)
                        - collections.Counter(applied_minus))
                    and not (collections.Counter(applied_plus)
                             - collections.Counter(reader_plus))
                    and not (collections.Counter(applied_minus)
                             - collections.Counter(reader_minus)),
                "reverse_restores": restored}


def ensure_extract(iid, inst):
    src = TMP / iid
    if not (src / ".extracted").exists():
        src.mkdir(parents=True, exist_ok=True)
        repo_dir = HERE / "repos" / inst["repo"].replace("/", "_")
        arc = subprocess.Popen(
            ["git", "-C", str(repo_dir), "archive", inst["base_commit"]],
            stdout=subprocess.PIPE)
        with tarfile.open(fileobj=arc.stdout, mode="r|") as tf:
            tf.extractall(src)
        arc.wait()
        (src / ".extracted").write_text("ok")
    return src


def audit():
    subset = {json.loads(l)["instance_id"]: json.loads(l)
              for l in open(HERE / "subset.jsonl")}
    gold = json.load(open(HERE / "gold.json"))
    rows_out = []
    for freeze, fname in (("frozen", "patch_results_frozen.jsonl"),
                          ("next", "patch_results_next.jsonl")):
        for l in open(HERE / fname):
            r = json.loads(l)
            iid, cond = r["id"], r["condition"]
            inst = subset[iid]
            src = ensure_extract(iid, inst)
            diff = extract_diff(r.get("answer") or "")
            rec = {"freeze": freeze, "id": iid, "condition": cond,
                   "has_diff": diff is not None, "applies_raw": False,
                   "applies_loose": False, "applies_strict": False,
                   "touches_gold": False, "files": []}
            if diff:
                rec["files"] = diff_files(diff)
                rec["touches_gold"] = bool(set(gold[iid]) & set(rec["files"]))
                rec["applies_raw"], rec["raw_err"] = git_apply_check(diff, src)
                loose = loose_repair(diff, src)
                rec["loose_repair_produced"] = loose is not None
                if loose is not None:
                    rec["applies_loose"], rec["loose_err"] = \
                        git_apply_check(loose, src)
                    if rec["applies_loose"]:
                        rec["loose_semantic"] = semantic_verify(diff, loose, src)
                strict, diag = strict_repair(diff, src)
                rec["strict_diag"] = diag
                rec["strict_repair_produced"] = strict is not None
                if strict is not None:
                    rec["applies_strict"], rec["strict_err"] = \
                        git_apply_check(strict, src)
                    if rec["applies_strict"]:
                        rec["strict_semantic"] = semantic_verify(diff, strict, src)
                # Single diagnosis label, strict-first.
                if rec["applies_raw"]:
                    rec["diagnosis"] = "applies_raw"
                elif rec["applies_strict"]:
                    rec["diagnosis"] = "strict_repaired_applies"
                elif strict is not None:
                    rec["diagnosis"] = "strict_repaired_apply_fail"
                else:
                    rec["diagnosis"] = diag["reason"]
            else:
                rec["diagnosis"] = "no_diff"
            rows_out.append(rec)
            print(f"{freeze:6s} {iid:42s} {cond:22s} "
                  f"raw={int(rec['applies_raw'])} loose={int(rec['applies_loose'])} "
                  f"strict={int(rec['applies_strict'])} gold={int(rec['touches_gold'])} "
                  f"{rec['diagnosis']}")
    with open(HERE / "cycle28_repair_audit.jsonl", "w") as f:
        for r in rows_out:
            f.write(json.dumps(r) + "\n")
    for freeze in ("frozen", "next", "combined"):
        rows = [r for r in rows_out if freeze == "combined" or r["freeze"] == freeze]
        print(f"\n== {freeze} n={len(rows)} ==")
        for key in ("has_diff", "applies_raw", "applies_loose", "applies_strict"):
            print(f"{key}: {sum(r[key] for r in rows)}/{len(rows)}")
        print("strict+gold:", sum(r["applies_strict"] and r["touches_gold"] for r in rows),
              "loose+gold:", sum(r["applies_loose"] and r["touches_gold"] for r in rows),
              "touches_gold:", sum(r["touches_gold"] for r in rows))
        print("diagnosis:", dict(collections.Counter(r["diagnosis"] for r in rows)))
        conds = sorted({r["condition"] for r in rows})
        for c in conds:
            rs = [r for r in rows if r["condition"] == c]
            print(f"  {c:22s} n={len(rs)} raw={sum(r['applies_raw'] for r in rs)} "
                  f"loose={sum(r['applies_loose'] for r in rs)} "
                  f"strict={sum(r['applies_strict'] for r in rs)} "
                  f"gold={sum(r['touches_gold'] for r in rs)} "
                  f"strict+gold={sum(r['applies_strict'] and r['touches_gold'] for r in rs)}")
    # Headline paired (next freeze): hybrid-pin vs code-pin.
    by = {(r["id"], r["condition"]): r for r in rows_out if r["freeze"] == "next"}
    ids = sorted({i for i, _ in by
                  if (i, "hybrid-pin1000") in by and (i, "babelea1000-code-pin") in by})
    for metric in ("applies_raw", "applies_strict", "touches_gold"):
        a = [by[(i, "hybrid-pin1000")][metric] for i in ids]
        b = [by[(i, "babelea1000-code-pin")][metric] for i in ids]
        print(f"paired headline {metric}: hybrid-pin {sum(a)}/{len(ids)} "
              f"code-pin {sum(b)}/{len(ids)} "
              f"win {sum(x and not y for x, y in zip(a, b))} "
              f"loss {sum(y and not x for x, y in zip(a, b))}")


def test():
    cases = []

    def run_case(name, files, diff):
        with tempfile.TemporaryDirectory(dir=HERE) as td:
            for f, text in files.items():
                p = Path(td) / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)
            strict, diag = strict_repair(diff, td)
            loose = loose_repair(diff, td)
            s_ok = git_apply_check(strict, td)[0] if strict else False
            l_ok = git_apply_check(loose, td)[0] if loose else False
            sem = semantic_verify(diff, strict, td) if strict and s_ok else None
            cases.append((name, strict, diag, s_ok, loose, l_ok, sem))
            print(f"{name:34s} strict={'OK' if s_ok else diag['reason']} "
                  f"loose={'OK' if l_ok else 'no'} sem={sem}")
            return strict, diag, s_ok, loose, l_ok, sem

    base = {"a.py": "x = 1\ny = 2\nz = 3\n"}
    d = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
         " x = 1\n-y = 2\n+y = 20\n z = 3\n")
    s, diag, ok, *_ , sem = run_case("bare unique context", base, d)
    assert ok and sem["only_headers_changed"] and sem["plus_minus_preserved"] \
        and sem["reverse_restores"]

    dup = {"a.py": "x = 1\ny = 2\nz = 3\nx = 1\ny = 2\nz = 3\n"}
    d2 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
          " x = 1\n-y = 2\n+y = 20\n z = 3\n")
    s, diag, ok, loose, l_ok, _ = run_case("bare ambiguous context", dup, d2)
    assert not ok and diag["reason"] == "context_ambiguous" and l_ok, \
        "loose first-match applies at an arbitrary duplicate"

    d3 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n"
          "@@ -1,3 +1,3 @@\n x = 1\n-y = 2\n+y = 20\n z = 3\n")
    s, diag, ok, *_ = run_case("valid header untouched", base, d3)
    assert ok and s == d3 and diag["headers_changed"] == 0

    d4 = d3.replace("@@ -1,3 +1,3 @@", "@@ -1,9 +1,9 @@")
    s, diag, ok, *_ = run_case("valid header wrong counts", base, d4)
    assert ok and "@@ -1,3 +1,3 @@" in s

    d5 = d3.replace("@@ -1,3 +1,3 @@", "@@ -2,3 +2,3 @@")
    s, diag, ok, loose, l_ok, _ = run_case("valid header wrong position", base, d5)
    assert not ok and diag["reason"] == "header_position_mismatch"

    d6 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n+y = 20\n")
    s, diag, ok, *_ = run_case("pure addition no anchor", base, d6)
    assert not ok and diag["reason"] == "no_anchor_pure_addition"

    d7 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
          " x = 1\n+y = 15\n y = 2\n")
    s, diag, ok, *_ = run_case("pure addition with context", base, d7)
    assert ok and "@@ -1,2 +1,3 @@" in s

    multi = {"a.py": "".join(f"l{i}\n" for i in range(1, 11))}
    d8 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
          " l1\n+new\n l2\n@@\n l9\n-l10\n+L10\n")
    s, diag, ok, *_ = run_case("multi-hunk delta", multi, d8)
    assert ok and "@@ -9,2 +10,2 @@" in s, s

    noeol = {"a.py": "x = 1\ny = 2"}
    d9 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
          " x = 1\n-y = 2\n\\ No newline at end of file\n"
          "+y = 20\n\\ No newline at end of file\n")
    s, diag, ok, *_ = run_case("no-newline marker counts", noeol, d9)
    assert ok and "@@ -1,2 +1,2 @@" in s, s

    d10 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
           "x = 1\n-y = 2\n+y = 20\n")
    s, diag, ok, *_ = run_case("malformed body prefix", base, d10)
    assert not ok and diag["reason"] == "malformed_body_prefix"

    d11 = d.replace("a.py", "nope.py")
    s, diag, ok, *_ = run_case("target file missing", base, d11)
    assert not ok and diag["reason"] == "target_file_missing"

    d12 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
           " x = 99\n-y = 2\n+y = 20\n")
    s, diag, ok, *_ = run_case("context not found", base, d12)
    assert not ok and diag["reason"] == "context_not_found"

    d14 = d + "*** End of File ***\n"
    s, diag, ok, *_ = run_case("trailing sentinel stripped", base, d14)
    assert ok and diag["trailers_stripped"] == 1

    edge = {"a.py": "a\nb\nc\nd\ne\n"}
    d15 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
           " b\n-c\n+C\n")
    s, diag, ok, *_ = run_case("no trailing context mid-file", edge, d15)
    assert ok and diag["context_lines_added"] == 2, (s, diag)
    d16 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
           "-c\n+C\n d\n")
    s, diag, ok, *_ = run_case("no leading context mid-file", edge, d16)
    assert ok and diag["context_lines_added"] == 2, (s, diag)

    empty_ctx = {"a.py": "x = 1\n\ny = 2\n"}
    d13 = ("diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@\n"
           " x = 1\n\n-y = 2\n+y = 20\n")
    s, diag, ok, *_ = run_case("empty context line", empty_ctx, d13)
    print("empty-context strict applies:", ok, "flags:", diag["flags"])
    print(f"synthetic cases: {len(cases)} run, assertions passed")


if __name__ == "__main__":
    {"test": test, "audit": audit}[sys.argv[1]]()
