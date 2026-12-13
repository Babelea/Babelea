#!/usr/bin/env python3
"""Cycle 105 C sys/inotify gloss (SPEC 12.105).
Self-authored from general C/Linux knowledge, no external
text copied or consulted. Bounded scope: the 28
sys/inotify.h subjects without purpose (filesystem event
mask bits, watch option flags and the event structure).
Sealed fresh71 prices it; in-set prices dilution. Chained
on the adopted float form when priced second.
Forms: all, events (15 filesystem event mask bits), rest
(13 watch option flags, status bits and the event
structure).
Usage: cycle105_c_inotify_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss105i{FORM}" / "facts.tsv"

_EVENTS = {
 "IN_ACCESS": "Inotify event mask bit reporting that a file was read",
 "IN_ALL_EVENTS": "Inotify event mask bit combining all the inotify event bits",
 "IN_ATTRIB": "Inotify event mask bit reporting that file metadata such as permissions or timestamps changed",
 "IN_CLOSE": "Inotify event mask bit combining the close after writing and close without writing events",
 "IN_CLOSE_NOWRITE": "Inotify event mask bit reporting that a file opened read only was closed",
 "IN_CLOSE_WRITE": "Inotify event mask bit reporting that a file opened for writing was closed",
 "IN_CREATE": "Inotify event mask bit reporting that a file or directory was created in a watched directory",
 "IN_DELETE": "Inotify event mask bit reporting that a file or directory was deleted from a watched directory",
 "IN_DELETE_SELF": "Inotify event mask bit reporting that a watched file itself was deleted",
 "IN_MODIFY": "Inotify event mask bit reporting that a file was modified",
 "IN_MOVE": "Inotify event mask bit combining the moved from and moved to events",
 "IN_MOVED_FROM": "Inotify event mask bit reporting that a file was moved out of a watched directory",
 "IN_MOVED_TO": "Inotify event mask bit reporting that a file was moved into a watched directory",
 "IN_MOVE_SELF": "Inotify event mask bit reporting that a watched file itself was moved",
 "IN_OPEN": "Inotify event mask bit reporting that a file was opened",
}
_REST = {
 "IN_CLOEXEC": "Inotify flag making the inotify file descriptor close on exec",
 "IN_DONT_FOLLOW": "Inotify watch flag refusing to follow a symbolic link when watching its target path",
 "IN_EXCL_UNLINK": "Inotify watch flag stopping events for children after they are unlinked from the watched directory",
 "IN_IGNORED": "Inotify event bit reporting that a watch was removed automatically or by request",
 "IN_ISDIR": "Inotify event bit marking that the subject of an event is a directory",
 "IN_MASK_ADD": "Inotify watch flag adding event bits to an existing watch mask instead of replacing it",
 "IN_MASK_CREATE": "Inotify watch flag failing if a watch already exists for the path instead of updating it",
 "IN_NONBLOCK": "Inotify flag making reads from the inotify file descriptor nonblocking",
 "IN_ONESHOT": "Inotify watch flag removing the watch after the first event is delivered",
 "IN_ONLYDIR": "Inotify watch flag asking for events only when the watched path is a directory",
 "IN_Q_OVERFLOW": "Inotify event bit reporting that the event queue overflowed and events were lost",
 "IN_UNMOUNT": "Inotify event bit reporting that the filesystem holding a watched object was unmounted",
 "inotify_event": "Structure describing one filesystem event read from the inotify descriptor",
}

def main():
    groups = {"events": _EVENTS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::inotify::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 28, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss105-c-inotify-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
