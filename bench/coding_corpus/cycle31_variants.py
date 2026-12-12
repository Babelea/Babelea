#!/usr/bin/env python3
"""Cycle 31 DOM patch variants (SPEC §12.31): deterministic
post-transforms of out-ts-dom/facts.tsv, priced before any of
them is folded into ts_atomize.py.

- v1: strip markdown ** from statements (MDN JSDoc bold; the ES
  lib has none, so ES facts are untouched by construction).
- v2: v1 + strip MDN purpose boilerplate ("The **x()** method
  of the Y interface ...") when the bold token is the fact's own
  member name — the subject prefix already states owner+member,
  and the boilerplate's generic words (method/interface/target)
  flood seed matching in a 30k-fact store.
- v3: v2 minus extends facts.
- v4: v2 minus kind facts.
- alias: v2 + symptom-vocabulary alias registrations
  (alias_expand.py rule) — generated separately.

Usage: cycle31_variants.py   (writes out-ts-dom-v{1..4}/facts.tsv)
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
rows = [l.rstrip("\n").split("\t") for l in open(HERE / "out-ts-dom/facts.tsv")]
for r in rows:
    while len(r) < 4:
        r.append("")

BOILER = re.compile(
    r"^(\S+) purpose: The (\S+?)(?:\(\))? (?:read-only )?"
    r"(?:method|property|constructor|event) of the \w+ interface,? (.*)$")


def v1(stmt: str) -> str:
    return stmt.replace("**", "")


def v2(stmt: str) -> str:
    m = BOILER.match(stmt)
    if not m:
        return stmt
    subject, token, rest = m.groups()
    member = subject.split("::")[-1]
    if token != member:
        return stmt
    rest = rest[:1].upper() + rest[1:]
    return f"{subject} purpose: {rest}"


def write(name, transform, keep=lambda kind: True):
    out = HERE / name
    out.mkdir(exist_ok=True)
    n = 0
    with open(out / "facts.tsv", "w") as f:
        for kind, title, stmt, aliases in rows:
            if not keep(kind):
                continue
            f.write(f"{kind}\t{title}\t{transform(stmt)}\t{aliases}\n")
            n += 1
    print(name, n)


write("out-ts-dom-v1", v1)
write("out-ts-dom-v2", lambda s: v2(v1(s)))
write("out-ts-dom-v3", lambda s: v2(v1(s)), keep=lambda k: k != "extends")
write("out-ts-dom-v4", lambda s: v2(v1(s)), keep=lambda k: k != "kind")
# how many purpose facts did the boilerplate strip touch?
touched = sum(1 for _, _, s, _ in rows if v2(v1(s)) != v1(s))
print("boilerplate stripped:", touched)
