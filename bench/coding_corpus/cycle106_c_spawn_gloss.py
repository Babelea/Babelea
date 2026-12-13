#!/usr/bin/env python3
"""Cycle 106 C spawn gloss (SPEC 12.106).
Self-authored from general C/POSIX knowledge, no external
text copied or consulted. Bounded scope: the 27 spawn.h
subjects without purpose (spawn attribute flags, attribute
accessors, file action additions and the attribute types).
Sealed fresh72 prices it; in-set prices dilution.
Forms: all, flags (8 POSIX_SPAWN attribute flag macros),
rest (19 attribute accessors, file action additions and
types).
Usage: cycle106_c_spawn_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss106s{FORM}" / "facts.tsv"

_FLAGS = {
 "POSIX_SPAWN_RESETIDS": "Spawn attribute flag resetting the child effective user and group ids to the real ids",
 "POSIX_SPAWN_SETPGROUP": "Spawn attribute flag placing the child in the process group stored in the attributes",
 "POSIX_SPAWN_SETSCHEDPARAM": "Spawn attribute flag applying the scheduling parameters stored in the attributes to the child",
 "POSIX_SPAWN_SETSCHEDULER": "Spawn attribute flag applying the scheduling policy and parameters stored in the attributes to the child",
 "POSIX_SPAWN_SETSID": "Spawn attribute flag making the child start in a new session",
 "POSIX_SPAWN_SETSIGDEF": "Spawn attribute flag resetting the signals listed in the attributes to their default disposition in the child",
 "POSIX_SPAWN_SETSIGMASK": "Spawn attribute flag setting the child signal mask from the attributes",
 "POSIX_SPAWN_USEVFORK": "Spawn attribute flag asking for the child to be created with vfork",
}
_REST = {
 "posix_spawn_file_actions_addchdir_np": "Adds changing the working directory by path before exec to a spawn file actions list",
 "posix_spawn_file_actions_addfchdir_np": "Adds changing the working directory by open directory descriptor before exec to a spawn file actions list",
 "posix_spawn_file_actions_t": "Type holding the list of file operations a spawned child performs before exec",
 "posix_spawnattr_destroy": "Destroys a spawn attributes object and releases its resources",
 "posix_spawnattr_getflags": "Reads the flags stored in a spawn attributes object",
 "posix_spawnattr_getpgroup": "Reads the process group id stored in a spawn attributes object",
 "posix_spawnattr_getschedparam": "Reads the scheduling parameters stored in a spawn attributes object",
 "posix_spawnattr_getschedpolicy": "Reads the scheduling policy stored in a spawn attributes object",
 "posix_spawnattr_getsigdefault": "Reads the set of signals to reset to default stored in a spawn attributes object",
 "posix_spawnattr_getsigmask": "Reads the signal mask stored in a spawn attributes object",
 "posix_spawnattr_init": "Initializes a spawn attributes object to its default values",
 "posix_spawnattr_setflags": "Sets the flags stored in a spawn attributes object",
 "posix_spawnattr_setpgroup": "Sets the process group id a spawned child joins in the attributes",
 "posix_spawnattr_setschedparam": "Sets the scheduling parameters stored in a spawn attributes object",
 "posix_spawnattr_setschedpolicy": "Sets the scheduling policy stored in a spawn attributes object",
 "posix_spawnattr_setsigdefault": "Sets the signals reset to their default disposition in a spawned child",
 "posix_spawnattr_setsigmask": "Sets the signal mask a spawned child starts with in the attributes",
 "posix_spawnattr_t": "Type holding the attributes that control how a spawned child starts",
 "sched_param": "Structure holding the scheduling priority parameter for a process",
}

def main():
    groups = {"flags": _FLAGS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"spawn::{name}": text for name, text in chosen.items()}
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
    print(f"gloss106-c-spawn-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
