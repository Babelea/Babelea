#!/usr/bin/env python3
"""Cycle 76 C inttypes gloss (SPEC 12.76).

Self-authored gloss, same rule as cycles 47-75: written from
general C library knowledge, no external text copied or
consulted. Bounded scope, stated: the 155 inttypes.h subjects
without a purpose fact (154 printf/scanf format macros plus
imaxdiv_t, mechanical enumeration in cycle76_audit.py).
Nothing outside the named scope is glossed. The macro wording
is generated from the macro name's own general pattern
(PRI/SCN + conversion + width class), the same shared-
description-per-value style as the cycle-75 telnet tranche;
no header text is reproduced. Sealed fresh17 (8 symptom
inside inttypes) prices it; in-set prices dilution.

Forms: all (155), pri (84 printf macros), scn (70 scanf
macros + imaxdiv_t), anchored (155) / anchored-noptr (144, PTR width
class excluded), wording anchored on
fixed-width-integer vocabulary with output/input conversion
instead of the printf/scanf words, so the gloss band does
not dilute those query tokens).

Usage: cycle76_c_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-c-musl-gloss76{FORM}" / "facts.tsv"

_CONV = {
    "d": "signed decimal",
    "i": "signed integer",
    "o": "unsigned octal",
    "u": "unsigned decimal",
    "x": "unsigned lowercase hexadecimal",
    "X": "unsigned uppercase hexadecimal",
}
_WIDTH = {
    "8": "8-bit",
    "16": "16-bit",
    "32": "32-bit",
    "64": "64-bit",
    "FAST8": "fastest 8-bit",
    "FAST16": "fastest 16-bit",
    "FAST32": "fastest 32-bit",
    "FAST64": "fastest 64-bit",
    "LEAST8": "at least 8-bit",
    "LEAST16": "at least 16-bit",
    "LEAST32": "at least 32-bit",
    "LEAST64": "at least 64-bit",
    "MAX": "maximum width",
    "PTR": "pointer holding",
}
_MACRO = re.compile(
    r"^(PRI|SCN)([dioxXu])(FAST8|FAST16|FAST32|FAST64|"
    r"LEAST8|LEAST16|LEAST32|LEAST64|8|16|32|64|MAX|PTR)$")


def gloss_for(name):
    if name == "imaxdiv_t":
        return ("Type holding the quotient and remainder of a "
                "maximum width integer division")
    m = _MACRO.match(name)
    assert m, name
    if FORM.startswith("anchored"):
        direction = "output format" if m.group(1) == "PRI" \
            else "input format"
    else:
        direction = "printf format" if m.group(1) == "PRI" \
            else "scanf format"
    return (f"Fixed width integer {direction} specifier macro "
            f"for {_CONV[m.group(2)]} conversion of a "
            f"{_WIDTH[m.group(3)]} integer")


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)

    def subject(stmt):
        m = re.match(r"^(\S+) (?:is |signature:|purpose:|"
                     r"deprecated)", stmt)
        return m.group(1) if m else None

    purpose_subj = {subject(r[2]) for r in rows
                    if r[0] == "purpose"}
    targets = {}
    for kind, title, stmt, alias in rows:
        if kind == "kind" and title == "inttypes":
            subj = subject(stmt)
            if subj and subj not in purpose_subj:
                targets[subj] = (title, alias)
    assert len(targets) == 155, len(targets)
    if FORM == "pri":
        targets = {s: v for s, v in targets.items()
                   if s.split("::")[-1].startswith("PRI")}
    elif FORM == "anchored-noptr":
        targets = {s: v for s, v in targets.items()
                   if not s.split("::")[-1].endswith("PTR")}
    elif FORM == "scn":
        targets = {s: v for s, v in targets.items()
                   if not s.split("::")[-1].startswith("PRI")}
    out = list(rows)
    for subj in sorted(targets):
        title, alias = targets[subj]
        name = subj.split("::")[-1]
        out.append(["purpose", title,
                    f"{subj} purpose: {gloss_for(name)}.",
                    alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss76-inttypes-{FORM}: base={len(rows)} "
          f"gloss={len(targets)} total={len(out)}")


if __name__ == "__main__":
    main()
