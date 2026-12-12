#!/usr/bin/env python3
"""Cycle 52 Go embedded-member alias registration (SPEC 12.52).

The Go patch files members under the declaring type only;
embedding edges are stated by kind facts the atomizer extracts
since cycle 52 (`io::ReadWriter embeds io::Reader.`), so
written-owner subjects (io.ReadWriter::Read,
bufio.ReadWriter::Flush, container/heap.Interface::Len) are
absent. This is the cycle-50/51 mechanism applied to Go: no new
facts in the adopted patch; register direct-embedded-base
child-owner dotted forms
(`io.ReadWriter.Read`, `ReadWriter.Read`, plus the full-path
form `container/heap.Interface.Len` users write for
slash packages) as aliases of the declaring member fact
(index surface only). A member the child already declares is
never aliased; first embedded base in fact order wins. The
embedding edge facts themselves are dropped from the adopted
patch: priced in the patch they left fresh/in-set reach flat
but cost one C full-mix query (17/24 -> 16/24, pack
competition from 174 extra facts), while the alias-only form
keeps the fresh gain (5/8 -> 8/8) with in-set identical to
base. Edge facts remain in the pre-alias form this script
reads. Idempotent on its own output only via that form.

Usage: cycle52_go_embed.py [src_facts.tsv] [out_facts.tsv]
Defaults: out-go-std-preembed52 -> out-go-std (adopted form).
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-go-std-preembed52" / "facts.tsv"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-go-std" / "facts.tsv"


def subject_of(stmt: str):
    m = re.match(r"^(\S+) ", stmt)
    return m.group(1) if m else None


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    edges = []                       # (child subject, base subject)
    members = defaultdict(set)       # owner -> member names
    for kind, _title, stmt, _alias in rows:
        m = re.match(r"^(\S+) embeds (\S+)\.$", stmt)
        if m:
            edges.append((m.group(1), m.group(2)))
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)

    def owner_of(subject: str) -> str:
        return subject.replace("::", ".")

    extra = defaultdict(list)        # declaring subject -> alias entries
    pairs = 0
    children = set()
    for child, base in edges:
        co, bo = owner_of(child), owner_of(base)
        own = members.get(co, set())
        children.add(child)
        for mem in sorted(members.get(bo, ())):
            if mem in own:
                continue
            subj = f"{bo}::{mem}"
            forms = [f"{co}.{mem}"]
            short_pkg = co.rsplit("/", 1)[-1]
            if short_pkg != co:
                forms.append(f"{short_pkg}.{mem}")
            type_only = co.rsplit(".", 1)[-1]
            forms.append(f"{type_only}.{mem}")
            entries = [f"{subj}={f}" for f in dict.fromkeys(forms)]
            if entries[0] in extra[subj]:
                continue  # first embedded base wins per child/member
            pairs += 1
            extra[subj].extend(entries)

    out_rows, added = [], 0
    for kind, title, stmt, alias in rows:
        if re.match(r"^\S+ embeds \S+\.$", stmt):
            continue  # edge facts stay in the pre-alias form
        s = subject_of(stmt)
        if s in extra:
            have = set(alias.split(";")) if alias else set()
            add = [a for a in extra[s] if a not in have]
            added += len(add)
            alias = ";".join(([alias] if alias else []) + add)
        out_rows.append([kind, title, stmt, alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out_rows))
    print(f"embed52alias: {len(edges)} embedding edges, "
          f"{len(children)} child types, {pairs} child-member pairs, "
          f"{added} alias entries added, facts unchanged "
          f"{len(out_rows)}")


if __name__ == "__main__":
    main()
