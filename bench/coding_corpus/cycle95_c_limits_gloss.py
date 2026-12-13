#!/usr/bin/env python3
"""Cycle 95 C limits gloss (SPEC 12.95).
Self-authored from general C/POSIX knowledge, no external text
copied or consulted. Bounded scope: the 58 limits.h subjects
without purpose (integer type limits and system resource
limits). Sealed fresh51 prices it; in-set prices dilution.
Forms: all, type (22 integer type limit macros), sys (36
system limit macros). Chained on the adopted netdb form when
priced second.
Usage: cycle95_c_limits_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss95l{FORM}" / "facts.tsv"

_TYPE = {
 "CHAR_BIT": "Macro giving the number of bits in a byte character",
 "CHAR_MAX": "Macro giving the maximum value of a char",
 "CHAR_MIN": "Macro giving the minimum value of a char",
 "INT_MAX": "Macro giving the maximum value of a signed int",
 "INT_MIN": "Macro giving the minimum value of a signed int",
 "LLONG_MAX": "Macro giving the maximum value of a signed long long integer",
 "LLONG_MIN": "Macro giving the minimum value of a signed long long integer",
 "LONG_BIT": "Macro giving the number of bits in a long integer",
 "LONG_MAX": "Macro giving the maximum value of a signed long integer",
 "LONG_MIN": "Macro giving the minimum value of a signed long integer",
 "MB_LEN_MAX": "Macro giving the maximum number of bytes in a multibyte character",
 "SCHAR_MAX": "Macro giving the maximum value of a signed char",
 "SCHAR_MIN": "Macro giving the minimum value of a signed char",
 "SHRT_MAX": "Macro giving the maximum value of a signed short integer",
 "SHRT_MIN": "Macro giving the minimum value of a signed short integer",
 "SSIZE_MAX": "Macro giving the maximum value of the signed size type",
 "UCHAR_MAX": "Macro giving the maximum value of an unsigned char",
 "UINT_MAX": "Macro giving the maximum value of an unsigned int",
 "ULLONG_MAX": "Macro giving the maximum value of an unsigned long long integer",
 "ULONG_MAX": "Macro giving the maximum value of an unsigned long integer",
 "USHRT_MAX": "Macro giving the maximum value of an unsigned short integer",
 "WORD_BIT": "Macro giving the number of bits in an int word",
}
_SYS = {
 "ARG_MAX": "Macro giving the maximum length of command line arguments",
 "BC_BASE_MAX": "Macro giving the maximum base value for the bc calculator",
 "BC_DIM_MAX": "Macro giving the maximum array dimension for the bc calculator",
 "BC_SCALE_MAX": "Macro giving the maximum scale value for the bc calculator",
 "BC_STRING_MAX": "Macro giving the maximum string length for the bc calculator",
 "CHARCLASS_NAME_MAX": "Macro giving the maximum length of a character class name",
 "COLL_WEIGHTS_MAX": "Macro giving the maximum number of collation weights",
 "DELAYTIMER_MAX": "Macro giving the maximum number of timer overruns",
 "EXPR_NEST_MAX": "Macro giving the maximum nesting of expressions",
 "FILESIZEBITS": "Macro giving the number of bits for file size offsets",
 "HOST_NAME_MAX": "Macro giving the maximum length of a host name",
 "IOV_MAX": "Macro giving the maximum number of scatter gather io vectors",
 "LINE_MAX": "Macro giving the maximum length of an input line",
 "LOGIN_NAME_MAX": "Macro giving the maximum length of a login user name",
 "MQ_PRIO_MAX": "Macro giving the maximum message queue priority",
 "NAME_MAX": "Macro giving the maximum number of bytes in a file name component",
 "NGROUPS_MAX": "Macro giving the maximum number of supplementary group IDs",
 "NL_ARGMAX": "Macro giving the maximum number of message catalog arguments",
 "NL_LANGMAX": "Macro giving the maximum length of a language name",
 "NL_MSGMAX": "Macro giving the maximum message number in a catalog",
 "NL_NMAX": "Macro giving the maximum number of bytes in a message string",
 "NL_SETMAX": "Macro giving the maximum message set number in a catalog",
 "NL_TEXTMAX": "Macro giving the maximum length of a message text",
 "NZERO": "Macro giving the default process scheduling priority nice value",
 "PAGE_SIZE": "Macro giving the size of a memory page in bytes",
 "PATH_MAX": "Macro giving the maximum length of a file path name",
 "PIPE_BUF": "Macro giving the size of a pipe buffer for atomic writes",
 "PTHREAD_DESTRUCTOR_ITERATIONS": "Macro giving the maximum iterations of thread key destructors",
 "PTHREAD_KEYS_MAX": "Macro giving the maximum number of thread specific data keys",
 "PTHREAD_STACK_MIN": "Macro giving the minimum stack size for a thread",
 "RE_DUP_MAX": "Macro giving the maximum number of regex repetitions",
 "SEM_NSEMS_MAX": "Macro giving the maximum number of semaphores per process",
 "SEM_VALUE_MAX": "Macro giving the maximum value of a semaphore",
 "SYMLOOP_MAX": "Macro giving the maximum number of symbolic link traversals",
 "TTY_NAME_MAX": "Macro giving the maximum length of a terminal device name",
 "TZNAME_MAX": "Macro giving the maximum length of a timezone name",
}

def main():
    groups = {"type": _TYPE, "sys": _SYS}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"limits::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 58, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss95-c-limits-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
