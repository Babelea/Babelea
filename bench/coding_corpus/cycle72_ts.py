#!/usr/bin/env python3
"""Cycle 72 TS-ES duplicated-purpose forms (SPEC 12.72).

The TS-ES patch carries 484 purpose facts in 38 texts shared by
>=10 subjects each (typed-array inherited docstrings, mechanical
count in cycle72_audit.py). Python's duplicated surface failed
the non-flipping requirement in all three priced forms
(cycles 70-71); this prices two general forms on TS-ES (no name
list, same >=10 rule):

  ts-del72   delete the duplicated purpose facts outright.
  ts-stub72  keep fact and aliases, replace the duplicated body
             with a short generic stub carrying no rare tokens
             ("A value of its type."), fact count unchanged.

Sealed fresh7 was written before either variant was built.
"""
import collections
import re
from pathlib import Path

HERE = Path(__file__).parent


def load(d):
    return [l.rstrip("\n").split("\t")
            for l in open(HERE / d / "facts.tsv", encoding="utf-8")]


def save(d, rows):
    out = HERE / d
    out.mkdir(exist_ok=True)
    with open(out / "facts.tsv", "w", encoding="utf-8") as f:
        for r in rows:
            f.write("\t".join(r) + "\n")
    print(d, len(rows))


def targets(rows):
    texts = collections.Counter()
    for r in rows:
        if r[0] == "purpose":
            m = re.match(r"^\S+ purpose: (.*)$", r[2])
            if m:
                texts[m.group(1)] += 1
    hit = set()
    for i, r in enumerate(rows):
        if r[0] != "purpose":
            continue
        m = re.match(r"^(\S+) purpose: (.*)$", r[2])
        if m and texts[m.group(2)] >= 10:
            hit.add(i)
    return hit


def main():
    rows = load("out-ts-es-alias")
    hit = targets(rows)
    print("duplicated-purpose facts:", len(hit))

    save("out-ts-es-del72",
         [r for i, r in enumerate(rows) if i not in hit])

    out = []
    for i, r in enumerate(rows):
        if i in hit:
            subj = re.match(r"^(\S+) purpose:", r[2]).group(1)
            r = [r[0], r[1], f"{subj} purpose: A value of its type.",
                 r[3]]
        out.append(r)
    save("out-ts-es-stub72", out)


if __name__ == "__main__":
    main()
