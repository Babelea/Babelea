#!/usr/bin/env python3
"""Cycle 96 C net/route gloss (SPEC 12.96).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 57 net/route.h subjects
without purpose (route flags, route cache flags, routing
message types, routing table classes and structures).
Sealed fresh52 prices it; in-set prices dilution.
Forms: all, flag (30 RTF_ route flags), rest (27 cache flags,
message types, table classes and structures).
Usage: cycle96_c_route_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss96r{FORM}" / "facts.tsv"

_FLAG = {
 "RTF_ADDRCLASSMASK": "Route flag mask selecting the address class bits of a route",
 "RTF_ADDRCONF": "Route flag marking a route installed by address autoconfiguration",
 "RTF_ALLONLINK": "Route flag treating every destination as being on the local link",
 "RTF_BROADCAST": "Route flag marking a broadcast route",
 "RTF_CACHE": "Route flag marking a cached route entry",
 "RTF_DEFAULT": "Route flag marking the default route",
 "RTF_DYNAMIC": "Route flag marking a route created by a redirect or daemon",
 "RTF_FLOW": "Route flag marking a route created for a specific flow",
 "RTF_GATEWAY": "Route flag marking a route that goes through a gateway",
 "RTF_HOST": "Route flag marking a host route to a single address",
 "RTF_INTERFACE": "Route flag marking an interface route",
 "RTF_IRTT": "Route flag saying the initial round trip time value is set",
 "RTF_LINKRT": "Route flag marking a route on a local link",
 "RTF_LOCAL": "Route flag marking a local route to this host",
 "RTF_MODIFIED": "Route flag marking a route modified by a redirect",
 "RTF_MSS": "Route flag saying the maximum segment size value is set",
 "RTF_MTU": "Route flag saying the maximum transmission unit value is set",
 "RTF_MULTICAST": "Route flag marking a multicast route",
 "RTF_NAT": "Route flag marking a route using network address translation",
 "RTF_NOFORWARD": "Route flag forbidding forwarding of packets on this route",
 "RTF_NONEXTHOP": "Route flag marking a route with no next hop gateway",
 "RTF_NOPMTUDISC": "Route flag disabling path MTU discovery for this route",
 "RTF_POLICY": "Route flag marking a policy based route",
 "RTF_REINSTATE": "Route flag asking to reinstate a route after a timeout",
 "RTF_REJECT": "Route flag marking a rejecting route that refuses packets",
 "RTF_STATIC": "Route flag marking a statically configured route",
 "RTF_THROW": "Route flag marking a throw route that stops policy lookup",
 "RTF_UP": "Route flag marking a route that is up and usable",
 "RTF_WINDOW": "Route flag saying the TCP window size value is set",
 "RTF_XRESOLVE": "Route flag asking an external resolver to resolve the route",
}
_REST = {
 "RTCF_DIRECTSRC": "Route cache flag for a direct source route",
 "RTCF_DOREDIRECT": "Route cache flag asking to send an ICMP redirect",
 "RTCF_LOG": "Route cache flag asking to log packets using this route",
 "RTCF_MASQ": "Route cache flag marking a masqueraded route",
 "RTCF_NAT": "Route cache flag marking address translation on this route",
 "RTCF_VALVE": "Route cache flag marking a special valve route entry",
 "RTMSG_ACK": "Routing message type acknowledging a routing request",
 "RTMSG_AR_FAILED": "Routing message type reporting address resolution failure",
 "RTMSG_CONTROL": "Routing message type for a routing control message",
 "RTMSG_DELDEVICE": "Routing message type reporting a network device was removed",
 "RTMSG_DELROUTE": "Routing message type reporting a route was deleted",
 "RTMSG_DELRULE": "Routing message type reporting a routing rule was deleted",
 "RTMSG_NEWDEVICE": "Routing message type reporting a new network device",
 "RTMSG_NEWROUTE": "Routing message type reporting a new route was added",
 "RTMSG_NEWRULE": "Routing message type reporting a new routing rule was added",
 "RTMSG_OVERRUN": "Routing message type reporting a routing message overrun",
 "RT_ADDRCLASS": "Macro extracting the address class from route flags",
 "RT_CLASS_DEFAULT": "Routing table class identifier for the default table",
 "RT_CLASS_LOCAL": "Routing table class identifier for the local table",
 "RT_CLASS_MAIN": "Routing table class identifier for the main table",
 "RT_CLASS_MAX": "Maximum routing table class identifier value",
 "RT_CLASS_UNSPEC": "Routing table class identifier for an unspecified table",
 "RT_LOCALADDR": "Macro testing whether an address is a local address",
 "RT_TOS": "Macro extracting the type of service from route flags",
 "in6_rtmsg": "Structure describing an IPv6 routing message",
 "rt_mss": "Macro naming the maximum segment size field of a route entry",
 "rtentry": "Structure describing a routing table entry for ioctl requests",
}

def main():
    groups = {"flag": _FLAG, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"net::route::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 57, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss96-c-route-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
