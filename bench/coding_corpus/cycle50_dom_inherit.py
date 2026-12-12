#!/usr/bin/env python3
"""Cycle 50 DOM inherited-member emission pricing (SPEC 12.50).

The DOM patch files members under the declaring interface only
(ts_atomize.py: inheritance is stated by extends facts, not by
refiling), so written-owner subjects (HTMLDivElement::click,
CanvasRenderingContext2D::fillRect, Element::querySelector) are
absent. Three bounded variants of the single change "surface
inherited members under the child owner", built from the adopted
patch (out-ts-dom-alias/facts.tsv), no external text:

- inh50mixin: emit member facts under the child for direct
  bases that are mixin-like (interface kind but no global
  constructor variable -- the DOM analogue of Java's non-public
  supertype, cycle 48: ParentNode, CanvasRect,
  GlobalEventHandlers, ...). Real superclasses (HTMLElement,
  Element, Node) keep their own members only.
- inh50direct: emit for every direct base, real or mixin.
  Transitive emission is not priced: mechanically it is
  +53,693 subjects / ~141k facts (4.7x the patch).
- inh50alias: no new facts; register every transitive
  child-owner dotted/spaced form as an alias of the declaring
  member fact (index surface only).

Emission copies all fact kinds of the declaring member
(kind/signature/purpose/deprecated/index-signature), rewriting
the subject owner in the statement and alias surfaces; the
purpose body text is unchanged. A member the child already
declares is never duplicated; when several bases declare the
same member the first base in extends order wins.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "out-ts-dom-alias" / "facts.tsv"


def spaced(name: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.replace("_", " ").lower()


def subject_of(stmt: str):
    m = re.match(r"^(\S+) (?:is |extends |signature:|purpose:|"
                 r"deprecated|index signature)", stmt)
    return m.group(1) if m else None


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    edges = defaultdict(list)          # child -> [bases in order]
    members = defaultdict(set)         # owner -> member names
    facts_of = defaultdict(list)       # subject -> row indices
    ctor, ifaces = set(), set()
    for i, (kind, _title, stmt, _alias) in enumerate(rows):
        if kind == "extends":
            m = re.match(r"^(\S+) extends (\S+)\.$", stmt)
            if m and m.group(2) not in edges[m.group(1)]:
                edges[m.group(1)].append(m.group(2))
        m = re.match(r"^(\S+) is an? (.+?) in the DOM API\.$", stmt)
        if m and "::" not in m.group(1):
            if m.group(2) == "global constructor variable":
                ctor.add(m.group(1))
            elif m.group(2) == "interface":
                ifaces.add(m.group(1))
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)
            facts_of[s].append(i)
    mixin = ifaces - ctor

    def inherited(child, bases):
        """member -> declaring base, first base wins."""
        own = members.get(child, set())
        out = {}
        for base in bases:
            for mem in sorted(members.get(base, ())):
                if mem not in own and mem not in out:
                    out[mem] = base
        return out

    def emit_variant(name, base_filter):
        new_rows, seen = [], {r[2] for r in rows}
        subjects = 0
        for child in sorted(edges):
            inh = inherited(child, [b for b in edges[child]
                                    if base_filter(b)])
            for mem, base in sorted(inh.items()):
                subjects += 1
                for i in facts_of[f"{base}::{mem}"]:
                    kind, title, stmt, alias = rows[i]
                    stmt2 = stmt.replace(f"{base}::{mem}",
                                         f"{child}::{mem}", 1)
                    # kind fact: "is an instance method of Base"
                    stmt2 = stmt2.replace(f" of {base} in the DOM API",
                                          f" of {child} in the DOM API")
                    alias2 = alias.replace(f"{base}::{mem}=",
                                           f"{child}::{mem}=")
                    alias2 = alias2.replace(f"={base}.", f"={child}.")
                    alias2 = alias2.replace(
                        f"={base} {spaced(mem)}",
                        f"={child} {spaced(mem)}")
                    if stmt2 in seen:
                        continue
                    seen.add(stmt2)
                    new_rows.append([kind, title, stmt2, alias2])
        out = HERE / f"out-ts-dom-{name}"
        out.mkdir(exist_ok=True)
        (out / "facts.tsv").write_text(
            "".join("\t".join(r) + "\n" for r in rows + new_rows))
        print(f"{name}: +{subjects} subjects +{len(new_rows)} facts "
              f"-> {len(rows) + len(new_rows)}")

    emit_variant("inh50mixin", lambda b: b in mixin)
    emit_variant("inh50direct", lambda b: True)

    # alias-transitive: child-owner forms as aliases of the
    # declaring member's facts.
    sys.setrecursionlimit(10000)

    def ancestors(x, acc):
        for b in edges.get(x, ()):
            if b not in acc:
                acc.add(b)
                ancestors(b, acc)
        return acc

    extra = defaultdict(list)  # declaring subject -> alias entries
    pairs = 0
    for child in sorted(edges):
        inh = {}
        own = members.get(child, set())
        for base in sorted(ancestors(child, set())):
            for mem in sorted(members.get(base, ())):
                if mem not in own and mem not in inh:
                    inh[mem] = base
        for mem, base in sorted(inh.items()):
            pairs += 1
            subj = f"{base}::{mem}"
            extra[subj].append(f"{subj}={child}.{mem}")
            extra[subj].append(f"{subj}={child} {spaced(mem)}")
    out_rows = []
    for kind, title, stmt, alias in rows:
        s = subject_of(stmt)
        if s in extra:
            have = set(alias.split(";")) if alias else set()
            add = [a for a in extra[s] if a not in have]
            alias = ";".join(([alias] if alias else []) + add)
        out_rows.append([kind, title, stmt, alias])
    out = HERE / "out-ts-dom-inh50alias"
    out.mkdir(exist_ok=True)
    (out / "facts.tsv").write_text(
        "".join("\t".join(r) + "\n" for r in out_rows))
    print(f"inh50alias: {pairs} child-member pairs, "
          f"{sum(len(v) for v in extra.values())} alias entries, "
          f"facts unchanged {len(out_rows)}")

    # Bounded alias form: direct bases only.
    extra_d = defaultdict(list)
    pairs_d = 0
    for child in sorted(edges):
        for mem, base in sorted(inherited(child, edges[child]).items()):
            pairs_d += 1
            subj = f"{base}::{mem}"
            extra_d[subj].append(f"{subj}={child}.{mem}")
            extra_d[subj].append(f"{subj}={child} {spaced(mem)}")
    out_rows = []
    for kind, title, stmt, alias in rows:
        s = subject_of(stmt)
        if s in extra_d:
            have = set(alias.split(";")) if alias else set()
            add = [a for a in extra_d[s] if a not in have]
            alias = ";".join(([alias] if alias else []) + add)
        out_rows.append([kind, title, stmt, alias])
    out = HERE / "out-ts-dom-inh50aliasdirect"
    out.mkdir(exist_ok=True)
    (out / "facts.tsv").write_text(
        "".join("\t".join(r) + "\n" for r in out_rows))
    print(f"inh50aliasdirect: {pairs_d} child-member pairs, "
          f"{sum(len(v) for v in extra_d.values())} alias entries, "
          f"facts unchanged {len(out_rows)}")


if __name__ == "__main__":
    main()
