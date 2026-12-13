#!/usr/bin/env python3
"""Cycle 110 C sys/epoll gloss (SPEC 12.110).
Self-authored from general C/Linux knowledge, no
external text copied or consulted. Bounded scope: the
23 sys/epoll.h subjects without purpose (readiness
event bits, behaviour and creation flags, control
operations, the event enum, and the user data type).
Sealed fresh81 prices it; in-set prices dilution.
Forms: all, ev (12 readiness event bits), rest (11
behaviour and creation flags, control operations,
enum, and data type).
Usage: cycle110_c_epoll_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss110e{FORM}" / "facts.tsv"

_EV = {
 "EPOLLERR": "epoll event bit reporting an error condition on the watched descriptor",
 "EPOLLHUP": "epoll event bit reporting a hang up where the peer closed the connection",
 "EPOLLIN": "epoll event bit reporting data is available to read from the descriptor",
 "EPOLLMSG": "epoll event bit reporting a message arriving on the watched descriptor",
 "EPOLLNVAL": "epoll event bit reporting the watched descriptor is not valid or not open",
 "EPOLLOUT": "epoll event bit reporting the descriptor is writable with room to write",
 "EPOLLPRI": "epoll event bit reporting urgent priority data is available to read",
 "EPOLLRDBAND": "epoll event bit reporting priority band data is available to read",
 "EPOLLRDHUP": "epoll event bit reporting the peer shut down its writing side of the connection",
 "EPOLLRDNORM": "epoll event bit reporting normal data is available to read from the descriptor",
 "EPOLLWRBAND": "epoll event bit reporting priority band data can be written to the descriptor",
 "EPOLLWRNORM": "epoll event bit reporting normal data can be written to the descriptor",
}
_REST = {
 "EPOLLET": "epoll flag requesting edge triggered notification instead of level triggered reporting",
 "EPOLLEXCLUSIVE": "epoll flag waking only one waiting instance when an event arrives",
 "EPOLLONESHOT": "epoll flag disabling the descriptor after one event until it is rearmed",
 "EPOLLWAKEUP": "epoll flag keeping the system awake while an event is pending",
 "EPOLL_CLOEXEC": "epoll creation flag closing the new epoll descriptor when the program execs",
 "EPOLL_CTL_ADD": "epoll control operation adding a descriptor to the interest list",
 "EPOLL_CTL_DEL": "epoll control operation removing a descriptor from the interest list",
 "EPOLL_CTL_MOD": "epoll control operation changing the events watched for a descriptor",
 "EPOLL_EVENTS": "epoll enum type naming the event bits reported for watched descriptors",
 "EPOLL_NONBLOCK": "epoll flag value requesting nonblocking operation for the descriptor",
 "epoll_data_t": "epoll type carrying user data such as a pointer or descriptor returned with an event",
}

def main():
    groups = {"ev": _EV, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::epoll::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 23, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss110-c-epoll-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
