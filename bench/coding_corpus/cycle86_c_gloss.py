#!/usr/bin/env python3
"""Cycle 86 C netinet/ip_icmp gloss (SPEC 12.86).
Self-authored from general ICMP knowledge, no external text
copied or consulted. Bounded scope: the 99 netinet/ip_icmp.h
subjects without purpose (message types, unreachable/redirect
codes, header structs and field macros). Sealed fresh34
prices it; in-set prices dilution. Forms: all, types
(message type macros), codes (code macros), fields
(structs and field-access macros).
Usage: cycle86_c_gloss.py [form] [src_facts] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss86{FORM}" / "facts.tsv"

_TYPES = {
 "ICMP_ADDRESS": "ICMP address mask request message type alias",
 "ICMP_ADDRESSREPLY": "ICMP address mask reply message type alias",
 "ICMP_DEST_UNREACH": "ICMP destination unreachable message type",
 "ICMP_ECHO": "ICMP echo request message type ping",
 "ICMP_ECHOREPLY": "ICMP echo reply message type ping answer",
 "ICMP_INFO_REPLY": "ICMP information reply message type obsolete",
 "ICMP_INFO_REQUEST": "ICMP information request message type obsolete",
 "ICMP_IREQ": "ICMP information request message type short alias",
 "ICMP_IREQREPLY": "ICMP information reply message type short alias",
 "ICMP_MASKREPLY": "ICMP address mask reply message type",
 "ICMP_MASKREQ": "ICMP address mask request message type",
 "ICMP_PARAMETERPROB": "ICMP parameter problem message type bad header field",
 "ICMP_PARAMPROB": "ICMP parameter problem message type short alias",
 "ICMP_REDIRECT": "ICMP redirect message type alternate gateway route",
 "ICMP_ROUTERADVERT": "ICMP router advertisement message type discovery",
 "ICMP_ROUTERSOLICIT": "ICMP router solicitation message type discovery",
 "ICMP_SOURCEQUENCH": "ICMP source quench message type congestion alias",
 "ICMP_SOURCE_QUENCH": "ICMP source quench message type slow down sending",
 "ICMP_TIMESTAMP": "ICMP timestamp request message type clock synchronization",
 "ICMP_TIMESTAMPREPLY": "ICMP timestamp reply message type clock answer",
 "ICMP_TIME_EXCEEDED": "ICMP time exceeded message type ttl expired",
 "ICMP_TIMXCEED": "ICMP time exceeded message type short alias",
 "ICMP_TSTAMP": "ICMP timestamp request message type short alias",
 "ICMP_TSTAMPREPLY": "ICMP timestamp reply message type short alias",
 "ICMP_UNREACH": "ICMP destination unreachable message type short alias",
}
_CODES = {
 "ICMP_EXC_FRAGTIME": "ICMP time exceeded code fragment reassembly timeout",
 "ICMP_EXC_TTL": "ICMP time exceeded code ttl expired in transit",
 "ICMP_FRAG_NEEDED": "ICMP unreachable code fragmentation needed dont fragment set",
 "ICMP_HOST_ANO": "ICMP unreachable code host administratively prohibited alias",
 "ICMP_HOST_ISOLATED": "ICMP unreachable code source host isolated",
 "ICMP_HOST_UNKNOWN": "ICMP unreachable code destination host unknown",
 "ICMP_HOST_UNREACH": "ICMP unreachable code destination host unreachable",
 "ICMP_HOST_UNR_TOS": "ICMP unreachable code host unreachable for type of service",
 "ICMP_NET_ANO": "ICMP unreachable code network administratively prohibited alias",
 "ICMP_NET_UNKNOWN": "ICMP unreachable code destination network unknown",
 "ICMP_NET_UNREACH": "ICMP unreachable code destination network unreachable",
 "ICMP_NET_UNR_TOS": "ICMP unreachable code network unreachable for type of service",
 "ICMP_PARAMPROB_OPTABSENT": "ICMP parameter problem code required option absent",
 "ICMP_PKT_FILTERED": "ICMP unreachable code packet filtered administratively prohibited",
 "ICMP_PORT_UNREACH": "ICMP unreachable code destination port unreachable",
 "ICMP_PREC_CUTOFF": "ICMP unreachable code precedence cutoff in effect",
 "ICMP_PREC_VIOLATION": "ICMP unreachable code communication precedence violation",
 "ICMP_PROT_UNREACH": "ICMP unreachable code destination protocol unreachable",
 "ICMP_REDIRECT_HOST": "ICMP redirect code for host route alternate gateway",
 "ICMP_REDIRECT_NET": "ICMP redirect code for network route alternate gateway",
 "ICMP_REDIRECT_TOSHOST": "ICMP redirect code host route for type of service",
 "ICMP_REDIRECT_TOSNET": "ICMP redirect code network route for type of service",
 "ICMP_REDIR_HOST": "ICMP redirect code host route short alias",
 "ICMP_REDIR_HOSTTOS": "ICMP redirect code host type of service short alias",
 "ICMP_REDIR_NET": "ICMP redirect code network route short alias",
 "ICMP_REDIR_NETTOS": "ICMP redirect code network type of service short alias",
 "ICMP_SR_FAILED": "ICMP unreachable code source route failed",
 "ICMP_TIMXCEED_INTRANS": "ICMP time exceeded code ttl zero during transit",
 "ICMP_TIMXCEED_REASS": "ICMP time exceeded code fragment reassembly timer expired",
 "ICMP_UNREACH_FILTER_PROHIB": "ICMP unreachable code packet filtered prohibition",
 "ICMP_UNREACH_HOST": "ICMP unreachable code host unreachable long alias",
 "ICMP_UNREACH_HOST_PRECEDENCE": "ICMP unreachable code host precedence cutoff alias",
 "ICMP_UNREACH_HOST_PROHIB": "ICMP unreachable code host administratively prohibited",
 "ICMP_UNREACH_HOST_UNKNOWN": "ICMP unreachable code host unknown long alias",
 "ICMP_UNREACH_ISOLATED": "ICMP unreachable code source host isolated long alias",
 "ICMP_UNREACH_NEEDFRAG": "ICMP unreachable code fragmentation needed long alias mtu",
 "ICMP_UNREACH_NET": "ICMP unreachable code network unreachable long alias",
 "ICMP_UNREACH_NET_PROHIB": "ICMP unreachable code network administratively prohibited",
 "ICMP_UNREACH_NET_UNKNOWN": "ICMP unreachable code network unknown long alias",
 "ICMP_UNREACH_PORT": "ICMP unreachable code port unreachable long alias",
 "ICMP_UNREACH_PRECEDENCE_CUTOFF": "ICMP unreachable code precedence cutoff long alias",
 "ICMP_UNREACH_PROTOCOL": "ICMP unreachable code protocol unreachable long alias",
 "ICMP_UNREACH_SRCFAIL": "ICMP unreachable code source route failed long alias",
 "ICMP_UNREACH_TOSHOST": "ICMP unreachable code host type of service long alias",
 "ICMP_UNREACH_TOSNET": "ICMP unreachable code network type of service long alias",
}
_FIELDS = {
 "ICMP_ADVLEN": "Length of icmp router advertisement header part",
 "ICMP_ADVLENMIN": "Minimum length of icmp router advertisement message",
 "ICMP_INFOTYPE": "Macro testing whether icmp type is information request reply",
 "ICMP_MASKLEN": "Length of icmp address mask message",
 "ICMP_MAXTYPE": "Maximum icmp message type value bound",
 "ICMP_MINLEN": "Minimum length of icmp error message header plus quoted ip",
 "ICMP_TSLEN": "Length of icmp timestamp message",
 "NR_ICMP_TYPES": "Count of icmp message type values",
 "NR_ICMP_UNREACH": "Count of icmp unreachable code values",
 "icmp": "Struct of icmp message header fields type code checksum union data",
 "icmp_data": "Field macro for icmp message payload data area",
 "icmp_gwaddr": "Field macro for icmp redirect gateway address",
 "icmp_id": "Field macro for icmp echo identifier sequence matching",
 "icmp_ip": "Field macro for quoted original ip header in icmp error",
 "icmp_lifetime": "Field macro for router advertisement address lifetime",
 "icmp_mask": "Field macro for icmp address mask value",
 "icmp_nextmtu": "Field macro for fragmentation needed next hop mtu value",
 "icmp_num_addrs": "Field macro for router advertisement number of addresses",
 "icmp_otime": "Field macro for icmp timestamp originate time",
 "icmp_pmvoid": "Field macro for parameter problem unused void area",
 "icmp_pptr": "Field macro for parameter problem pointer to bad byte",
 "icmp_ra_addr": "Struct of router advertisement address preference entry",
 "icmp_radv": "Field macro for router advertisement data union member",
 "icmp_rtime": "Field macro for icmp timestamp receive time",
 "icmp_seq": "Field macro for icmp echo sequence number",
 "icmp_ttime": "Field macro for icmp timestamp transmit time",
 "icmp_void": "Field macro for icmp unused void field area",
 "icmp_wpa": "Field macro for router advertisement words per address",
 "icmphdr": "Struct of icmp header type code checksum union fields",
}

def main():
    groups = {"types": _TYPES, "codes": _CODES, "fields": _FIELDS}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"netinet::ip_icmp::{name}": text for name, text in chosen.items()}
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
    print(f"gloss86-c-ip-icmp-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
