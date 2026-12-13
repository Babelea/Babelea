#!/usr/bin/env python3
"""Cycle 108 C tar gloss (SPEC 12.108).
Self-authored from general C/tar knowledge, no external
text copied or consulted. Bounded scope: the 25 tar.h
subjects without purpose (archive entry type flags, mode
permission bits, and ustar magic and version values).
Sealed fresh76 prices it; in-set prices dilution.
Forms: all, types (9 entry type flags), rest (16 mode bits
and magic/version values).
Usage: cycle108_c_tar_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss108t{FORM}" / "facts.tsv"

_TYPES = {
 "AREGTYPE": "tar header type flag marking a regular file entry in an archive, the older spelling",
 "BLKTYPE": "tar header type flag marking a block device entry in an archive",
 "CHRTYPE": "tar header type flag marking a character device entry in an archive",
 "CONTTYPE": "tar header type flag marking a contiguous file entry in an archive",
 "DIRTYPE": "tar header type flag marking a directory entry in an archive",
 "FIFOTYPE": "tar header type flag marking a named pipe fifo entry in an archive",
 "LNKTYPE": "tar header type flag marking a hard link entry in an archive",
 "REGTYPE": "tar header type flag marking a regular file entry in an archive",
 "SYMTYPE": "tar header type flag marking a symbolic link entry in an archive",
}
_REST = {
 "TGEXEC": "tar mode bit granting the owning group execute permission in an archive entry",
 "TGREAD": "tar mode bit granting the owning group read permission in an archive entry",
 "TGWRITE": "tar mode bit granting the owning group write permission in an archive entry",
 "TMAGIC": "tar magic string identifying a ustar format archive header",
 "TMAGLEN": "tar constant giving the length of the magic field in a ustar header",
 "TOEXEC": "tar mode bit granting other users execute permission in an archive entry",
 "TOREAD": "tar mode bit granting other users read permission in an archive entry",
 "TOWRITE": "tar mode bit granting other users write permission in an archive entry",
 "TSGID": "tar mode bit making an extracted program run with the group identity of its owner group",
 "TSUID": "tar mode bit making an extracted program run with the user identity of its owner",
 "TSVTX": "tar mode bit marking the sticky bit on an archive entry directory",
 "TUEXEC": "tar mode bit granting the file owner execute permission in an archive entry",
 "TUREAD": "tar mode bit granting the file owner read permission in an archive entry",
 "TUWRITE": "tar mode bit granting the file owner write permission in an archive entry",
 "TVERSION": "tar version string stored in a ustar format archive header",
 "TVERSLEN": "tar constant giving the length of the version field in a ustar header",
}

def main():
    groups = {"types": _TYPES, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"tar::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 25, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss108-c-tar-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
