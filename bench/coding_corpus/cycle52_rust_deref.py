#!/usr/bin/env python3
"""Cycle 52 Rust Deref-target alias registration (SPEC 12.52).

Audit finding: unlike Go embedding, Rust Deref edges are
already in the adopted patch as associated-type signature
facts (`String::Target signature: type Target = str.`), minted
by rust_atomize.py from the Deref impl blocks; no atomizer
change is needed. Of 21 Deref impls only six have a concrete
target with members in the patch (String->str, Vec->[T],
CString->CStr, OsString->OsStr, PathBuf->Path,
IoSlice/IoSliceMut->[u8]); the rest deref to a generic
parameter (Box/Rc/Arc/Ref/... -> T). Slice targets are filed
under the `slice` owner. This is the cycle-50/51 mechanism:
no new facts; register child-owner written/spaced forms
(`String::lines`, `String lines`) as aliases of the declaring
member fact. A member the child already declares is never
aliased. Idempotent on its own output.

Usage: cycle52_rust_deref.py [src_facts.tsv] [out_facts.tsv]
Defaults: out-rust-std-prederef52 -> out-rust-std (adopted).
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-rust-std-prederef52" / "facts.tsv"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-rust-std" / "facts.tsv"


def spaced(name: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.replace("_", " ").lower()


def subject_of(stmt: str):
    m = re.match(r"^(\S+) ", stmt)
    return m.group(1) if m else None


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    deref = []
    target = {}
    members = defaultdict(set)
    for kind, _title, stmt, _alias in rows:
        m = re.match(r"^(\S+) implements Deref ", stmt)
        if m:
            deref.append(m.group(1))
        m = re.match(r"^(\S+)::Target signature: type Target = (.+)\.$",
                     stmt)
        if m:
            target[m.group(1)] = m.group(2)
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)

    extra = defaultdict(list)
    pairs = concrete = 0
    for child in deref:
        tg = target.get(child, "")
        if re.fullmatch(r"\[.+\]", tg):
            tg = "slice"
        if tg not in members:
            continue
        concrete += 1
        own = members.get(child, set())
        for mem in sorted(members[tg]):
            if mem in own:
                continue
            pairs += 1
            subj = f"{tg}::{mem}"
            extra[subj].append(f"{subj}={child}::{mem}")
            extra[subj].append(f"{subj}={spaced(child)} {spaced(mem)}")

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
    print(f"deref52alias: {len(deref)} Deref impls, {concrete} "
          f"concrete targets with members, {pairs} child-member "
          f"pairs, {added} alias entries added, facts unchanged "
          f"{len(out_rows)}")


if __name__ == "__main__":
    main()
