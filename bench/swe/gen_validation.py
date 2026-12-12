"""Generate held-out validation localization tasks for a second
repository (fatrag, same owner, MIT) from its atomized facts:
caller-named tasks from resolved call edges, named tasks from
symbols, symptom tasks from purpose (doc) facts with the symbol
name stripped. Deterministic (Random(21)).

This is graph-generated validation, not issue realism: a
caller task's gold edge exists in the fact set by construction,
so absolute recall is inflated for the fact representation.
What it validates is the pack configuration (saturation /
floors / bridge) and the BM25 comparison on a corpus the
configuration was not tuned on.

Usage: gen_validation.py <facts.jsonl> <units.jsonl> <out.tsv>
"""
import json, random, re, sys

facts = [json.loads(l)["text"] for l in open(sys.argv[1])]
units = [json.loads(l) for l in open(sys.argv[2])]
sym_file = {}
for u in units:
    sym_file.setdefault(u["symbol"], u["file"])

edges, purposes = [], []
for text in facts:
    stmt = text.split(": ", 1)[-1]
    m = re.match(r"([\w:]+) calls ([\w:]+)\.$", stmt)
    if m and m.group(1) in sym_file and m.group(2) in sym_file:
        edges.append((m.group(1), m.group(2)))
    m = re.match(r"([\w:]+) purpose: (.+)\.$", stmt)
    if m and m.group(1) in sym_file and len(m.group(2)) >= 40:
        purposes.append((m.group(1), m.group(2)))

rng = random.Random(21)
rng.shuffle(edges)
rng.shuffle(purposes)
symbols = sorted(sym_file)
rng.shuffle(symbols)

rows = []
seen_gold = set()
for caller, callee in edges:
    if callee in seen_gold or caller == callee:
        continue
    seen_gold.add(callee)
    rows.append((
        f"v{len(rows)+1:02d}", "caller", sym_file[callee], callee,
        f"{caller} behaves incorrectly at its delegation step. "
        f"Find the function it delegates to that should be fixed.",
    ))
    if len(rows) >= 16:
        break
n = 0
for sym in symbols:
    if sym in seen_gold:
        continue
    seen_gold.add(sym)
    rows.append((
        f"v{len(rows)+1:02d}", "named", sym_file[sym], sym,
        f"{sym} needs a fix. Locate its definition and the code that calls it.",
    ))
    n += 1
    if n >= 8:
        break
n = 0
for sym, doc in purposes:
    if sym in seen_gold:
        continue
    name = sym.split("::")[-1]
    issue_doc = re.sub(re.escape(name), "this function", doc, flags=re.I)
    if name.lower() in issue_doc.lower():
        continue
    seen_gold.add(sym)
    rows.append((
        f"v{len(rows)+1:02d}", "symptom", sym_file[sym], sym,
        f"Bug: {issue_doc}. This behavior is wrong; locate the function to fix.",
    ))
    n += 1
    if n >= 8:
        break

with open(sys.argv[3], "w") as f:
    f.write("id\tcategory\tgold_file\tgold_symbol\tissue\n")
    for r in rows:
        f.write("\t".join(r) + "\n")
print(f"tasks={len(rows)} edges={len(edges)} purposes={len(purposes)} symbols={len(symbols)}")
