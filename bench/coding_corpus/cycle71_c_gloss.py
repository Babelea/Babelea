#!/usr/bin/env python3
"""Cycle 71 C netinet/tcp long-tail purpose gloss (SPEC 12.71).

Self-authored gloss, same rule as cycles 46-70: written from
general C/POSIX library knowledge, no external text copied or
consulted. Bounded scope, stated: the 121 subjects declared in
netinet/tcp.h that carry no purpose fact yet (mechanical
enumeration in cycle71_audit.py). Nothing outside the named
scope is glossed. Sealed fresh9 (8 symptom queries inside the
scope) prices it; in-set prices dilution.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[2]) / "facts.tsv") if len(sys.argv) > 2 else \
    HERE / "out-c-musl-gloss71" / "facts.tsv"

_GLOSS = """
netinet::tcp::SOL_TCP|Socket option level selecting TCP specific options for setsockopt and getsockopt
netinet::tcp::TCPI_OPT_ECN|Flag in tcp info reporting explicit congestion notification support
netinet::tcp::TCPI_OPT_SACK|Flag in tcp info reporting selective acknowledgement support
netinet::tcp::TCPI_OPT_TIMESTAMPS|Flag in tcp info reporting timestamp option support
netinet::tcp::TCPI_OPT_WSCALE|Flag in tcp info reporting window scaling support
netinet::tcp::TCPOLEN_MAXSEG|Length in bytes of the maximum segment size TCP header option
netinet::tcp::TCPOLEN_SACK_PERMITTED|Length in bytes of the selective acknowledgement permitted TCP header option
netinet::tcp::TCPOLEN_TIMESTAMP|Length in bytes of the timestamp TCP header option
netinet::tcp::TCPOLEN_WINDOW|Length in bytes of the window scale TCP header option
netinet::tcp::TCPOPT_EOL|TCP header option kind marking the end of the option list
netinet::tcp::TCPOPT_MAXSEG|TCP header option kind announcing the maximum segment size
netinet::tcp::TCPOPT_NOP|TCP header option kind for no operation padding between options
netinet::tcp::TCPOPT_SACK|TCP header option kind carrying selective acknowledgement blocks
netinet::tcp::TCPOPT_SACK_PERMITTED|TCP header option kind indicating selective acknowledgement is permitted
netinet::tcp::TCPOPT_TIMESTAMP|TCP header option kind carrying timestamps for round trip measurement
netinet::tcp::TCPOPT_WINDOW|TCP header option kind announcing the window scale shift
netinet::tcp::TCP_CA_CWR|Congestion state where the sender is in congestion window reduction
netinet::tcp::TCP_CA_Disorder|Congestion state where out of order acknowledgements suggest reordering
netinet::tcp::TCP_CA_Loss|Congestion state where loss recovery is in progress
netinet::tcp::TCP_CA_Open|Congestion state where the connection is open with no congestion events
netinet::tcp::TCP_CA_Recovery|Congestion state where fast recovery from loss is in progress
netinet::tcp::TCP_CC_INFO|Socket option retrieving congestion control algorithm information
netinet::tcp::TCP_CLOSE|TCP connection state closed with no connection
netinet::tcp::TCP_CLOSE_WAIT|TCP connection state waiting for the application to close after the peer finished
netinet::tcp::TCP_CLOSING|TCP connection state where both sides are closing simultaneously
netinet::tcp::TCP_CM_INQ|Control message type reporting bytes available in the receive queue
netinet::tcp::TCP_CONGESTION|Socket option selecting the congestion control algorithm by name
netinet::tcp::TCP_CORK|Socket option holding back partial frames until the application uncorks the socket
netinet::tcp::TCP_DEFER_ACCEPT|Socket option deferring accept wakeup until data arrives on the connection
netinet::tcp::TCP_ESTABLISHED|TCP connection state established and transferring data
netinet::tcp::TCP_FASTOPEN|Socket option enabling data in the opening SYN packet to cut a round trip
netinet::tcp::TCP_FASTOPEN_CONNECT|Socket option allowing fast open on an active connect call
netinet::tcp::TCP_FASTOPEN_KEY|Socket option setting the fast open cookie key
netinet::tcp::TCP_FASTOPEN_NO_COOKIE|Socket option enabling fast open without cookies
netinet::tcp::TCP_FIN_WAIT1|TCP connection state waiting for acknowledgement of the closing FIN
netinet::tcp::TCP_FIN_WAIT2|TCP connection state waiting for the peer to close after our FIN was acknowledged
netinet::tcp::TCP_INFO|Socket option retrieving connection state and statistics such as round trip time
netinet::tcp::TCP_INQ|Socket option and control message reporting bytes in the receive queue
netinet::tcp::TCP_KEEPCNT|Socket option setting the number of keepalive probes before dropping the connection
netinet::tcp::TCP_KEEPIDLE|Socket option setting how long a connection stays idle before keepalive probes start
netinet::tcp::TCP_KEEPINTVL|Socket option setting the interval between keepalive probes
netinet::tcp::TCP_LAST_ACK|TCP connection state waiting for the final acknowledgement of the closing FIN
netinet::tcp::TCP_LINGER2|Socket option setting the lifetime of orphaned closing sockets
netinet::tcp::TCP_LISTEN|TCP connection state listening for incoming connection requests
netinet::tcp::TCP_MAXSEG|Socket option setting the maximum segment size announced to the peer
netinet::tcp::TCP_MD5SIG|Socket option enabling MD5 signatures on TCP segments for BGP sessions
netinet::tcp::TCP_MD5SIG_EXT|Socket option setting extended MD5 signature parameters
netinet::tcp::TCP_MD5SIG_FLAG_IFINDEX|Flag indicating the MD5 signature key is bound to an interface index
netinet::tcp::TCP_MD5SIG_FLAG_PREFIX|Flag indicating the MD5 signature key applies to an address prefix
netinet::tcp::TCP_MD5SIG_MAXKEYLEN|Maximum length in bytes of a TCP MD5 signature key
netinet::tcp::TCP_NLA_BUSY|Netlink attribute reporting time the connection was busy sending
netinet::tcp::TCP_NLA_BYTES_NOTSENT|Netlink attribute reporting bytes queued but not yet sent
netinet::tcp::TCP_NLA_BYTES_RETRANS|Netlink attribute reporting bytes retransmitted
netinet::tcp::TCP_NLA_BYTES_SENT|Netlink attribute reporting bytes sent
netinet::tcp::TCP_NLA_CA_STATE|Netlink attribute reporting the congestion avoidance state
netinet::tcp::TCP_NLA_DATA_SEGS_OUT|Netlink attribute reporting data segments sent
netinet::tcp::TCP_NLA_DELIVERED|Netlink attribute reporting packets delivered and acknowledged
netinet::tcp::TCP_NLA_DELIVERED_CE|Netlink attribute reporting delivered packets marked with congestion experienced
netinet::tcp::TCP_NLA_DELIVERY_RATE|Netlink attribute reporting the estimated delivery rate
netinet::tcp::TCP_NLA_DELIVERY_RATE_APP_LMT|Netlink attribute flagging whether the delivery rate is application limited
netinet::tcp::TCP_NLA_DSACK_DUPS|Netlink attribute reporting duplicate selective acknowledgement blocks
netinet::tcp::TCP_NLA_EDT|Netlink attribute reporting the earliest departure time for pacing
netinet::tcp::TCP_NLA_MIN_RTT|Netlink attribute reporting the minimum observed round trip time
netinet::tcp::TCP_NLA_PACING_RATE|Netlink attribute reporting the pacing rate of the connection
netinet::tcp::TCP_NLA_PAD|Netlink attribute padding for alignment
netinet::tcp::TCP_NLA_RECUR_RETRANS|Netlink attribute reporting recursive retransmissions
netinet::tcp::TCP_NLA_REORDERING|Netlink attribute reporting the reordering metric
netinet::tcp::TCP_NLA_REORD_SEEN|Netlink attribute reporting the maximum reordering seen
netinet::tcp::TCP_NLA_RWND_LIMITED|Netlink attribute reporting time limited by the receive window
netinet::tcp::TCP_NLA_SNDBUF_LIMITED|Netlink attribute reporting time limited by the send buffer
netinet::tcp::TCP_NLA_SNDQ_SIZE|Netlink attribute reporting the send queue size
netinet::tcp::TCP_NLA_SND_CWND|Netlink attribute reporting the congestion window size
netinet::tcp::TCP_NLA_SND_SSTHRESH|Netlink attribute reporting the slow start threshold
netinet::tcp::TCP_NLA_SRTT|Netlink attribute reporting the smoothed round trip time
netinet::tcp::TCP_NLA_TIMEOUT_REHASH|Netlink attribute reporting timeout based rehash events
netinet::tcp::TCP_NLA_TOTAL_RETRANS|Netlink attribute reporting the total number of retransmissions
netinet::tcp::TCP_NLA_TTL|Netlink attribute reporting the time to live of the connection
netinet::tcp::TCP_NODELAY|Socket option disabling Nagle algorithm so small writes are sent immediately without delay
netinet::tcp::TCP_NOTSENT_LOWAT|Socket option setting the unsent bytes low water mark for write readiness
netinet::tcp::TCP_QUEUE_SEQ|Socket option retrieving the sequence number of queued data
netinet::tcp::TCP_QUICKACK|Socket option requesting immediate acknowledgements instead of delayed ACK
netinet::tcp::TCP_RECEIVE_ZEROCOPY_FLAG_TLB_CLEAN_HINT|Flag hinting the kernel to clean the TLB during zero copy receive
netinet::tcp::TCP_REPAIR|Socket option putting the connection into repair mode for checkpoint restore
netinet::tcp::TCP_REPAIR_OFF|Value turning repair mode off and resuming normal operation
netinet::tcp::TCP_REPAIR_OFF_NO_WP|Value turning repair mode off without waking the peer
netinet::tcp::TCP_REPAIR_ON|Value turning repair mode on for the connection
netinet::tcp::TCP_REPAIR_OPTIONS|Socket option setting header options while in repair mode
netinet::tcp::TCP_REPAIR_QUEUE|Socket option selecting which queue repair operations apply to
netinet::tcp::TCP_REPAIR_WINDOW|Socket option setting window parameters while in repair mode
netinet::tcp::TCP_SAVED_SYN|Socket option retrieving the saved SYN packet of the connection
netinet::tcp::TCP_SAVE_SYN|Socket option asking the kernel to save the SYN packet for later retrieval
netinet::tcp::TCP_SYNCNT|Socket option setting the number of SYN retransmissions before giving up
netinet::tcp::TCP_SYN_RECV|TCP connection state where a SYN was received and the handshake is incomplete
netinet::tcp::TCP_SYN_SENT|TCP connection state where a SYN was sent and the handshake is incomplete
netinet::tcp::TCP_THIN_DUPACK|Socket option enabling duplicate acknowledgement handling for thin streams
netinet::tcp::TCP_THIN_LINEAR_TIMEOUTS|Socket option enabling linear retransmission timeouts for thin streams
netinet::tcp::TCP_TIMESTAMP|Socket option retrieving the timestamp of the last received packet
netinet::tcp::TCP_TIME_WAIT|TCP connection state waiting after close to absorb delayed segments
netinet::tcp::TCP_TX_DELAY|Socket option adding a delay before transmitting for pacing experiments
netinet::tcp::TCP_ULP|Socket option attaching an upper layer protocol such as TLS to the connection
netinet::tcp::TCP_USER_TIMEOUT|Socket option bounding how long transmitted data may remain unacknowledged before dropping the connection
netinet::tcp::TCP_WINDOW_CLAMP|Socket option clamping the maximum receive window size
netinet::tcp::TCP_ZEROCOPY_RECEIVE|Socket option receiving data zero copy by mapping kernel pages
netinet::tcp::TFO_COOKIE_UNAVAILABLE|Fast open status indicating no cookie is available
netinet::tcp::TFO_DATA_NOT_ACKED|Fast open status indicating data in the SYN was not acknowledged
netinet::tcp::TFO_STATUS_UNSPEC|Fast open status unspecified
netinet::tcp::TFO_SYN_RETRANSMITTED|Fast open status indicating the SYN was retransmitted
netinet::tcp::TH_ACK|TCP header flag indicating the acknowledgement field is valid
netinet::tcp::TH_FIN|TCP header flag indicating the sender has finished sending data
netinet::tcp::TH_PUSH|TCP header flag asking the receiver to push data to the application
netinet::tcp::TH_RST|TCP header flag resetting the connection
netinet::tcp::TH_SYN|TCP header flag synchronizing sequence numbers to open a connection
netinet::tcp::TH_URG|TCP header flag indicating the urgent pointer field is valid
netinet::tcp::tcp_diag_md5sig|Struct describing an MD5 signature key in TCP diagnostic messages
netinet::tcp::tcp_fastopen_client_fail|Enum describing why a fast open client attempt failed
netinet::tcp::tcp_info|Struct holding TCP connection state and statistics returned by the info option
netinet::tcp::tcp_md5sig|Struct configuring an MD5 signature key for a peer address
netinet::tcp::tcp_repair_window|Struct holding window parameters used in repair mode
netinet::tcp::tcp_seq|Type of TCP sequence numbers
netinet::tcp::tcp_zerocopy_receive|Struct describing a zero copy receive request and its mapping
netinet::tcp::tcphdr|Struct layout of the TCP segment header with ports sequence and flags
"""

GLOSS = {}
for _line in _GLOSS.strip().splitlines():
    _subj, _text = _line.split("|", 1)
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
        set(GLOSS) - set(title_alias))
    out = list(rows)
    for subj in sorted(GLOSS):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {GLOSS[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss71-c: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
