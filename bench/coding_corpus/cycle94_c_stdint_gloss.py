#!/usr/bin/env python3
"""Cycle 94 C stdint gloss (SPEC 12.94).
Self-authored from general C knowledge, no external text
copied or consulted. Bounded scope: the 61 stdint.h subjects
without purpose (least/fast integer types, fixed width limits,
constant macros, widest integer, wchar/wint and sig_atomic
limits). Sealed fresh48 prices it; in-set prices dilution.
Forms: all, type (12 least/fast types), lim (49 limit and
constant macros).
Usage: cycle94_c_stdint_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss94{FORM}" / "facts.tsv"

_TYPE = {}
for _bits in (8, 16, 32, 64):
    _TYPE[f"int_least{_bits}_t"] = (
        f"Type for the smallest signed integer type with at least {_bits} bits")
    _TYPE[f"uint_least{_bits}_t"] = (
        f"Type for the smallest unsigned integer type with at least {_bits} bits")
for _bits in (8, 64):
    _TYPE[f"int_fast{_bits}_t"] = (
        f"Type for the fastest signed integer type with at least {_bits} bits")
    _TYPE[f"uint_fast{_bits}_t"] = (
        f"Type for the fastest unsigned integer type with at least {_bits} bits")

_LIM = {}
for _bits in (8, 16, 32, 64):
    _LIM[f"INT{_bits}_MAX"] = f"Macro for the maximum value of a signed {_bits} bit integer"
    _LIM[f"INT{_bits}_MIN"] = f"Macro for the minimum value of a signed {_bits} bit integer"
    _LIM[f"UINT{_bits}_MAX"] = f"Macro for the maximum value of an unsigned {_bits} bit integer"
    _LIM[f"INT{_bits}_C"] = (
        f"Macro expanding a constant to a signed {_bits} bit integer literal type")
    _LIM[f"UINT{_bits}_C"] = (
        f"Macro expanding a constant to an unsigned {_bits} bit integer literal type")
for _bits in (8, 16, 32, 64):
    _LIM[f"INT_LEAST{_bits}_MAX"] = (
        f"Macro for the maximum value of the smallest signed integer type "
        f"with at least {_bits} bits")
    _LIM[f"INT_LEAST{_bits}_MIN"] = (
        f"Macro for the minimum value of the smallest signed integer type "
        f"with at least {_bits} bits")
    _LIM[f"UINT_LEAST{_bits}_MAX"] = (
        f"Macro for the maximum value of the smallest unsigned integer type "
        f"with at least {_bits} bits")
for _bits in (8, 64):
    _LIM[f"INT_FAST{_bits}_MAX"] = (
        f"Macro for the maximum value of the fastest signed integer type "
        f"with at least {_bits} bits")
    _LIM[f"INT_FAST{_bits}_MIN"] = (
        f"Macro for the minimum value of the fastest signed integer type "
        f"with at least {_bits} bits")
    _LIM[f"UINT_FAST{_bits}_MAX"] = (
        f"Macro for the maximum value of the fastest unsigned integer type "
        f"with at least {_bits} bits")
_LIM.update({
 "INTMAX_MAX": "Macro for the maximum value of the widest signed integer type",
 "INTMAX_MIN": "Macro for the minimum value of the widest signed integer type",
 "UINTMAX_MAX": "Macro for the maximum value of the widest unsigned integer type",
 "INTMAX_C": "Macro expanding a constant to the widest signed integer literal type",
 "UINTMAX_C": "Macro expanding a constant to the widest unsigned integer literal type",
 "SIG_ATOMIC_MAX": "Macro for the maximum value of the atomic signal integer type",
 "SIG_ATOMIC_MIN": "Macro for the minimum value of the atomic signal integer type",
 "WCHAR_MAX": "Macro for the maximum value of a wide character type",
 "WCHAR_MIN": "Macro for the minimum value of a wide character type",
 "WINT_MAX": "Macro for the maximum value of a wide integer character type",
 "WINT_MIN": "Macro for the minimum value of a wide integer character type",
})

def main():
    groups = {"type": _TYPE, "lim": _LIM}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"stdint::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 61, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss94-c-stdint-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
