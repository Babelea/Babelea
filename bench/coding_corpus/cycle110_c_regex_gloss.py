#!/usr/bin/env python3
"""Cycle 110 C regex gloss (SPEC 12.110).
Self-authored from general C knowledge, no external
text copied or consulted. Bounded scope: the 23
regex.h subjects without purpose (compile and match
error codes, matching flags and return codes, and the
compiled pattern and match offset types). Sealed
fresh80 prices it; in-set prices dilution.
Forms: all, errs (13 error codes), rest (10 flags,
return codes, and types).
Usage: cycle110_c_regex_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss110r{FORM}" / "facts.tsv"

_ERRS = {
 "REG_BADBR": "regular expression error code for invalid contents inside a brace interval expression",
 "REG_BADPAT": "regular expression error code for a pattern that is not a valid regular expression",
 "REG_BADRPT": "regular expression error code for a repetition operator with nothing before it to repeat",
 "REG_EBRACE": "regular expression error code for a brace interval expression missing its closing brace",
 "REG_EBRACK": "regular expression error code for a bracket expression missing its closing bracket",
 "REG_ECOLLATE": "regular expression error code for a reference to an invalid collating element",
 "REG_ECTYPE": "regular expression error code for an invalid character class name in the pattern",
 "REG_EESCAPE": "regular expression error code for a pattern ending in a trailing backslash escape",
 "REG_ENOSYS": "regular expression error code meaning the requested function is not supported",
 "REG_EPAREN": "regular expression error code for unbalanced parentheses missing a closing parenthesis",
 "REG_ERANGE": "regular expression error code for an invalid range endpoint inside a bracket expression",
 "REG_ESPACE": "regular expression error code meaning memory ran out while compiling or matching",
 "REG_ESUBREG": "regular expression error code for an invalid back reference to a subexpression",
}
_REST = {
 "REG_EXTENDED": "regular expression flag selecting the extended pattern syntax instead of the basic syntax",
 "REG_ICASE": "regular expression flag making matching ignore the case of letters",
 "REG_NEWLINE": "regular expression flag treating newline characters as line boundaries during matching",
 "REG_NOMATCH": "regular expression return code meaning the pattern did not match the string",
 "REG_NOSUB": "regular expression flag saying match positions need not be reported back",
 "REG_NOTBOL": "regular expression flag saying the start of the string is not the beginning of a line",
 "REG_NOTEOL": "regular expression flag saying the end of the string is not the end of a line",
 "REG_OK": "regular expression return code meaning the operation succeeded",
 "regex_t": "regular expression type holding a compiled pattern ready for matching",
 "regmatch_t": "regular expression type holding the start and end offsets of a match",
}

def main():
    groups = {"errs": _ERRS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"regex::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 23, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss110-c-regex-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
