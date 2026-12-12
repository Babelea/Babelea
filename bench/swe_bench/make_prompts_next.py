"""Next patch-prompt freeze preparation (cycle 26, SPEC §12.26).

Not run against the reader yet; the frozen 200-row run
(patch_prompts.jsonl, cycle 24) is untouched. This prepares the
successor freeze so it can start the moment quota allows:

Conditions (1000-token evidence, priority order per instance so
a quota-truncated run completes the headline pair first):
  hybrid-pin1000  cycle-25 hybrid with pin facts as facts part
                  (pack-level any 34/40, srcAny 31/40, §12.25)
  hybrid1000      frozen cycle-24 hybrid evidence
  babelea1000-code-pin  pin fact pack (cycle-25 base1000-code-pin)
  raw1000         BM25 raw code units (same as cycle 23/24)
Dropped from the frozen set: none (weakest information per
quota token) and bm25-facts1000 (pack-level dominated by the
code/hybrid conditions). At the measured ~4.2k tokens/call
(cycle 26 readout) 160 rows is ~670k tokens vs ~840k for 200.

Template change vs the frozen run, stated: an explicit
hunk-header requirement line. In the first 6 frozen rows,
5 diffs used bare `@@` headers and none applied; the example
alone did not carry the format for gpt-oss-20b. This breaks
strict template comparability with the frozen run and is the
reason the successor is a new freeze, not an append.

Instance blocks shuffled Random(23), same order as the frozen
run. Gold/test patches and FAIL_TO_PASS lists are never read.

Writes hybrid_pin_packs.jsonl (evidence) and
patch_prompts_next.jsonl (160 rows).
"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from hybrid import hybrid_evidence, load, ntok  # noqa: E402
from make_prompts import TEMPLATE  # noqa: E402
from score import bm25_pick, bm25_rank  # noqa: E402

TEMPLATE_NEXT = TEMPLATE.replace(
    "Do not output any explanation.",
    "Every hunk header MUST include line numbers and counts, "
    "exactly like @@ -10,7 +10,7 @@ above; a bare @@ header "
    "will not apply. Do not output any explanation.")


def hybrid_pin_evidence(inst):
    """Cycle-25 hybrid-pin construction: pin facts (cap 250) as
    the facts part, anchor beam and source fill unchanged."""
    iid = inst["instance_id"]
    packs, units, edges, _facts = load(iid)
    title = {}
    for l in open(HERE / "instances" / iid / "facts.tsv"):
        f = l.rstrip("\n").split("\t")
        if len(f) >= 3:
            title.setdefault(f[2], f[1])
    pin_lines = []
    for l in open(HERE / "cycle25" / iid / "pin.tsv"):
        budget, stmt = l.rstrip("\n").split("\t", 1)
        if budget == "1000":
            pin_lines.append(f"{title[stmt]}: {stmt}")
    packs = dict(packs)
    packs["babelea250-code"] = {
        "pack_text": "\n".join(pin_lines),
        "pack_tokens": sum(ntok(x) for x in pin_lines)}
    evidence, _picked, used = hybrid_evidence(inst, packs, units, edges)
    return evidence, used


def main():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    random.Random(23).shuffle(subset)
    hybrid = {json.loads(l)["id"]: json.loads(l)["evidence"]
              for l in open(HERE / "hybrid_packs.jsonl")}
    rows, hp_rows = [], []
    for inst in subset:
        iid = inst["instance_id"]
        d = HERE / "instances" / iid
        units = [json.loads(l) for l in open(d / "units.jsonl")]
        unit_texts = [f"{u['file']}: {u['text']}" for u in units]
        picked, _ = bm25_pick(
            bm25_rank(unit_texts, inst["problem_statement"]), 1000)
        raw_ev = "\n".join(unit_texts[i] for i in picked)
        code_pin_ev = None
        for l in open(HERE / "cycle25" / iid / "packs_base.jsonl"):
            p = json.loads(l)
            if p["condition"] == "base1000-code-pin":
                code_pin_ev = p["pack_text"]
        assert code_pin_ev is not None
        hp_ev, hp_tok = hybrid_pin_evidence(inst)
        hp_rows.append({"id": iid, "condition": "hybrid-pin1000",
                        "evidence": hp_ev, "tokens": hp_tok})
        for cond, ev in [("hybrid-pin1000", hp_ev),
                         ("hybrid1000", hybrid[iid]),
                         ("babelea1000-code-pin", code_pin_ev),
                         ("raw1000", raw_ev)]:
            prompt = TEMPLATE_NEXT.format(
                issue=inst["problem_statement"],
                evidence_intro=" and retrieved evidence from the codebase",
                evidence_block=f"\n<evidence>\n{ev}\n</evidence>\n")
            rows.append({"id": iid, "condition": cond, "prompt": prompt})
        print(iid, "done", flush=True)
    with open(HERE / "hybrid_pin_packs.jsonl", "w") as f:
        for r in hp_rows:
            f.write(json.dumps(r) + "\n")
    with open(HERE / "patch_prompts_next.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"rows={len(rows)} hybrid_pin_evidence={len(hp_rows)}")


if __name__ == "__main__":
    main()
