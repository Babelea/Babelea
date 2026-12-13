#!/usr/bin/env python3
"""Cycle 99 C sys/resource gloss (SPEC 12.99).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 46 sys/resource.h
subjects without purpose (resource limit selectors and values,
priority selectors, usage selectors and the limit/priority
functions). Sealed fresh58 prices it; in-set prices dilution.
Forms: all, lim (24 RLIMIT_ selectors and RLIM_ values), rest
(22 priority and usage selectors, functions and structures).
Usage: cycle99_c_resource_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss99r{FORM}" / "facts.tsv"

_LIM = {
 "RLIM64_INFINITY": "Value meaning no limit for a 64 bit resource limit",
 "RLIM64_SAVED_CUR": "Saved current value marker for a 64 bit resource limit that cannot be represented",
 "RLIM64_SAVED_MAX": "Saved maximum value marker for a 64 bit resource limit that cannot be represented",
 "RLIMIT_AS": "Resource limit on the total virtual address space size of a process",
 "RLIMIT_CORE": "Resource limit on the maximum size of a core dump file",
 "RLIMIT_CPU": "Resource limit on processor time a process may consume in seconds",
 "RLIMIT_DATA": "Resource limit on the data segment size of a process",
 "RLIMIT_FSIZE": "Resource limit on the maximum size of a file a process may create",
 "RLIMIT_LOCKS": "Resource limit on the number of file locks a process may hold",
 "RLIMIT_MEMLOCK": "Resource limit on memory a process may lock into RAM",
 "RLIMIT_MSGQUEUE": "Resource limit on bytes allocated for POSIX message queues",
 "RLIMIT_NICE": "Resource limit on how far a process may raise its scheduling priority",
 "RLIMIT_NLIMITS": "Number of resource limit selectors defined",
 "RLIMIT_NOFILE": "Resource limit on the number of open file descriptors a process may have",
 "RLIMIT_NPROC": "Resource limit on the number of processes or threads for a user",
 "RLIMIT_RSS": "Resource limit on the resident set size of a process in memory",
 "RLIMIT_RTPRIO": "Resource limit on the realtime scheduling priority a process may request",
 "RLIMIT_RTTIME": "Resource limit on realtime processor time before blocking in microseconds",
 "RLIMIT_SIGPENDING": "Resource limit on the number of queued pending signals",
 "RLIMIT_STACK": "Resource limit on the main thread stack size of a process",
 "RLIM_INFINITY": "Value meaning no limit for a resource limit",
 "RLIM_NLIMITS": "Number of resource limit selectors defined",
 "RLIM_SAVED_CUR": "Saved current value marker for a resource limit that cannot be represented",
 "RLIM_SAVED_MAX": "Saved maximum value marker for a resource limit that cannot be represented",
}
_REST = {
 "PRIO_MAX": "Highest priority value bound for process scheduling priority",
 "PRIO_MIN": "Lowest priority value bound for process scheduling priority",
 "PRIO_PGRP": "Priority selector naming a whole process group",
 "PRIO_PROCESS": "Priority selector naming a single process",
 "PRIO_USER": "Priority selector naming all processes of a user",
 "RUSAGE_CHILDREN": "Usage selector for terminated and waited for child processes",
 "RUSAGE_SELF": "Usage selector for the calling process itself",
 "RUSAGE_THREAD": "Usage selector for the calling thread itself",
 "getpriority": "Function reading the scheduling priority of a process group or user",
 "getrlimit": "Function reading the current and maximum value of a resource limit",
 "getrlimit64": "Function reading a resource limit using 64 bit values",
 "getrusage": "Function reporting resource usage statistics such as processor time and page faults",
 "prlimit": "Function reading or setting resource limits of another process by its identifier",
 "prlimit64": "Function reading or setting resource limits of another process using 64 bit values",
 "rlim64_t": "Type holding a 64 bit resource limit value",
 "rlim_t": "Type holding a resource limit value",
 "rlimit": "Structure holding the current soft and maximum hard value of a resource limit",
 "rlimit64": "Structure holding soft and hard resource limit values in 64 bit form",
 "rusage": "Structure holding resource usage statistics for a process",
 "setpriority": "Function setting the scheduling priority of a process group or user",
 "setrlimit": "Function setting the current and maximum value of a resource limit",
 "setrlimit64": "Function setting a resource limit using 64 bit values",
}

def main():
    groups = {"lim": _LIM, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::resource::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 46, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss99-c-resource-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
