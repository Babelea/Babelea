"""Generate graph validation localization tasks for the http
corpus (cycle 22, SPEC §12.22) from its atomized facts:
caller-named tasks from resolved call edges, named tasks from
symbols, symptom tasks from purpose (docstring) facts with the
symbol name stripped. Deterministic (Random(22)).

Graph-generated validation, not issue realism: a caller task's
gold edge exists in the fact set by construction, so absolute
recall is inflated for the fact representation. What it
validates is the pack configuration and the BM25 comparison on
a corpus the configuration was not tuned on.

Usage: gen_validation.py <bench_dir>  (reads facts.tsv/units.jsonl,
writes tasks.tsv in the same directory)
"""
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(sys.argv[1])
facts = [l.rstrip("\n").split("\t") for l in open(HERE / "facts.tsv")]
units = [json.loads(l) for l in open(HERE / "units.jsonl")]
sym_file = {}
for u in units:
    sym_file.setdefault(u["symbol"], u["file"])

edges, purposes = [], []
for kind, _title, stmt, *_ in facts:
    m = re.match(r"([\w:]+) calls ([\w:]+)\.$", stmt)
    if m and m.group(1) in sym_file and m.group(2) in sym_file:
        edges.append((m.group(1), m.group(2)))
    m = re.match(r"([\w:]+) purpose: (.+)\.$", stmt)
    if m and m.group(1) in sym_file and len(m.group(2)) >= 40:
        purposes.append((m.group(1), m.group(2)))

rng = random.Random(22)
rng.shuffle(edges)
rng.shuffle(purposes)
symbols = sorted(sym_file)
rng.shuffle(symbols)

rows, seen = [], set()
for caller, callee in edges:
    if callee in seen or caller == callee:
        continue
    seen.add(callee)
    rows.append((
        f"v{len(rows)+1:02d}", "caller", sym_file[callee], callee,
        f"{caller.replace('::', '.')} behaves incorrectly at its "
        f"delegation step. Find the function it delegates to that "
        f"should be fixed."))
    if len(rows) >= 16:
        break
n = 0
for sym in symbols:
    if sym in seen:
        continue
    seen.add(sym)
    n += 1
    rows.append((
        f"v{len(rows)+1:02d}", "named", sym_file[sym], sym,
        f"{sym.replace('::', '.')} needs a fix. Locate its "
        f"definition and the code that calls it."))
    if n >= 8:
        break
n = 0
for sym, doc in purposes:
    if sym in seen:
        continue
    name = sym.split("::")[-1]
    issue = re.sub(re.escape(name), "this function", doc, flags=re.I)
    if name.lower() in issue.lower():
        continue
    seen.add(sym)
    n += 1
    rows.append((
        f"v{len(rows)+1:02d}", "symptom", sym_file[sym], sym,
        f"Bug: {issue}. This behavior is wrong; locate the "
        f"function to fix."))
    if n >= 8:
        break

with open(HERE / "tasks.tsv", "w") as f:
    f.write("id\tcategory\tgold_file\tgold_symbol\tissue\n")
    for r in rows:
        f.write("\t".join(r) + "\n")
print(f"tasks={len(rows)} edges={len(edges)} purposes={len(purposes)} "
      f"symbols={len(symbols)}")
