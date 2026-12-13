#!/usr/bin/env python3
"""Cycle 87 C sys/ioctl gloss (SPEC 12.87).
Self-authored from general ioctl knowledge, no external text
copied or consulted. Bounded scope: the 92 sys/ioctl.h
subjects without purpose (line discipline numbers, SIOC
socket/interface/route/arp requests, TIOCPKT packet-mode
bits, the ioctl function). Sealed fresh35 prices it; in-set
prices dilution. Forms: all, sioc (SIOC requests), rest
(line disciplines + TIOCPKT + ioctl function).
Usage: cycle87_c_gloss.py [form] [src_facts] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss87{FORM}" / "facts.tsv"

_SIOC = {
 "SIOCADDDLCI": "Ioctl request to add a frame relay dlci device",
 "SIOCADDMULTI": "Ioctl request to add a multicast address filter on interface",
 "SIOCADDRT": "Ioctl request to add a routing table entry route",
 "SIOCDARP": "Ioctl request to delete an arp cache entry",
 "SIOCDELDLCI": "Ioctl request to delete a frame relay dlci device",
 "SIOCDELMULTI": "Ioctl request to delete a multicast address filter on interface",
 "SIOCDELRT": "Ioctl request to delete a routing table entry route",
 "SIOCDEVPRIVATE": "Ioctl request range base for device private commands",
 "SIOCDIFADDR": "Ioctl request to delete interface address",
 "SIOCDRARP": "Ioctl request to delete a reverse arp rarp entry",
 "SIOCGARP": "Ioctl request to get an arp cache entry address mapping",
 "SIOCGIFADDR": "Ioctl request to get interface ip address",
 "SIOCGIFBR": "Ioctl request to get bridge parameters of interface",
 "SIOCGIFBRDADDR": "Ioctl request to get interface broadcast address",
 "SIOCGIFCONF": "Ioctl request to get interface configuration list addresses",
 "SIOCGIFCOUNT": "Ioctl request to get count of network interfaces",
 "SIOCGIFDSTADDR": "Ioctl request to get interface destination point to point address",
 "SIOCGIFENCAP": "Ioctl request to get interface encapsulation type",
 "SIOCGIFFLAGS": "Ioctl request to get interface flags up running promiscuous",
 "SIOCGIFHWADDR": "Ioctl request to get interface hardware mac address",
 "SIOCGIFINDEX": "Ioctl request to get interface index number by name",
 "SIOCGIFMAP": "Ioctl request to get interface hardware map parameters",
 "SIOCGIFMEM": "Ioctl request to get interface shared memory address",
 "SIOCGIFMETRIC": "Ioctl request to get interface routing metric",
 "SIOCGIFMTU": "Ioctl request to get interface mtu maximum transmission unit",
 "SIOCGIFNAME": "Ioctl request to get interface name by index",
 "SIOCGIFNETMASK": "Ioctl request to get interface network mask netmask",
 "SIOCGIFPFLAGS": "Ioctl request to get interface private flags",
 "SIOCGIFSLAVE": "Ioctl request to get interface slave device name bonding",
 "SIOCGIFTXQLEN": "Ioctl request to get interface transmit queue length",
 "SIOCGRARP": "Ioctl request to get a reverse arp rarp entry",
 "SIOCPROTOPRIVATE": "Ioctl request range base for protocol private commands",
 "SIOCRTMSG": "Ioctl request for routing message obsolete",
 "SIOCSARP": "Ioctl request to set an arp cache entry address mapping",
 "SIOCSIFADDR": "Ioctl request to set interface ip address",
 "SIOCSIFBR": "Ioctl request to set bridge parameters of interface",
 "SIOCSIFBRDADDR": "Ioctl request to set interface broadcast address",
 "SIOCSIFDSTADDR": "Ioctl request to set interface destination point to point address",
 "SIOCSIFENCAP": "Ioctl request to set interface encapsulation type",
 "SIOCSIFFLAGS": "Ioctl request to set interface flags up running promiscuous",
 "SIOCSIFHWADDR": "Ioctl request to set interface hardware mac address",
 "SIOCSIFHWBROADCAST": "Ioctl request to set interface hardware broadcast address",
 "SIOCSIFLINK": "Ioctl request to set interface link parameters",
 "SIOCSIFMAP": "Ioctl request to set interface hardware map parameters",
 "SIOCSIFMEM": "Ioctl request to set interface shared memory address",
 "SIOCSIFMETRIC": "Ioctl request to set interface routing metric",
 "SIOCSIFMTU": "Ioctl request to set interface mtu maximum transmission unit",
 "SIOCSIFNAME": "Ioctl request to set interface name rename",
 "SIOCSIFNETMASK": "Ioctl request to set interface network mask netmask",
 "SIOCSIFPFLAGS": "Ioctl request to set interface private flags",
 "SIOCSIFSLAVE": "Ioctl request to set interface slave device bonding",
 "SIOCSIFTXQLEN": "Ioctl request to set interface transmit queue length",
 "SIOCSRARP": "Ioctl request to set a reverse arp rarp entry",
 "SIOGIFINDEX": "Ioctl request alias to get interface index number",
}
_REST = {
 "N_6PACK": "Line discipline number for 6pack amateur radio protocol",
 "N_AX25": "Line discipline number for ax25 amateur packet radio",
 "N_CAIF": "Line discipline number for caif modem protocol",
 "N_GIGASET_M101": "Line discipline number for gigaset m101 dect device",
 "N_GSM0710": "Line discipline number for gsm 0710 multiplexing modem",
 "N_HCI": "Line discipline number for bluetooth hci uart transport",
 "N_HDLC": "Line discipline number for hdlc synchronous framing",
 "N_IRDA": "Line discipline number for irda infrared protocol",
 "N_MASC": "Line discipline number for masc modem protocol",
 "N_MOUSE": "Line discipline number for serial mouse input",
 "N_NCI": "Line discipline number for nfc nci transport",
 "N_NULL": "Line discipline number for null discarding discipline",
 "N_PPP": "Line discipline number for ppp point to point protocol",
 "N_PPS": "Line discipline number for pps pulse per second timing",
 "N_PROFIBUS_FDL": "Line discipline number for profibus fdl fieldbus",
 "N_R3964": "Line discipline number for r3964 siemens serial protocol",
 "N_SLCAN": "Line discipline number for slcan serial can bus adapter",
 "N_SLIP": "Line discipline number for slip serial line ip",
 "N_SMSBLOCK": "Line discipline number for smsblock modem protocol",
 "N_SPEAKUP": "Line discipline number for speakup speech synthesizer",
 "N_STRIP": "Line discipline number for strip starmode radio ip",
 "N_SYNC_PPP": "Line discipline number for synchronous ppp wan",
 "N_TI_WL": "Line discipline number for ti wireless connectivity chip",
 "N_TRACEROUTER": "Line discipline number for trace router debugging sink",
 "N_TRACESINK": "Line discipline number for trace sink debugging",
 "N_TTY": "Line discipline number for standard tty terminal discipline",
 "N_V253": "Line discipline number for v253 modem command protocol",
 "N_X25": "Line discipline number for x25 packet network",
 "TIOCPKT_DATA": "Packet mode tty status bit data available",
 "TIOCPKT_DOSTOP": "Packet mode tty status bit output stopped ctrl s",
 "TIOCPKT_FLUSHREAD": "Packet mode tty status bit read queue flushed",
 "TIOCPKT_FLUSHWRITE": "Packet mode tty status bit write queue flushed",
 "TIOCPKT_IOCTL": "Packet mode tty status bit ioctl termios changed",
 "TIOCPKT_NOSTOP": "Packet mode tty status bit output restarted ctrl q",
 "TIOCPKT_START": "Packet mode tty status bit output started",
 "TIOCPKT_STOP": "Packet mode tty status bit output stopped",
 "TIOCSER_TEMT": "Ioctl request to test serial transmitter empty temt",
 "ioctl": "Function sending device specific control request to file descriptor",
}

def main():
    groups = {"sioc": _SIOC, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::ioctl::{name}": text for name, text in chosen.items()}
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
    print(f"gloss87-c-ioctl-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
