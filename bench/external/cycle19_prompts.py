"""Cycle 19 reader prompts: budget sweep x corpus scale.

Identical template to cycles 15-17. Condition naming as in
cycle19_pack_diag.py. Three prompt files by reader allocation:
  prompts_cycle19_allam.jsonl    main frozen reader, full factorial
  prompts_cycle19_gptoss120b.jsonl strong-reader key cells
  prompts_cycle19_qwen27b.jsonl  few-10B reasoning key cells
Key cells first within each file so a quota stop leaves complete
conditions. Reused frozen results (not in these files): allam
none/raw250/raw500 small (cycle 15), gpt-oss-120b none/raw250 small
and babelea250/500 cycle-17 packs.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
INSTR = ("Answer using only the evidence below. "
         "Reply with only the answer, nothing else.")
sample = [json.loads(l) for l in open(HERE / "sample.jsonl")]
question = {r["id"]: r["question"] for r in sample}
order = {r["id"]: i for i, r in enumerate(sample)}


def load(name, rename):
    out = {}
    for r in map(json.loads, open(HERE / name)):
        c = rename.get(r["condition"])
        if not c:
            continue
        if "prompt" not in r:
            r["prompt"] = (f"{INSTR}\n\nEvidence:\n{r['evidence']}\n\n"
                           f"Question: {question[r['id']]}\nAnswer:")
        r = {k: r[k] for k in ("id", "category", "condition", "gold",
                               "pack_facts", "pack_tokens", "pack_texts",
                               "prompt") if k in r}
        r["condition"] = c
        out[(r["id"], c)] = r
    return out


pool = {}
pool.update(load("raw_packs_cycle19.jsonl",
                 {f"raw{b}": f"raw{b}" for b in (100, 250, 500)}))
pool.update(load("raw_packs_cycle19_large.jsonl",
                 {f"raw{b}-large": f"raw{b}-large" for b in (100, 250, 500)}))
pool.update(load("babelea_packs_cycle19.jsonl",
                 {f"babelea{b}": f"babelea{b}" for b in (100, 250, 500)}))
pool.update(load("babelea_packs_cycle19_c15config.jsonl",
                 {f"babelea{b}-notitle": f"babelea-c15{b}"
                  for b in (100, 250, 500)}))
pool.update(load("babelea_packs_cycle19_large.jsonl",
                 {f"babelea{b}": f"babelea{b}-large" for b in (100, 250, 500)}))
pool.update(load("babelea_packs_cycle19_large_c15config.jsonl",
                 {f"babelea{b}-notitle": f"babelea-c15{b}-large"
                  for b in (100, 250, 500)}))

FILES = {
    "prompts_cycle19_allam.jsonl": [
        "raw100", "babelea100", "babelea250", "babelea500",
        "babelea-c15250",
        "raw250-large", "babelea250-large",
        "raw100-large", "babelea100-large",
        "raw500-large", "babelea500-large",
        "babelea-c15250-large",
    ],
    "prompts_cycle19_gptoss120b.jsonl": [
        "raw250-large", "babelea250-large",
        "raw100", "babelea100",
        "babelea-c15250",
        "raw100-large", "babelea100-large",
        "babelea250",
    ],
    "prompts_cycle19_qwen27b.jsonl": [
        "raw250-large", "babelea250-large",
        "raw100", "babelea100",
    ],
}

for name, conds in FILES.items():
    rows = []
    for c in conds:
        sel = [pool[(r["id"], c)] for r in sample]
        assert len(sel) == 100, (name, c, len(sel))
        rows += sel
    with open(HERE / name, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(name, len(rows), conds)
