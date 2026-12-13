#!/usr/bin/env python3
"""Cycle 102 C netpacket/packet gloss (SPEC 12.102).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 35 netpacket/packet.h
subjects without purpose (packet socket types, membership
controls, socket options and address structures). Sealed
fresh64 prices it; in-set prices dilution.
Forms: all, type (14 packet types, membership controls and
structures), rest (21 packet socket options).
Usage: cycle102_c_packet_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss102p{FORM}" / "facts.tsv"

_TYPE = {
 "PACKET_ADD_MEMBERSHIP": "Socket option adding a packet socket membership such as promiscuous or multicast reception",
 "PACKET_BROADCAST": "Packet type marking a frame received as a link layer broadcast",
 "PACKET_DROP_MEMBERSHIP": "Socket option dropping a packet socket membership previously added",
 "PACKET_HOST": "Packet type marking a frame addressed to the local host",
 "PACKET_LOOPBACK": "Packet type marking a frame looped back from a local interface",
 "PACKET_MR_ALLMULTI": "Membership type receiving all multicast frames on an interface",
 "PACKET_MR_MULTICAST": "Membership type receiving frames for one specific multicast address",
 "PACKET_MR_PROMISC": "Membership type putting an interface into promiscuous mode receiving every frame",
 "PACKET_MR_UNICAST": "Membership type receiving frames for one specific unicast address",
 "PACKET_MULTICAST": "Packet type marking a frame received as a link layer multicast",
 "PACKET_OTHERHOST": "Packet type marking a frame addressed to some other host seen in promiscuous mode",
 "PACKET_OUTGOING": "Packet type marking a frame sent out from a local interface",
 "packet_mreq": "Structure describing a packet socket membership request with interface index and address",
 "sockaddr_ll": "Link layer socket address structure holding protocol interface index and hardware address",
}
_REST = {
 "PACKET_AUXDATA": "Socket option requesting auxiliary data such as vlan tag with each received packet",
 "PACKET_COPY_THRESH": "Socket option setting the size threshold above which received packets are copied",
 "PACKET_FANOUT": "Socket option joining a fanout group distributing received packets across sockets",
 "PACKET_FANOUT_DATA": "Socket option setting per socket fanout data used for packet distribution",
 "PACKET_FASTROUTE": "Obsolete socket option once requesting fast routing of packet socket frames",
 "PACKET_HDRLEN": "Macro giving the length of the packet socket ring header structure",
 "PACKET_IGNORE_OUTGOING": "Socket option ignoring outgoing frames so only received packets are delivered",
 "PACKET_LOSS": "Socket option reporting packets dropped because the receive buffer was full",
 "PACKET_ORIGDEV": "Socket option requesting the original device a received packet arrived on",
 "PACKET_QDISC_BYPASS": "Socket option bypassing the queueing discipline when transmitting raw frames",
 "PACKET_RECV_OUTPUT": "Socket option also receiving packets transmitted from the same socket",
 "PACKET_RESERVE": "Socket option reserving headroom space before packet data in the ring buffer",
 "PACKET_ROLLOVER_STATS": "Socket option requesting statistics on receive ring rollover events",
 "PACKET_RX_RING": "Socket option setting up a memory mapped ring buffer for receiving packets",
 "PACKET_STATISTICS": "Socket option reading packet socket statistics including dropped packet counts",
 "PACKET_TIMESTAMP": "Socket option requesting a timestamp with each received packet",
 "PACKET_TX_HAS_OFF": "Flag in the transmit ring header indicating a hardware offload offset is present",
 "PACKET_TX_RING": "Socket option setting up a memory mapped ring buffer for transmitting packets",
 "PACKET_TX_TIMESTAMP": "Socket option requesting a timestamp when a transmitted packet leaves",
 "PACKET_VERSION": "Socket option selecting the version of the packet socket ring interface",
 "PACKET_VNET_HDR": "Socket option prepending a virtual network header for offload metadata",
}

def main():
    groups = {"type": _TYPE, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"netpacket::packet::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 35, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss102-c-packet-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
