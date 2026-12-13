#!/usr/bin/env python3
"""Cycle 100 C sched gloss (SPEC 12.100).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 41 sched.h subjects
without purpose (clone flags, scheduling policies, the cpu set
type and the memory functions declared alongside). Sealed
fresh60 prices it; in-set prices dilution.
Forms: all, clone (25 CLONE_ flags and CSIGNAL), rest
(15 scheduling policies, cpu set, parameter struct and memory
functions).
Usage: cycle100_c_sched_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss100c{FORM}" / "facts.tsv"

_CLONE = {
 "CLONE_CHILD_CLEARTID": "Clone flag clearing the child thread identifier in memory when the child exits",
 "CLONE_CHILD_SETTID": "Clone flag storing the child thread identifier into child memory",
 "CLONE_DETACHED": "Clone flag for a detached child that the parent does not wait for",
 "CLONE_FILES": "Clone flag sharing the open file descriptor table between parent and child",
 "CLONE_FS": "Clone flag sharing filesystem information such as root and working directory and umask",
 "CLONE_IO": "Clone flag sharing the I/O context and disk scheduling state with the parent",
 "CLONE_NEWCGROUP": "Clone flag creating the child in a new cgroup namespace",
 "CLONE_NEWIPC": "Clone flag creating the child in a new System V IPC and message queue namespace",
 "CLONE_NEWNET": "Clone flag creating the child in a new network namespace with its own interfaces",
 "CLONE_NEWNS": "Clone flag creating the child in a new mount namespace",
 "CLONE_NEWPID": "Clone flag creating the child in a new process identifier namespace",
 "CLONE_NEWTIME": "Clone flag creating the child in a new time namespace with offset clocks",
 "CLONE_NEWUSER": "Clone flag creating the child in a new user namespace with its own user identifiers",
 "CLONE_NEWUTS": "Clone flag creating the child in a new UTS namespace with its own hostname",
 "CLONE_PARENT": "Clone flag making the new child share the parent of the caller instead of the caller",
 "CLONE_PARENT_SETTID": "Clone flag storing the child thread identifier into parent memory",
 "CLONE_PIDFD": "Clone flag returning a file descriptor referring to the new child process",
 "CLONE_PTRACE": "Clone flag keeping the child traced by a debugger tracing the parent",
 "CLONE_SETTLS": "Clone flag setting the thread local storage descriptor for the child",
 "CLONE_SIGHAND": "Clone flag sharing the signal handler table between parent and child",
 "CLONE_SYSVSEM": "Clone flag sharing the System V semaphore adjustment list with the parent",
 "CLONE_THREAD": "Clone flag placing the child in the same thread group as the parent",
 "CLONE_UNTRACED": "Clone flag preventing a tracing parent from forcing tracing on the child",
 "CLONE_VFORK": "Clone flag suspending the parent until the child execs or exits, sharing memory meanwhile",
 "CLONE_VM": "Clone flag sharing the same address space and memory between parent and child",
 "CSIGNAL": "Mask of clone flag bits selecting the signal sent to the parent when the child exits",
}
_REST = {
 "CPU_SETSIZE": "Maximum number of processors a cpu set bitmask can represent",
 "SCHED_BATCH": "Scheduling policy for batch style background work that yields the processor readily",
 "SCHED_DEADLINE": "Scheduling policy granting a runtime budget within a period before a deadline",
 "SCHED_FIFO": "Realtime scheduling policy running first in first out until it blocks or yields",
 "SCHED_IDLE": "Scheduling policy running only when the processor would otherwise be idle",
 "SCHED_OTHER": "Default time sharing scheduling policy for ordinary processes",
 "SCHED_RESET_ON_FORK": "Scheduling flag resetting a realtime policy to the default in forked children",
 "SCHED_RR": "Realtime scheduling policy rotating among equal priority tasks in round robin time slices",
 "calloc": "Function allocating zero initialized memory for an array of elements",
 "cpu_set_t": "Type of a bitmask set of processors used for processor affinity",
 "free": "Function releasing memory previously allocated on the heap",
 "memcmp": "Function comparing two memory blocks byte by byte",
 "memcpy": "Function copying a block of memory from one address to another",
 "memset": "Function filling a block of memory with a repeated byte value",
 "sched_param": "Structure holding the scheduling priority parameter for a policy",
}

def main():
    groups = {"clone": _CLONE, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sched::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 41, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss100-c-sched-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
