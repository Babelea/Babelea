"""Cycle 23/24 patch-generation prompts (SPEC §12.23, §12.24).

Conditions at equal 1000-token evidence budget, same template:
none / raw1000 (BM25 raw code units) / bm25-facts1000 /
babelea1000-code / hybrid1000 (cycle 24 facts+source pack,
hybrid.py). Evidence is the localization pack text; the
query side only (issue + pack) enters the prompt. Gold files,
gold/test patches, and FAIL_TO_PASS lists are never read here.
Rows are instance-major (all 5 conditions per instance) with
instance blocks shuffled Random(23), so a quota-truncated run
still yields a paired-complete random subset.
"""
import json, random, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score import bm25_rank, bm25_pick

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

def main():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    random.Random(23).shuffle(subset)
    hybrid = {json.loads(l)["id"]: json.loads(l)["evidence"]
              for l in open(HERE / "hybrid_packs.jsonl")}
    rows = []
    for inst in subset:
        iid = inst["instance_id"]
        d = HERE / "instances" / iid
        units = [json.loads(l) for l in open(d / "units.jsonl")]
        unit_texts = [f"{u['file']}: {u['text']}" for u in units]
        facts = [f"{f[1]}: {f[2]}" for f in
                 (l.rstrip("\n").split("\t") for l in open(d / "facts.tsv"))
                 if len(f) >= 3]
        picked, _ = bm25_pick(bm25_rank(unit_texts, inst["problem_statement"]), 1000)
        raw_ev = "\n".join(unit_texts[i] for i in picked)
        picked, _ = bm25_pick(bm25_rank(facts, inst["problem_statement"]), 1000)
        facts_ev = "\n".join(facts[i] for i in picked)
        code_ev = None
        for l in open(d / "packs.jsonl"):
            p = json.loads(l)
            if p["condition"] == "babelea1000-code":
                code_ev = p["pack_text"]
        assert code_ev is not None
        for cond, ev in [("none", None), ("raw1000", raw_ev),
                         ("bm25-facts1000", facts_ev),
                         ("babelea1000-code", code_ev),
                         ("hybrid1000", hybrid[iid])]:
            if ev is None:
                prompt = TEMPLATE.format(
                    issue=inst["problem_statement"], evidence_intro="",
                    evidence_block="")
            else:
                prompt = TEMPLATE.format(
                    issue=inst["problem_statement"],
                    evidence_intro=" and retrieved evidence from the codebase",
                    evidence_block=f"\n<evidence>\n{ev}\n</evidence>\n")
            rows.append({"id": iid, "condition": cond, "prompt": prompt})
        print(iid, "done", flush=True)
    with open(HERE / "patch_prompts.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"rows={len(rows)}")

if __name__ == "__main__":
    main()
