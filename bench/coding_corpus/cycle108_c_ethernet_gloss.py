#!/usr/bin/env python3
"""Cycle 108 C net/ethernet gloss (SPEC 12.108).
Self-authored from general C/Ethernet knowledge, no external
text copied or consulted. Bounded scope: the 24 net/ethernet.h
subjects without purpose (protocol type values, frame length
constants, the length check macro, and the address and header
structs). Sealed fresh77 prices it; in-set prices dilution.
Forms: all, types (13 protocol type values), rest (11 length
constants, check macro, and structs).
Usage: cycle108_c_ethernet_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss108e{FORM}" / "facts.tsv"

_TYPES = {
 "ETHERTYPE_AARP": "Ethernet protocol type value marking an AppleTalk address resolution packet",
 "ETHERTYPE_ARP": "Ethernet protocol type value marking an address resolution packet that maps an IP address to a hardware address",
 "ETHERTYPE_AT": "Ethernet protocol type value marking an AppleTalk packet in a frame header",
 "ETHERTYPE_IP": "Ethernet protocol type value marking an IPv4 packet in a frame header",
 "ETHERTYPE_IPV6": "Ethernet protocol type value marking an IPv6 packet in a frame header",
 "ETHERTYPE_IPX": "Ethernet protocol type value marking a Novell IPX packet in a frame header",
 "ETHERTYPE_LOOPBACK": "Ethernet protocol type value marking a loopback test packet",
 "ETHERTYPE_NTRAILER": "Ethernet protocol type value counting the trailer protocol types",
 "ETHERTYPE_PUP": "Ethernet protocol type value marking a Xerox PUP packet in a frame header",
 "ETHERTYPE_REVARP": "Ethernet protocol type value marking a reverse address resolution packet",
 "ETHERTYPE_SPRITE": "Ethernet protocol type value marking a Sprite packet in a frame header",
 "ETHERTYPE_TRAIL": "Ethernet protocol type value marking a trailer encapsulation packet",
 "ETHERTYPE_VLAN": "Ethernet protocol type value marking a VLAN tagged frame",
}
_REST = {
 "ETHERMIN": "Ethernet constant giving the minimum payload size of a frame",
 "ETHERMTU": "Ethernet constant giving the maximum payload size of a frame, the usual MTU",
 "ETHER_ADDR_LEN": "Ethernet constant giving the byte length of a hardware address",
 "ETHER_CRC_LEN": "Ethernet constant giving the byte length of the frame check sequence",
 "ETHER_HDR_LEN": "Ethernet constant giving the byte length of the frame header",
 "ETHER_IS_VALID_LEN": "Ethernet macro checking whether a frame length is within the valid range",
 "ETHER_MAX_LEN": "Ethernet constant giving the maximum frame length including the header",
 "ETHER_MIN_LEN": "Ethernet constant giving the minimum frame length including the header",
 "ETHER_TYPE_LEN": "Ethernet constant giving the byte length of the protocol type field",
 "ether_addr": "Ethernet struct holding one hardware address of a network interface",
 "ether_header": "Ethernet struct holding the destination and source addresses and protocol type of a frame header",
}

def main():
    groups = {"types": _TYPES, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"net::ethernet::{name}": text for name, text in chosen.items()}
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
    print(f"gloss108-c-ethernet-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
