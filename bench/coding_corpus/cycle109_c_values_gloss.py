#!/usr/bin/env python3
"""Cycle 109 C values gloss (SPEC 12.109).
Self-authored from general C knowledge, no external
text copied or consulted. Bounded scope: the 24
values.h subjects without purpose (legacy type bit
widths, integer and floating point limits, sign bit
masks, and exponent bounds). Sealed fresh79 prices it;
in-set prices dilution.
Forms: all, bits (8 type bit width constants), rest
(16 limit, mask, and exponent constants).
Usage: cycle109_c_values_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss109v{FORM}" / "facts.tsv"

_BITS = {
 "BITSPERBYTE": "legacy values constant giving the number of bits in a byte",
 "CHARBITS": "legacy values constant giving the number of bits in a char",
 "DOUBLEBITS": "legacy values constant giving the number of bits in a double",
 "FLOATBITS": "legacy values constant giving the number of bits in a float",
 "INTBITS": "legacy values constant giving the number of bits in an int",
 "LONGBITS": "legacy values constant giving the number of bits in a long",
 "PTRBITS": "legacy values constant giving the number of bits in a pointer",
 "SHORTBITS": "legacy values constant giving the number of bits in a short integer",
}
_REST = {
 "DMAXEXP": "legacy values constant giving the maximum exponent of a double",
 "DMINEXP": "legacy values constant giving the minimum exponent of a double",
 "FMAXEXP": "legacy values constant giving the maximum exponent of a float",
 "FMINEXP": "legacy values constant giving the minimum exponent of a float",
 "HIBITL": "legacy values constant giving the sign bit mask of a long",
 "HIBITS": "legacy values constant giving the sign bit mask of an int",
 "MAXDOUBLE": "legacy values constant giving the largest finite value a double can hold",
 "MAXFLOAT": "legacy values constant giving the largest finite value a float can hold",
 "MAXINT": "legacy values constant giving the largest value an int can hold",
 "MAXLONG": "legacy values constant giving the largest value a long can hold",
 "MAXSHORT": "legacy values constant giving the largest value a short can hold",
 "MINDOUBLE": "legacy values constant giving the smallest positive normalized value a double can hold",
 "MINFLOAT": "legacy values constant giving the smallest positive normalized value a float can hold",
 "MININT": "legacy values constant giving the smallest value an int can hold",
 "MINLONG": "legacy values constant giving the smallest value a long can hold",
 "MINSHORT": "legacy values constant giving the smallest value a short can hold",
}

def main():
    groups = {"bits": _BITS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"values::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 24, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss109-c-values-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
