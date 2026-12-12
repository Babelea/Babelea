#!/usr/bin/env python3
"""Cycle 73 C netinet/in.h purpose gloss (SPEC 12.73).

Self-authored gloss, same rule as cycles 47-72: written from
general C/POSIX library knowledge, no external text copied or
consulted. Bounded scope, stated: the 242 netinet/in.h subjects
that carry no purpose fact yet (mechanical enumeration in
cycle73_audit.py). Nothing outside the named scope is glossed.
Sealed fresh11 (8 symptom queries inside the scope) prices it;
in-set prices dilution.

IPPROTO_x protocol numbers share one authored description per
protocol; every other subject has its own authored line.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle73_c_gloss.py [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[2]) / "facts.tsv") if len(sys.argv) > 2 else \
    HERE / "out-c-musl-gloss73" / "facts.tsv"

# One authored description per IP protocol number.
PROTO = {
    "AH": "IPsec authentication header",
    "BEETPH": "Bound End-to-End Tunnel pseudo header",
    "COMP": "IP payload compression",
    "DCCP": "Datagram Congestion Control Protocol",
    "DSTOPTS": "IPv6 destination options extension header",
    "EGP": "Exterior Gateway Protocol",
    "ENCAP": "IP encapsulation within IP",
    "ESP": "IPsec encapsulating security payload encryption",
    "ETHERNET": "Ethernet frames carried over IP",
    "FRAGMENT": "IPv6 fragment extension header",
    "GRE": "Generic Routing Encapsulation tunnelling",
    "HOPOPTS": "IPv6 hop by hop options extension header",
    "ICMP": "Internet Control Message Protocol for IPv4 errors and ping",
    "ICMPV6": "Internet Control Message Protocol for IPv6",
    "IDP": "Xerox Internet Datagram Protocol",
    "IGMP": "Internet Group Management Protocol for multicast membership",
    "IP": "the IP protocol itself as a wildcard protocol number",
    "IPIP": "IP in IP tunnelling encapsulation",
    "IPV6": "IPv6 encapsulation and IPv6 socket options level",
    "MAX": "upper bound sentinel of IP protocol numbers",
    "MH": "IPv6 mobility header for mobile nodes",
    "MPLS": "MPLS label switched packets carried over IP",
    "MPTCP": "Multipath TCP spreading one connection over several paths",
    "MTP": "Multicast Transport Protocol",
    "NONE": "no next header in an IPv6 packet",
    "PIM": "Protocol Independent Multicast routing",
    "PUP": "PARC Universal Packet protocol",
    "RAW": "raw IP packets with a custom protocol number",
    "ROUTING": "IPv6 routing extension header",
    "RSVP": "Resource Reservation Protocol for quality of service",
    "SCTP": "Stream Control Transmission Protocol message streams",
    "TCP": "Transmission Control Protocol reliable byte streams",
    "TP": "ISO transport protocol class four",
    "UDP": "User Datagram Protocol connectionless datagrams",
    "UDPLITE": "UDP Lite datagrams with partial checksum coverage",
}

_GLOSS = """
GROUP_FILTER_SIZE|Macro computing the size of a multicast group filter structure
IN6ADDR_ANY_INIT|Initializer for the IPv6 unspecified address binding all interfaces
IN6ADDR_LOOPBACK_INIT|Initializer for the IPv6 loopback address
IN6_ARE_ADDR_EQUAL|Macro testing whether two IPv6 addresses are equal
IN6_IS_ADDR_LINKLOCAL|Macro testing whether an IPv6 address is link local fe80
IN6_IS_ADDR_LOOPBACK|Macro testing whether an IPv6 address is the loopback address
IN6_IS_ADDR_MC_GLOBAL|Macro testing whether an IPv6 multicast address has global scope
IN6_IS_ADDR_MC_LINKLOCAL|Macro testing whether an IPv6 multicast address has link local scope
IN6_IS_ADDR_MC_NODELOCAL|Macro testing whether an IPv6 multicast address has node local scope
IN6_IS_ADDR_MC_ORGLOCAL|Macro testing whether an IPv6 multicast address has organization local scope
IN6_IS_ADDR_MC_SITELOCAL|Macro testing whether an IPv6 multicast address has site local scope
IN6_IS_ADDR_MULTICAST|Macro testing whether an IPv6 address is a multicast group address
IN6_IS_ADDR_SITELOCAL|Macro testing whether an IPv6 address is site local deprecated
IN6_IS_ADDR_UNSPECIFIED|Macro testing whether an IPv6 address is the unspecified all zero address
IN6_IS_ADDR_V4COMPAT|Macro testing whether an IPv6 address is IPv4 compatible deprecated
IN6_IS_ADDR_V4MAPPED|Macro testing whether an IPv6 address is an IPv4 mapped address
INADDR_ALLHOSTS_GROUP|IPv4 multicast group address reaching all hosts on the subnet
INADDR_ALLRTRS_GROUP|IPv4 multicast group address reaching all routers on the subnet
INADDR_ALLSNOOPERS_GROUP|IPv4 multicast group address for multicast snooping routers
INADDR_ANY|Wildcard IPv4 address binding a server socket to all local interfaces
INADDR_BROADCAST|IPv4 limited broadcast address reaching every host on the local network
INADDR_DUMMY|Placeholder IPv4 address used as a dummy multicast source
INADDR_LOOPBACK|IPv4 loopback address 127.0.0.1 reaching the local machine itself
INADDR_MAX_LOCAL_GROUP|Highest IPv4 multicast group address reserved for local network use
INADDR_NONE|Invalid IPv4 address value signalling an address conversion error
INADDR_UNSPEC_GROUP|IPv4 multicast group address for unspecified group membership
INET6_ADDRSTRLEN|Buffer length needed to hold an IPv6 address as text
INET_ADDRSTRLEN|Buffer length needed to hold an IPv4 address as text
IN_BADCLASS|Macro testing whether an IPv4 address class is invalid
IN_CLASSA|Macro testing whether an IPv4 address is class A
IN_CLASSA_HOST|Host part mask of a class A IPv4 address
IN_CLASSA_MAX|Largest network number of a class A IPv4 address
IN_CLASSA_NET|Network part mask of a class A IPv4 address
IN_CLASSA_NSHIFT|Bit shift of the network part of a class A IPv4 address
IN_CLASSB|Macro testing whether an IPv4 address is class B
IN_CLASSB_HOST|Host part mask of a class B IPv4 address
IN_CLASSB_MAX|Largest network number of a class B IPv4 address
IN_CLASSB_NET|Network part mask of a class B IPv4 address
IN_CLASSB_NSHIFT|Bit shift of the network part of a class B IPv4 address
IN_CLASSC|Macro testing whether an IPv4 address is class C
IN_CLASSC_HOST|Host part mask of a class C IPv4 address
IN_CLASSC_NET|Network part mask of a class C IPv4 address
IN_CLASSC_NSHIFT|Bit shift of the network part of a class C IPv4 address
IN_CLASSD|Macro testing whether an IPv4 address is class D multicast
IN_EXPERIMENTAL|Macro testing whether an IPv4 address is experimental class E
IN_LOOPBACKNET|Network number of the IPv4 loopback network 127
IN_MULTICAST|Macro testing whether an IPv4 address is a multicast group address
IPPORT_RESERVED|Highest privileged port number reserved for root bound services
IPV6_2292DSTOPTS|Legacy socket option receiving IPv6 destination options with packets
IPV6_2292HOPLIMIT|Legacy socket option receiving the IPv6 hop limit with packets
IPV6_2292HOPOPTS|Legacy socket option receiving IPv6 hop by hop options with packets
IPV6_2292PKTINFO|Legacy socket option receiving IPv6 packet information with packets
IPV6_2292PKTOPTIONS|Legacy socket option setting IPv6 packet options on send
IPV6_2292RTHDR|Legacy socket option receiving the IPv6 routing header with packets
IPV6_ADDRFORM|Socket option converting an IPv4 socket into an IPv6 socket
IPV6_ADDR_PREFERENCES|Socket option setting preferences for source address selection
IPV6_ADD_MEMBERSHIP|Socket option joining an IPv6 multicast group to receive group datagrams
IPV6_AUTHHDR|Socket option receiving the IPv6 authentication header with packets
IPV6_AUTOFLOWLABEL|Socket option automatically assigning IPv6 flow labels to connections
IPV6_CHECKSUM|Socket option setting the checksum offset for raw IPv6 sockets
IPV6_DONTFRAG|Socket option disabling IPv6 fragmentation of outgoing packets
IPV6_DROP_MEMBERSHIP|Socket option leaving an IPv6 multicast group
IPV6_DSTOPTS|Socket option setting IPv6 destination options on outgoing packets
IPV6_FREEBIND|Socket option binding to an IPv6 address not yet assigned locally
IPV6_HDRINCL|Socket option supplying the IPv6 header manually on raw sockets
IPV6_HOPLIMIT|Socket option setting the hop limit on outgoing IPv6 packets
IPV6_HOPOPTS|Socket option setting IPv6 hop by hop options on outgoing packets
IPV6_IPSEC_POLICY|Socket option setting the IPsec policy for IPv6 traffic
IPV6_JOIN_ANYCAST|Socket option joining an IPv6 anycast group address
IPV6_JOIN_GROUP|Socket option joining an IPv6 multicast group newer name
IPV6_LEAVE_ANYCAST|Socket option leaving an IPv6 anycast group address
IPV6_LEAVE_GROUP|Socket option leaving an IPv6 multicast group newer name
IPV6_MINHOPCOUNT|Socket option requiring a minimum hop count on received IPv6 packets
IPV6_MTU|Socket option querying or setting the IPv6 path MTU
IPV6_MTU_DISCOVER|Socket option controlling IPv6 path MTU discovery behaviour
IPV6_MULTICAST_ALL|Socket option receiving all IPv6 multicast traffic on the interface
IPV6_MULTICAST_HOPS|Socket option setting the hop limit on outgoing IPv6 multicast packets
IPV6_MULTICAST_IF|Socket option choosing the interface for outgoing IPv6 multicast packets
IPV6_MULTICAST_LOOP|Socket option looping back outgoing IPv6 multicast packets locally
IPV6_NEXTHOP|Socket option setting the next hop address for outgoing IPv6 packets
IPV6_ORIGDSTADDR|Socket option receiving the original destination address of redirected packets
IPV6_PATHMTU|Socket option receiving path MTU information with IPv6 packets
IPV6_PKTINFO|Socket option setting or receiving IPv6 packet information source address and interface
IPV6_PMTUDISC_DO|Path MTU discovery mode always performing discovery and never fragmenting
IPV6_PMTUDISC_DONT|Path MTU discovery mode never discovering and always fragmenting
IPV6_PMTUDISC_INTERFACE|Path MTU discovery mode using the interface MTU without discovery
IPV6_PMTUDISC_OMIT|Path MTU discovery mode omitting discovery but accepting larger packets
IPV6_PMTUDISC_PROBE|Path MTU discovery mode probing with larger packets than the known MTU
IPV6_PMTUDISC_WANT|Path MTU discovery mode letting the kernel decide per route
IPV6_PREFER_SRC_CGA|Source address preference preferring cryptographically generated addresses
IPV6_PREFER_SRC_COA|Source address preference preferring care of addresses for mobility
IPV6_PREFER_SRC_HOME|Source address preference preferring home addresses for mobility
IPV6_PREFER_SRC_NONCGA|Source address preference avoiding cryptographically generated addresses
IPV6_PREFER_SRC_PUBLIC|Source address preference preferring public addresses over temporary ones
IPV6_PREFER_SRC_PUBTMP_DEFAULT|Source address preference using the default public temporary choice
IPV6_PREFER_SRC_TMP|Source address preference preferring temporary privacy addresses
IPV6_RECVDSTOPTS|Socket option receiving IPv6 destination options with each packet
IPV6_RECVERR|Socket option receiving extended IPv6 error information on the error queue
IPV6_RECVFRAGSIZE|Socket option receiving the fragment size of received IPv6 packets
IPV6_RECVHOPLIMIT|Socket option receiving the hop limit of each incoming IPv6 packet
IPV6_RECVHOPOPTS|Socket option receiving IPv6 hop by hop options with each packet
IPV6_RECVORIGDSTADDR|Socket option receiving the original destination address of each packet
IPV6_RECVPATHMTU|Socket option receiving path MTU updates for IPv6 sockets
IPV6_RECVPKTINFO|Socket option receiving packet information with each incoming IPv6 packet
IPV6_RECVRTHDR|Socket option receiving the IPv6 routing header with each packet
IPV6_RECVTCLASS|Socket option receiving the traffic class of each incoming IPv6 packet
IPV6_ROUTER_ALERT|Socket option receiving IPv6 packets carrying the router alert option
IPV6_ROUTER_ALERT_ISOLATE|Socket option isolating router alert packets to sockets requesting them
IPV6_RTHDR|Socket option setting the IPv6 routing header on outgoing packets
IPV6_RTHDRDSTOPTS|Socket option setting destination options before the routing header
IPV6_RTHDR_LOOSE|Routing header type for loose source routing through listed hops
IPV6_RTHDR_STRICT|Routing header type for strict source routing through listed hops
IPV6_RTHDR_TYPE_0|Deprecated IPv6 type zero routing header
IPV6_RXDSTOPTS|Socket option receiving destination options in the receive path
IPV6_RXHOPOPTS|Socket option receiving hop by hop options in the receive path
IPV6_TCLASS|Socket option setting the traffic class byte on outgoing IPv6 packets
IPV6_TRANSPARENT|Socket option binding to nonlocal IPv6 addresses for transparent proxying
IPV6_UNICAST_HOPS|Socket option setting the hop limit on outgoing IPv6 unicast packets
IPV6_UNICAST_IF|Socket option choosing the interface for outgoing IPv6 unicast packets
IPV6_V6ONLY|Socket option restricting an IPv6 socket to IPv6 only without IPv4 mapped traffic
IPV6_XFRM_POLICY|Socket option setting the transform IPsec policy for IPv6
IP_ADD_MEMBERSHIP|Socket option joining an IPv4 multicast group to receive group datagrams
IP_ADD_SOURCE_MEMBERSHIP|Socket option joining a source specific IPv4 multicast group
IP_BIND_ADDRESS_NO_PORT|Socket option binding an address without reserving an ephemeral port
IP_BLOCK_SOURCE|Socket option blocking one source of an IPv4 multicast group
IP_CHECKSUM|Socket option enabling checksum generation on raw IPv4 sockets
IP_DEFAULT_MULTICAST_LOOP|Default value for looping back outgoing IPv4 multicast packets
IP_DEFAULT_MULTICAST_TTL|Default time to live for outgoing IPv4 multicast packets
IP_DROP_MEMBERSHIP|Socket option leaving an IPv4 multicast group
IP_DROP_SOURCE_MEMBERSHIP|Socket option leaving a source specific IPv4 multicast group
IP_FREEBIND|Socket option binding to an IPv4 address not yet assigned locally
IP_HDRINCL|Socket option supplying the IPv4 header manually on raw sockets
IP_IPSEC_POLICY|Socket option setting the IPsec policy for IPv4 traffic
IP_MAX_MEMBERSHIPS|Maximum number of IPv4 multicast groups one socket may join
IP_MINTTL|Socket option requiring a minimum time to live on received IPv4 packets
IP_MSFILTER|Socket option setting the source filter of an IPv4 multicast group
IP_MSFILTER_SIZE|Macro computing the size of an IPv4 multicast source filter structure
IP_MTU|Socket option querying the current IPv4 path MTU
IP_MTU_DISCOVER|Socket option controlling IPv4 path MTU discovery behaviour
IP_MULTICAST_ALL|Socket option receiving all IPv4 multicast traffic on the interface
IP_MULTICAST_IF|Socket option choosing the interface for outgoing IPv4 multicast packets
IP_MULTICAST_LOOP|Socket option looping back outgoing IPv4 multicast packets locally
IP_MULTICAST_TTL|Socket option setting the time to live on outgoing IPv4 multicast packets
IP_NODEFRAG|Socket option disabling reassembly of fragmented IPv4 packets
IP_OPTIONS|Socket option setting IPv4 header options on outgoing packets
IP_ORIGDSTADDR|Socket option receiving the original destination address of redirected IPv4 packets
IP_PASSSEC|Socket option receiving the security context with each IPv4 packet
IP_PKTINFO|Socket option receiving packet information interface and destination with IPv4 packets
IP_PKTOPTIONS|Socket option receiving IPv4 header options with each packet
IP_PMTUDISC|Socket option controlling IPv4 path MTU discovery older name
IP_PMTUDISC_DO|IPv4 path MTU discovery mode always discovering and never fragmenting
IP_PMTUDISC_DONT|IPv4 path MTU discovery mode never discovering and fragmenting as needed
IP_PMTUDISC_INTERFACE|IPv4 path MTU discovery mode using the interface MTU
IP_PMTUDISC_OMIT|IPv4 path MTU discovery mode omitting discovery for larger packets
IP_PMTUDISC_PROBE|IPv4 path MTU discovery mode probing beyond the known MTU
IP_PMTUDISC_WANT|IPv4 path MTU discovery mode letting the kernel decide per route
IP_RECVERR|Socket option receiving extended IPv4 error information on the error queue
IP_RECVERR_RFC4884|Socket option receiving ICMP extensions with IPv4 error messages
IP_RECVFRAGSIZE|Socket option receiving the fragment size of received IPv4 packets
IP_RECVOPTS|Socket option receiving IPv4 header options with each packet
IP_RECVORIGDSTADDR|Socket option receiving the original destination address of each IPv4 packet
IP_RECVRETOPTS|Socket option receiving returned IPv4 header options with each packet
IP_RECVTOS|Socket option receiving the type of service byte with each IPv4 packet
IP_RECVTTL|Socket option receiving the time to live with each incoming IPv4 packet
IP_RETOPTS|Socket option setting returned IPv4 header options on replies
IP_ROUTER_ALERT|Socket option receiving IPv4 packets carrying the router alert option
IP_TOS|Socket option setting the type of service byte on outgoing IPv4 packets
IP_TRANSPARENT|Socket option binding to nonlocal IPv4 addresses for transparent proxying
IP_TTL|Socket option setting the time to live on outgoing IPv4 packets
IP_UNBLOCK_SOURCE|Socket option unblocking one source of an IPv4 multicast group
IP_UNICAST_IF|Socket option choosing the interface for outgoing IPv4 unicast packets
IP_XFRM_POLICY|Socket option setting the transform IPsec policy for IPv4
MCAST_BLOCK_SOURCE|Socket option blocking one source of a multicast group protocol independent
MCAST_EXCLUDE|Multicast source filter mode excluding the listed sources
MCAST_INCLUDE|Multicast source filter mode including only the listed sources
MCAST_JOIN_GROUP|Socket option joining a multicast group protocol independent
MCAST_JOIN_SOURCE_GROUP|Socket option joining a source specific multicast group protocol independent
MCAST_LEAVE_GROUP|Socket option leaving a multicast group protocol independent
MCAST_LEAVE_SOURCE_GROUP|Socket option leaving a source specific multicast group
MCAST_MSFILTER|Socket option setting the multicast source filter protocol independent
MCAST_UNBLOCK_SOURCE|Socket option unblocking one source of a multicast group
group_filter|Struct describing a multicast group source filter with mode and source list
group_req|Struct naming a multicast group and interface for join and leave requests
group_source_req|Struct naming a multicast group source and interface for source specific requests
htonl|Function converting a 32 bit value from host byte order to network byte order
htons|Function converting a 16 bit port value from host byte order to network byte order
in6_addr|Struct holding a 128 bit IPv6 address as sixteen bytes
in6_pktinfo|Struct carrying IPv6 packet information source address and interface index
in6addr_loopback|Variable holding the IPv6 loopback address constant
in_addr|Struct holding a 32 bit IPv4 address in network byte order
in_addr_t|Type of a 32 bit IPv4 address value
in_pktinfo|Struct carrying IPv4 packet information interface and destination address
in_port_t|Type of a 16 bit TCP or UDP port number
ip6_mtuinfo|Struct carrying IPv6 path MTU information with the destination address
ip_mreq|Struct naming an IPv4 multicast group and local interface for joining
ip_mreq_source|Struct naming an IPv4 multicast group source and interface
ip_mreqn|Struct naming an IPv4 multicast group interface address and interface index
ip_msfilter|Struct describing an IPv4 multicast source filter
ip_opts|Struct holding IPv4 header options for a socket
ipv6_mreq|Struct naming an IPv6 multicast group and interface index for joining
ntohl|Function converting a 32 bit value from network byte order to host byte order
ntohs|Function converting a 16 bit port value from network byte order to host byte order
s6_addr|Field name of the sixteen address bytes inside an IPv6 address struct
s6_addr16|Field name viewing an IPv6 address as eight 16 bit words
s6_addr32|Field name viewing an IPv6 address as four 32 bit words
sockaddr_in|Struct holding an IPv4 socket address with family port and address
sockaddr_in6|Struct holding an IPv6 socket address with family port flow info address and scope
"""

GLOSS = {}
for _name, _desc in PROTO.items():
    GLOSS[f"netinet::in::IPPROTO_{_name}"] = \
        f"Protocol number for {_desc}"
for _line in _GLOSS.strip().splitlines():
    _name, _text = _line.split("|", 1)
    _subj = f"netinet::in::{_name}"
    assert _subj not in GLOSS, _subj
    GLOSS[_subj] = _text


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in GLOSS:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(GLOSS), (
        sorted(set(GLOSS) - set(title_alias)),
        sorted(set(title_alias) - set(GLOSS)))
    out = list(rows)
    for subj in sorted(GLOSS):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {GLOSS[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss73-c: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
