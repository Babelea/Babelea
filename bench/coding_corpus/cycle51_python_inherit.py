#!/usr/bin/env python3
"""Cycle 51 Python inherited-member alias registration (SPEC 12.51).

The Python patch files members under the declaring class only
(inheritance is stated by "inheriting from" kind facts), so
written-owner subjects (collections.OrderedDict::get,
bool::bit_length, pathlib.Path::match) are absent. This is the
cycle-50 DOM mechanism applied to Python: no new facts; register
direct-base child-owner dotted/spaced forms as aliases of the
declaring member fact (index surface only). Adopted form is
bounded to module bases: module-less builtin bases (dict/int/
str/list/...) are skipped, because aliasing their members under
every subclass floods class-name packs (in-set alone 17 -> 15,
eight-patch full-mix 146 -> 144; the module-bounded form keeps
in-set flat and still lifts sealed fresh9 declaring reach
4/8 -> 6/8). Reads the pre-inheritance patch, writes the adopted
patch; regeneration is byte-identical to the priced artifact.

Base resolution from the "inheriting from" text: strip generics,
split top-level commas, then resolve a base name to a member
owner by (1) exact owner match (builtins: dict/int/str),
(2) same-module owner (pathlib.PurePath, queue.Queue),
(3) dotted base as owner, (4) unique class short-name owner.
Unresolved bases are counted, not guessed. A member the child
already declares is never aliased; first base in listed order
wins. Idempotent on its own output.
"""
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "out-python-stdlib-preinh51" / "facts.tsv"
OUT = HERE / "out-python-stdlib" / "facts.tsv"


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
    edges = {}                       # child class subject -> [bases]
    members = defaultdict(set)       # owner -> member names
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

    def child_owner(child: str) -> str:
        # collections::OrderedDict -> collections.OrderedDict; bool -> bool
        return child.replace("::", ".")

    def resolve(child: str, base: str):
        if base in owners:
            return base
        if "::" in child:
            cand = child.split("::", 1)[0] + "." + base
            if cand in owners:
                return cand
        short = base.rsplit(".", 1)[-1]
        cands = by_short.get(short, set())
        if len(cands) == 1:
            return next(iter(cands))
        return None

    extra = defaultdict(list)        # declaring subject -> alias entries
    pairs = resolved = unresolved = 0
    unresolved_examples = []
    for child in sorted(edges):
        co = child_owner(child)
        own = members.get(co, set())
        inh = {}
        for base in edges[child]:
            bo = resolve(child, base)
            if bo is None:
                unresolved += 1
                if len(unresolved_examples) < 10:
                    unresolved_examples.append(f"{child} <- {base}")
                continue
            resolved += 1
            if "." not in bo:
                continue  # builtin base: bounded out (see docstring)
            for mem in sorted(members.get(bo, ())):
                if mem not in own and mem not in inh:
                    inh[mem] = bo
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
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out_rows))
    print(f"inh51aliasdirect: {len(edges)} child classes, "
          f"{resolved} bases resolved, {unresolved} unresolved, "
          f"{pairs} child-member pairs, {added} alias entries added, "
          f"facts unchanged {len(out_rows)}")
    print("unresolved examples:", "; ".join(unresolved_examples))


if __name__ == "__main__":
    main()
