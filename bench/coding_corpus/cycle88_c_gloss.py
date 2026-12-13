#!/usr/bin/env python3
"""Cycle 88 C net/if_arp gloss (SPEC 12.88).
Self-authored from general ARP knowledge, no external text
copied or consulted. Bounded scope: the 89 net/if_arp.h
subjects without purpose (ARPHRD hardware types, ARPOP
opcodes, ATF entry flags, ARPD daemon commands, arp
structs). Sealed fresh36 prices it; in-set prices dilution.
Forms: all, hw (ARPHRD types), rest (opcodes/flags/structs).
Usage: cycle88_c_gloss.py [form] [src_facts] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss88{FORM}" / "facts.tsv"

_HW = {
 "ARPHRD_6LOWPAN": "Arp hardware type for 6lowpan ipv6 low power wireless personal area network",
 "ARPHRD_ADAPT": "Arp hardware type for adapt",
 "ARPHRD_APPLETLK": "Arp hardware type for appletalk",
 "ARPHRD_ARCNET": "Arp hardware type for arcnet",
 "ARPHRD_ASH": "Arp hardware type for ash",
 "ARPHRD_ATM": "Arp hardware type for atm asynchronous transfer mode",
 "ARPHRD_AX25": "Arp hardware type for ax25 amateur packet radio",
 "ARPHRD_BIF": "Arp hardware type for bif",
 "ARPHRD_CAIF": "Arp hardware type for caif modem protocol",
 "ARPHRD_CAN": "Arp hardware type for can controller area network bus",
 "ARPHRD_CHAOS": "Arp hardware type for chaosnet",
 "ARPHRD_CISCO": "Arp hardware type for cisco hdlc",
 "ARPHRD_CSLIP": "Arp hardware type for compressed slip cslip",
 "ARPHRD_CSLIP6": "Arp hardware type for compressed slip cslip6 ipv6",
 "ARPHRD_DDCMP": "Arp hardware type for ddcmp decnet",
 "ARPHRD_DLCI": "Arp hardware type for frame relay dlci",
 "ARPHRD_ECONET": "Arp hardware type for econet acorn",
 "ARPHRD_EETHER": "Arp hardware type for experimental ethernet eether",
 "ARPHRD_ETHER": "Arp hardware type for ethernet",
 "ARPHRD_EUI64": "Arp hardware type for eui64 extended unique identifier",
 "ARPHRD_FCAL": "Arp hardware type for fibre channel arbitrated loop fcal",
 "ARPHRD_FCFABRIC": "Arp hardware type for fibre channel fabric fcfabric",
 "ARPHRD_FCPL": "Arp hardware type for fibre channel public loop fcpl",
 "ARPHRD_FCPP": "Arp hardware type for fibre channel point to point fcpp",
 "ARPHRD_FDDI": "Arp hardware type for fddi fiber distributed data interface",
 "ARPHRD_FRAD": "Arp hardware type for frame relay access device frad",
 "ARPHRD_HDLC": "Arp hardware type for hdlc synchronous framing",
 "ARPHRD_HIPPI": "Arp hardware type for hippi high performance parallel interface",
 "ARPHRD_HWX25": "Arp hardware type for hardware x25 hwx25",
 "ARPHRD_IEEE1394": "Arp hardware type for ieee1394 firewire",
 "ARPHRD_IEEE802": "Arp hardware type for ieee802 token ring",
 "ARPHRD_IEEE80211": "Arp hardware type for ieee80211 wireless lan wifi",
 "ARPHRD_IEEE80211_PRISM": "Arp hardware type for ieee80211 prism monitor header",
 "ARPHRD_IEEE80211_RADIOTAP": "Arp hardware type for ieee80211 radiotap monitor header",
 "ARPHRD_IEEE802154": "Arp hardware type for ieee802154 low rate wireless",
 "ARPHRD_IEEE802154_MONITOR": "Arp hardware type for ieee802154 monitor mode",
 "ARPHRD_IEEE802_TR": "Arp hardware type for ieee802 token ring tr",
 "ARPHRD_INFINIBAND": "Arp hardware type for infiniband",
 "ARPHRD_IP6GRE": "Arp hardware type for ip6gre ipv6 gre tunnel",
 "ARPHRD_IPDDP": "Arp hardware type for ipddp ip over ddp tunnel",
 "ARPHRD_IPGRE": "Arp hardware type for ipgre ipv4 gre tunnel",
 "ARPHRD_IRDA": "Arp hardware type for irda infrared",
 "ARPHRD_LAPB": "Arp hardware type for lapb x25 link access",
 "ARPHRD_LOCALTLK": "Arp hardware type for localtalk apple",
 "ARPHRD_LOOPBACK": "Arp hardware type for loopback device",
 "ARPHRD_METRICOM": "Arp hardware type for metricom ricochet radio",
 "ARPHRD_NETLINK": "Arp hardware type for netlink socket",
 "ARPHRD_NETROM": "Arp hardware type for netrom amateur radio",
 "ARPHRD_NONE": "Arp hardware type none no hardware header",
 "ARPHRD_PHONET": "Arp hardware type for phonet nokia modem",
 "ARPHRD_PHONET_PIPE": "Arp hardware type for phonet pipe",
 "ARPHRD_PIMREG": "Arp hardware type for pim register multicast tunnel pimreg",
 "ARPHRD_PPP": "Arp hardware type for ppp point to point protocol",
 "ARPHRD_PRONET": "Arp hardware type for pronet proteon token ring",
 "ARPHRD_RAWHDLC": "Arp hardware type for raw hdlc",
 "ARPHRD_RAWIP": "Arp hardware type for raw ip no link header",
 "ARPHRD_ROSE": "Arp hardware type for rose amateur radio x25",
 "ARPHRD_RSRVD": "Arp hardware type reserved rsrvd not used",
 "ARPHRD_SIT": "Arp hardware type for sit ipv6 in ipv4 tunnel",
 "ARPHRD_SKIP": "Arp hardware type for skip ipsec",
 "ARPHRD_SLIP": "Arp hardware type for slip serial line ip",
 "ARPHRD_SLIP6": "Arp hardware type for slip6 serial line ipv6",
 "ARPHRD_TUNNEL": "Arp hardware type for ipip tunnel",
 "ARPHRD_TUNNEL6": "Arp hardware type for ipv6 tunnel tunnel6",
 "ARPHRD_VOID": "Arp hardware type void undefined",
 "ARPHRD_VSOCKMON": "Arp hardware type for vsock monitor vmware",
 "ARPHRD_X25": "Arp hardware type for x25 packet network",
}
_REST = {
 "ARPD_FLUSH": "Arp daemon command to flush arp cache entries",
 "ARPD_LOOKUP": "Arp daemon command to look up arp cache entry",
 "ARPD_UPDATE": "Arp daemon command to update arp cache entry",
 "ARPOP_InREPLY": "Arp opcode for inverse arp inarp reply",
 "ARPOP_InREQUEST": "Arp opcode for inverse arp inarp request",
 "ARPOP_NAK": "Arp opcode for negative acknowledgement nak",
 "ARPOP_REPLY": "Arp opcode for arp reply answering hardware address",
 "ARPOP_REQUEST": "Arp opcode for arp request asking who has ip address",
 "ARPOP_RREPLY": "Arp opcode for reverse arp rarp reply",
 "ARPOP_RREQUEST": "Arp opcode for reverse arp rarp request",
 "ATF_COM": "Arp entry flag complete resolved hardware address known",
 "ATF_DONTPUB": "Arp entry flag do not publish dontpub proxy",
 "ATF_MAGIC": "Arp entry flag magic automatic proxy arp",
 "ATF_NETMASK": "Arp entry flag netmask applies to entry",
 "ATF_PERM": "Arp entry flag permanent entry never expires",
 "ATF_PUBL": "Arp entry flag publish proxy arp entry",
 "ATF_USETRAILERS": "Arp entry flag use trailers encapsulation",
 "MAX_ADDR_LEN": "Maximum hardware address length constant",
 "arpd_request": "Struct for arp daemon request message",
 "arphdr": "Struct arp packet header hardware protocol address lengths opcode",
 "arpreq": "Struct passed to arp ioctls get set arp cache entry",
 "arpreq_old": "Struct old arp request layout for arp ioctls",
}

def main():
    groups = {"hw": _HW, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"net::if_arp::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 89, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss88-c-ifarp-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
