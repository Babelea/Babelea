#!/usr/bin/env python3
"""Cycle 72 C sys/socket.h purpose gloss (SPEC 12.72).

Self-authored gloss, same rule as cycles 47-71: written from
general C/POSIX library knowledge, no external text copied or
consulted. Bounded scope, stated: the 248 sys/socket.h subjects
that carry no purpose fact yet (mechanical enumeration in
cycle72_audit.py). Nothing outside the named scope is glossed.
Sealed fresh10 (8 symptom queries inside the scope) prices it;
in-set prices dilution.

Address/protocol family pairs (AF_x / PF_x) and socket option
levels (SOL_x) share one authored description per family, with
the family/protocol/level role word differing; every other
subject has its own authored line.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle72_c_gloss.py [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[2]) / "facts.tsv") if len(sys.argv) > 2 else \
    HERE / "out-c-musl-gloss72" / "facts.tsv"

# One authored description per address/protocol family.
FAMILY = {
    "ALG": "kernel cryptographic algorithm interface",
    "APPLETALK": "AppleTalk networking",
    "ASH": "Amateur radio AX.25 packet networking variant",
    "ATMPVC": "ATM permanent virtual circuits",
    "ATMSVC": "ATM switched virtual circuits",
    "AX25": "amateur radio AX.25 packet networking",
    "BLUETOOTH": "Bluetooth wireless networking",
    "BRIDGE": "network bridge configuration",
    "CAIF": "CAIF modem communication",
    "CAN": "Controller Area Network vehicle bus",
    "DECnet": "DECnet networking",
    "ECONET": "Acorn Econet networking",
    "FILE": "local file based sockets same as unix domain",
    "IB": "InfiniBand networking",
    "IEEE802154": "IEEE 802.15.4 low power wireless networking",
    "INET": "IPv4 internet protocol networking",
    "INET6": "IPv6 internet protocol networking",
    "IPX": "Novell IPX networking",
    "IRDA": "infrared IrDA networking",
    "ISDN": "ISDN telephony networking",
    "IUCV": "z/VM inter user communication vehicle",
    "KCM": "kernel connection multiplexor for message framing",
    "KEY": "IPsec security association key management",
    "LLC": "logical link control layer networking",
    "LOCAL": "local unix domain sockets named by filesystem paths",
    "MAX": "upper bound sentinel of address family numbers",
    "MPLS": "multiprotocol label switching networking",
    "NETBEUI": "NetBEUI legacy networking",
    "NETLINK": "kernel netlink configuration and monitoring messages",
    "NETROM": "amateur radio NET/ROM networking",
    "NFC": "near field communication",
    "PACKET": "raw link layer packet access",
    "PHONET": "Nokia Phonet modem networking",
    "PPPOX": "PPP over Ethernet or similar transports",
    "QIPCRTR": "Qualcomm IPC router for modem processors",
    "RDS": "reliable datagram sockets for cluster communication",
    "ROSE": "amateur radio ROSE networking",
    "ROUTE": "routing table access same as netlink",
    "RXRPC": "RxRPC remote procedure call networking",
    "SECURITY": "security module networking hooks",
    "SMC": "shared memory communications over RDMA",
    "SNA": "IBM SNA networking",
    "TIPC": "transparent inter process communication for clusters",
    "UNIX": "local unix domain sockets named by filesystem paths",
    "UNSPEC": "unspecified address family for disconnecting a socket",
    "VSOCK": "virtual socket communication between host and virtual machines",
    "WANPIPE": "Sangoma WANPIPE wide area networking",
    "X25": "X.25 packet switched networking",
    "XDP": "express data path high performance packet sockets",
}

# One authored description per socket option level.
LEVEL = {
    "AAL": "ATM adaptation layer options",
    "ALG": "kernel cryptographic algorithm socket options",
    "ATM": "ATM socket options",
    "BLUETOOTH": "Bluetooth socket options",
    "CAIF": "CAIF socket options",
    "DCCP": "DCCP datagram congestion control protocol options",
    "DECNET": "DECnet socket options",
    "ICMPV6": "ICMPv6 socket options",
    "IP": "IPv4 socket options",
    "IPV6": "IPv6 socket options",
    "IRDA": "infrared IrDA socket options",
    "IUCV": "z/VM IUCV socket options",
    "KCM": "kernel connection multiplexor socket options",
    "LLC": "logical link control socket options",
    "NETBEUI": "NetBEUI socket options",
    "NETLINK": "netlink socket options",
    "NFC": "near field communication socket options",
    "PACKET": "raw packet socket options",
    "PNPIPE": "Phonet pipe socket options",
    "PPPOL2TP": "PPP over L2TP socket options",
    "RAW": "raw IP socket options",
    "RDS": "reliable datagram socket options",
    "RXRPC": "RxRPC socket options",
    "SOCKET": "generic socket level options applying to any socket",
    "TIPC": "TIPC cluster socket options",
    "TLS": "kernel TLS offload socket options",
    "X25": "X.25 socket options",
    "XDP": "express data path socket options",
}

_GLOSS = """
CMSG_ALIGN|Macro rounding a control message length up to the alignment boundary
CMSG_DATA|Macro giving a pointer to the data payload of a control message header
CMSG_FIRSTHDR|Macro returning the first control message header in a message header
CMSG_LEN|Macro computing the length of a control message header plus its data
CMSG_NXTHDR|Macro returning the next control message header after the given one
CMSG_SPACE|Macro computing buffer space needed for a control message with given data
MSG_BATCH|Flag receiving multiple datagrams in one recvmmsg call
MSG_CMSG_CLOEXEC|Flag setting close on exec on file descriptors received as ancillary data
MSG_CONFIRM|Flag telling the link layer that forward progress happened for neighbour discovery
MSG_CTRUNC|Flag reporting that control message ancillary data was truncated
MSG_DONTROUTE|Flag sending without routing table lookup on a directly connected network
MSG_DONTWAIT|Flag making one send or receive call nonblocking regardless of socket mode
MSG_EOR|Flag marking the end of a record in record oriented sockets
MSG_ERRQUEUE|Flag receiving queued socket errors from the error queue
MSG_FASTOPEN|Flag sending data in the opening SYN packet of a TCP connection
MSG_FIN|Flag marking the final packet of a connection teardown
MSG_MORE|Flag holding data to coalesce with following sends before transmitting
MSG_NOSIGNAL|Flag suppressing the SIGPIPE signal when writing to a closed socket
MSG_OOB|Flag sending or receiving out of band urgent data
MSG_PEEK|Flag peeking at incoming data without removing it from the socket queue
MSG_PROXY|Flag requesting proxy protocol information with received data
MSG_RST|Flag marking a connection reset packet
MSG_SYN|Flag marking the opening SYN packet of a connection
MSG_TRUNC|Flag reporting that a received datagram was truncated to fit the buffer
MSG_WAITALL|Flag waiting until the full requested amount of data has arrived
MSG_WAITFORONE|Flag waiting for at least one datagram in a recvmmsg batch
MSG_ZEROCOPY|Flag requesting zero copy transmission avoiding copying user data
SCM_CREDENTIALS|Ancillary message type carrying process credentials over a unix socket
SCM_RIGHTS|Ancillary message type passing open file descriptors between processes
SCM_TIMESTAMP|Ancillary message type carrying the receive timestamp of a packet
SCM_TIMESTAMPING|Ancillary message type carrying detailed hardware and software packet timestamps
SCM_TIMESTAMPING_OPT_STATS|Ancillary message type carrying timestamping statistics
SCM_TIMESTAMPING_PKTINFO|Ancillary message type carrying packet information with timestamps
SCM_TIMESTAMPNS|Ancillary message type carrying the receive timestamp in nanoseconds
SCM_TXTIME|Ancillary message type carrying the desired transmit time of a packet
SCM_WIFI_STATUS|Ancillary message type carrying wifi acknowledgement status
SHUT_RD|Shutdown argument closing only the reading half of a socket connection
SHUT_RDWR|Shutdown argument closing both reading and writing halves of a socket
SHUT_WR|Shutdown argument closing only the writing half of a socket connection
SOCK_CLOEXEC|Socket creation flag setting close on exec on the new socket descriptor
SOCK_DCCP|Socket type for DCCP datagram congestion controlled connections
SOCK_DGRAM|Socket type for unreliable connectionless datagram delivery like UDP
SOCK_NONBLOCK|Socket creation flag making the new socket nonblocking
SOCK_PACKET|Obsolete socket type for raw link layer packet access
SOCK_RAW|Socket type for raw network protocol access bypassing transport headers
SOCK_RDM|Socket type for reliably delivered datagram messages
SOCK_SEQPACKET|Socket type for sequenced reliable packet records with boundaries preserved
SOCK_STREAM|Socket type for reliable ordered byte stream connections like TCP
SOMAXCONN|Maximum length of the pending connection queue for listen
SO_ACCEPTCONN|Socket option reporting whether the socket is listening for connections
SO_ATTACH_BPF|Socket option attaching a BPF filter program to the socket
SO_ATTACH_FILTER|Socket option attaching a classic packet filter to the socket
SO_ATTACH_REUSEPORT_CBPF|Socket option attaching a classic BPF program choosing a reuseport socket
SO_ATTACH_REUSEPORT_EBPF|Socket option attaching an eBPF program choosing a reuseport socket
SO_BINDTODEVICE|Socket option binding the socket to one named network device
SO_BINDTOIFINDEX|Socket option binding the socket to a network interface by index
SO_BPF_EXTENSIONS|Socket option querying supported BPF filter extensions
SO_BROADCAST|Socket option permitting sending broadcast datagrams
SO_BSDCOMPAT|Socket option enabling BSD compatibility bug behaviour
SO_BUSY_POLL|Socket option busy polling the device for low latency receives
SO_BUSY_POLL_BUDGET|Socket option setting the busy poll packet budget
SO_CNX_ADVICE|Socket option giving connection advice for load balancing
SO_COOKIE|Socket option returning the unique kernel cookie identifying the socket
SO_DEBUG|Socket option enabling socket debugging output
SO_DETACH_BPF|Socket option detaching the BPF filter program from the socket
SO_DETACH_FILTER|Socket option detaching the classic packet filter from the socket
SO_DETACH_REUSEPORT_BPF|Socket option detaching the reuseport BPF program
SO_DOMAIN|Socket option returning the address family domain of the socket
SO_DONTROUTE|Socket option sending without routing on a directly connected network
SO_ERROR|Socket option returning and clearing the pending socket error
SO_GET_FILTER|Socket option reading back the attached classic packet filter
SO_INCOMING_CPU|Socket option reporting or setting the CPU that received packets
SO_INCOMING_NAPI_ID|Socket option reporting the NAPI device identifier of received packets
SO_KEEPALIVE|Socket option enabling periodic keepalive probes on an idle connection
SO_LINGER|Socket option controlling whether close waits to flush unsent data
SO_LOCK_FILTER|Socket option locking the attached packet filter against changes
SO_MARK|Socket option setting the packet mark used by routing policy rules
SO_MAX_PACING_RATE|Socket option capping the pacing rate of transmitted packets
SO_MEMINFO|Socket option returning socket memory accounting information
SO_NOFCS|Socket option disabling frame check sequence on packet sockets
SO_NO_CHECK|Socket option disabling UDP checksum generation
SO_OOBINLINE|Socket option receiving out of band urgent data inline in the stream
SO_PASSCRED|Socket option receiving sender process credentials with each message
SO_PASSSEC|Socket option receiving the sender security context with each message
SO_PEEK_OFF|Socket option setting the offset from which peeking reads data
SO_PEERCRED|Socket option returning the process credentials of the connected peer
SO_PEERGROUPS|Socket option returning the supplementary groups of the connected peer
SO_PEERNAME|Socket option returning the address of the connected peer
SO_PEERSEC|Socket option returning the security context of the connected peer
SO_PREFER_BUSY_POLL|Socket option preferring busy polling over interrupt driven receives
SO_PRIORITY|Socket option setting the protocol priority of outgoing packets
SO_PROTOCOL|Socket option returning the protocol number of the socket
SO_RCVBUF|Socket option setting the size of the receive buffer
SO_RCVBUFFORCE|Socket option forcing the receive buffer size beyond the system limit
SO_RCVLOWAT|Socket option setting the minimum bytes before a receive returns
SO_RCVTIMEO|Socket option setting a timeout on blocking receive calls
SO_REUSEADDR|Socket option allowing binding to a local address still in TIME_WAIT
SO_REUSEPORT|Socket option allowing multiple sockets to bind the same port for load balancing
SO_RXQ_OVFL|Socket option reporting receive queue overflow drops with each message
SO_SECURITY_AUTHENTICATION|Socket option setting the security authentication level
SO_SECURITY_ENCRYPTION_NETWORK|Socket option requiring network layer encryption
SO_SECURITY_ENCRYPTION_TRANSPORT|Socket option requiring transport layer encryption
SO_SELECT_ERR_QUEUE|Socket option waking select when errors queue on the socket
SO_SNDBUF|Socket option setting the size of the send buffer
SO_SNDBUFFORCE|Socket option forcing the send buffer size beyond the system limit
SO_SNDLOWAT|Socket option setting the minimum space before a send proceeds
SO_SNDTIMEO|Socket option setting a timeout on blocking send calls
SO_TIMESTAMP|Socket option receiving a timestamp with each incoming packet
SO_TIMESTAMPING|Socket option receiving detailed packet timestamps with each message
SO_TIMESTAMPNS|Socket option receiving a nanosecond timestamp with each packet
SO_TXTIME|Socket option setting the earliest transmit time for scheduled packets
SO_TYPE|Socket option returning the socket type such as stream or datagram
SO_WIFI_STATUS|Socket option receiving wifi acknowledgement status with sent packets
SO_ZEROCOPY|Socket option enabling zero copy transmission on the socket
cmsghdr|Struct heading one ancillary control message with its level type and length
linger|Struct controlling whether socket close lingers to flush unsent data
mmsghdr|Struct wrapping one message header for batched sendmmsg and recvmmsg calls
msghdr|Struct describing one message with scatter gather buffers address and control data
sockaddr|Generic struct holding a socket address with its family tag
sockaddr_storage|Struct large enough to hold any socket address family
timespec|Struct holding a time value in seconds and nanoseconds
ucred|Struct carrying process credentials pid uid and gid over a unix socket
"""

GLOSS = {}
for _name, _desc in FAMILY.items():
    GLOSS[f"sys::socket::AF_{_name}"] = \
        f"Address family for {_desc}"
    GLOSS[f"sys::socket::PF_{_name}"] = \
        f"Protocol family for {_desc}"
for _name, _desc in LEVEL.items():
    GLOSS[f"sys::socket::SOL_{_name}"] = \
        f"Socket option level for {_desc}"
for _line in _GLOSS.strip().splitlines():
    _name, _text = _line.split("|", 1)
    _subj = f"sys::socket::{_name}"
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
    print(f"gloss72-c: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
