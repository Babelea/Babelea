#!/usr/bin/env python3
"""Cycle 93 C stdio gloss (SPEC 12.93).
Self-authored from general C/POSIX knowledge, no external text
copied or consulted. Bounded scope: the 65 stdio.h subjects
without purpose (unlocked stream IO, locking, memory streams,
cookie streams, large-file variants, seek constants, standard
streams). Sealed fresh46 prices it; in-set prices dilution.
Forms: all, fn (functions), rest (macros, types, streams).
Usage: cycle93_c_stdio_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss93{FORM}" / "facts.tsv"

_FN = {
 "asprintf": "Function formatting output into a newly allocated string",
 "clearerr_unlocked": "Function clearing stream error and end of file indicators without locking",
 "ctermid": "Function returning the name of the controlling terminal device",
 "cuserid": "Function returning the login name of the user",
 "dprintf": "Function writing formatted output directly to a file descriptor",
 "feof_unlocked": "Function testing the end of file indicator of a stream without locking",
 "ferror_unlocked": "Function testing the error indicator of a stream without locking",
 "fflush_unlocked": "Function flushing a stream output buffer without locking",
 "fgetc_unlocked": "Function reading one byte from a stream without locking",
 "fgetln": "Function reading a line from a stream returning its length",
 "fgetpos64": "Function recording the current file position of a large file stream",
 "fgets_unlocked": "Function reading a line from a stream without locking",
 "fileno_unlocked": "Function returning the file descriptor underlying a stream without locking",
 "flockfile": "Function locking a stream for exclusive use by the calling thread",
 "fmemopen": "Function opening a stream backed by a memory buffer",
 "fopen64": "Function opening a file as a large file stream",
 "fopencookie": "Function opening a stream with caller supplied read and write callbacks",
 "fputc_unlocked": "Function writing one byte to a stream without locking",
 "fputs_unlocked": "Function writing a string to a stream without locking",
 "fread_unlocked": "Function reading blocks from a stream without locking",
 "freopen64": "Function reopening a stream on a large file",
 "fseeko": "Function seeking within a stream using a wide file offset",
 "fseeko64": "Function seeking within a large file stream using a wide offset",
 "fsetpos64": "Function restoring a recorded large file stream position",
 "ftello": "Function reporting the current stream position as a wide offset",
 "ftello64": "Function reporting the current large file stream position",
 "ftrylockfile": "Function trying to lock a stream without blocking",
 "funlockfile": "Function unlocking a stream locked for the calling thread",
 "fwrite_unlocked": "Function writing blocks to a stream without locking",
 "getc_unlocked": "Function reading one byte from a stream without locking",
 "getchar_unlocked": "Function reading one byte from standard input without locking",
 "getdelim": "Function reading from a stream up to a delimiter allocating the buffer",
 "getline": "Function reading a whole line from a stream allocating the buffer itself",
 "getw": "Function reading one word sized integer from a stream",
 "open_memstream": "Function creating a stream that writes into a dynamically grown memory buffer",
 "putc_unlocked": "Function writing one byte to a stream without locking",
 "putchar_unlocked": "Function writing one byte to standard output without locking",
 "putw": "Function writing one word sized integer to a stream",
 "renameat": "Function renaming a file relative to directory descriptors",
 "setbuffer": "Function assigning a caller buffer to a stream",
 "setlinebuf": "Function switching a stream to line buffered mode",
 "tempnam": "Function generating a unique temporary file name in a chosen directory",
 "tmpfile64": "Function creating a temporary large file stream deleted on close",
 "vasprintf": "Function formatting a variable argument list into a newly allocated string",
 "vdprintf": "Function writing a variable argument list formatted to a file descriptor",
}
_REST = {
 "BUFSIZ": "Macro for the default stream buffer size",
 "EOF": "Macro for the end of file return value",
 "FILENAME_MAX": "Macro for the maximum length of a file name",
 "FOPEN_MAX": "Macro for the minimum number of streams open at once",
 "L_ctermid": "Macro for the buffer size holding a terminal name",
 "L_cuserid": "Macro for the buffer size holding a login name",
 "L_tmpnam": "Macro for the buffer size holding a temporary file name",
 "NULL": "Macro for the null pointer constant",
 "P_tmpdir": "Macro naming the default temporary file directory",
 "SEEK_CUR": "Seek origin relative to the current file position",
 "SEEK_END": "Seek origin relative to the end of the file",
 "SEEK_SET": "Seek origin relative to the start of the file",
 "TMP_MAX": "Macro for the number of unique temporary file names",
 "cookie_io_functions_t": "Type holding the callback table for a cookie stream",
 "fpos64_t": "Type holding a large file stream position",
 "fpos_t": "Type holding a stream file position",
 "off64_t": "Type for large file offsets",
 "stderr": "Standard error output stream",
 "stdin": "Standard input stream",
 "stdout": "Standard output stream",
}

def main():
    groups = {"fn": _FN, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"stdio::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 65, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss93-c-stdio-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
