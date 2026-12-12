"""Merge raw + Babelea packs into reader prompts (identical template
for every evidence condition; Babelea evidence is the canonical
delimiter-joined serialization, raw evidence is newline-joined
title-prefixed sentences)."""
import json
from pathlib import Path

HERE = Path(__file__).parent
INSTR = ("Answer using only the evidence below. "
         "Reply with only the answer, nothing else.")
sample = [json.loads(l) for l in open(HERE / "sample.jsonl")]
question = {r["id"]: r["question"] for r in sample}
order = {r["id"]: i for i, r in enumerate(sample)}
CONDS = ["none", "raw250", "raw500", "babelea250", "babelea500",
         "babelea250-nobridge"]

rows = []
for name in ["raw_packs.jsonl", "babelea_packs.jsonl"]:
    for l in open(HERE / name):
        r = json.loads(l)
        if r["condition"] not in CONDS:
            continue
        if "prompt" not in r:
            r["prompt"] = (f"{INSTR}\n\nEvidence:\n{r.pop('evidence')}\n\n"
                           f"Question: {question[r['id']]}\nAnswer:")
        else:
            r.pop("evidence", None)
        rows.append(r)
rows.sort(key=lambda r: (order[r["id"]], CONDS.index(r["condition"])))
assert len(rows) == len(sample) * len(CONDS), len(rows)
with open(HERE / "prompts.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
# pilot: first 8 questions, all conditions
pilot_ids = {r["id"] for r in sample[:8]}
with open(HERE / "prompts_pilot.jsonl", "w") as f:
    for r in rows:
        if r["id"] in pilot_ids:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"prompts={len(rows)} pilot={8*len(CONDS)}")
