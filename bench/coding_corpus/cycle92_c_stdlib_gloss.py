#!/usr/bin/env python3
"""Cycle 92 C stdlib gloss (SPEC 12.92).
Self-authored from general C/POSIX knowledge, no external text
copied or consulted. Bounded scope: the 66 stdlib.h subjects
without purpose (exit/status macros, wait-status macros, random,
environment, temporary file, pseudoterminal and allocation
functions, div types). Sealed fresh44 prices it; in-set prices
dilution. Forms: all, fn (functions and wait macros), rest.
Usage: cycle92_c_stdlib_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss92{FORM}" / "facts.tsv"

_FN = {
 "WCOREDUMP": "Wait status macro testing whether a child dumped core",
 "WEXITSTATUS": "Wait status macro extracting the exit status of a terminated child",
 "WIFCONTINUED": "Wait status macro testing whether a stopped child was continued",
 "WIFEXITED": "Wait status macro testing whether a child exited normally",
 "WIFSIGNALED": "Wait status macro testing whether a child was killed by a signal",
 "WIFSTOPPED": "Wait status macro testing whether a child is stopped",
 "WSTOPSIG": "Wait status macro extracting the signal that stopped a child",
 "WTERMSIG": "Wait status macro extracting the signal that terminated a child",
 "a64l": "Function converting a base 64 string to a long integer",
 "clearenv": "Function removing every variable from the environment",
 "drand48": "Function returning a uniform double random number from the 48 bit generator",
 "ecvt": "Function converting a double to a digit string with decimal point position",
 "erand48": "Function returning a uniform double random number from a supplied 48 bit state",
 "fcvt": "Function converting a double to a digit string with fixed fractional digits",
 "gcvt": "Function converting a double to a printable string in fixed or exponential form",
 "getloadavg": "Function reporting the system load average over recent minutes",
 "getsubopt": "Function parsing comma separated suboptions from an option argument",
 "grantpt": "Function granting access to a pseudoterminal slave device",
 "initstate": "Function initializing the random number generator state array",
 "jrand48": "Function returning a signed long random number from a supplied 48 bit state",
 "l64a": "Function converting a long integer to a base 64 string",
 "lcong48": "Function setting the parameters of the 48 bit linear congruential generator",
 "lrand48": "Function returning a nonnegative long random number from the 48 bit generator",
 "memalign": "Function allocating memory aligned to a specified boundary",
 "mkostemp": "Function creating a temporary file with extra open flags",
 "mkostemp64": "Function creating a large file temporary file with extra open flags",
 "mkostemps": "Function creating a temporary file with a suffix and extra open flags",
 "mkostemps64": "Function creating a large file temporary file with a suffix and extra open flags",
 "mkstemp64": "Function creating a large file temporary file from a template name",
 "mkstemps": "Function creating a temporary file with a suffix from a template name",
 "mkstemps64": "Function creating a large file temporary file with a suffix from a template name",
 "mktemp": "Function generating a temporary file name from a template without creating it",
 "mrand48": "Function returning a signed long random number from the 48 bit generator",
 "nrand48": "Function returning a nonnegative long random number from a supplied 48 bit state",
 "posix_memalign": "Function allocating memory aligned to a specified boundary",
 "posix_openpt": "Function opening a pseudoterminal master device",
 "ptsname": "Function returning the name of the pseudoterminal slave device",
 "ptsname_r": "Function returning the pseudoterminal slave name into a caller buffer",
 "putenv": "Function adding or changing a variable in the environment from a string",
 "qsort_r": "Function sorting an array with a comparator taking extra context",
 "rand_r": "Function returning a random number using a caller supplied seed state",
 "random": "Function returning a pseudorandom number from the nonlinear generator",
 "reallocarray": "Function reallocating an array checking multiplication overflow of its size",
 "secure_getenv": "Function reading an environment variable ignoring setuid programs",
 "seed48": "Function seeding the 48 bit random generator with a supplied state",
 "setenv": "Function setting an environment variable to a value",
 "setkey": "Function setting the key for the legacy encryption routine",
 "setstate": "Function switching the random number generator state array",
 "srand48": "Function seeding the 48 bit random generator with a long value",
 "srandom": "Function seeding the nonlinear pseudorandom generator",
 "strtod_l": "Function parsing a double from a string under a given locale",
 "strtof_l": "Function parsing a float from a string under a given locale",
 "strtold_l": "Function parsing a long double from a string under a given locale",
 "unlockpt": "Function unlocking a pseudoterminal master slave pair",
 "unsetenv": "Function removing one variable from the environment",
 "valloc": "Function allocating memory aligned to a page boundary",
}
_REST = {
 "EXIT_FAILURE": "Macro for the unsuccessful program termination status",
 "EXIT_SUCCESS": "Macro for the successful program termination status",
 "MB_CUR_MAX": "Macro for the maximum bytes in a multibyte character in the current locale",
 "NULL": "Macro for the null pointer constant",
 "RAND_MAX": "Macro for the maximum value returned by the rand function",
 "WNOHANG": "Wait option returning immediately if no child has exited",
 "WUNTRACED": "Wait option reporting stopped children as well as terminated ones",
 "div_t": "Type holding the quotient and remainder of integer division",
 "ldiv_t": "Type holding the quotient and remainder of long integer division",
 "lldiv_t": "Type holding the quotient and remainder of long long integer division",
}

def main():
    groups = {"fn": _FN, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"stdlib::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 66, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss92-c-stdlib-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
