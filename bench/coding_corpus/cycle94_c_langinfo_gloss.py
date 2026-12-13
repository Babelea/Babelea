#!/usr/bin/env python3
"""Cycle 94 C langinfo gloss (SPEC 12.94).
Self-authored from general C/POSIX knowledge, no external text
copied or consulted. Bounded scope: the 60 langinfo.h subjects
without purpose (day and month name items, date/time format
items, numeric and currency items, yes/no items, era items,
nl_langinfo functions). Sealed fresh49 prices it; in-set
prices dilution.
Forms: all, daymon (38 day/month name items), rest (22 format,
numeric, era and function subjects).
Usage: cycle94_c_langinfo_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss94l{FORM}" / "facts.tsv"

_ORD = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth",
        6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth",
        11: "eleventh", 12: "twelfth"}
_DAYMON = {}
for _i in range(1, 8):
    _DAYMON[f"DAY_{_i}"] = f"Locale item for the full name of the {_ORD[_i]} day of the week"
    _DAYMON[f"ABDAY_{_i}"] = (
        f"Locale item for the abbreviated name of the {_ORD[_i]} day of the week")
for _i in range(1, 13):
    _DAYMON[f"MON_{_i}"] = f"Locale item for the full name of the {_ORD[_i]} month of the year"
    _DAYMON[f"ABMON_{_i}"] = (
        f"Locale item for the abbreviated name of the {_ORD[_i]} month of the year")

_REST = {
 "ALT_DIGITS": "Locale item for alternative digit symbols for numbers",
 "AM_STR": "Locale item for the ante meridiem morning time string",
 "CODESET": "Locale item naming the character encoding codeset of the locale",
 "CRNCYSTR": "Locale item for the currency symbol string",
 "D_FMT": "Locale item for the date format string",
 "D_T_FMT": "Locale item for the format string for date and time together",
 "ERA": "Locale item describing era based year numbering",
 "ERA_D_FMT": "Locale item for the era based date format string",
 "ERA_D_T_FMT": "Locale item for the era based date and time format string",
 "ERA_T_FMT": "Locale item for the era based time format string",
 "NL_LOCALE_NAME": "Locale item for the name of the current locale",
 "NOEXPR": "Locale item for the expression matching a negative no response",
 "NOSTR": "Locale item for the string representing a negative no response",
 "PM_STR": "Locale item for the post meridiem afternoon time string",
 "RADIXCHAR": "Locale item for the decimal point character for numbers",
 "THOUSEP": "Locale item for the thousands separator character for numbers",
 "T_FMT": "Locale item for the time format string",
 "T_FMT_AMPM": "Locale item for the twelve hour time format string with am pm",
 "YESEXPR": "Locale item for the expression matching an affirmative yes response",
 "YESSTR": "Locale item for the string representing an affirmative yes response",
 "nl_langinfo": "Function retrieving a locale information item by category constant",
 "nl_langinfo_l": "Function retrieving a locale information item for a given locale object",
}

def main():
    groups = {"daymon": _DAYMON, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"langinfo::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 60, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss94-c-langinfo-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
