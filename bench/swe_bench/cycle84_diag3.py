#!/usr/bin/env python3
"""Cycle 84 repair4 shape diagnosis, third census (SPEC 12.84).

context_align: the old side aligns to a contiguous file
window at one offset where every '-' line matches the file
exactly and k context lines match at their relative offsets;
the non-matching context lines (reader misquotes in place)
are dropped / replaced by the file lines. This is the dual
of drop_k_context (reader inserted extra context lines, so
the remainder is contiguous only after removal). Census
reports, per stuck first failing hunk, the best and
second-best offsets by matched context count under the
all-minus-match constraint (pure additions: no constraint),
with matched/total context and minus counts.
"""
import collections, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, parse_hunks, classify_body
from cycle83_repair3 import occurrences
from cycle84_diag import stuck_lines
TMP = HERE / ".tmp_eval"

def main():
    rows = [json.loads(l) for l in open(HERE / "patch_results_next.jsonl")]
    best = {(r["id"], r["condition"]): r for r in rows if r.get("answer")}
    out = []
    for (iid, cond), r in sorted(best.items()):
        diff = extract_diff(r["answer"])
        if not diff:
            continue
        src = TMP / iid
        lines = stuck_lines(diff, src)
        if not lines:
            continue
        for h_idx, b0, b1, cur, prev in parse_hunks(lines):
            body = lines[b0:b1]
            old, new, plus, minus, flags, err = classify_body(body)
            if err or not cur or cur == "/dev/null" or not old:
                break
            path = cur[2:] if cur.startswith(("a/", "b/")) else cur
            target = src / path
            if not target.is_file():
                break
            text = target.read_text(errors="replace").splitlines()
            if len(occurrences(text, old)) >= 1:
                if len(occurrences(text, old)) == 1:
                    continue
                break
            kinds = []
            oi = 0
            for b in body:
                if b[:1] in (" ", "-") or b == "":
                    kinds.append("-" if b[:1] == "-" else " ")
                    oi += 1
            ctx_total = kinds.count(" ")
            scored = []
            for off in range(0, len(text) - len(old) + 1):
                if any(kinds[j] == "-" and text[off + j] != old[j]
                       for j in range(len(old))):
                    continue
                matched = sum(1 for j in range(len(old))
                              if kinds[j] == " " and old[j].strip()
                              and text[off + j] == old[j])
                scored.append((matched, off))
            if not scored:
                out.append((iid, cond, path, f"no_offset_all_minus_match minus={len(minus)} ctx={ctx_total}"))
                break
            scored.sort(reverse=True)
            best_m, best_off = scored[0]
            second = scored[1][0] if len(scored) > 1 else -1
            n_best = sum(1 for m, _ in scored if m == best_m)
            out.append((iid, cond, path,
                        f"align best_ctx={best_m}/{ctx_total} second={second} "
                        f"n_best={n_best} minus={len(minus)} off={best_off}"))
            break
    hits = [o for o in out if "align best_ctx=" in o[3]
            and int(o[3].split("best_ctx=")[1].split("/")[0]) >= 2
            and "n_best=1" in o[3]]
    print(f"align candidates (best_ctx>=2, unique best): {len(hits)}")
    for o in hits:
        print(" HIT", o)
    print(f"no-offset rows: {sum(1 for o in out if 'no_offset' in o[3])}")
    rest = [o for o in out if o not in hits]
    for o in rest:
        print("    ", o)

if __name__ == "__main__":
    main()
