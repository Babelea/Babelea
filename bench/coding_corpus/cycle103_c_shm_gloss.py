#!/usr/bin/env python3
"""Cycle 103 C sys/shm gloss (SPEC 12.103).
Self-authored from general C/Linux knowledge, no external
text copied or consulted. Bounded scope: the 34 sys/shm.h
subjects without purpose (System V shared memory functions,
control commands, attach flags and huge page options).
Sealed fresh67 prices it; in-set prices dilution. Chained
on the adopted math form when priced second.
Forms: all, ops (18 shared memory functions, control
commands, permissions and attach flags), rest (16 huge
page size options and the no reserve flag).
Usage: cycle103_c_shm_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss103s{FORM}" / "facts.tsv"

_OPS = {
 "SHM_DEST": "Flag marking a shared memory segment as scheduled for destruction",
 "SHM_EXEC": "Attach flag allowing execution of code stored in a shared memory segment",
 "SHM_INFO": "Control command returning system wide shared memory limits and usage information",
 "SHM_LOCK": "Control command locking a shared memory segment in memory so it is not swapped out",
 "SHM_LOCKED": "Flag showing a shared memory segment is locked in memory",
 "SHM_R": "Permission bit allowing reading a shared memory segment",
 "SHM_RDONLY": "Attach flag mapping a shared memory segment read only",
 "SHM_REMAP": "Attach flag replacing any existing mapping at the requested attach address",
 "SHM_RND": "Attach flag rounding the requested attach address down to a page boundary",
 "SHM_STAT": "Control command returning status information about a shared memory segment",
 "SHM_STAT_ANY": "Control command returning status for any segment regardless of read permission",
 "SHM_UNLOCK": "Control command unlocking a shared memory segment so it can be swapped out again",
 "SHM_W": "Permission bit allowing writing a shared memory segment",
 "shmat": "Function attaching a System V shared memory segment into the calling process address space",
 "shmatt_t": "Type counting how many processes are attached to a shared memory segment",
 "shmctl": "Function performing control operations such as removing or querying a shared memory segment",
 "shmdt": "Function detaching a shared memory segment from the calling process address space",
 "shmget": "Function creating or opening a System V shared memory segment identified by a key",
}
_REST = {
 "SHM_HUGETLB": "Flag allocating a shared memory segment backed by huge pages",
 "SHM_HUGE_16GB": "Huge page size option requesting sixteen gigabyte pages for a shared memory segment",
 "SHM_HUGE_16MB": "Huge page size option requesting sixteen megabyte pages for a shared memory segment",
 "SHM_HUGE_1GB": "Huge page size option requesting one gigabyte pages for a shared memory segment",
 "SHM_HUGE_1MB": "Huge page size option requesting one megabyte pages for a shared memory segment",
 "SHM_HUGE_256MB": "Huge page size option requesting two hundred fifty six megabyte pages for a shared memory segment",
 "SHM_HUGE_2GB": "Huge page size option requesting two gigabyte pages for a shared memory segment",
 "SHM_HUGE_2MB": "Huge page size option requesting two megabyte pages for a shared memory segment",
 "SHM_HUGE_32MB": "Huge page size option requesting thirty two megabyte pages for a shared memory segment",
 "SHM_HUGE_512KB": "Huge page size option requesting five hundred twelve kilobyte pages for a shared memory segment",
 "SHM_HUGE_512MB": "Huge page size option requesting five hundred twelve megabyte pages for a shared memory segment",
 "SHM_HUGE_64KB": "Huge page size option requesting sixty four kilobyte pages for a shared memory segment",
 "SHM_HUGE_8MB": "Huge page size option requesting eight megabyte pages for a shared memory segment",
 "SHM_HUGE_MASK": "Mask extracting the huge page size encoding from shared memory creation flags",
 "SHM_HUGE_SHIFT": "Shift position where the huge page size encoding sits in shared memory creation flags",
 "SHM_NORESERVE": "Flag creating a shared memory segment without reserving swap space for it",
}

def main():
    groups = {"ops": _OPS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::shm::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 34, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss103-c-shm-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
