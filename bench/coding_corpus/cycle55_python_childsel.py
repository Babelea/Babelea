#!/usr/bin/env python3
"""Cycle 55 per-child member selection pricing (SPEC 12.55).

Open form left by cycles 53/54: inherited-member registration is
all-members x all-children alias fanout. Three instances share it:
private-module bases (cycle 54 full form: +131 declaring facts,
596 new dotted alias pairs, in-set 17/24 -> 16/24), builtin bases
(cycle 53 caps rejected), depth-3+ closure (unpriced). The alias
surface, not the declaring facts, displaces packs (cycle-54
noalias ablation restores 17/24).

Per-child member selection, one form for all three: register an
inherited member for a child only when
  (a) the child is a public written owner (no private module
      component) -- private children are never written;
  (b) the child is a leaf in the emitted class graph (its short
      name is no emitted class's base) -- concrete written
      owners; an abstract base's members stay reachable through
      its concrete descendants, so registering them again on the
      base only widens the declaring fact's match surface;
  (c) the declaring ancestor is the nearest one for that
      (child, member) -- one registration per pair, not one per
      declaring level (io read was aliased from three levels).
Members the child declares itself are never registered (adopted
cycle-51 rule).

Priced instance: the 12 private-module classes of cycle 54.
Variant = cycle-54 bounded patch (out-python-stdlib-priv54pub,
BASE override) + the 131
private-module declaring facts (taken from the cycle-54 full
form, out-python-stdlib-priv54, byte-identical rows) + selected
child-owner alias entries (dotted + spaced, cycle-51 forms) on
those declaring facts. Mode `public` drops rule (b) as an
ablation; mode `leaf` is the priced form. Sealed fresh12
(8 private-module written-owner queries, sha256 in
cycle55_fresh_seal.log before any variant was built).
"""
import os
import re
import sys
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).parent
ADOPTED = Path(os.environ.get(
    "BASE", HERE / "out-python-stdlib-priv54pub" / "facts.tsv"))
FULL = HERE / "out-python-stdlib-priv54" / "facts.tsv"
MODE = sys.argv[1]
OUT = Path(sys.argv[2])
assert MODE in ("leaf", "public")


def rows(p):
    out = [ln.rstrip("\n").split("\t") for ln in p.read_text().splitlines()]
    assert all(len(r) == 4 for r in out)
    return out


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
    adopted = rows(ADOPTED)
    full = rows(FULL)
    adopted_keys = {(r[0], r[2]) for r in adopted}
    declaring = [r for r in full if (r[0], r[2]) not in adopted_keys]
    # declaring facts must be exactly the private-module rows
    for _k, _t, stmt, _a in declaring:
        owner = subject_of(stmt).split("::", 1)[0]
        assert any(p.startswith("_") for p in owner.split(".")), stmt

    # class graph + member owners from the full form
    edges = {}
    members = defaultdict(set)
    for _kind, _title, stmt, _alias in full:
        m = re.match(r"^(\S+) is a class inheriting from (.+)\.$", stmt)
        if m:
            edges[m.group(1)] = split_bases(m.group(2))
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)
    owners = set(members) | {c.replace("::", ".") for c in edges}
    by_short = defaultdict(set)
    for o in owners:
        by_short[o.rsplit(".", 1)[-1]].add(o)
    base_shorts = set()
    for bases in edges.values():
        for b in bases:
            base_shorts.add(b.rsplit(".", 1)[-1])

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

    # members each child declares itself (adopted patch subjects)
    own = defaultdict(set)
    for _kind, _title, stmt, _alias in adopted:
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            own[owner].add(mem)

    priv_member_owners = set()
    for r in declaring:
        s = subject_of(r[2])
        if "::" in s:
            priv_member_owners.add(s.rsplit("::", 1)[0])

    edge_key = {k.replace("::", "."): k for k in edges}
    # BFS from each public child over resolved bases; record the
    # nearest private-module declaring owner per member.
    selected = {}  # (child, member) -> declaring owner
    stats = defaultdict(int)
    for child in sorted(edges):
        co = child.replace("::", ".")
        if any(p.startswith("_") for p in co.split(".")):
            stats["private_child_skipped"] += 1
            continue
        if MODE == "leaf" and co.rsplit(".", 1)[-1] in base_shorts:
            stats["nonleaf_child_skipped"] += 1
            continue
        seen = {co}
        queue = deque([(child, 0)])
        found = {}  # member -> (distance, declaring owner)
        while queue:
            node, dist = queue.popleft()
            for base in edges.get(node, []):
                bo = resolve(node, base)
                if bo is None or bo in seen:
                    continue
                seen.add(bo)
                if bo in priv_member_owners:
                    for mem in members.get(bo, ()):
                        if mem in own.get(co, ()):
                            continue
                        cand = (dist + 1, bo)
                        if mem not in found or cand < found[mem]:
                            found[mem] = cand
                key = edge_key.get(bo)
                if key is not None:
                    queue.append((key, dist + 1))
        for mem, (_d, bo) in found.items():
            selected[(co, mem)] = bo
    stats["selected_pairs"] = len(selected)
    stats["selected_children"] = len({c for c, _m in selected})

    extra = defaultdict(list)
    for (co, mem), bo in sorted(selected.items()):
        subj = f"{bo}::{mem}"
        extra[subj].append(f"{subj}={co}.{mem}")
        extra[subj].append(f"{subj}={co} {spaced(mem)}")

    out_rows = list(adopted)
    added = 0
    for kind, title, stmt, _full_alias in declaring:
        # strip the cycle-54 full-form alias fanout; only the
        # selected entries below are registered
        alias = ""
        s = subject_of(stmt)
        if s in extra:
            have = set(alias.split(";")) if alias else set()
            add = [a for a in extra[s] if a not in have]
            added += len(add)
            alias = ";".join(([alias] if alias else []) + add)
        out_rows.append([kind, title, stmt, alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out_rows))
    print(f"{MODE}: declaring facts +{len(declaring)}, "
          f"selected pairs {stats['selected_pairs']} over "
          f"{stats['selected_children']} children, alias entries "
          f"+{added}, total {len(out_rows)} (was {len(adopted)}); "
          f"private children skipped {stats['private_child_skipped']}, "
          f"non-leaf children skipped {stats['nonleaf_child_skipped']}")


if __name__ == "__main__":
    main()
