#!/usr/bin/env python3
"""Cycle 91 C sys/fanotify gloss (SPEC 12.91).
Self-authored from general Linux knowledge, no external text
copied or consulted. Bounded scope: the 69 sys/fanotify.h
subjects without purpose (FAN_* event masks, mark/init/report
flags, permission responses, event structs, fanotify_init and
fanotify_mark). Sealed fresh43 prices it; in-set prices
dilution. Forms: all, ev (event masks), rest.
Usage: cycle91_c_fanotify_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss91f{FORM}" / "facts.tsv"

_EV = {
 "FAN_ACCESS": "Fanotify event mask for a file being read accessed",
 "FAN_ACCESS_PERM": "Fanotify permission event mask before a file is read accessed",
 "FAN_ATTRIB": "Fanotify event mask for file metadata attributes changing",
 "FAN_CLOSE": "Fanotify event mask for a file being closed",
 "FAN_CLOSE_NOWRITE": "Fanotify event mask for a file closed after read only access",
 "FAN_CLOSE_WRITE": "Fanotify event mask for a file closed after being opened for writing",
 "FAN_CREATE": "Fanotify event mask for a file or directory being created",
 "FAN_DELETE": "Fanotify event mask for a file or directory being deleted",
 "FAN_DELETE_SELF": "Fanotify event mask for the watched object itself being deleted",
 "FAN_DIR_MODIFY": "Fanotify event mask for a directory entry changing",
 "FAN_EVENT_ON_CHILD": "Fanotify flag reporting events on children of a watched directory",
 "FAN_MODIFY": "Fanotify event mask for a file content being modified written",
 "FAN_MOVE": "Fanotify event mask for a file or directory being moved renamed",
 "FAN_MOVED_FROM": "Fanotify event mask for a file moved out of a watched directory",
 "FAN_MOVED_TO": "Fanotify event mask for a file moved into a watched directory",
 "FAN_MOVE_SELF": "Fanotify event mask for the watched object itself being moved",
 "FAN_ONDIR": "Fanotify flag reporting events for directories themselves",
 "FAN_OPEN": "Fanotify event mask for a file being opened",
 "FAN_OPEN_EXEC": "Fanotify event mask for a file being opened for execution",
 "FAN_OPEN_EXEC_PERM": "Fanotify permission event mask before a file is opened for execution",
 "FAN_OPEN_PERM": "Fanotify permission event mask before a file is opened",
 "FAN_Q_OVERFLOW": "Fanotify event mask reporting the event queue overflowed",
}
_REST = {
 "FANOTIFY_METADATA_VERSION": "Version number of the fanotify event metadata format",
 "FAN_ALLOW": "Fanotify permission response allowing the access",
 "FAN_ALL_CLASS_BITS": "Mask of all fanotify notification class bits",
 "FAN_ALL_EVENTS": "Mask of all fanotify event types",
 "FAN_ALL_INIT_FLAGS": "Mask of all fanotify init flags",
 "FAN_ALL_MARK_FLAGS": "Mask of all fanotify mark flags",
 "FAN_ALL_OUTGOING_EVENTS": "Mask of fanotify events delivered to userspace",
 "FAN_ALL_PERM_EVENTS": "Mask of all fanotify permission events",
 "FAN_AUDIT": "Fanotify response flag asking for an audit record of the decision",
 "FAN_CLASS_CONTENT": "Fanotify class for content access permission events",
 "FAN_CLASS_NOTIF": "Fanotify class for plain notification events",
 "FAN_CLASS_PRE_CONTENT": "Fanotify class for pre content permission events before access",
 "FAN_CLOEXEC": "Fanotify init flag setting close on exec for the group file descriptor",
 "FAN_DENY": "Fanotify permission response denying the access",
 "FAN_ENABLE_AUDIT": "Fanotify init flag enabling audit logging of permission decisions",
 "FAN_EVENT_INFO_TYPE_DFID": "Fanotify event info type carrying a directory file handle identifier",
 "FAN_EVENT_INFO_TYPE_DFID_NAME": "Fanotify event info type carrying a directory handle and file name",
 "FAN_EVENT_INFO_TYPE_FID": "Fanotify event info type carrying a file handle identifier",
 "FAN_EVENT_METADATA_LEN": "Length of the fanotify event metadata structure",
 "FAN_EVENT_NEXT": "Macro advancing to the next fanotify event in a buffer",
 "FAN_EVENT_OK": "Macro testing whether a fanotify event fits in the remaining buffer",
 "FAN_MARK_ADD": "Fanotify mark flag adding a mark to a filesystem object",
 "FAN_MARK_DONT_FOLLOW": "Fanotify mark flag not following symbolic links",
 "FAN_MARK_FILESYSTEM": "Fanotify mark flag watching a whole filesystem",
 "FAN_MARK_FLUSH": "Fanotify mark flag removing all marks of a type",
 "FAN_MARK_IGNORED_MASK": "Fanotify mark flag ignoring events in the given mask",
 "FAN_MARK_IGNORED_SURV_MODIFY": "Fanotify mark flag keeping the ignore mask after modification",
 "FAN_MARK_INODE": "Fanotify mark flag watching a single inode",
 "FAN_MARK_MOUNT": "Fanotify mark flag watching a whole mount point",
 "FAN_MARK_ONLYDIR": "Fanotify mark flag requiring the target to be a directory",
 "FAN_MARK_REMOVE": "Fanotify mark flag removing a mark from a filesystem object",
 "FAN_MARK_TYPE_MASK": "Mask of fanotify mark target type bits",
 "FAN_NOFD": "Fanotify event file descriptor value when no descriptor is given",
 "FAN_NONBLOCK": "Fanotify init flag making reads from the group nonblocking",
 "FAN_REPORT_DFID_NAME": "Fanotify init flag reporting directory handle and name in events",
 "FAN_REPORT_DIR_FID": "Fanotify init flag reporting directory file handles in events",
 "FAN_REPORT_FID": "Fanotify init flag reporting file handles instead of descriptors",
 "FAN_REPORT_NAME": "Fanotify init flag reporting file names in events",
 "FAN_REPORT_TID": "Fanotify init flag reporting the thread id causing events",
 "FAN_UNLIMITED_MARKS": "Fanotify init flag removing the limit on number of marks",
 "FAN_UNLIMITED_QUEUE": "Fanotify init flag removing the limit on the event queue size",
 "fanotify_event_info_fid": "Structure carrying a file handle identifier in a fanotify event",
 "fanotify_event_info_header": "Structure header prefixing extra info records in a fanotify event",
 "fanotify_event_metadata": "Structure describing one fanotify event read from the group",
 "fanotify_init": "Function creating a fanotify notification group",
 "fanotify_mark": "Function adding removing or modifying a fanotify mark",
 "fanotify_response": "Structure answering a fanotify permission event",
}

def main():
    groups = {"ev": _EV, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::fanotify::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 69, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss91-c-fanotify-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
