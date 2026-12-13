#!/usr/bin/env python3
"""Cycle 107 C fmtmsg gloss (SPEC 12.107).
Self-authored from general C/POSIX knowledge, no external
text copied or consulted. Bounded scope: the 26 fmtmsg.h
subjects without purpose (formatted message classification
values, severity and return values, null argument values
and the fmtmsg function). Sealed fresh75 prices it; in-set
prices dilution. Chained on the adopted ftp form when
priced second.
Forms: all, class (10 classification values), rest (16
severity, return and null values plus the function).
Usage: cycle107_c_fmtmsg_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss107f{FORM}" / "facts.tsv"

_CLASS = {
 "MM_APPL": "Formatted message classification value marking the source as an application program",
 "MM_CONSOLE": "Formatted message classification value asking for display on the system console",
 "MM_FIRM": "Formatted message classification value marking the source as firmware",
 "MM_HARD": "Formatted message classification value marking the source as hardware",
 "MM_NRECOV": "Formatted message classification value marking the condition as not recoverable",
 "MM_OPSYS": "Formatted message classification value marking the source as the operating system",
 "MM_PRINT": "Formatted message classification value asking for printing to standard error",
 "MM_RECOVER": "Formatted message classification value marking the condition as recoverable",
 "MM_SOFT": "Formatted message classification value marking the source as software",
 "MM_UTIL": "Formatted message classification value marking the source as a utility program",
}
_REST = {
 "MM_ERROR": "Formatted message severity value for an error condition",
 "MM_HALT": "Formatted message severity value for a halt condition that stops the application",
 "MM_INFO": "Formatted message severity value for an informational condition",
 "MM_NOCON": "Formatted message return value saying console display failed",
 "MM_NOMSG": "Formatted message return value saying the message could not be generated",
 "MM_NOSEV": "Formatted message severity value saying no severity level is supplied",
 "MM_NOTOK": "Formatted message return value saying the function failed completely",
 "MM_NULLACT": "Formatted message null value standing for no action text argument",
 "MM_NULLLBL": "Formatted message null value standing for no label argument",
 "MM_NULLMC": "Formatted message null value standing for no classification argument",
 "MM_NULLSEV": "Formatted message null value standing for no severity argument",
 "MM_NULLTAG": "Formatted message null value standing for no tag argument",
 "MM_NULLTXT": "Formatted message null value standing for no message text argument",
 "MM_OK": "Formatted message return value saying the function succeeded",
 "MM_WARNING": "Formatted message severity value for a warning condition",
 "fmtmsg": "Displays a formatted message built from a classification label severity text action and tag",
}

def main():
    groups = {"class": _CLASS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"fmtmsg::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 26, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss107-c-fmtmsg-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
