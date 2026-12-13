#!/usr/bin/env python3
"""Cycle 103 C math gloss (SPEC 12.103).
Self-authored from general C knowledge, no external text
copied or consulted. Bounded scope: the 34 math.h subjects
without purpose (mathematical constants, special values,
floating point classification codes and error reporting
macros). Sealed fresh66 prices it; in-set prices dilution.
Forms: all, const (20 mathematical constants and special
values), rest (14 classification codes, fast fused
multiply add indicators and error reporting macros).
Usage: cycle103_c_math_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss103m{FORM}" / "facts.tsv"

_CONST = {
 "HUGE": "Legacy macro naming a huge double value returned on overflow by older math functions",
 "HUGE_VAL": "Positive huge double value returned by math functions when the result overflows",
 "HUGE_VALF": "Positive huge float value returned by math functions when the result overflows",
 "HUGE_VALL": "Positive huge long double value returned by math functions when the result overflows",
 "INFINITY": "Constant expression evaluating to positive infinity as a float value",
 "MAXFLOAT": "Legacy macro naming the largest finite float value",
 "M_1_PI": "Mathematical constant for the reciprocal of pi one divided by pi",
 "M_2_PI": "Mathematical constant for two divided by pi",
 "M_2_SQRTPI": "Mathematical constant for two divided by the square root of pi",
 "M_E": "Mathematical constant for e the base of the natural logarithm",
 "M_LN10": "Mathematical constant for the natural logarithm of ten",
 "M_LN2": "Mathematical constant for the natural logarithm of two",
 "M_LOG10E": "Mathematical constant for the base ten logarithm of e",
 "M_LOG2E": "Mathematical constant for the base two logarithm of e",
 "M_PI": "Mathematical constant for pi the ratio of a circle circumference to its diameter",
 "M_PI_2": "Mathematical constant for pi divided by two a quarter turn in radians",
 "M_PI_4": "Mathematical constant for pi divided by four an eighth turn in radians",
 "M_SQRT1_2": "Mathematical constant for the square root of one half",
 "M_SQRT2": "Mathematical constant for the square root of two",
 "NAN": "Constant expression evaluating to a quiet not a number float value",
}
_REST = {
 "FP_FAST_FMA": "Indicator that fused multiply add for double is at least as fast as separate operations",
 "FP_FAST_FMAF": "Indicator that fused multiply add for float is at least as fast as separate operations",
 "FP_FAST_FMAL": "Indicator that fused multiply add for long double is at least as fast as separate operations",
 "FP_ILOGB0": "Value ilogb returns when its argument is zero",
 "FP_ILOGBNAN": "Value ilogb returns when its argument is not a number",
 "FP_INFINITE": "Floating point classification code for an infinite value",
 "FP_NAN": "Floating point classification code for a not a number value",
 "FP_NORMAL": "Floating point classification code for a normal finite nonzero value",
 "FP_SUBNORMAL": "Floating point classification code for a subnormal value smaller than the smallest normal",
 "FP_ZERO": "Floating point classification code for a zero value",
 "MATH_ERREXCEPT": "Bit in math_errhandling meaning math errors raise floating point exceptions",
 "MATH_ERRNO": "Bit in math_errhandling meaning math errors are reported through errno",
 "math_errhandling": "Macro describing how math functions report errors through errno or exceptions",
 "signgam": "Variable holding the sign of the gamma function result from lgamma",
}

def main():
    groups = {"const": _CONST, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"math::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 34, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss103-c-math-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
