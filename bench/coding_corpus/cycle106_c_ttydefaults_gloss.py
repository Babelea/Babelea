#!/usr/bin/env python3
"""Cycle 106 C sys/ttydefaults gloss (SPEC 12.106).
Self-authored from general C/POSIX knowledge, no external
text copied or consulted. Bounded scope: the 27
sys/ttydefaults.h subjects without purpose (default
terminal special characters and default terminal mode
flags). Sealed fresh73 prices it; in-set prices dilution.
Chained on the adopted spawn form when priced second.
Forms: all, chars (22 default special character values and
the control character macro), rest (5 default mode flag
and speed values).
Usage: cycle106_c_ttydefaults_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss106t{FORM}" / "facts.tsv"

_CHARS = {
 "CBRK": "Macro giving the default terminal break character value",
 "CDISCARD": "Macro giving the default terminal character that discards pending output",
 "CDSUSP": "Macro giving the default terminal character that requests a delayed suspend of the foreground process",
 "CEOF": "Macro giving the default terminal end of file character",
 "CEOL": "Macro giving the default terminal end of line character",
 "CEOT": "Macro giving the default terminal end of transmission character, the same role as end of file",
 "CERASE": "Macro giving the default terminal character that erases the last typed character",
 "CFLUSH": "Macro giving the default terminal character that flushes pending output",
 "CINTR": "Macro giving the default terminal interrupt character that sends SIGINT",
 "CKILL": "Macro giving the default terminal character that erases the whole typed line",
 "CLNEXT": "Macro giving the default terminal character that quotes the next typed character literally",
 "CMIN": "Macro giving the default minimum number of bytes a noncanonical terminal read waits for",
 "CQUIT": "Macro giving the default terminal quit character that sends SIGQUIT",
 "CREPRINT": "Macro giving the default terminal character that reprints the typed line, an alias of the reprint character",
 "CRPRNT": "Macro giving the default terminal character that reprints the typed line",
 "CSTART": "Macro giving the default terminal character that resumes stopped output",
 "CSTATUS": "Macro giving the default terminal character that requests a status report from the foreground process",
 "CSTOP": "Macro giving the default terminal character that stops output",
 "CSUSP": "Macro giving the default terminal character that suspends the foreground process",
 "CTIME": "Macro giving the default timeout in tenths of a second for a noncanonical terminal read",
 "CTRL": "Macro converting a letter into the matching control character code",
 "CWERASE": "Macro giving the default terminal character that erases the last typed word",
}
_REST = {
 "TTYDEF_CFLAG": "Macro giving the default terminal control mode flag bits",
 "TTYDEF_IFLAG": "Macro giving the default terminal input mode flag bits",
 "TTYDEF_LFLAG": "Macro giving the default terminal local mode flag bits",
 "TTYDEF_OFLAG": "Macro giving the default terminal output mode flag bits",
 "TTYDEF_SPEED": "Macro giving the default terminal line speed",
}

def main():
    groups = {"chars": _CHARS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::ttydefaults::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 27, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss106-c-ttydefaults-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
