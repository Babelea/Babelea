#!/usr/bin/env python3
"""Cycle 82 C icmp6 gloss (SPEC 12.82).

Self-authored gloss, same rule as cycles 47-81: written from
general IPv6 / ICMPv6 protocol knowledge, no external text
copied or consulted. Bounded scope, stated: the 124
netinet/icmp6.h subjects without a purpose fact (100 macro,
6 function-like macro, 18 struct; mechanical enumeration in
cycle82_audit.py). Nothing outside the named scope is
glossed. Sealed fresh29 (8 symptom inside icmp6) prices it;
in-set prices dilution. Forms: all (124), macro (106 macro
+ function-like), struct (18), upper (67 uppercase macro
names), lower (57 lowercase field/struct names),
upperstruct (85).

Usage: cycle82_c_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-c-musl-gloss82{FORM}" / "facts.tsv"

_GLOSS = """
ICMP6_DST_UNREACH|ICMPv6 message type for a destination unreachable error
ICMP6_DST_UNREACH_ADDR|Destination unreachable code for an unreachable address
ICMP6_DST_UNREACH_ADMIN|Destination unreachable code for communication prohibited by policy
ICMP6_DST_UNREACH_BEYONDSCOPE|Destination unreachable code for an address beyond the source scope
ICMP6_DST_UNREACH_NOPORT|Destination unreachable code for a closed destination port
ICMP6_DST_UNREACH_NOROUTE|Destination unreachable code for no route to the destination
ICMP6_ECHO_REPLY|ICMPv6 message type for an echo reply ping answer
ICMP6_ECHO_REQUEST|ICMPv6 message type for an echo request ping
ICMP6_FILTER|Socket option selecting which ICMPv6 message types are delivered
ICMP6_FILTER_BLOCK|Filter action blocking one ICMPv6 message type
ICMP6_FILTER_BLOCKOTHERS|Filter action blocking message types not explicitly passed
ICMP6_FILTER_PASS|Filter action passing one ICMPv6 message type
ICMP6_FILTER_PASSONLY|Filter action passing only one ICMPv6 message type
ICMP6_FILTER_SETBLOCK|Macro setting a filter to block a message type
ICMP6_FILTER_SETBLOCKALL|Macro setting a filter to block all message types
ICMP6_FILTER_SETPASS|Macro setting a filter to pass a message type
ICMP6_FILTER_SETPASSALL|Macro setting a filter to pass all message types
ICMP6_FILTER_WILLBLOCK|Macro testing whether a filter blocks a message type
ICMP6_FILTER_WILLPASS|Macro testing whether a filter passes a message type
ICMP6_INFOMSG_MASK|Mask distinguishing informational ICMPv6 message types from errors
ICMP6_PACKET_TOO_BIG|ICMPv6 message type reporting a packet too big for a link
ICMP6_PARAMPROB_HEADER|Parameter problem code for an erroneous header field
ICMP6_PARAMPROB_NEXTHEADER|Parameter problem code for an unrecognized next header
ICMP6_PARAMPROB_OPTION|Parameter problem code for an unrecognized IPv6 option
ICMP6_PARAM_PROB|ICMPv6 message type for a parameter problem error
ICMP6_ROUTER_RENUMBERING|ICMPv6 message type for router renumbering commands
ICMP6_RR_FLAGS_FORCEAPPLY|Router renumbering flag forcing immediate application
ICMP6_RR_FLAGS_PREVDONE|Router renumbering flag marking a previous command done
ICMP6_RR_FLAGS_REQRESULT|Router renumbering flag requesting a result report
ICMP6_RR_FLAGS_SPECSITE|Router renumbering flag for site specific processing
ICMP6_RR_FLAGS_TEST|Router renumbering flag for a test command
ICMP6_RR_PCOUSE_FLAGS_DECRPLTIME|Renumbering flag decreasing preferred lifetime
ICMP6_RR_PCOUSE_FLAGS_DECRVLTIME|Renumbering flag decreasing valid lifetime
ICMP6_RR_PCOUSE_RAFLAGS_AUTO|Renumbering flag copying autonomous address configuration
ICMP6_RR_PCOUSE_RAFLAGS_ONLINK|Renumbering flag copying the on link prefix flag
ICMP6_RR_RESULT_FLAGS_FORBIDDEN|Renumbering result flag for a forbidden operation
ICMP6_RR_RESULT_FLAGS_OOB|Renumbering result flag for out of bounds values
ICMP6_TIME_EXCEEDED|ICMPv6 message type for a time exceeded error
ICMP6_TIME_EXCEED_REASSEMBLY|Time exceeded code for fragment reassembly timeout
ICMP6_TIME_EXCEED_TRANSIT|Time exceeded code for hop limit exceeded in transit
MLD_LISTENER_QUERY|Multicast listener discovery query message type
MLD_LISTENER_REDUCTION|Multicast listener done message leaving a group
MLD_LISTENER_REPORT|Multicast listener report joining a group
ND_NA_FLAG_OVERRIDE|Neighbor advertisement flag overriding cached link address
ND_NA_FLAG_ROUTER|Neighbor advertisement flag sender is a router
ND_NA_FLAG_SOLICITED|Neighbor advertisement flag sent in reply to solicitation
ND_NEIGHBOR_ADVERT|Neighbor discovery message type for a neighbor advertisement
ND_NEIGHBOR_SOLICIT|Neighbor discovery message type for a neighbor solicitation
ND_OPT_HOME_AGENT_INFO|Neighbor discovery option with home agent information
ND_OPT_MTU|Neighbor discovery option advertising link maximum transmission unit
ND_OPT_PI_FLAG_AUTO|Prefix information flag for autonomous address configuration
ND_OPT_PI_FLAG_ONLINK|Prefix information flag prefix is on link
ND_OPT_PI_FLAG_RADDR|Prefix information flag router address included
ND_OPT_PREFIX_INFORMATION|Neighbor discovery option carrying a prefix and lifetimes
ND_OPT_REDIRECTED_HEADER|Neighbor discovery option carrying part of a redirected packet
ND_OPT_RTR_ADV_INTERVAL|Neighbor discovery option with router advertisement interval
ND_OPT_SOURCE_LINKADDR|Neighbor discovery option with source link layer address
ND_OPT_TARGET_LINKADDR|Neighbor discovery option with target link layer address
ND_RA_FLAG_HOME_AGENT|Router advertisement flag sender is a home agent
ND_RA_FLAG_MANAGED|Router advertisement flag managed address configuration
ND_RA_FLAG_OTHER|Router advertisement flag other stateful configuration
ND_REDIRECT|Neighbor discovery message type redirecting to a better router
ND_ROUTER_ADVERT|Neighbor discovery message type for a router advertisement
ND_ROUTER_SOLICIT|Neighbor discovery message type for a router solicitation
RPM_PCO_ADD|Router renumbering command adding a prefix
RPM_PCO_CHANGE|Router renumbering command changing a prefix
RPM_PCO_SETGLOBAL|Router renumbering command setting global parameters
icmp6_data16|Macro accessing sixteen bit data in an ICMPv6 header union
icmp6_data32|Macro accessing thirty two bit data in an ICMPv6 header union
icmp6_data8|Macro accessing eight bit data in an ICMPv6 header union
icmp6_filter|Struct holding an ICMPv6 message type filter bitmap
icmp6_hdr|Struct header of an ICMPv6 message with type code and checksum
icmp6_id|Macro accessing the echo identifier field of an ICMPv6 header
icmp6_maxdelay|Macro accessing the multicast listener maximum delay field
icmp6_mtu|Macro accessing the packet too big mtu field
icmp6_pptr|Macro accessing the parameter problem pointer field
icmp6_router_renum|Struct header of a router renumbering message
icmp6_seq|Macro accessing the echo sequence number field
mld_cksum|Macro accessing the multicast listener checksum field
mld_code|Macro accessing the multicast listener code field
mld_hdr|Struct header of a multicast listener discovery message
mld_maxdelay|Macro accessing the multicast listener maximum response delay
mld_reserved|Macro accessing the multicast listener reserved field
mld_type|Macro accessing the multicast listener message type field
nd_na_cksum|Macro accessing the neighbor advertisement checksum field
nd_na_code|Macro accessing the neighbor advertisement code field
nd_na_flags_reserved|Macro accessing neighbor advertisement flags and reserved field
nd_na_type|Macro accessing the neighbor advertisement type field
nd_neighbor_advert|Struct of a neighbor advertisement message with target address
nd_neighbor_solicit|Struct of a neighbor solicitation message with target address
nd_ns_cksum|Macro accessing the neighbor solicitation checksum field
nd_ns_code|Macro accessing the neighbor solicitation code field
nd_ns_reserved|Macro accessing the neighbor solicitation reserved field
nd_ns_type|Macro accessing the neighbor solicitation type field
nd_opt_adv_interval|Struct neighbor discovery option with advertisement interval
nd_opt_hdr|Struct header of a neighbor discovery option
nd_opt_home_agent_info|Struct neighbor discovery option with home agent preference
nd_opt_mtu|Struct neighbor discovery option carrying link mtu
nd_opt_prefix_info|Struct neighbor discovery prefix information option
nd_opt_rd_hdr|Struct neighbor discovery redirected header option
nd_ra_cksum|Macro accessing the router advertisement checksum field
nd_ra_code|Macro accessing the router advertisement code field
nd_ra_curhoplimit|Macro accessing the router advertisement current hop limit
nd_ra_flags_reserved|Macro accessing router advertisement flags and reserved field
nd_ra_router_lifetime|Macro accessing the router advertisement lifetime field
nd_ra_type|Macro accessing the router advertisement type field
nd_rd_cksum|Macro accessing the redirect message checksum field
nd_rd_code|Macro accessing the redirect message code field
nd_rd_reserved|Macro accessing the redirect message reserved field
nd_rd_type|Macro accessing the redirect message type field
nd_redirect|Struct of a redirect message with target and destination addresses
nd_router_advert|Struct of a router advertisement message
nd_router_solicit|Struct of a router solicitation message
nd_rs_cksum|Macro accessing the router solicitation checksum field
nd_rs_code|Macro accessing the router solicitation code field
nd_rs_reserved|Macro accessing the router solicitation reserved field
nd_rs_type|Macro accessing the router solicitation type field
rr_cksum|Macro accessing the router renumbering checksum field
rr_code|Macro accessing the router renumbering code field
rr_pco_match|Struct prefix control operation match part of renumbering
rr_pco_use|Struct prefix control operation use part of renumbering
rr_result|Struct result of a router renumbering operation
rr_seqnum|Macro accessing the router renumbering sequence number
rr_type|Macro accessing the router renumbering type field
"""


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    kind_of = {}
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? (\S+)", stmt)
        if kind == "kind" and m:
            kind_of[m.group(1)] = m.group(2)
            title_alias[m.group(1)] = (title, alias)
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        name, text = line.split("|", 1)
        subj = f"netinet::icmp6::{name}"
        k = kind_of.get(subj)
        if FORM == "struct" and k != "struct":
            continue
        if FORM == "macro" and k == "struct":
            continue
        if FORM == "upper" and not name[0].isupper():
            continue
        if FORM == "lower" and not name[0].islower():
            continue
        if FORM == "upperstruct" and not (name[0].isupper()
                                          or k == "struct"):
            continue
        gloss[subj] = text
    assert set(gloss) <= set(title_alias), (
        set(gloss) - set(title_alias))
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss82-icmp6-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
