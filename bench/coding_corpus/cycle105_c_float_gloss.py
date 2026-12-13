#!/usr/bin/env python3
"""Cycle 105 C float gloss (SPEC 12.105).
Self-authored from general C knowledge, no external text
copied or consulted. Bounded scope: the 28 float.h
subjects without purpose (floating point type limits,
precision and exponent ranges). Sealed fresh70 prices it;
in-set prices dilution.
Forms: all, flt (14 float type limits plus the radix and
rounding mode macros), rest (14 double and long double
type limits).
Usage: cycle105_c_float_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss105f{FORM}" / "facts.tsv"

_FLT = {
 "FLT_DECIMAL_DIG": "Macro giving the number of decimal digits that round trip through a float without change",
 "FLT_DIG": "Macro giving the number of decimal digits a float represents precisely",
 "FLT_EPSILON": "Macro giving the difference between 1 and the least float value greater than 1",
 "FLT_HAS_SUBNORM": "Macro saying whether the float type supports subnormal numbers",
 "FLT_MANT_DIG": "Macro giving the number of radix digits in the float significand",
 "FLT_MAX": "Macro giving the largest finite value of the float type",
 "FLT_MAX_10_EXP": "Macro giving the largest power of ten exponent for a finite float value",
 "FLT_MAX_EXP": "Macro giving the largest exponent for a finite float value in the floating point radix",
 "FLT_MIN": "Macro giving the smallest positive normal value of the float type",
 "FLT_MIN_10_EXP": "Macro giving the smallest power of ten exponent for a normalized float value",
 "FLT_MIN_EXP": "Macro giving the smallest exponent for a normalized float value in the floating point radix",
 "FLT_RADIX": "Macro giving the radix of the exponent representation for floating point types",
 "FLT_ROUNDS": "Macro telling the rounding mode used for floating point addition",
 "FLT_TRUE_MIN": "Macro giving the smallest positive subnormal value of the float type",
}
_REST = {
 "DBL_DECIMAL_DIG": "Macro giving the number of decimal digits that round trip through a double without change",
 "DBL_DIG": "Macro giving the number of decimal digits a double represents precisely",
 "DBL_EPSILON": "Macro giving the difference between 1 and the least double value greater than 1",
 "DBL_HAS_SUBNORM": "Macro saying whether the double type supports subnormal numbers",
 "DBL_MANT_DIG": "Macro giving the number of radix digits in the double significand",
 "DBL_MAX": "Macro giving the largest finite value of the double type",
 "DBL_MAX_10_EXP": "Macro giving the largest power of ten exponent for a finite double value",
 "DBL_MAX_EXP": "Macro giving the largest exponent for a finite double value in the floating point radix",
 "DBL_MIN": "Macro giving the smallest positive normal value of the double type",
 "DBL_MIN_10_EXP": "Macro giving the smallest power of ten exponent for a normalized double value",
 "DBL_MIN_EXP": "Macro giving the smallest exponent for a normalized double value in the floating point radix",
 "DBL_TRUE_MIN": "Macro giving the smallest positive subnormal value of the double type",
 "LDBL_DECIMAL_DIG": "Macro giving the number of decimal digits that round trip through a long double without change",
 "LDBL_HAS_SUBNORM": "Macro saying whether the long double type supports subnormal numbers",
}

def main():
    groups = {"flt": _FLT, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"float::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 28, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss105-c-float-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
