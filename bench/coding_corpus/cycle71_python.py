#!/usr/bin/env python3
"""Cycle 71 Python duplicated-purpose non-flipping forms (SPEC 12.71).

Cycle 70 priced deletion of duplicated purpose facts (text shared
by >=10 subjects, on instance subjects): fresh19 +1 but in-set
alone 18/24 -> 17/24, not adopted. This cycle prices two weaker,
general forms on the same population (no name list, same >=10 /
instance-subject rule):

  py-alias71  keep the fact, empty its alias column, so the
              subject name no longer generates candidates for a
              purpose text that belongs to the type, not the
              subject; body matching is unchanged.
  py-stub71   keep the fact and aliases, replace the duplicated
              body with a short generic stub carrying no rare
              tokens ("A value of its type."), so the type's
              docstring vocabulary stops ranking instance
              subjects; fact count unchanged.

Sealed fresh20 was written before either variant was built.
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
    kind = {}
    for r in rows:
        m = re.match(r"^(.+?) is (?:a|an) (.+?)(?:\.| inheriting| of type)",
                     r[2])
        if r[0] == "kind" and m:
            kind.setdefault(m.group(1), m.group(2))
    texts = collections.Counter(
        re.sub(r"^.+? purpose: ", "", r[2])
        for r in rows if r[0] == "purpose")
    hit = set()
    for i, r in enumerate(rows):
        if r[0] != "purpose":
            continue
        subj = re.match(r"^(.+?) purpose:", r[2]).group(1)
        text = re.sub(r"^.+? purpose: ", "", r[2])
        k = kind.get(subj, "?")
        instance = (k == "variable" or k.startswith("enum member")
                    or k.startswith("class variable"))
        if texts[text] >= 10 and instance:
            hit.add(i)
    return hit


def main():
    rows = load("out-python-stdlib")
    hit = targets(rows)
    print("duplicated-purpose instance facts:", len(hit))

    out = []
    for i, r in enumerate(rows):
        if i in hit:
            r = [r[0], r[1], r[2], ""]
        out.append(r)
    save("out-python-stdlib-alias71", out)

    out = []
    for i, r in enumerate(rows):
        if i in hit:
            subj = re.match(r"^(.+?) purpose:", r[2]).group(1)
            r = [r[0], r[1], f"{subj} purpose: A value of its type.",
                 r[3]]
        out.append(r)
    save("out-python-stdlib-stub71", out)


if __name__ == "__main__":
    main()
