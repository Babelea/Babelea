#!/usr/bin/env python3
"""Cycle 84 validator-retry + exact-replacement prompt freeze
(SPEC 12.84). Supersedes the cycle-83 freeze (41 rows,
paired-13 at freeze time, generation never started): subset
is now paired-complete instances (18 at final freeze) whose
repair4 form does
not apply. Retry feedback is mechanical only: reason code,
offending path, and for CONTEXT_NOT_FOUND the quoted old
lines that do not occur in the named file (validator output
from reader diff + base tree; no gold/test information, no
alternative path suggested). Exact-replacement prompts are
the cycle-83 form (FILE/OLD/NEW/END, OLD with >=2 exact
context lines) on the same subset. Generation remains
quota-gated behind raw1000 (18 rows left at final freeze, Pi
runner in 429 patient sleep). Reader contract unchanged:
gpt-oss-20b, reasoning_effort low, temperature 0, max 2
retries, EMPTY retained, all attempts recorded.
"""
import collections, hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body, strict_repair
from cycle82_validator import REASON_FEEDBACK
from cycle83_retry_prep import EXACT_TAIL, reason_for
TMP = HERE / ".tmp_eval"

def nonoccurring_lines(answer, src, path):
    diff = extract_diff(answer)
    if not diff or not path:
        return []
    target = Path(src) / path
    if not target.is_file():
        return []
    text = set(target.read_text(errors="replace").splitlines())
    lines = [l for l in diff.splitlines()
             if l.strip() not in ("*** End of File ***", "*** End of File",
                                  "*** End Patch")]
    for h_idx, b0, b1, cur, prev in parse_hunks(lines):
        cur_path = cur[2:] if cur and cur.startswith(("a/", "b/")) else cur
        if cur_path != path:
            continue
        old, new, plus, minus, flags, err = classify_body(lines[b0:b1])
        if err or not old:
            continue
        missing = [s for s in old if s.strip() and s not in text]
        if missing:
            return missing[:8]
    return []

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
    repair4 = {(json.loads(l)["id"], json.loads(l)["condition"]): json.loads(l)
               for l in open(HERE / "cycle84_repair4_results.jsonl")}
    retry_rows, exact_rows = [], []
    reasons = collections.Counter()
    for iid in paired:
        for cond in conds:
            if repair4[(iid, cond)]["repair4"]:
                continue
            answer = best[(iid, cond)]["answer"]
            reason, detail = reason_for(answer, TMP / iid)
            reasons[(cond, reason)] += 1
            fb = REASON_FEEDBACK.get(reason, reason)
            where = f" (file: {detail['path']})" if detail.get("path") else ""
            extra = ""
            if reason == "CONTEXT_NOT_FOUND":
                missing = nonoccurring_lines(answer, TMP / iid,
                                             detail.get("path"))
                if missing:
                    extra = (" These quoted lines do not occur in that "
                             "file: " + " | ".join(
                                 m.strip()[:120] for m in missing) + ".")
            retry_prompt = (prompts[(iid, cond)]
                            + f"\n\nYour previous patch failed mechanical "
                              f"validation: {reason}{where}. {fb}{extra} "
                              f"Output ONLY a corrected unified diff with "
                              f"exact context lines copied from the evidence.")
            retry_rows.append({"id": iid, "condition": cond,
                               "reason": reason, "prompt": retry_prompt})
            base = prompts[(iid, cond)]
            cut = base.rfind("\nWrite a patch that fixes the issue.")
            exact_rows.append({"id": iid, "condition": cond,
                               "prompt": base[:cut] + EXACT_TAIL})
    for name, rows in (("patch_prompts_retry84.jsonl", retry_rows),
                       ("patch_prompts_exact84.jsonl", exact_rows)):
        with open(HERE / name, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        sha = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        print(name, len(rows), "rows sha256", sha)
    print("paired-complete", len(paired), paired)
    for k, v in sorted(reasons.items()):
        print(k, v)
    print("reason totals", dict(collections.Counter(
        r["reason"] for r in retry_rows)))
    print("est tokens retry", sum(len(r["prompt"]) // 3 + 1600
                                  for r in retry_rows))

if __name__ == "__main__":
    main()
