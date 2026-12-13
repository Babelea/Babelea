#!/usr/bin/env python3
"""Cycle 104 C threads gloss (SPEC 12.104).
Self-authored from general C knowledge, no external text
copied or consulted. Bounded scope: the 33 threads.h
subjects without purpose (C11 thread lifecycle, mutexes,
condition variables, thread specific storage and once
initialization). Sealed fresh68 prices it; in-set prices
dilution.
Forms: all, thrd (11 thread lifecycle functions, thread
types and the thread local storage specifier), rest (22
mutex, condition variable, thread specific storage and
once initialization subjects).
Usage: cycle104_c_threads_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss104t{FORM}" / "facts.tsv"

_THRD = {
 "thrd_create": "Function starting a new C11 thread running a given function with an argument",
 "thrd_current": "Function returning the identifier of the calling thread",
 "thrd_detach": "Function detaching a thread so its resources are released when it finishes without joining",
 "thrd_equal": "Function testing whether two thread identifiers refer to the same thread",
 "thrd_exit": "Function ending the calling thread with a result value for a joining thread",
 "thrd_join": "Function waiting for a thread to finish and collecting its result value",
 "thrd_sleep": "Function suspending the calling thread for a requested duration",
 "thrd_start_t": "Function pointer type for the entry function a new thread runs",
 "thrd_t": "Type identifying a C11 thread",
 "thrd_yield": "Function offering the processor to other runnable threads",
 "thread_local": "Storage specifier giving each thread its own separate copy of a variable",
}
_REST = {
 "ONCE_FLAG_INIT": "Initializer value for a once flag before any call once use",
 "TSS_DTOR_ITERATIONS": "Maximum number of times thread specific storage destructors are called at thread exit",
 "call_once": "Function running an initialization function exactly once across all threads",
 "cnd_broadcast": "Function waking all threads waiting on a condition variable",
 "cnd_destroy": "Function releasing the resources of a condition variable",
 "cnd_init": "Function initializing a condition variable for waiting and signaling",
 "cnd_signal": "Function waking one thread waiting on a condition variable",
 "cnd_timedwait": "Function waiting on a condition variable until signaled or a deadline passes",
 "cnd_wait": "Function waiting on a condition variable while releasing its mutex",
 "mtx_destroy": "Function releasing the resources of a mutex",
 "mtx_init": "Function initializing a mutex with a chosen plain recursive or timed type",
 "mtx_lock": "Function locking a mutex blocking until it becomes available",
 "mtx_timedlock": "Function locking a timed mutex giving up when a deadline passes",
 "mtx_trylock": "Function trying to lock a mutex without blocking if it is already held",
 "mtx_unlock": "Function unlocking a mutex held by the calling thread",
 "once_flag": "Type holding the state that ensures one time initialization runs only once",
 "tss_create": "Function creating a thread specific storage key with an optional destructor",
 "tss_delete": "Function deleting a thread specific storage key",
 "tss_dtor_t": "Function pointer type for a destructor cleaning up a thread specific value",
 "tss_get": "Function reading the calling thread value stored under a thread specific key",
 "tss_set": "Function storing a value for the calling thread under a thread specific key",
 "tss_t": "Type identifying a thread specific storage key",
}

def main():
    groups = {"thrd": _THRD, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"threads::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 33, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss104-c-threads-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
