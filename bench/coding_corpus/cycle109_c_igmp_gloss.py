#!/usr/bin/env python3
"""Cycle 109 C netinet/igmp gloss (SPEC 12.109).
Self-authored from general C/IGMP knowledge, no external
text copied or consulted. Bounded scope: the 24
netinet/igmp.h subjects without purpose (message type
values, timer and host state values, router version
values, and the message header struct). Sealed fresh78
prices it; in-set prices dilution.
Forms: all, msgs (13 message type values), rest (11
length, timer, state, and router values plus struct).
Usage: cycle109_c_igmp_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss109i{FORM}" / "facts.tsv"

_MSGS = {
 "IGMP_DVMRP": "IGMP message type value marking a distance vector multicast routing protocol message",
 "IGMP_HOST_LEAVE_MESSAGE": "IGMP message type value with the older name for a host leaving a multicast group",
 "IGMP_HOST_MEMBERSHIP_QUERY": "IGMP message type value with the older name for a query asking hosts about group membership",
 "IGMP_HOST_MEMBERSHIP_REPORT": "IGMP message type value with the older name for a host reporting group membership",
 "IGMP_HOST_NEW_MEMBERSHIP_REPORT": "IGMP message type value with the older name for a host newly joining a multicast group",
 "IGMP_MEMBERSHIP_QUERY": "IGMP message type value asking hosts to report their multicast group membership",
 "IGMP_MTRACE": "IGMP message type value marking a multicast trace request message",
 "IGMP_MTRACE_RESP": "IGMP message type value marking a multicast trace response message",
 "IGMP_PIM": "IGMP message type value marking a protocol independent multicast message",
 "IGMP_TRACE": "IGMP message type value marking a multicast trace message",
 "IGMP_V1_MEMBERSHIP_REPORT": "IGMP message type value reporting group membership under version 1",
 "IGMP_V2_LEAVE_GROUP": "IGMP message type value a host sends when leaving a multicast group under version 2",
 "IGMP_V2_MEMBERSHIP_REPORT": "IGMP message type value reporting group membership under version 2",
}
_REST = {
 "IGMP_AWAKENING_MEMBER": "IGMP host state value for a member coming back to active reporting",
 "IGMP_DELAYING_MEMBER": "IGMP host state value meaning a membership report is pending while a delay timer runs",
 "IGMP_IDLE_MEMBER": "IGMP host state value for a member with no membership report pending",
 "IGMP_LAZY_MEMBER": "IGMP host state value for a member letting another host report the group",
 "IGMP_MAX_HOST_REPORT_DELAY": "IGMP constant giving the longest delay before a host sends a membership report",
 "IGMP_MINLEN": "IGMP constant giving the minimum length of an IGMP message header",
 "IGMP_SLEEPING_MEMBER": "IGMP host state value for a member quiet while another host reports",
 "IGMP_TIMER_SCALE": "IGMP constant giving the scale factor applied to report delay timer values",
 "IGMP_v1_ROUTER": "IGMP value marking that the querier router on an interface speaks version 1",
 "IGMP_v2_ROUTER": "IGMP value marking that the querier router on an interface speaks version 2",
 "igmp": "IGMP struct holding the message type, checksum, and group address of a message header",
}

def main():
    groups = {"msgs": _MSGS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"netinet::igmp::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 24, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss109-c-igmp-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
