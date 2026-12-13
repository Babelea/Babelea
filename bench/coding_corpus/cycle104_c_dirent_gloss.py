#!/usr/bin/env python3
"""Cycle 104 C dirent gloss (SPEC 12.104).
Self-authored from general C/Linux knowledge, no external
text copied or consulted. Bounded scope: the 29 dirent.h
subjects without purpose (directory entry type codes,
directory scanning and sorting functions and large file
variants). Sealed fresh69 prices it; in-set prices
dilution. Chained on the adopted threads form when priced
second.
Forms: all, types (13 directory stream type, entry type
codes and type conversion macros), rest (16 scanning,
sorting, reading functions and large file variants).
Usage: cycle104_c_dirent_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss104d{FORM}" / "facts.tsv"

_TYPES = {
 "DIR": "Opaque type representing an open directory stream",
 "DTTOIF": "Macro converting a directory entry type code into a file mode type",
 "DT_BLK": "Directory entry type code for a block device",
 "DT_CHR": "Directory entry type code for a character device",
 "DT_DIR": "Directory entry type code for a directory",
 "DT_FIFO": "Directory entry type code for a named pipe fifo",
 "DT_LNK": "Directory entry type code for a symbolic link",
 "DT_REG": "Directory entry type code for a regular file",
 "DT_SOCK": "Directory entry type code for a socket",
 "DT_UNKNOWN": "Directory entry type code meaning the file type is unknown",
 "DT_WHT": "Directory entry type code for a whiteout entry in overlay filesystems",
 "IFTODT": "Macro converting a file mode type into a directory entry type code",
 "d_fileno": "Macro naming the inode number field of a directory entry",
}
_REST = {
 "alphasort": "Comparison function sorting directory entries alphabetically by name for scandir",
 "alphasort64": "Large file variant of the alphabetical directory entry comparison for scandir",
 "dirent64": "Large file variant of the directory entry structure",
 "dirfd": "Function returning the file descriptor associated with an open directory stream",
 "fdopendir": "Function opening a directory stream from an existing file descriptor",
 "getdents": "Function reading raw directory entries from a file descriptor into a buffer",
 "getdents64": "Large file variant reading raw directory entries from a file descriptor",
 "ino64_t": "Large file variant of the inode number type",
 "off64_t": "Large file variant of the file offset type",
 "readdir64": "Large file variant reading the next entry from a directory stream",
 "readdir64_r": "Large file reentrant variant reading the next directory entry into caller storage",
 "readdir_r": "Reentrant function reading the next directory entry into caller provided storage",
 "scandir": "Function collecting selected directory entries into a sorted allocated array",
 "scandir64": "Large file variant collecting selected directory entries into a sorted array",
 "versionsort": "Comparison function sorting directory entries in natural version number order",
 "versionsort64": "Large file variant of the natural version order directory entry comparison",
}

def main():
    groups = {"types": _TYPES, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"dirent::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 29, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss104-c-dirent-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
