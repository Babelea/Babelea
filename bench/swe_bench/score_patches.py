"""Cycle 23 patch scoring, environment-free metrics (SPEC §12.23;
hunk-header repair metric and hybrid condition added cycle 26,
§12.26).

Per (instance, condition) generated patch: extract unified diff
from the reader answer, check it applies cleanly to the
base_commit tree (git apply --check in a fresh archive extract,
tests included in the tree but never shown to the reader),
and whether it touches any / only gold files (gold.json,
scoring side). Resolved rate is measured separately where a
test environment is feasible (eval_resolved.py); this script
never reads gold/test patches or FAIL_TO_PASS lists.

Repair metrics: gpt-oss-20b frequently emits bare `@@` hunk
headers, which git apply rejects as garbage regardless of
patch content. `applies_repaired` (cycle 26, loose) recomputes
hunk ranges by first exact context match. `applies_strict`
(cycle 28, adopted formal harness stage, SPEC §12.28) is the
strict repair in `strict_repair` below: only header lines,
trailing sentinels, and exact copied context lines may change;
ambiguous/not-found context and claimed-position mismatches
reject instead of guessing. Both are harness-side, applied
identically to every condition; raw `applies` is unchanged
and reported alongside. Audit + synthetic tests:
cycle28_repair.py.
"""
import collections, json, os, re, subprocess, sys, tarfile
from pathlib import Path

HERE = Path(__file__).parent
TMP = HERE / ".tmp_eval"
HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")

def extract_diff(answer):
    m = re.search(r"```(?:diff)?\n(.*?)```", answer, re.S)
    text = m.group(1) if m else answer
    i = text.find("diff --git ")
    if i < 0:
        i = text.find("--- a/")
    if i < 0:
        return None
    return text[i:].strip() + "\n"

def repair_diff(diff, src_root):
    """Recompute bare/wrong @@ hunk headers. Returns repaired
    diff text, or None if a hunk's context cannot be located
    uniquely enough (first exact match wins; git apply --check
    remains the judge)."""
    lines = diff.splitlines()
    out = []
    cur_file = None
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
            out.append(line)
            i += 1
            continue
        if line.startswith("@@"):
            # Collect hunk body: lines starting with ' ', '+', '-',
            # '\\', or empty (context), until the next header.
            body = []
            j = i + 1
            while j < len(lines) and not lines[j].startswith(
                    ("@@", "diff --git ", "--- ", "+++ ")):
                body.append(lines[j])
                j += 1
            while body and body[-1] == "":
                body.pop()
            old = [b[1:] if b[:1] in (" ", "-") else b
                   for b in body if not b.startswith("+")]
            new_count = sum(1 for b in body if not b.startswith("-"))
            start = None
            if cur_file:
                target = Path(src_root) / cur_file
                if target.is_file():
                    text = target.read_text(errors="replace").splitlines()
                    for k in range(len(text) - len(old) + 1):
                        if text[k:k + len(old)] == old:
                            start = k + 1
                            break
            if start is None:
                return None
            out.append(f"@@ -{start},{len(old)} +{start},{new_count} @@")
            out.extend(body)
            i = j
            continue
        out.append(line)
        i += 1
    return "\n".join(out) + "\n"



