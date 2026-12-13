#!/usr/bin/env python3
"""Cycle 90 C pthread gloss (SPEC 12.90).
Self-authored from general POSIX threads knowledge, no
external text copied or consulted. Bounded scope: the 78
pthread.h subjects without purpose (PTHREAD_* constants,
attribute-object accessors for attr/barrier/cond/mutex/
rwlock, affinity and naming extensions), chained on the
adopted sys/stat form. Sealed fresh41 prices it; in-set
prices dilution. Forms: all, mac (PTHREAD_*), rest.
Usage: cycle90_c_pthread_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss90p{FORM}" / "facts.tsv"

_MAC = {
 "PTHREAD_BARRIER_SERIAL_THREAD": "Return value identifying the one thread serialized at a barrier",
 "PTHREAD_CANCELED": "Exit status value of a thread that was canceled",
 "PTHREAD_CANCEL_ASYNCHRONOUS": "Cancellation type acting immediately at any point",
 "PTHREAD_CANCEL_DEFERRED": "Cancellation type acting only at cancellation points",
 "PTHREAD_CANCEL_DISABLE": "Cancellation state disabling thread cancellation",
 "PTHREAD_CANCEL_ENABLE": "Cancellation state enabling thread cancellation",
 "PTHREAD_CANCEL_MASKED": "Cancellation state masking cancellation during cleanup",
 "PTHREAD_COND_INITIALIZER": "Static initializer for a condition variable",
 "PTHREAD_CREATE_DETACHED": "Detach state making a new thread detached so it cannot be joined",
 "PTHREAD_CREATE_JOINABLE": "Detach state making a new thread joinable",
 "PTHREAD_EXPLICIT_SCHED": "Scheduling inheritance taking explicit attributes instead of the creator policy",
 "PTHREAD_INHERIT_SCHED": "Scheduling inheritance inheriting the creator thread policy",
 "PTHREAD_MUTEX_DEFAULT": "Default mutex type with undefined relock behavior",
 "PTHREAD_MUTEX_ERRORCHECK": "Mutex type reporting errors on relocking or unlocking by another thread",
 "PTHREAD_MUTEX_INITIALIZER": "Static initializer for a mutex",
 "PTHREAD_MUTEX_NORMAL": "Mutex type deadlocking when relocked by its owner",
 "PTHREAD_MUTEX_RECURSIVE": "Mutex type selecting a recursive mutex the owner may lock repeatedly",
 "PTHREAD_MUTEX_ROBUST": "Mutex attribute value making a mutex robust against owner death",
 "PTHREAD_MUTEX_STALLED": "Mutex attribute value leaving a mutex stalled when its owner dies",
 "PTHREAD_NULL": "Null thread identifier value",
 "PTHREAD_ONCE_INIT": "Static initializer for a once control",
 "PTHREAD_PRIO_INHERIT": "Mutex protocol inheriting the priority of a waiting thread",
 "PTHREAD_PRIO_NONE": "Mutex protocol with no priority inheritance or ceiling",
 "PTHREAD_PRIO_PROTECT": "Mutex protocol protecting with a priority ceiling",
 "PTHREAD_PROCESS_PRIVATE": "Sharing scope keeping a synchronization object private to one process",
 "PTHREAD_PROCESS_SHARED": "Sharing scope sharing a synchronization object between processes",
 "PTHREAD_RWLOCK_INITIALIZER": "Static initializer for a read write lock",
 "PTHREAD_SCOPE_PROCESS": "Contention scope scheduling threads within the process",
 "PTHREAD_SCOPE_SYSTEM": "Contention scope scheduling threads system wide",
}
_REST = {
 "cpu_set_t": "Type holding a set of CPUs for thread affinity masks",
 "pthread_attr_getinheritsched": "Function reading the scheduling inheritance attribute of thread attributes",
 "pthread_attr_getschedparam": "Function reading scheduling parameters from thread attributes",
 "pthread_attr_getschedpolicy": "Function reading the scheduling policy from thread attributes",
 "pthread_attr_getscope": "Function reading the contention scope from thread attributes",
 "pthread_attr_setinheritsched": "Function setting the scheduling inheritance attribute of thread attributes",
 "pthread_attr_setschedparam": "Function setting scheduling parameters in thread attributes",
 "pthread_attr_setschedpolicy": "Function setting the scheduling policy in thread attributes",
 "pthread_attr_setscope": "Function setting the contention scope in thread attributes",
 "pthread_barrierattr_destroy": "Function destroying a barrier attributes object",
 "pthread_barrierattr_getpshared": "Function reading the process sharing of barrier attributes",
 "pthread_barrierattr_init": "Function initializing a barrier attributes object",
 "pthread_barrierattr_setpshared": "Function setting the process sharing of barrier attributes",
 "pthread_condattr_destroy": "Function destroying a condition variable attributes object",
 "pthread_condattr_getclock": "Function reading the clock used for condition variable timeouts",
 "pthread_condattr_getpshared": "Function reading the process sharing of condition attributes",
 "pthread_condattr_init": "Function initializing a condition variable attributes object",
 "pthread_condattr_setclock": "Function setting the clock used for condition variable timeouts",
 "pthread_condattr_setpshared": "Function setting the process sharing of condition attributes",
 "pthread_getaffinity_np": "Function reading the CPU affinity mask of a thread",
 "pthread_getattr_default_np": "Function reading the default thread attributes",
 "pthread_getattr_np": "Function reading the attributes of a running thread",
 "pthread_getconcurrency": "Function reading the concurrency level hint",
 "pthread_getcpuclockid": "Function getting the CPU time clock id of a thread",
 "pthread_getname_np": "Function reading the name of a thread",
 "pthread_mutex_getprioceiling": "Function reading the priority ceiling of a mutex",
 "pthread_mutex_setprioceiling": "Function setting the priority ceiling of a mutex",
 "pthread_mutexattr_destroy": "Function destroying a mutex attributes object",
 "pthread_mutexattr_getprioceiling": "Function reading the priority ceiling from mutex attributes",
 "pthread_mutexattr_getprotocol": "Function reading the priority protocol from mutex attributes",
 "pthread_mutexattr_getpshared": "Function reading the process sharing of mutex attributes",
 "pthread_mutexattr_getrobust": "Function reading the robust attribute of mutex attributes",
 "pthread_mutexattr_gettype": "Function reading the mutex type from mutex attributes",
 "pthread_mutexattr_init": "Function initializing a mutex attributes object",
 "pthread_mutexattr_setprioceiling": "Function setting the priority ceiling in mutex attributes",
 "pthread_mutexattr_setprotocol": "Function setting the priority protocol in mutex attributes",
 "pthread_mutexattr_setpshared": "Function setting the process sharing of mutex attributes",
 "pthread_mutexattr_setrobust": "Function setting the robust attribute of a mutex attributes object",
 "pthread_mutexattr_settype": "Function setting the mutex type in mutex attributes",
 "pthread_rwlockattr_destroy": "Function destroying a read write lock attributes object",
 "pthread_rwlockattr_getpshared": "Function reading the process sharing of read write lock attributes",
 "pthread_rwlockattr_init": "Function initializing a read write lock attributes object",
 "pthread_rwlockattr_setpshared": "Function setting the process sharing of read write lock attributes",
 "pthread_setaffinity_np": "Function setting the CPU affinity mask of a thread",
 "pthread_setattr_default_np": "Function setting the default thread attributes",
 "pthread_setconcurrency": "Function setting the concurrency level hint",
 "pthread_setname_np": "Function setting the name of a thread for debugging",
 "pthread_timedjoin_np": "Function joining a thread with a timeout",
 "pthread_tryjoin_np": "Function joining a thread only if it already finished",
}

def main():
    groups = {"mac": _MAC, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"pthread::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 78, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss90-c-pthread-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
