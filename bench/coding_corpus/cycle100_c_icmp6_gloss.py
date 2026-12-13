#!/usr/bin/env python3
"""Cycle 100 C netinet/icmp6 gloss (SPEC 12.100).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 39 netinet/icmp6.h
subjects without purpose (field access macros for the generic
ICMPv6 header, multicast listener, neighbor discovery and
router renumbering messages). Sealed fresh61 prices it; in-set
prices dilution. Chained on the adopted sched form when priced
second.
Forms: all, nd (22 neighbor discovery message fields), rest
(17 generic, multicast listener and renumbering fields).
Usage: cycle100_c_icmp6_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss100i{FORM}" / "facts.tsv"

_ND = {
 "nd_na_cksum": "Field macro for the checksum of a neighbor advertisement message",
 "nd_na_code": "Field macro for the code of a neighbor advertisement message",
 "nd_na_flags_reserved": "Field macro for the router solicited and override flags and reserved bits of a neighbor advertisement",
 "nd_na_type": "Field macro for the type of a neighbor advertisement message",
 "nd_ns_cksum": "Field macro for the checksum of a neighbor solicitation message",
 "nd_ns_code": "Field macro for the code of a neighbor solicitation message",
 "nd_ns_reserved": "Field macro for the reserved field of a neighbor solicitation message",
 "nd_ns_type": "Field macro for the type of a neighbor solicitation message",
 "nd_ra_cksum": "Field macro for the checksum of a router advertisement message",
 "nd_ra_code": "Field macro for the code of a router advertisement message",
 "nd_ra_curhoplimit": "Field macro for the current hop limit a router advertisement tells hosts to use",
 "nd_ra_flags_reserved": "Field macro for the managed and other configuration flags and reserved bits of a router advertisement",
 "nd_ra_router_lifetime": "Field macro for how long a router advertisement says the sender stays a default router",
 "nd_ra_type": "Field macro for the type of a router advertisement message",
 "nd_rd_cksum": "Field macro for the checksum of a redirect message",
 "nd_rd_code": "Field macro for the code of a redirect message",
 "nd_rd_reserved": "Field macro for the reserved field of a redirect message",
 "nd_rd_type": "Field macro for the type of a redirect message",
 "nd_rs_cksum": "Field macro for the checksum of a router solicitation message",
 "nd_rs_code": "Field macro for the code of a router solicitation message",
 "nd_rs_reserved": "Field macro for the reserved field of a router solicitation message",
 "nd_rs_type": "Field macro for the type of a router solicitation message",
}
_REST = {
 "icmp6_data16": "Field macro viewing the message specific data of an ICMPv6 header as 16 bit words",
 "icmp6_data32": "Field macro viewing the message specific data of an ICMPv6 header as 32 bit words",
 "icmp6_data8": "Field macro viewing the message specific data of an ICMPv6 header as bytes",
 "icmp6_id": "Field macro for the identifier of an ICMPv6 echo request or reply",
 "icmp6_maxdelay": "Field macro for the maximum response delay in a multicast listener query",
 "icmp6_mtu": "Field macro for the link maximum transmission unit reported in a packet too big message",
 "icmp6_pptr": "Field macro for the pointer to the bad field in a parameter problem message",
 "icmp6_seq": "Field macro for the sequence number of an ICMPv6 echo request or reply",
 "mld_cksum": "Field macro for the checksum of a multicast listener discovery message",
 "mld_code": "Field macro for the code of a multicast listener discovery message",
 "mld_maxdelay": "Field macro for the maximum response delay in a multicast listener discovery query",
 "mld_reserved": "Field macro for the reserved field of a multicast listener discovery message",
 "mld_type": "Field macro for the type of a multicast listener discovery message",
 "rr_cksum": "Field macro for the checksum of a router renumbering message",
 "rr_code": "Field macro for the code of a router renumbering message",
 "rr_seqnum": "Field macro for the sequence number of a router renumbering message",
 "rr_type": "Field macro for the type of a router renumbering message",
}

def main():
    groups = {"nd": _ND, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"netinet::icmp6::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 39, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss100-c-icmp6-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