def parse_hunks(lines):
    """Yield (header_idx, body_start, body_end, cur_file, prev_file)
    per hunk. Body ends at the next header/file boundary; a
    deletion line that itself starts with '--- ' inside a bare
    hunk would end the body early — counted as malformed by the
    caller via the leftover lines, never silently repaired."""
    hunks = []
    cur_file = prev_file = None
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("--- "):
            prev_file = line[4:].strip()
            i += 1
            continue
        if line.startswith("+++ "):
            cur_file = line[4:].strip()
            i += 1
            continue
        if line.startswith("@@"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith(
                    ("@@", "diff --git ", "--- ", "+++ ")):
                j += 1
            body = lines[i + 1:j]
            while body and body[-1] == "":
                body.pop()
                j -= 1
            hunks.append((i, i + 1, j, cur_file, prev_file))
            i = j
            continue
        i += 1
    return hunks


def classify_body(body):
    """Returns (old_seq, new_seq, plus, minus, flags, error)."""
    old, new, plus, minus, flags = [], [], [], [], []
    for b in body:
        if b.startswith("\\"):
            flags.append("no_newline_marker")
            continue
        if b == "":
            flags.append("empty_context")
            old.append("")
            new.append("")
        elif b[0] == " ":
            old.append(b[1:])
            new.append(b[1:])
        elif b[0] == "-":
            old.append(b[1:])
            minus.append(b[1:])
        elif b[0] == "+":
            new.append(b[1:])
            plus.append(b[1:])
        else:
            return None, None, plus, minus, flags, "malformed_body_prefix"
    return old, new, plus, minus, flags, None


def occurrences(text_lines, seq):
    if not seq:
        return []
    return [k for k in range(len(text_lines) - len(seq) + 1)
            if text_lines[k:k + len(seq)] == seq]


def strict_repair(diff, src_root):
    """Returns (repaired_diff_or_None, diag dict).

    Two passes: verify every hunk (target exists, old-side
    locates uniquely or at its claimed position), then emit
    with repaired headers and, where a hunk edge has no context
    line and is not at the file boundary, up to 3 exact context
    lines copied from the target file at the verified location
    (git apply anchors a context-free edge to BOF/EOF and
    rejects otherwise; added context changes no +/- line).
    Added context never overlaps another hunk's old range."""
    lines = diff.splitlines()
    trailers = 0
    while lines and lines[-1].strip() in (
            "*** End of File ***", "*** End of File", "*** End Patch"):
        lines.pop()
        trailers += 1
    hunks = parse_hunks(lines)
    diag = {"hunks": len(hunks), "bare_headers": 0, "valid_headers": 0,
            "headers_changed": 0, "context_lines_added": 0,
            "flags": [], "reason": None,
            "occurrences": [], "trailers_stripped": trailers}
    if not hunks:
        diag["reason"] = "no_hunk"
        return None, diag
    infos = []
    for h_idx, b0, b1, cur_file, prev_file in hunks:
        body = lines[b0:b1]
        old, new, plus, minus, flags, err = classify_body(body)
        diag["flags"].extend(flags)
        if err:
            diag["reason"] = err
            return None, diag
        if not cur_file or cur_file == "/dev/null" or prev_file == "/dev/null":
            diag["reason"] = "create_or_delete_file"
            return None, diag
        path = cur_file[2:] if cur_file.startswith(("a/", "b/")) else cur_file
        target = Path(src_root) / path
        if not target.is_file():
            diag["reason"] = "target_file_missing"
            diag["target"] = path
            return None, diag
        if not old:
            diag["reason"] = "no_anchor_pure_addition"
            return None, diag
        text = target.read_text(errors="replace").splitlines()
        occ = occurrences(text, old)
        diag["occurrences"].append(len(occ))
        m = HEADER_RE.match(lines[h_idx])
        if m:
            diag["valid_headers"] += 1
            o_start = int(m.group(1))
            o_cnt = int(m.group(2)) if m.group(2) is not None else 1
            n_cnt = int(m.group(4)) if m.group(4) is not None else 1
            if o_start < 1 or text[o_start - 1:o_start - 1 + len(old)] != old:
                diag["reason"] = "header_position_mismatch"
                return None, diag
            counts_ok = (o_cnt == len(old) and n_cnt == len(new))
        else:
            diag["bare_headers"] += 1
            counts_ok = False
            if len(occ) == 0:
                diag["reason"] = "context_not_found"
                return None, diag
            if len(occ) > 1:
                diag["reason"] = "context_ambiguous"
                return None, diag
            o_start = occ[0] + 1
        infos.append({"h_idx": h_idx, "b0": b0, "b1": b1, "body": body,
                      "old": old, "new": new, "path": path, "text": text,
                      "o_start": o_start, "counts_ok": counts_ok,
                      "valid_header": bool(m)})
    # Old ranges per file, for context-overlap limits.
    ranges = collections.defaultdict(list)
    for info in infos:
        ranges[info["path"]].append(
            (info["o_start"], info["o_start"] + len(info["old"]) - 1))
    delta_by_file = collections.defaultdict(int)
    out = []
    pos = 0
    for info in infos:
        out.extend(lines[pos:info["h_idx"]])
        body, text, o_start = info["body"], info["text"], info["o_start"]
        o_end = o_start + len(info["old"]) - 1
        lead = trail = []
        first = next((b for b in body if not b.startswith("\\")), "")
        last = next((b for b in reversed(body)
                     if not b.startswith("\\")), "")
        if first[:1] in ("+", "-") and o_start > 1:
            room = o_start - 1
            for a, b in ranges[info["path"]]:
                if b < o_start:
                    room = min(room, o_start - b - 1)
            n = min(3, room)
            lead = [" " + t for t in text[o_start - 1 - n:o_start - 1]]
        if last[:1] in ("+", "-") and o_end < len(text):
            room = len(text) - o_end
            for a, b in ranges[info["path"]]:
                if a > o_end:
                    room = min(room, a - o_end - 1)
            n = min(3, room)
            trail = [" " + t for t in text[o_end:o_end + n]]
        added = len(lead) + len(trail)
        diag["context_lines_added"] += added
        if added:
            diag["flags"].append("context_completed")
        new_o_start = o_start - len(lead)
        n_start = new_o_start + delta_by_file[info["path"]]
        header = (f"@@ -{new_o_start},{len(info['old']) + added} "
                  f"+{n_start},{len(info['new']) + added} @@")
        if info["valid_header"] and info["counts_ok"] and not added:
            out.append(lines[info["h_idx"]])  # untouched
        else:
            out.append(header)
            diag["headers_changed"] += 1
            if info["valid_header"] and not info["counts_ok"]:
                diag["flags"].append("counts_recomputed")
        out.extend(lead)
        out.extend(body)
        out.extend(trail)
        delta_by_file[info["path"]] += len(info["new"]) - len(info["old"])
        pos = info["b1"]
    out.extend(lines[pos:])
    return "\n".join(out) + "\n", diag

def git_apply(diff, cwd, *extra):
    """git apply with repo discovery ceilinged at cwd's parent.

    Extract/temp dirs live inside this repository; without the
    ceiling git discovers the enclosing repo, treats patch paths
    as outside the cwd prefix, prints "Skipped patch" and exits
    0 — a spurious applies=True (found cycle 28; it invalidated
    the cycle-26/27 repaired-applies *verification*, though the
    loose repair only produced a diff when its context matched
    exactly, so the patches themselves still had to be rechecked
    here). A skip is a harness error, never an apply."""
    env = dict(os.environ,
               GIT_CEILING_DIRECTORIES=str(Path(cwd).resolve().parent))
    p = subprocess.run(["git", "apply", "-v", *extra, "-"], input=diff,
                       capture_output=True, text=True, cwd=cwd, env=env)
    if "Skipped patch" in p.stderr:
        return False, "harness_skip: " + p.stderr.strip()[:200]
    return p.returncode == 0, p.stderr.strip()[:200]


def git_apply_check(diff, cwd):
    return git_apply(diff, cwd, "--check")


def diff_files(diff):
    files = []
    for m in re.finditer(r"^\+\+\+ b/(.+)$", diff, re.M):
        f = m.group(1).strip()
        if f != "/dev/null" and f not in files:
            files.append(f)
    return files

def main():
    results_path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "patch_results.jsonl"
    subset = {json.loads(l)["instance_id"]: json.loads(l)
              for l in open(HERE / "subset.jsonl")}
    gold = json.load(open(HERE / "gold.json"))
    rows = [json.loads(l) for l in open(results_path)]
    # last row wins per (id, condition) with non-empty answer
    best = {}
    for r in rows:
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    scored = []
    for (iid, cond), r in sorted(best.items()):
        inst = subset[iid]
        diff = extract_diff(r["answer"])
        rec = {"id": iid, "condition": cond, "repo": inst["repo"],
               "has_diff": diff is not None, "applies": False,
               "applies_repaired": False, "applies_strict": False,
               "strict_reason": None,
               "touches_gold": False, "only_gold": False, "files": []}
        if diff:
            rec["files"] = diff_files(diff)
            gf = set(gold[iid])
            rec["touches_gold"] = bool(gf & set(rec["files"]))
            rec["only_gold"] = bool(rec["files"]) and set(rec["files"]) <= gf
            # fresh extract of full tree at base_commit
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
            # GIT_CEILING_DIRECTORIES: extracts live inside this
            # repo; without it git discovers the enclosing repo,
            # skips patch paths outside the cwd prefix and exits
            # 0 (spurious applies; found cycle 28, SPEC §12.28).
            env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(TMP))
            p = subprocess.run(["git", "apply", "--check", "-v", "-"],
                               input=diff, capture_output=True, text=True,
                               cwd=src, env=env)
            rec["applies"] = p.returncode == 0 and "Skipped patch" not in p.stderr
            if not rec["applies"]:
                rec["apply_err"] = p.stderr.strip()[:200]
                repaired = repair_diff(diff, src)
                if repaired is not None:
                    p2 = subprocess.run(
                        ["git", "apply", "--check", "-v", "-"], input=repaired,
                        capture_output=True, text=True, cwd=src, env=env)
                    rec["applies_repaired"] = (p2.returncode == 0
                                               and "Skipped patch" not in p2.stderr)
            else:
                rec["applies_repaired"] = True
            # Adopted strict repair stage (§12.28), identical
            # for every condition; rejection = not-applies.
            strict, diag = strict_repair(diff, src)
            rec["strict_diag"] = diag
            if strict is not None:
                rec["applies_strict"] = git_apply_check(strict, src)[0]
                rec["strict_reason"] = (None if rec["applies_strict"]
                                        else "strict_repaired_apply_fail")
            else:
                rec["strict_reason"] = diag["reason"]
        scored.append(rec)
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "patch_scores.jsonl"
    with open(out_path, "w") as f:
        for s in scored:
            f.write(json.dumps(s) + "\n")
    order = ["none", "raw1000", "bm25-facts1000", "babelea1000-code",
             "hybrid1000", "babelea1000-code-pin", "hybrid-pin1000"]
    present = {s["condition"] for s in scored}
    conds = [c for c in order if c in present] + \
        sorted(present - set(order))
    print(f"scored={len(scored)}")
    print(f"{'condition':22s} {'n':>3s} {'diff':>5s} {'applies':>8s} "
          f"{'rep':>4s} {'gold':>5s} {'only_gold':>10s} {'apply+gold':>11s} "
          f"{'rep+gold':>9s} {'strict':>7s} {'strict+gold':>12s}")
    for cond in conds:
        rs = [s for s in scored if s["condition"] == cond]
        print(f"{cond:22s} {len(rs):3d} {sum(s['has_diff'] for s in rs):5d} "
              f"{sum(s['applies'] for s in rs):8d} "
              f"{sum(s['applies_repaired'] for s in rs):4d} "
              f"{sum(s['touches_gold'] for s in rs):5d} "
              f"{sum(s['only_gold'] for s in rs):10d} "
              f"{sum(s['applies'] and s['touches_gold'] for s in rs):11d} "
              f"{sum(s['applies_repaired'] and s['touches_gold'] for s in rs):9d} "
              f"{sum(s['applies_strict'] for s in rs):7d} "
              f"{sum(s['applies_strict'] and s['touches_gold'] for s in rs):12d}")
    # paired apply+gold vs raw, complete instances only
    by = {(s["id"], s["condition"]): s for s in scored}
    complete = [i for i in subset if all((i, c) in by for c in conds)]
    print(f"paired-complete instances={len(complete)} "
          f"(conditions: {', '.join(conds)})")
    for cond in [c for c in conds if c != "raw1000"] if "raw1000" in conds else []:
        win = loss = tie = 0
        for i in complete:
            a = by[(i, cond)]["applies"] and by[(i, cond)]["touches_gold"]
            b = by[(i, "raw1000")]["applies"] and by[(i, "raw1000")]["touches_gold"]
            if a and not b:
                win += 1
            elif b and not a:
                loss += 1
            else:
                tie += 1
        print(f"paired {cond} vs raw1000 apply+gold: win {win} loss {loss} tie {tie}")

if __name__ == "__main__":
    main()
