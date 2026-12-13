#!/usr/bin/env python3
"""Cycle 101 C time gloss (SPEC 12.101).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 38 time.h subjects
without purpose (clock identifiers, timer and conversion
functions, timezone variables and structures). Sealed fresh62
prices it; in-set prices dilution.
Forms: all, clock (13 clock identifiers and ticks per second),
rest (25 functions, variables, structures and other macros).
Usage: cycle101_c_time_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss101t{FORM}" / "facts.tsv"

_CLOCK = {
 "CLOCKS_PER_SEC": "Number of processor clock ticks per second returned by the clock function",
 "CLOCK_BOOTTIME": "Clock measuring elapsed time since boot including time spent suspended",
 "CLOCK_BOOTTIME_ALARM": "Alarm clock based on boot time including suspend that can wake the system",
 "CLOCK_MONOTONIC": "Clock measuring steadily increasing elapsed time unaffected by wall clock changes",
 "CLOCK_MONOTONIC_COARSE": "Faster coarse grained version of the steadily increasing elapsed time clock",
 "CLOCK_MONOTONIC_RAW": "Raw hardware based steadily increasing clock without frequency adjustments",
 "CLOCK_PROCESS_CPUTIME_ID": "Clock measuring processor time consumed by the calling process",
 "CLOCK_REALTIME": "Wall clock measuring calendar time since the epoch that can be set",
 "CLOCK_REALTIME_ALARM": "Alarm wall clock based on calendar time that can wake the system",
 "CLOCK_REALTIME_COARSE": "Faster coarse grained version of the calendar wall clock",
 "CLOCK_SGI_CYCLE": "Clock measuring raw processor cycle counter ticks on SGI hardware",
 "CLOCK_TAI": "Wall clock measuring International Atomic Time without leap second adjustments",
 "CLOCK_THREAD_CPUTIME_ID": "Clock measuring processor time consumed by the calling thread",
}
_REST = {
 "NULL": "Null pointer constant representing a pointer that points to nothing",
 "TIMER_ABSTIME": "Flag requesting a timer or sleep use an absolute deadline instead of a relative interval",
 "TIME_UTC": "Time base identifier for coordinated universal time used by timespec_get",
 "asctime_r": "Reentrant function converting a broken down time structure to a string in a caller supplied buffer",
 "clock_getcpuclockid": "Function obtaining the clock identifier measuring processor time of a given process",
 "clock_nanosleep": "Function sleeping for an interval measured by a chosen clock with nanosecond precision",
 "clock_settime": "Function setting the current value of a chosen clock",
 "ctime_r": "Reentrant function converting calendar time to a string in a caller supplied buffer",
 "daylight": "Variable indicating whether daylight saving time applies in the local timezone",
 "getdate_err": "Variable holding the error code from the most recent getdate call",
 "itimerspec": "Structure holding initial expiration and repeat interval for a POSIX interval timer",
 "sigevent": "Structure describing how a process is notified when an asynchronous event occurs",
 "stime": "Function setting the system calendar time from seconds since the epoch",
 "strftime_l": "Function formatting broken down time into a string using a specified locale",
 "strptime": "Function parsing a date and time string into broken down time fields",
 "timegm": "Function converting broken down coordinated universal time to seconds since the epoch",
 "timer_create": "Function creating a POSIX per process interval timer that notifies on expiration",
 "timer_delete": "Function deleting a POSIX interval timer and releasing its resources",
 "timer_getoverrun": "Function reporting how many extra expirations a timer missed before delivery",
 "timer_gettime": "Function reading remaining time and interval of a POSIX interval timer",
 "timer_settime": "Function arming or disarming a POSIX interval timer with expiration and interval",
 "timezone": "Variable holding seconds west of coordinated universal time for standard local time",
 "tm": "Structure holding broken down calendar time fields such as year month day and hour",
 "tzname": "Array of names for standard and daylight saving local time zones",
 "tzset": "Function initializing timezone information from the environment",
}

def main():
    groups = {"clock": _CLOCK, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"time::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 38, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss101-c-time-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
