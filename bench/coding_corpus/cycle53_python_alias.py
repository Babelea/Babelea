#!/usr/bin/env python3
"""Cycle 53 Python alias bounds pricing (SPEC 12.53).

Two unpriced forms left by cycle 51: (a) builtin-base alias
registration under a fanout cap (the unbounded form flooded
class-name packs: in-set 17 -> 15), (b) transitive (depth-2)
module-grandbase alias registration. Each is priced as a
single change on top of the adopted cycle-51 module-base
direct form, against sealed fresh10 (4 builtin-base + 4
transitive written-owner queries, declaring-gold scoring).

Modes (argv[1]), out path argv[2]:
  capfan6     + builtin bases with <=6 resolved subclasses
              (excludes OSError 27, tuple 26, operator 13,
              BaseException 7; keeps dict/int/str/list/...)
  cappairs100 + builtin bases whose new child-member pair
              count is <=100 (keeps dict/list, drops int/str)
  trans2      + depth-2 module-grandbase members (child ->
              module base -> module grandbase), members the
              child neither declares nor inherits directly
  capfan6+trans2  both (only built if each prices adoptable)

Reads the pre-inheritance patch, writes the variant; the
adopted form (if any) regenerates byte-identically from the
same script. Alias forms match cycle 51 (dotted + spaced).
"""
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(os.environ.get("SRC", HERE / "out-python-stdlib-preinh51" / "facts.tsv"))
MODE = sys.argv[1]
OUT = Path(sys.argv[2])


def spaced(name: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.replace("_", " ").lower()


def subject_of(stmt: str):
    m = re.match(r"^(\S+) ", stmt)
    return m.group(1) if m else None


def split_bases(text: str):
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "[(":
            depth += 1
        elif ch in "])":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    out = []
    for p in parts:
        p = re.sub(r"\[.*\]$", "", p.strip()).strip()
        if p:
            out.append(p)
    return out


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    edges = {}
    members = defaultdict(set)
    for kind, _title, stmt, _alias in rows:
        m = re.match(r"^(\S+) is a class inheriting from (.+)\.$", stmt)
        if m:
            edges[m.group(1)] = split_bases(m.group(2))
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)
    owners = set(members)
    by_short = defaultdict(set)
    for o in owners:
        by_short[o.rsplit(".", 1)[-1]].add(o)
    child_of = {c.replace("::", "."): c for c in edges}

    def resolve(child: str, base: str):
        if base in owners:
            return base
        if "::" in child:
            cand = child.split("::", 1)[0] + "." + base
            if cand in owners:
                return cand
        cands = by_short.get(base.rsplit(".", 1)[-1], set())
        if len(cands) == 1:
            return next(iter(cands))
        return None

    # builtin-base fanout stats (resolved subclasses, new pairs)
    builtin_subs = defaultdict(set)
    builtin_pairs = defaultdict(int)
    for child in edges:
        co = child.replace("::", ".")
        own = members.get(co, set())
        for base in edges[child]:
            bo = resolve(child, base)
            if bo is not None and "." not in bo:
                builtin_subs[bo].add(co)
                builtin_pairs[bo] += len(
                    [m for m in members.get(bo, ()) if m not in own])

    def builtin_allowed(bo: str) -> bool:
        if "capfan6" in MODE:
            return len(builtin_subs[bo]) <= 6
        if "cappairs100" in MODE:
            return builtin_pairs[bo] <= 100
        return False

    extra = defaultdict(list)
    pairs = direct_pairs = builtin_added = trans_added = 0
    for child in sorted(edges):
        co = child.replace("::", ".")
        own = members.get(co, set())
        inh = {}
        # cycle-51 adopted direct module bases
        for base in edges[child]:
            bo = resolve(child, base)
            if bo is None or "." not in bo:
                continue
            for mem in sorted(members.get(bo, ())):
                if mem not in own and mem not in inh:
                    inh[mem] = bo
                    direct_pairs += 1
        # (a) capped builtin bases
        if "cap" in MODE:
            for base in edges[child]:
                bo = resolve(child, base)
                if bo is None or "." in bo or not builtin_allowed(bo):
                    continue
                for mem in sorted(members.get(bo, ())):
                    if mem not in own and mem not in inh:
                        inh[mem] = bo
                        builtin_added += 1
        # (b) depth-2 module grandbases
        if "trans2" in MODE:
            for base in edges[child]:
                bo = resolve(child, base)
                if bo is None or "." not in bo:
                    continue
                bchild = child_of.get(bo)
                if bchild is None:
                    continue
                for gbase in edges.get(bchild, []):
                    go = resolve(bchild, gbase)
                    if go is None or "." not in go:
                        continue
                    for mem in sorted(members.get(go, ())):
                        if mem not in own and mem not in inh:
                            inh[mem] = go
                            trans_added += 1
        for mem, bo in sorted(inh.items()):
            pairs += 1
            subj = f"{bo}::{mem}"
            extra[subj].append(f"{subj}={co}.{mem}")
            extra[subj].append(f"{subj}={co} {spaced(mem)}")

    out_rows, added = [], 0
    for kind, title, stmt, alias in rows:
        s = subject_of(stmt)
        if s in extra:
            have = set(alias.split(";")) if alias else set()
            add = [a for a in extra[s] if a not in have]
            added += len(add)
            alias = ";".join(([alias] if alias else []) + add)
        out_rows.append([kind, title, stmt, alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out_rows))
    print(f"{MODE}: {pairs} child-member pairs "
          f"(direct-module {direct_pairs}, builtin-capped "
          f"{builtin_added}, transitive {trans_added}), "
          f"{added} alias entries added, facts unchanged "
          f"{len(out_rows)}")
    if "cap" in MODE:
        kept = [bo for bo in sorted(builtin_subs)
                if builtin_allowed(bo)]
        dropped = [bo for bo in sorted(builtin_subs)
                   if not builtin_allowed(bo)]
        print("builtin kept:", ", ".join(
            f"{bo}({len(builtin_subs[bo])}sub/"
            f"{builtin_pairs[bo]}pairs)" for bo in kept))
        print("builtin dropped:", ", ".join(
            f"{bo}({len(builtin_subs[bo])}sub/"
            f"{builtin_pairs[bo]}pairs)" for bo in dropped))


if __name__ == "__main__":
    main()
