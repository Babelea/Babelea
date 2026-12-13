#!/usr/bin/env python3
"""Cycle 85 C netinet/ip gloss (SPEC 12.85). Self-authored
from general IPv4 header knowledge, no external text copied
or consulted. Bounded scope: the 104 netinet/ip.h subjects
without purpose (IPOPT_* options, IPTOS_* type-of-service /
DSCP / ECN / precedence values, fragment and header macros,
4 structs). Sealed fresh33 prices it; in-set prices dilution.
Forms: all, opt (IPOPT_*), tos (IPTOS_*), core (the rest).
Usage: cycle85_c_gloss.py [form] [src_facts] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss85{FORM}" / "facts.tsv"

_OPT = {
 "IPOPT_CLASS": "Macro extracting IPv4 option class field from option type byte",
 "IPOPT_CLASS_MASK": "Mask for IPv4 option class bits in option type byte",
 "IPOPT_CONTROL": "IPv4 option class value for control options",
 "IPOPT_COPIED": "Flag bit marking IPv4 option copied into all fragments",
 "IPOPT_COPY": "Macro extracting copied flag from IPv4 option type byte",
 "IPOPT_DEBMEAS": "IPv4 option class value for debugging and measurement options",
 "IPOPT_END": "IPv4 option type end of option list padding",
 "IPOPT_EOL": "IPv4 option type end of list terminator",
 "IPOPT_LSRR": "IPv4 option type loose source and record route",
 "IPOPT_MEASUREMENT": "IPv4 option class value for measurement options",
 "IPOPT_MINOFF": "Minimum offset value in IPv4 source route option pointer",
 "IPOPT_NOOP": "IPv4 option type no operation single byte padding",
 "IPOPT_NOP": "IPv4 option type no operation padding byte",
 "IPOPT_NUMBER": "Macro extracting IPv4 option number from option type byte",
 "IPOPT_NUMBER_MASK": "Mask for IPv4 option number bits in option type byte",
 "IPOPT_OFFSET": "Byte offset of pointer field in IPv4 source route option",
 "IPOPT_OLEN": "Byte offset of length field in IPv4 option",
 "IPOPT_OPTVAL": "Byte offset of type field in IPv4 option",
 "IPOPT_RA": "IPv4 option type router alert for multicast routers",
 "IPOPT_RESERVED1": "IPv4 option class reserved value one",
 "IPOPT_RESERVED2": "IPv4 option class reserved value two",
 "IPOPT_RR": "IPv4 option type record route taken by packet",
 "IPOPT_SATID": "IPv4 option type stream identifier satellite",
 "IPOPT_SEC": "IPv4 option type security classification markings",
 "IPOPT_SECURITY": "IPv4 option type basic security classification",
 "IPOPT_SECUR_CONFID": "IPv4 security option level confidential",
 "IPOPT_SECUR_EFTO": "IPv4 security option level efto handling",
 "IPOPT_SECUR_MMMM": "IPv4 security option level mmmm marking",
 "IPOPT_SECUR_RESTR": "IPv4 security option level restricted",
 "IPOPT_SECUR_SECRET": "IPv4 security option level secret",
 "IPOPT_SECUR_TOPSECRET": "IPv4 security option level top secret",
 "IPOPT_SECUR_UNCLASS": "IPv4 security option level unclassified",
 "IPOPT_SID": "IPv4 option type stream identifier",
 "IPOPT_SSRR": "IPv4 option type strict source and record route",
 "IPOPT_TIMESTAMP": "IPv4 option type internet timestamp recording hop times",
 "IPOPT_TS": "IPv4 option type timestamp short name",
 "IPOPT_TS_PRESPEC": "IPv4 timestamp option flag prespecified address timestamps",
 "IPOPT_TS_TSANDADDR": "IPv4 timestamp option flag timestamp and address pairs",
 "IPOPT_TS_TSONLY": "IPv4 timestamp option flag timestamps only without addresses",
}
_TOS = {
 "IPTOS_CLASS": "Macro extracting traffic class from IPv4 type of service byte",
 "IPTOS_CLASS_CS0": "Differentiated services class selector cs0 best effort traffic class",
 "IPTOS_CLASS_CS1": "Differentiated services class selector cs1 traffic class",
 "IPTOS_CLASS_CS2": "Differentiated services class selector cs2 traffic class",
 "IPTOS_CLASS_CS3": "Differentiated services class selector cs3 traffic class",
 "IPTOS_CLASS_CS4": "Differentiated services class selector cs4 traffic class",
 "IPTOS_CLASS_CS5": "Differentiated services class selector cs5 traffic class",
 "IPTOS_CLASS_CS6": "Differentiated services class selector cs6 network control traffic class",
 "IPTOS_CLASS_CS7": "Differentiated services class selector cs7 network control traffic class",
 "IPTOS_CLASS_DEFAULT": "Default traffic class value in IPv4 type of service byte",
 "IPTOS_CLASS_MASK": "Mask for traffic class bits in IPv4 type of service byte",
 "IPTOS_DSCP": "Macro extracting differentiated services code point from type of service byte",
 "IPTOS_DSCP_AF11": "Assured forwarding dscp af11 low drop precedence traffic class",
 "IPTOS_DSCP_AF12": "Assured forwarding dscp af12 medium drop precedence traffic class",
 "IPTOS_DSCP_AF13": "Assured forwarding dscp af13 high drop precedence traffic class",
 "IPTOS_DSCP_AF21": "Assured forwarding dscp af21 low drop precedence traffic class",
 "IPTOS_DSCP_AF22": "Assured forwarding dscp af22 medium drop precedence traffic class",
 "IPTOS_DSCP_AF23": "Assured forwarding dscp af23 high drop precedence traffic class",
 "IPTOS_DSCP_AF31": "Assured forwarding dscp af31 low drop precedence traffic class",
 "IPTOS_DSCP_AF32": "Assured forwarding dscp af32 medium drop precedence traffic class",
 "IPTOS_DSCP_AF33": "Assured forwarding dscp af33 high drop precedence traffic class",
 "IPTOS_DSCP_AF41": "Assured forwarding dscp af41 low drop precedence traffic class",
 "IPTOS_DSCP_AF42": "Assured forwarding dscp af42 medium drop precedence traffic class",
 "IPTOS_DSCP_AF43": "Assured forwarding dscp af43 high drop precedence traffic class",
 "IPTOS_DSCP_EF": "Expedited forwarding dscp value for low latency voice traffic class",
 "IPTOS_DSCP_MASK": "Mask for differentiated services code point bits in type of service byte",
 "IPTOS_ECN": "Macro extracting explicit congestion notification bits from type of service byte",
 "IPTOS_ECN_CE": "Explicit congestion notification codepoint congestion experienced ce marking",
 "IPTOS_ECN_ECT0": "Explicit congestion notification codepoint ect0 ecn capable transport",
 "IPTOS_ECN_ECT1": "Explicit congestion notification codepoint ect1 ecn capable transport",
 "IPTOS_ECN_MASK": "Mask for explicit congestion notification bits in type of service byte",
 "IPTOS_ECN_NOT_ECT": "Explicit congestion notification codepoint not ecn capable transport",
 "IPTOS_LOWCOST": "Type of service bit requesting low cost routing preference",
 "IPTOS_LOWDELAY": "Type of service bit requesting low delay minimize latency",
 "IPTOS_MINCOST": "Type of service bit requesting minimum monetary cost routing",
 "IPTOS_PREC": "Macro extracting precedence field from IPv4 type of service byte",
 "IPTOS_PREC_CRITIC_ECP": "IP precedence level critic ecp above flash override",
 "IPTOS_PREC_FLASH": "IP precedence level flash above immediate",
 "IPTOS_PREC_FLASHOVERRIDE": "IP precedence level flash override above flash",
 "IPTOS_PREC_IMMEDIATE": "IP precedence level immediate above priority",
 "IPTOS_PREC_INTERNETCONTROL": "IP precedence level internetwork control near highest",
 "IPTOS_PREC_MASK": "Mask for precedence bits in IPv4 type of service byte",
 "IPTOS_PREC_NETCONTROL": "IP precedence level network control highest value",
 "IPTOS_PREC_PRIORITY": "IP precedence level priority above routine",
 "IPTOS_PREC_ROUTINE": "IP precedence level routine lowest default",
 "IPTOS_RELIABILITY": "Type of service bit requesting maximum reliability routing",
 "IPTOS_THROUGHPUT": "Type of service bit requesting maximum throughput routing",
 "IPTOS_TOS": "Macro extracting type of service bits from IPv4 header tos byte",
 "IPTOS_TOS_MASK": "Mask for type of service bits in IPv4 header tos byte",
}
_CORE = {
 "IPDEFTTL": "Default time to live ttl value for outgoing IPv4 packets",
 "IPFRAGTTL": "Time to live ttl value used for IPv4 fragments",
 "IPTTLDEC": "Amount time to live ttl is decremented per forwarding hop",
 "IPVERSION": "IPv4 protocol version number four in header version field",
 "IP_DF": "IPv4 fragment flag do not fragment df bit in header",
 "IP_MAXPACKET": "Maximum size of an IPv4 packet datagram in bytes",
 "IP_MF": "IPv4 fragment flag more fragments mf bit in header",
 "IP_MSS": "Default maximum segment size mss assumed for IPv4 packets",
 "IP_OFFMASK": "Mask for fragment offset field in IPv4 header flags offset word",
 "IP_RF": "IPv4 fragment flag reserved rf bit in header",
 "MAXTTL": "Maximum time to live ttl value in IPv4 header field",
 "MAX_IPOPTLEN": "Maximum length in bytes of IPv4 header options area",
 "ip": "Struct of IPv4 packet header fields addresses protocol ttl checksum",
 "ip_timestamp": "Struct of IPv4 timestamp option header fields pointer flags overflow",
 "iphdr": "Struct of IPv4 packet header with source destination addresses protocol ttl",
 "timestamp": "Struct union member layout of IPv4 timestamp option data",
}

def main():
    groups = {"opt": _OPT, "tos": _TOS, "core": _CORE}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"netinet::ip::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss85-c-ip-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
