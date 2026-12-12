"""Cycle 23 SWE-bench subset preparation (SPEC §12.23).

Reads the SWE-bench Verified parquet downloaded from Hugging Face
(princeton-nlp/SWE-bench_Verified, data/test-00000-of-00001.parquet).

Leakage discipline: the gold patch / test patch / FAIL_TO_PASS /
PASS_TO_PASS columns are NEVER written to any output, never ingested
into a corpus, and never shown to any condition. The only thing
derived from the gold patch is the list of file paths in its diff
headers, written to gold.json (scoring side only) for localization
recall. subset.jsonl (query side) carries instance_id, repo,
base_commit, version, difficulty, problem_statement only. hints_text
is excluded: the query is the issue text alone.

Subset: n=40, stratified by repository proportional to Verified
counts (largest remainder, minimum 1 per repo), deterministic
Random(23) shuffle within repo over instance_id-sorted rows.
Instances whose gold files are all test files are skipped (the
corpus excludes tests/, so they are unreachable by construction)
and replaced by the next shuffled instance of the same repo.
"""
import json, math, random, re
from pathlib import Path
import pyarrow.parquet as pq

HERE = Path(__file__).parent
N = 40
SEED = 23

t = pq.read_table(HERE / "data" / "verified.parquet")
rows = t.to_pylist()
assert len(rows) == 500

def gold_files(patch):
    files = []
    for m in re.finditer(r"^diff --git a/(.+?) b/(.+)$", patch, re.M):
        f = m.group(2)
        if f not in files:
            files.append(f)
    return files

def is_test(f):
    parts = f.split("/")
    return ("tests" in parts or "test" in parts
            or parts[-1].startswith("test_") or parts[-1].endswith("_test.py")
            or parts[-1] == "conftest.py")

by_repo = {}
for r in rows:
    by_repo.setdefault(r["repo"], []).append(r)
for v in by_repo.values():
    v.sort(key=lambda r: r["instance_id"])

# proportional allocation, largest remainder, min 1
quota = {repo: N * len(v) / len(rows) for repo, v in by_repo.items()}
alloc = {repo: max(1, math.floor(q)) for repo, q in quota.items()}
while sum(alloc.values()) > N:
    repo = max((r for r in alloc if alloc[r] > 1),
               key=lambda r: alloc[r] - quota[r])
    alloc[repo] -= 1
while sum(alloc.values()) < N:
    repo = max(alloc, key=lambda r: quota[r] - alloc[r])
    alloc[repo] += 1

rng = random.Random(SEED)
subset, gold, skipped = [], {}, []
for repo in sorted(by_repo):
    pool = by_repo[repo][:]
    rng.shuffle(pool)
    picked = 0
    for r in pool:
        if picked >= alloc[repo]:
            break
        gf = gold_files(r["patch"])
        if not gf or all(is_test(f) for f in gf):
            skipped.append((r["instance_id"], gf))
            continue
        subset.append({
            "instance_id": r["instance_id"], "repo": repo,
            "base_commit": r["base_commit"], "version": r["version"],
            "difficulty": r["difficulty"],
            "problem_statement": r["problem_statement"],
        })
        gold[r["instance_id"]] = gf
        picked += 1
    assert picked == alloc[repo], (repo, picked, alloc[repo])

assert len(subset) == N
with open(HERE / "subset.jsonl", "w") as f:
    for s in subset:
        f.write(json.dumps(s) + "\n")
with open(HERE / "gold.json", "w") as f:
    json.dump(gold, f, indent=1, sort_keys=True)

import collections
print("alloc:", dict(sorted(alloc.items())))
print("skipped (gold all-test or empty):", skipped)
print("gold file count dist:", collections.Counter(len(v) for v in gold.values()))
print("gold non-test files total:", sum(1 for v in gold.values() for f in v if not is_test(f)),
      "test files in gold:", sum(1 for v in gold.values() for f in v if is_test(f)))
lens = sorted(len(s["problem_statement"]) for s in subset)
print(f"issue chars min/med/max: {lens[0]}/{lens[len(lens)//2]}/{lens[-1]}")
print("difficulty:", collections.Counter(s["difficulty"] for s in subset))
