#!/usr/bin/env python3
"""Cycle 53 Go transitive embedding alias pricing (SPEC 12.53).

Cycle 52 adopted direct embedded-base alias registration and
left transitive embedding uncovered (hash.Hash32::Write via
hash.Hash embedding io.Writer). This registers depth-2
embedded-grandbase child-owner forms on top of the adopted
form: 59 child-member pairs (hash.Hash32/Hash64/Cloner Write,
ecdsa.PrivateKey curve methods, dwarf *Type CommonType
fields, macho.FatArch FileHeader fields, draw.RGBA64Image
image.Image methods, template/parse node Type/Position).
Members the child declares or inherits directly are never
aliased; first path wins. Reads the pre-alias form (edge
facts present), writes the variant; edge facts are dropped
as in cycle 52. Alias forms match cycle 52.

Usage: cycle53_go_trans.py [src_facts.tsv] [out_facts.tsv]
Defaults: out-go-std-preembed52 -> out-go-std-trans53.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-go-std-preembed52" / "facts.tsv"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-go-std-trans53" / "facts.tsv"


def subject_of(stmt: str):
    m = re.match(r"^(\S+) ", stmt)
    return m.group(1) if m else None


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    edges = defaultdict(list)        # child owner -> [base owners]
    members = defaultdict(set)
    for kind, _title, stmt, _alias in rows:
        m = re.match(r"^(\S+) embeds (\S+)\.$", stmt)
        if m:
            edges[m.group(1).replace("::", ".")].append(
                m.group(2).replace("::", "."))
        s = subject_of(stmt)
        if s and "::" in s:
            owner, mem = s.rsplit("::", 1)
            members[owner].add(mem)

    extra = defaultdict(list)
    pairs = direct_pairs = trans_pairs = 0
    for child in sorted(edges):
        own = members.get(child, set())
        direct_mems = set()
        regs = []                            # (declaring owner, mem, is_trans)
        for bo in edges[child]:              # cycle-52 direct
            for mem in sorted(members.get(bo, ())):
                if mem not in own:
                    regs.append((bo, mem, False))
                    direct_mems.add(mem)
        for bo in edges[child]:              # depth-2 grandbase
            for go in edges.get(bo, []):
                for mem in sorted(members.get(go, ())):
                    if mem not in own and mem not in direct_mems:
                        regs.append((go, mem, True))
        seen = set()
        for bo, mem, is_trans in regs:
            if (bo, mem) in seen:
                continue
            seen.add((bo, mem))
            pairs += 1
            if is_trans:
                trans_pairs += 1
            else:
                direct_pairs += 1
            subj = f"{bo}::{mem}"
            forms = [f"{child}.{mem}"]
            short_pkg = child.rsplit("/", 1)[-1]
            if short_pkg != child:
                forms.append(f"{short_pkg}.{mem}")
            forms.append(f"{child.rsplit('.', 1)[-1]}.{mem}")
            extra[subj].extend(
                f"{subj}={f}" for f in dict.fromkeys(forms))

    out_rows, added = [], 0
    for kind, title, stmt, alias in rows:
        if re.match(r"^\S+ embeds \S+\.$", stmt):
            continue
        s = subject_of(stmt)
        if s in extra:
            have = set(alias.split(";")) if alias else set()
            add = [a for a in extra[s] if a not in have]
            added += len(add)
            alias = ";".join(([alias] if alias else []) + add)
        out_rows.append([kind, title, stmt, alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out_rows))
    print(f"trans53: {pairs} child-member pairs (direct "
          f"{direct_pairs}, transitive {trans_pairs}), {added} "
          f"alias entries added, facts unchanged {len(out_rows)}")


if __name__ == "__main__":
    main()
