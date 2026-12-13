#!/usr/bin/env python3
"""Cycle 101 C netinet/ip6 gloss (SPEC 12.101).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 37 netinet/ip6.h
subjects without purpose (packet and extension header
structures, header field macros, fragment and option codes and
router alert values). Sealed fresh63 prices it; in-set prices
dilution. Chained on the adopted time form when priced second.
Forms: all, hdr (18 header structures and field macros), rest
(19 fragment flags, option codes and router alert values).
Usage: cycle101_c_ip6_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss101i{FORM}" / "facts.tsv"

_HDR = {
 "ip6_dest": "Structure for the IPv6 destination options extension header",
 "ip6_ext": "Structure for a generic IPv6 extension header with next header and length fields",
 "ip6_flow": "Field macro for the version traffic class and flow label word of the IPv6 header",
 "ip6_frag": "Structure for the IPv6 fragment extension header carrying fragment offset and identification",
 "ip6_hbh": "Structure for the IPv6 hop by hop options extension header examined by every router",
 "ip6_hdr": "Structure for the fixed IPv6 packet header with source and destination addresses",
 "ip6_hlim": "Field macro for the hop limit field of the IPv6 header",
 "ip6_hops": "Field macro alias for the hop limit field of the IPv6 header",
 "ip6_nxt": "Field macro for the next header field identifying the following header or protocol",
 "ip6_opt": "Structure for a single IPv6 extension header option with type and length",
 "ip6_opt_jumbo": "Structure for the jumbo payload option carrying a payload length beyond the usual limit",
 "ip6_opt_nsap": "Structure for the NSAP address option in an IPv6 extension header",
 "ip6_opt_router": "Structure for the router alert option asking routers to examine the packet closely",
 "ip6_opt_tunnel": "Structure for the tunnel encapsulation limit option bounding nested tunnels",
 "ip6_plen": "Field macro for the payload length field of the IPv6 header",
 "ip6_rthdr": "Structure for the IPv6 routing extension header listing intermediate nodes to visit",
 "ip6_rthdr0": "Structure for the original type zero IPv6 routing extension header",
 "ip6_vfc": "Field macro for the version and traffic class byte of the IPv6 header",
}
_REST = {
 "IP6F_MORE_FRAG": "Fragment header flag indicating more fragments follow this one",
 "IP6F_OFF_MASK": "Mask extracting the fragment offset bits from the fragment header field",
 "IP6F_RESERVED_MASK": "Mask covering the reserved bits in the fragment header offset field",
 "IP6OPT_JUMBO": "Option type code for the jumbo payload option in the hop by hop header",
 "IP6OPT_JUMBO_LEN": "Size in bytes of the jumbo payload option",
 "IP6OPT_NSAP_ADDR": "Option type code for the NSAP address option",
 "IP6OPT_PAD1": "Option type code for the single byte padding option",
 "IP6OPT_PADN": "Option type code for the multi byte padding option with length",
 "IP6OPT_ROUTER_ALERT": "Option type code for the router alert option",
 "IP6OPT_TUNNEL_LIMIT": "Option type code for the tunnel encapsulation limit option",
 "IP6OPT_TYPE": "Macro extracting the option type action bits from an option type byte",
 "IP6OPT_TYPE_DISCARD": "Option action code telling a node to discard a packet with an unrecognized option",
 "IP6OPT_TYPE_FORCEICMP": "Option action code discarding the packet and sending an ICMP parameter problem even for multicast",
 "IP6OPT_TYPE_ICMP": "Option action code discarding the packet and sending an ICMP parameter problem message",
 "IP6OPT_TYPE_MUTABLE": "Bit marking option data that may change while the packet travels",
 "IP6OPT_TYPE_SKIP": "Option action code telling a node to skip an unrecognized option and continue",
 "IP6_ALERT_AN": "Router alert value for active networks packets",
 "IP6_ALERT_MLD": "Router alert value for multicast listener discovery packets",
 "IP6_ALERT_RSVP": "Router alert value for resource reservation protocol packets",
}

def main():
    groups = {"hdr": _HDR, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"netinet::ip6::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 37, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss101-c-ip6-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
