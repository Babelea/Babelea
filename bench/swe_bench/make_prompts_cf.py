"""cf_r450 freeze preparation (cycle 67, SPEC 12.67).

Prices the cycle-29 adopted fill (complete-first, reserve
450/1000, cap 150, anchor beam 2000) against the completed
tiered headline hybrid-pin arm. Evidence packs were prepared
in cycle 29 (hybrid_cf_packs.jsonl, condition
hybrid-cf_r4501000, 40 packs); this script only wraps them
in the identical TEMPLATE_NEXT prompt used by the tiered
freeze and verifies, byte for byte, that re-wrapping the
hybrid-pin evidence reproduces the tiered freeze's
hybrid-pin1000 prompts -- so the existing pin results
(40/40, EMPTY rows retained as recorded failures) are the
paired control and only the 40 cf rows need reader quota.
Instance order follows the tiered headline order. Reader is
gpt-oss-20b via run_patch_reader_on_pi.py (reasoning_effort
low, temperature 0), launched only after the running tiered
auxiliary tier no longer competes for quota; this script
does not launch anything.

Gold/test patches and FAIL_TO_PASS lists are never read.
Scoring after generation: score_patches.py (raw / repaired /
strict applies, gold contact from diff-header paths only),
then cycle44_resolved.py for strict-applied rows
(FAIL_TO_PASS only, PASS_TO_PASS unchecked, stated wherever
reported).

Writes patch_prompts_cf.jsonl (40 rows, gitignored like the
other prompt freezes) and prints verification counts.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).parent

# Verbatim copy of make_prompts.TEMPLATE (importing it pulls
# score.py -> tiktoken, unavailable in the system python);
# the pin-prompt replication gate below proves the copy.
TEMPLATE = """You are fixing a bug in a Python repository. Below is the issue report{evidence_intro}.

<issue>
{issue}
</issue>
{evidence_block}
Write a patch that fixes the issue. Output ONLY a unified diff in git diff format, paths relative to the repository root, with proper hunk headers and enough exact context lines to apply cleanly, like:

diff --git a/path/to/file.py b/path/to/file.py
--- a/path/to/file.py
+++ b/path/to/file.py
@@ -10,7 +10,7 @@ def example():
     unchanged context line
-    old line
+    new line
     unchanged context line

Do not output any explanation."""

TEMPLATE_NEXT = TEMPLATE.replace(
    "Do not output any explanation.",
    "Every hunk header MUST include line numbers and counts, "
    "exactly like @@ -10,7 +10,7 @@ above; a bare @@ header "
    "will not apply. Do not output any explanation.")


def wrap(issue, evidence):
    return TEMPLATE_NEXT.format(
        issue=issue,
        evidence_intro=" and retrieved evidence from the codebase",
        evidence_block=f"\n<evidence>\n{evidence}\n</evidence>\n")


def main():
    subset = {s["instance_id"]: s for s in
              (json.loads(l) for l in open(HERE / "subset.jsonl"))}
    tiered = [json.loads(l) for l in
              open(HERE / "patch_prompts_next_tiered.jsonl")]
    pin_prompts = {r["id"]: r["prompt"] for r in tiered
                   if r["condition"] == "hybrid-pin1000"}
    order = [r["id"] for r in tiered
             if r["condition"] == "hybrid-pin1000"]
    assert len(order) == 40 and len(set(order)) == 40
    assert set(order) == set(subset)
    pin_ev = {r["id"]: r for r in
              (json.loads(l) for l in
               open(HERE / "hybrid_pin_packs.jsonl"))}
    cf_ev = {r["id"]: r for r in
             (json.loads(l) for l in
              open(HERE / "hybrid_cf_packs.jsonl"))}
    assert set(pin_ev) == set(order) and set(cf_ev) == set(order)
    assert all(r["condition"] == "hybrid-cf_r4501000"
               for r in cf_ev.values())
    # Control-arm replication gate: re-wrapped pin prompts must
    # equal the tiered freeze prompts byte for byte.
    identical = sum(
        wrap(subset[i]["problem_statement"],
             pin_ev[i]["evidence"]) == pin_prompts[i]
        for i in order)
    assert identical == 40, identical
    rows = []
    for iid in order:
        rows.append({
            "id": iid,
            "condition": "hybrid-cf_r4501000",
            "prompt": wrap(subset[iid]["problem_statement"],
                           cf_ev[iid]["evidence"]),
        })
    out = HERE / "patch_prompts_cf.jsonl"
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    cf_tok = [cf_ev[i].get("tokens") for i in order]
    pin_tok = [pin_ev[i].get("tokens") for i in order]
    print(f"rows={len(rows)} pin_prompt_replication={identical}/40")
    print(f"cf evidence tokens: present={sum(t is not None for t in cf_tok)}"
          f" mean={sum(t for t in cf_tok if t) / max(1, sum(t is not None for t in cf_tok)):.1f}")
    print(f"pin evidence tokens: present={sum(t is not None for t in pin_tok)}"
          f" mean={sum(t for t in pin_tok if t) / max(1, sum(t is not None for t in pin_tok)):.1f}")
    print(f"patch_prompts_cf.jsonl sha256={digest}")


if __name__ == "__main__":
    main()
