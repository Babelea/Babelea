#!/usr/bin/env python3
"""Cycle 56 per-child member selection pricing, builtin-base and
depth-3+ instances (SPEC 12.56).

Cycle 55 adopted the leaf/nearest/public-child selection form
for private-module bases and left two instances of the same
open form unpriced: builtin bases (cycle 53 fanout/pair caps
rejected: fresh gain, in-set flooding) and depth-3+ closure
(direct + depth-2 module registration adopted cycles 51/53).

Forms predeclared before any variant was built, each a single
change on the adopted patch (BASE override, default the adopted
out-python-stdlib), sealed fresh13 (8 builtin-base written
owners) / fresh14 (8 depth-3+ written owners), sha256 in
cycle56_fresh_seal.log:

  builtin-leaf     nearest declaring ancestor is module-less
                   (builtin), child public + leaf, all members
  builtin-leafpub  same, public members only (no leading _):
                   dunder members are rarely the written form,
                   and they are most of the int/str surface
  depth3-leaf      nearest declaring ancestor is a public
                   module owner at distance >= 3, child public
                   + leaf, all members
  depth3-leafpub   same, public members only

Pairs already registered by the adopted direct/depth-2/private
forms are skipped (alias entry present). Alias forms match
cycle 51 (dotted + spaced). Facts unchanged in every form.
"""
import os
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).parent
BASE = Path(os.environ.get(
    "BASE", HERE / "out-python-stdlib" / "facts.tsv"))
MODE = sys.argv[1]
OUT = Path(sys.argv[2])
assert MODE in ("builtin-leaf", "builtin-leafpub",
                "depth3-leaf", "depth3-leafpub")
PUBLIC_ONLY = MODE.endswith("leafpub")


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


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in BASE.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    edges = {}
    members = defaultdict(set)
    alias_entries = set()
    for _kind, _title, stmt, alias in rows:
        m = re.match(r"^(\S+) is a class inheriting from (.+)\.$", stmt)
        if m:
            edges[m.group(1)] = split_bases(m.group(2))
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)
        alias_entries.update(e for e in alias.split(";") if "=" in e)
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
            priv = ".".join(parts[:-1] + ["_" + parts[-1]]) + "." + base
            if priv in owners:
                return priv
        cands = by_short.get(base.rsplit(".", 1)[-1], set())
        if len(cands) == 1:
            return next(iter(cands))
        return None

    selected = {}  # (child, member) -> (distance, declaring owner)
    stats = defaultdict(int)
    for child in sorted(edges):
        co = child.replace("::", ".")
        if any(p.startswith("_") for p in co.split(".")):
            stats["private_child_skipped"] += 1
            continue
        if co.rsplit(".", 1)[-1] in base_shorts:
            stats["nonleaf_child_skipped"] += 1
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
                    cand = (dist + 1, bo)
                    if mem not in found or cand < found[mem]:
                        found[mem] = cand
                key = edge_key.get(bo)
                if key is not None:
                    queue.append((key, dist + 1))
        for mem, (dist, bo) in found.items():
            if PUBLIC_ONLY and mem.startswith("_"):
                continue
            if MODE.startswith("builtin"):
                if "." in bo:
                    continue
            else:
                if dist < 3 or "." not in bo:
                    continue
                if any(p.startswith("_") for p in bo.split(".")):
                    continue
            if f"{bo}::{mem}={co}.{mem}" in alias_entries:
                stats["already_registered"] += 1
                continue
            selected[(co, mem)] = (dist, bo)
    stats["selected_pairs"] = len(selected)
    stats["selected_children"] = len({c for c, _m in selected})
    by_owner = defaultdict(int)
    for (_c, _m), (_d, bo) in selected.items():
        by_owner[bo] += 1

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
    print(f"{MODE}: selected pairs {stats['selected_pairs']} over "
          f"{stats['selected_children']} children, alias entries "
          f"+{added}, facts unchanged {len(out_rows)}; "
          f"already registered {stats['already_registered']}, "
          f"private children skipped {stats['private_child_skipped']}, "
          f"non-leaf children skipped {stats['nonleaf_child_skipped']}")
    print("declaring owners:",
          ", ".join(f"{o}({n})" for o, n in
                    sorted(by_owner.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
