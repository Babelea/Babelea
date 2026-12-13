#!/usr/bin/env python3
"""Cycle 89 C arpa/nameser gloss (SPEC 12.89).
Self-authored from general DNS knowledge, no external text
copied or consulted. Bounded scope: the 128 arpa/nameser.h
subjects without purpose (T_* record types, opcodes, response
codes, classes, size macros, cert type ids). Sealed fresh38
prices it; in-set prices dilution. Forms: all, rr (T_* types),
rest (opcodes/rcodes/classes/sizes/cert).
Usage: cycle89_c_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss89{FORM}" / "facts.tsv"

_RR = {
 "T_A": "Dns record type holding an ipv4 host address",
 "T_A6": "Dns record type for obsolete ipv6 address a6",
 "T_AAAA": "Dns record type holding an ipv6 host address",
 "T_AFSDB": "Dns record type naming an afs database server",
 "T_ANY": "Dns query type requesting any record type",
 "T_ATMA": "Dns record type for atm address",
 "T_AVC": "Dns record type for application visibility control avc",
 "T_AXFR": "Dns query type requesting full zone transfer axfr",
 "T_CAA": "Dns record type for certification authority authorization caa",
 "T_CDNSKEY": "Dns record type for child dnskey copy in parent zone",
 "T_CDS": "Dns record type for child ds copy in parent zone",
 "T_CNAME": "Dns record type for canonical name alias to another domain",
 "T_CSYNC": "Dns record type for child to parent synchronization csync",
 "T_DHCID": "Dns record type for dhcp identifier dhcid",
 "T_DLV": "Dns record type for dnssec lookaside validation dlv",
 "T_DNAME": "Dns record type delegating a whole subtree to another domain dname",
 "T_DNSKEY": "Dns record type holding a dnssec public key dnskey",
 "T_DS": "Dns record type for delegation signer digest of child key ds",
 "T_EID": "Dns record type for endpoint identifier eid",
 "T_EUI48": "Dns record type holding a 48 bit eui mac address",
 "T_EUI64": "Dns record type holding a 64 bit eui address",
 "T_GID": "Dns record type for group identifier gid",
 "T_GPOS": "Dns record type for geographical position gpos",
 "T_HINFO": "Dns record type describing host cpu and operating system hinfo",
 "T_HIP": "Dns record type for host identity protocol hip",
 "T_IPSECKEY": "Dns record type holding an ipsec public key",
 "T_ISDN": "Dns record type for isdn address",
 "T_IXFR": "Dns query type requesting incremental zone transfer ixfr",
 "T_KEY": "Dns record type holding a public key",
 "T_L32": "Dns record type for locator 32 l32",
 "T_L64": "Dns record type for locator 64 l64",
 "T_LOC": "Dns record type giving geographical location of a host loc",
 "T_LP": "Dns record type for locator pointer lp",
 "T_MAILA": "Dns query type for mail agent records maila",
 "T_MAILB": "Dns query type for mailbox records mailb",
 "T_MB": "Dns record type naming a mailbox host mb",
 "T_MD": "Dns record type for obsolete mail destination md",
 "T_MF": "Dns record type for obsolete mail forwarder mf",
 "T_MG": "Dns record type naming a mail group member mg",
 "T_MINFO": "Dns record type with mailbox information minfo",
 "T_MR": "Dns record type naming a mail rename mailbox mr",
 "T_MX": "Dns record type for mail exchange servers of a domain",
 "T_NAPTR": "Dns record type for naming authority pointer naptr rewrite rules",
 "T_NID": "Dns record type for node identifier nid",
 "T_NIMLOC": "Dns record type for nimrod locator nimloc",
 "T_NINFO": "Dns record type for ninfo data",
 "T_NS": "Dns record type naming an authoritative name server for a zone",
 "T_NSAP": "Dns record type for nsap address",
 "T_NSAP_PTR": "Dns record type for nsap pointer",
 "T_NSEC": "Dns record type proving nonexistence of a name in dnssec nsec",
 "T_NSEC3": "Dns record type proving nonexistence with hashed names nsec3",
 "T_NSEC3PARAM": "Dns record type holding nsec3 parameters",
 "T_NULL": "Dns record type for null experimental data",
 "T_NXT": "Dns record type for obsolete dnssec next nxt",
 "T_OPENPGPKEY": "Dns record type holding an openpgp public key",
 "T_PTR": "Dns record type pointing an address back to a domain name ptr reverse lookup",
 "T_PX": "Dns record type for x400 mail mapping px",
 "T_RKEY": "Dns record type for rkey public key",
 "T_RP": "Dns record type naming the responsible person for a domain rp",
 "T_RRSIG": "Dns record type holding a dnssec signature over a record set rrsig",
 "T_RT": "Dns record type for route through host rt",
 "T_SIG": "Dns record type for signature sig",
 "T_SMIMEA": "Dns record type associating an smime certificate smimea",
 "T_SOA": "Dns record type marking start of authority for a zone soa",
 "T_SPF": "Dns record type for sender policy framework spf",
 "T_SRV": "Dns record type locating a service host and port srv",
 "T_SSHFP": "Dns record type holding an ssh host key fingerprint sshfp",
 "T_TA": "Dns record type for trust anchor ta",
 "T_TALINK": "Dns record type for trust anchor link talink",
 "T_TKEY": "Dns record type for transaction key tkey",
 "T_TLSA": "Dns record type associating a tls certificate tlsa dane",
 "T_TSIG": "Dns record type for transaction signature tsig shared secret",
 "T_TXT": "Dns record type carrying arbitrary text strings",
 "T_UID": "Dns record type for user identifier uid",
 "T_UINFO": "Dns record type for user information uinfo",
 "T_UNSPEC": "Dns record type for unspecified data",
 "T_URI": "Dns record type publishing a uri for a name",
 "T_WKS": "Dns record type describing well known services wks",
 "T_X25": "Dns record type for x25 psdn address",
}
_REST = {
 "ADD": "Dns update section marker for records being added",
 "C_ANY": "Dns class wildcard matching any class",
 "C_CHAOS": "Dns class chaos for chaosnet style queries",
 "C_HS": "Dns class hesiod hs",
 "C_IN": "Dns class internet in the usual class",
 "C_NONE": "Dns class none used in dynamic update prerequisites",
 "DELETE": "Dns update marker for records being deleted",
 "FORMERR": "Dns response code format error the server could not interpret the query",
 "GETLONG": "Macro reading a 32 bit long from a dns message buffer",
 "GETSHORT": "Macro reading a 16 bit short from a dns message buffer",
 "HEADER": "Struct type for the dns message header",
 "HFIXEDSZ": "Size in bytes of the fixed dns header",
 "IN6ADDRSZ": "Size in bytes of an ipv6 address in dns messages",
 "INADDRSZ": "Size in bytes of an ipv4 address in dns messages",
 "INDIR_MASK": "Mask marking a dns name compression pointer",
 "INT16SZ": "Size in bytes of a 16 bit integer in dns messages",
 "INT32SZ": "Size in bytes of a 32 bit integer in dns messages",
 "INT8SZ": "Size in bytes of an 8 bit integer in dns messages",
 "IQUERY": "Dns opcode for obsolete inverse query iquery",
 "MAXCDNAME": "Maximum length of a compressed dns domain name",
 "MAXDNAME": "Maximum length of a dns domain name",
 "MAXLABEL": "Maximum length of one dns label",
 "NAMESERVER_PORT": "Udp tcp port number of the dns nameserver service",
 "NOERROR": "Dns response code no error the query succeeded",
 "NOTAUTH": "Dns response code not authoritative for the zone",
 "NOTIMP": "Dns response code not implemented the server does not support the opcode",
 "NOTZONE": "Dns response code name not contained in the zone",
 "NXDOMAIN": "Dns response code meaning the queried domain name does not exist",
 "NXRRSET": "Dns response code prerequisite record set does not exist",
 "PACKETSZ": "Maximum size of a dns packet over udp",
 "PUTLONG": "Macro writing a 32 bit long into a dns message buffer",
 "PUTSHORT": "Macro writing a 16 bit short into a dns message buffer",
 "QFIXEDSZ": "Size in bytes of the fixed part of a dns question",
 "QUERY": "Dns opcode for a standard query",
 "REFUSED": "Dns response code refused the server declines to answer for policy reasons",
 "RRFIXEDSZ": "Size in bytes of the fixed part of a dns resource record",
 "SERVFAIL": "Dns response code server failure when processing the query",
 "STATUS": "Dns opcode for server status request",
 "S_ADDT": "Dns update section index for additional records",
 "S_PREREQ": "Dns update section index for prerequisite records",
 "S_UPDATE": "Dns update section index for update records",
 "S_ZONE": "Dns update section index for the zone record",
 "YXDOMAIN": "Dns response code prerequisite name exists when it should not",
 "YXRRSET": "Dns response code prerequisite record set exists when it should not",
 "cert_t_oid": "Dns cert record type identifier for an object identifier oid",
 "cert_t_pgp": "Dns cert record type identifier for a pgp key",
 "cert_t_pkix": "Dns cert record type identifier for a pkix x509 certificate",
 "cert_t_spki": "Dns cert record type identifier for an spki certificate",
 "cert_t_url": "Dns cert record type identifier for a certificate url",
}

def main():
    groups = {"rr": _RR, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"arpa::nameser::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 128, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss89-c-nameser-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
