#!/usr/bin/env python3
"""Cycle 83 C if_ether gloss (SPEC 12.83). Self-authored from
general Ethernet protocol knowledge, no external text copied
or consulted. Bounded scope: the 112 netinet/if_ether.h
subjects without a purpose fact (109 macro, 1 function-like,
2 struct). ETH_P_* are EtherType protocol identifiers; the
gloss names the protocol where known. Sealed fresh31 prices
it; in-set prices dilution. Forms: all, ethp (ETH_P_*),
nonethp (sizes/structs/arp fields), struct.
Usage: cycle83_c_gloss.py [form] [src_facts] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss83{FORM}" / "facts.tsv"

_PROTO = {
 "LOOP": "loopback test", "PUP": "Xerox PUP", "PUPAT": "Xerox PUP address translation",
 "TSN": "time sensitive networking", "ERSPAN2": "ERSPAN version 2 mirroring",
 "IP": "IPv4 internet protocol", "X25": "X.25 packet switching",
 "ARP": "address resolution protocol", "BPQ": "BPQ AX.25 bridge",
 "IEEEPUP": "IEEE PUP", "IEEEPUPAT": "IEEE PUP address translation",
 "BATMAN": "B.A.T.M.A.N mesh routing", "DEC": "DEC protocols",
 "DNA_DL": "DEC DNA data link", "DNA_RC": "DEC DNA remote console",
 "DNA_RT": "DEC DNA routing", "LAT": "DEC local area transport",
 "DIAG": "DEC diagnostics", "CUST": "DEC customer protocol",
 "SCA": "DEC systems communication architecture", "TEB": "trans ether bridging",
 "RARP": "reverse address resolution protocol", "ATALK": "AppleTalk",
 "AARP": "AppleTalk address resolution", "8021Q": "802.1Q VLAN tagged frames",
 "IPX": "Novell IPX", "IPV6": "IPv6 internet protocol",
 "PAUSE": "Ethernet pause flow control", "SLOW": "slow protocols such as LACP",
 "WCCP": "web cache coordination protocol", "MPLS_UC": "MPLS unicast",
 "MPLS_MC": "MPLS multicast", "ATMMPOA": "ATM multiprotocol over ATM",
 "PPP_DISC": "PPPoE discovery", "PPP_SES": "PPPoE session",
 "LINK_CTL": "link control", "ATMFATE": "ATM frame based transport",
 "PAE": "802.1X port access entity authentication", "AOE": "ATA over Ethernet",
 "8021AD": "802.1ad provider VLAN QinQ", "802_EX1": "802.1 local experimental",
 "ERSPAN": "ERSPAN mirroring", "PREAUTH": "preauthentication",
 "TIPC": "transparent inter process communication", "LLDP": "link layer discovery protocol",
 "MRP": "media redundancy protocol", "MACSEC": "MAC security encryption",
 "8021AH": "802.1ah provider backbone bridging", "MVRP": "multiple VLAN registration protocol",
 "1588": "IEEE 1588 precision time protocol", "NCSI": "network controller sideband interface",
 "PRP": "parallel redundancy protocol", "CFM": "connectivity fault management",
 "FCOE": "Fibre Channel over Ethernet", "TDLS": "tunneled direct link setup",
 "FIP": "FCoE initialization protocol", "IBOE": "InfiniBand over Ethernet RoCE",
 "80221": "802.21 media independent handover", "HSR": "high availability seamless redundancy",
 "NSH": "network service header", "LOOPBACK": "loopback",
 "QINQ1": "QinQ VLAN variant 1", "QINQ2": "QinQ VLAN variant 2", "QINQ3": "QinQ VLAN variant 3",
 "EDSA": "Ethernet DSA switch tagging", "DSA_8021Q": "DSA 802.1Q switch tagging",
 "IFE": "inter frame encapsulation", "AF_IUCV": "IBM IUCV socket family",
 "802_3_MIN": "minimum 802.3 length value", "802_3": "802.3 length field frames",
 "AX25": "AX.25 amateur packet radio", "ALL": "all protocols promiscuous capture",
 "802_2": "802.2 logical link control", "SNAP": "subnetwork access protocol",
 "DDCMP": "DEC DDCMP", "WAN_PPP": "WAN PPP", "PPP_MP": "PPP multilink",
 "LOCALTALK": "Apple LocalTalk", "CAN": "controller area network",
 "CANFD": "CAN flexible data rate", "PPPTALK": "PPP over AppleTalk",
 "TR_802_2": "token ring 802.2", "MOBITEX": "Mobitex radio",
 "CONTROL": "control frames", "IRDA": "infrared IrDA", "ECONET": "Acorn Econet",
 "HDLC": "HDLC framing", "ARCNET": "ARCnet", "DSA": "distributed switch architecture tagging",
 "TRAILER": "trailer encapsulation", "PHONET": "Nokia Phonet",
 "IEEE802154": "IEEE 802.15.4 low rate wireless", "CAIF": "CAIF modem protocol",
 "XDSA": "XDSA switch tagging", "MAP": "MAP protocol",
}
_OTHER = {
 "ethhdr": "Struct Ethernet frame header with destination source and protocol type",
 "ether_arp": "Struct ARP packet carried over Ethernet with hardware and protocol addresses",
 "ETH_ALEN": "Length in bytes of an Ethernet hardware MAC address",
 "ETH_TLEN": "Length in bytes of the Ethernet type field",
 "ETH_HLEN": "Length in bytes of the total Ethernet header",
 "ETH_ZLEN": "Minimum length in bytes of an Ethernet frame without frame check sequence",
 "ETH_DATA_LEN": "Maximum payload length in bytes of an Ethernet frame MTU",
 "ETH_FRAME_LEN": "Maximum length in bytes of a whole Ethernet frame",
 "ETH_FCS_LEN": "Length in bytes of the Ethernet frame check sequence",
 "ETH_MIN_MTU": "Minimum MTU for Ethernet interfaces",
 "ETH_MAX_MTU": "Maximum jumbo MTU for Ethernet interfaces",
 "arp_hrd": "Macro accessing the ARP hardware address format field",
 "arp_pro": "Macro accessing the ARP protocol address format field",
 "arp_hln": "Macro accessing the ARP hardware address length field",
 "arp_pln": "Macro accessing the ARP protocol address length field",
 "arp_op": "Macro accessing the ARP operation code field",
 "ETHER_MAP_IP_MULTICAST": "Function-like macro mapping an IPv4 multicast address to an Ethernet multicast address",
}

def main():
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    kind_of, title_alias = {}, {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? (\S+)", stmt)
        if kind == "kind" and m:
            kind_of[m.group(1)] = m.group(2)
            title_alias[m.group(1)] = (title, alias)
    gloss = {}
    for name, text in _OTHER.items():
        gloss[f"netinet::if_ether::{name}"] = text
    for suffix, proto in _PROTO.items():
        gloss[f"netinet::if_ether::ETH_P_{suffix}"] = \
            f"Ethernet protocol type EtherType for {proto}"
    if FORM == "ethp":
        gloss = {k: v for k, v in gloss.items() if "::ETH_P_" in k}
    elif FORM == "nonethp":
        gloss = {k: v for k, v in gloss.items() if "::ETH_P_" not in k}
    elif FORM == "struct":
        gloss = {k: v for k, v in gloss.items() if kind_of.get(k) == "struct"}
    assert set(gloss) <= set(title_alias), set(gloss) - set(title_alias)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss83-if_ether-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
