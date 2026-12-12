#!/usr/bin/env python3
"""Cycle 66 Python recovered-member inherited-alias registration
(SPEC 12.66).

Cycle 65 recovered 615 class-body Assign subjects (enum members
and class constants) as a delta on the adopted patch, because
re-running the cycle-53 trans2 alias script on the adopted patch
is not idempotent (+538 alias entries). Diagnosis this cycle:
all 278 unique added entries declare on private owners
(_io._IOBase/_BufferedIOBase/_TextIOBase/_RawIOBase,
email._policybase._PolicyBase) -- trans2 has no private-owner
exclusion, while the adopted form registers private-module
members only under cycle-55 leaf/nearest/public-child selection.
The non-idempotency is therefore unrelated to the recovered
members; a delta restricted to recovered declaring subjects
cannot reintroduce it.

This script prices that delta as its own form. Recovered
subjects are those present in the adopted patch but absent from
the pre-cycle-65 patch (PRE65 override). For each child class,
the nearest declaring ancestor per member is found by BFS over
resolved bases (cycle-56 resolution, including the private
counterpart module). A (child, member) pair is registered only
when the nearest declaring subject is a recovered subject, the
child does not declare the member itself, and the alias entry
is not already present. Alias forms match cycle 51 (dotted +
spaced). Facts unchanged.

Two forms predeclared before pricing, sealed fresh16
(4 direct + 3 depth-2 + 1 depth-3 written owners, declaring
gold in queries_python_fresh16_decl.tsv, sha256 in
cycle66_fresh_seal.log):
  adopted-rules  distance 1-2 for any child (cycle-51/53
                 direct + transitive module-base rules),
                 distance >=3 only for public leaf children
                 with a public module declaring owner
                 (cycle-56 depth3-leaf rule)
  leaf           public leaf children only, any distance
                 (cycle-55 per-child selection applied to the
                 whole recovered set)
"""
import os
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).parent
BASE = Path(os.environ.get(
    "BASE", HERE / "out-python-stdlib" / "facts.tsv"))
PRE65 = Path(os.environ.get(
    "PRE65", HERE / "out-python-stdlib-pre65" / "facts.tsv"))
MODE = sys.argv[1]
OUT = Path(sys.argv[2])
assert MODE in ("adopted-rules", "leaf")


def spaced(name: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.replace("_", " ").lower()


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


def subject_of(stmt: str):
    m = re.match(r"^(\S+) ", stmt)
    return m.group(1) if m else None


def subjects(path: Path):
    out = set()
    for ln in path.read_text().splitlines():
        s = subject_of(ln.split("\t")[2])
        if s:
            out.add(s)
    return out


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in BASE.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    recovered = {s for s in subjects(BASE) - subjects(PRE65)
                 if "::" in s}
    edges = {}
    members = defaultdict(set)
    alias_entries = set()
    for _kind, _title, stmt, alias in rows:
        m = re.match(r"^(\S+) is a class inheriting from (.+)\.$",
                     stmt)
        if m:
            edges[m.group(1)] = split_bases(m.group(2))
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)
        alias_entries.update(e for e in alias.split(";")
                             if "=" in e)
    owners = set(members) | {c.replace("::", ".") for c in edges}
    by_short = defaultdict(set)
    for o in owners:
        by_short[o.rsplit(".", 1)[-1]].add(o)
    base_shorts = {b.rsplit(".", 1)[-1]
                   for bases in edges.values() for b in bases}
    edge_key = {k.replace("::", "."): k for k in edges}

    def resolve(child: str, base: str):
        if base in owners:
            return base
        if "::" in child:
            cand = child.split("::", 1)[0] + "." + base
            if cand in owners:
                return cand
            parts = child.split("::", 1)[0].split(".")
            priv = ".".join(parts[:-1] + ["_" + parts[-1]]) \
                + "." + base
            if priv in owners:
                return priv
        cands = by_short.get(base.rsplit(".", 1)[-1], set())
        if len(cands) == 1:
            return next(iter(cands))
        return None

    def is_public(name: str) -> bool:
        return all(not p.startswith("_") for p in name.split("."))

    selected = {}  # (child, member) -> (distance, declaring owner)
    for child in sorted(edges):
        co = child.replace("::", ".")
        leaf = is_public(co) and \
            co.rsplit(".", 1)[-1] not in base_shorts
        if MODE == "leaf" and not leaf:
            continue
        seen = {co}
        queue = deque([(child, 0)])
        found = {}
        while queue:
            node, dist = queue.popleft()
            for base in edges.get(node, []):
                bo = resolve(node, base)
                if bo is None or bo in seen:
                    continue
                seen.add(bo)
                for mem in members.get(bo, ()):
                    if mem in members.get(co, ()):
                        continue
                    # nearest declaring ancestor overall wins,
                    # recovered or not; filtering happens below
                    cand = (dist + 1, bo)
                    if mem not in found or cand < found[mem]:
                        found[mem] = cand
                key = edge_key.get(bo)
                if key is not None:
                    queue.append((key, dist + 1))
        for mem, (dist, bo) in found.items():
            if f"{bo}::{mem}" not in recovered:
                continue
            if MODE == "adopted-rules" and dist >= 3:
                if not leaf or "." not in bo \
                        or not is_public(bo):
                    continue
            if f"{bo}::{mem}={co}.{mem}" in alias_entries:
                continue
            selected[(co, mem)] = (dist, bo)

    extra = defaultdict(list)
    for (co, mem), (_d, bo) in sorted(selected.items()):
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
    by_dist = defaultdict(int)
    by_owner = defaultdict(int)
    for (_c, _m), (d, bo) in selected.items():
        by_dist[d if d < 3 else 3] += 1
        by_owner[bo] += 1
    print(f"{MODE}: recovered subjects {len(recovered)}, "
          f"selected pairs {len(selected)} over "
          f"{len({c for c, _m in selected})} children "
          f"(d1 {by_dist[1]}, d2 {by_dist[2]}, d3+ {by_dist[3]}), "
          f"alias entries +{added}, facts unchanged "
          f"{len(out_rows)}")
    print("declaring owners:",
          ", ".join(f"{o}({n})" for o, n in
                    sorted(by_owner.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
