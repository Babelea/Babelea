#!/usr/bin/env python3
"""Cycle 98 C net/if gloss (SPEC 12.98).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 50 net/if.h subjects
without purpose (interface flags, name index functions and the
ifreq/ifconf structures). Sealed fresh57 prices it; in-set
prices dilution. Chained on the adopted syslog form when
priced second.
Forms: all, flag (20 IFF_ interface flags), rest (30 sizes,
functions, structures and field macros).
Usage: cycle98_c_netif_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss98n{FORM}" / "facts.tsv"

_FLAG = {
 "IFF_ALLMULTI": "Interface flag receiving all multicast packets on the network",
 "IFF_AUTOMEDIA": "Interface flag selecting the media type automatically",
 "IFF_BROADCAST": "Interface flag saying the broadcast address is valid",
 "IFF_DEBUG": "Interface flag enabling driver debug mode",
 "IFF_DORMANT": "Interface flag saying the interface is dormant awaiting an event",
 "IFF_DYNAMIC": "Interface flag saying the interface address is assigned dynamically",
 "IFF_ECHO": "Interface flag echoing received packets back on the interface",
 "IFF_LOOPBACK": "Interface flag marking a loopback network interface",
 "IFF_LOWER_UP": "Interface flag reporting the physical link layer signal is present",
 "IFF_MASTER": "Interface flag marking the master of a load balancing group",
 "IFF_MULTICAST": "Interface flag saying the interface supports multicast delivery",
 "IFF_NOARP": "Interface flag disabling the address resolution protocol",
 "IFF_NOTRAILERS": "Interface flag avoiding trailer encapsulation on the interface",
 "IFF_POINTOPOINT": "Interface flag marking a point to point link between two endpoints",
 "IFF_PORTSEL": "Interface flag saying the media port can be selected",
 "IFF_PROMISC": "Interface flag receiving every packet regardless of destination address",
 "IFF_RUNNING": "Interface flag saying interface resources are allocated and operational",
 "IFF_SLAVE": "Interface flag marking a slave of a load balancing group",
 "IFF_UP": "Interface flag saying the interface is administratively enabled",
 "IFF_VOLATILE": "Interface flag marking volatile flags that user space cannot change",
}
_REST = {
 "IFHWADDRLEN": "Maximum length of a network interface hardware address",
 "IFNAMSIZ": "Maximum length of a network interface name including its terminator",
 "IF_NAMESIZE": "Maximum length of a network interface name including its terminator",
 "if_freenameindex": "Function freeing the list of interface names and indexes",
 "if_indextoname": "Function converting a network interface index into its name",
 "if_nametoindex": "Function converting a network interface name into its numeric index",
 "ifa_broadaddr": "Macro naming the broadcast address field of an interface address structure",
 "ifa_dstaddr": "Macro naming the destination address field of an interface address structure",
 "ifaddr": "Structure describing the address assigned to a network interface",
 "ifc_buf": "Macro naming the buffer field of an interface configuration list structure",
 "ifc_req": "Macro naming the request array field of an interface configuration list structure",
 "ifconf": "Structure holding the buffer listing network interface configurations",
 "ifmap": "Structure describing the memory and interrupt mapping of a network interface",
 "ifr_addr": "Macro naming the address field of an interface request structure",
 "ifr_bandwidth": "Macro naming the bandwidth field of an interface request structure",
 "ifr_broadaddr": "Macro naming the broadcast address field of an interface request structure",
 "ifr_data": "Macro naming the data pointer field of an interface request structure",
 "ifr_dstaddr": "Macro naming the destination address field of an interface request structure",
 "ifr_flags": "Macro naming the flags field of an interface request structure",
 "ifr_hwaddr": "Macro naming the hardware address field of an interface request structure",
 "ifr_ifindex": "Macro naming the interface index field of an interface request structure",
 "ifr_map": "Macro naming the mapping field of an interface request structure",
 "ifr_metric": "Macro naming the metric field of an interface request structure",
 "ifr_mtu": "Macro naming the maximum transmission unit field of an interface request structure",
 "ifr_name": "Macro naming the name field of an interface request structure",
 "ifr_netmask": "Macro naming the netmask field of an interface request structure",
 "ifr_newname": "Macro naming the new name field of an interface request structure",
 "ifr_qlen": "Macro naming the transmit queue length field of an interface request structure",
 "ifr_slave": "Macro naming the slave device field of an interface request structure",
 "ifreq": "Structure carrying an interface name and parameters for interface control requests",
}

def main():
    groups = {"flag": _FLAG, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"net::if::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 50, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss98-c-netif-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
