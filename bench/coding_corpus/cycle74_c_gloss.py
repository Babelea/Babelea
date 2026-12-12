#!/usr/bin/env python3
"""Cycle 74 C arpa/nameser.h purpose gloss (SPEC 12.74).

Self-authored gloss, same rule as cycles 47-73: written from
general C/DNS library knowledge, no external text copied or
consulted. Bounded scope, stated: the 384 arpa/nameser.h
subjects that carry no purpose fact yet (mechanical enumeration
in cycle74_audit.py; 10 core ns_t_* record types were already
glossed in an earlier cycle and are outside this tranche).
Nothing outside the named scope is glossed. Sealed fresh13
(8 symptom queries inside the scope) prices it; in-set prices
dilution. Split forms: modern = the 171 ns_* subjects,
legacy = the other 213 (NS_* macros and pre-ns_ names).

DNS record types, response codes, classes and opcodes share one
authored description per value across their modern and legacy
names; every other subject has its own authored line.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle74_c_gloss.py [all|modern|legacy] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / "out-c-musl-gloss74" / "facts.tsv"

# One authored description per DNS record type value.
RECT = {
    "a": "an IPv4 host address",
    "a6": "an obsolete IPv6 address chain",
    "aaaa": "an IPv6 host address",
    "afsdb": "an AFS database server location",
    "any": "any record type in a wildcard query",
    "apl": "an address prefix list",
    "atma": "an ATM address",
    "avc": "application visibility and control data",
    "axfr": "a full zone transfer request",
    "caa": "certification authority authorization policy",
    "cert": "a certificate stored in DNS",
    "cdnskey": "a child copy of a DNSSEC public key",
    "cds": "a child copy of a delegation signer digest",
    "cname": "a canonical name alias",
    "csync": "child to parent synchronization data",
    "dhcid": "a DHCP client identifier",
    "dlv": "a DNSSEC lookaside validation trust anchor",
    "dname": "a delegation name alias for a subtree",
    "dnskey": "a DNSSEC public key for a zone",
    "ds": "a delegation signer digest of a child key",
    "eid": "an endpoint identifier",
    "eui48": "a 48 bit extended unique identifier",
    "eui64": "a 64 bit extended unique identifier",
    "gid": "a group identifier",
    "gpos": "a geographical position",
    "hinfo": "host CPU and operating system information",
    "hip": "a host identity protocol identity",
    "invalid": "an invalid record type sentinel",
    "ipseckey": "an IPsec public key",
    "isdn": "an ISDN address",
    "ixfr": "an incremental zone transfer request",
    "key": "a public key",
    "kx": "a key exchanger for mail encryption",
    "l32": "a 32 bit locator for the identifier locator protocol",
    "l64": "a 64 bit locator for the identifier locator protocol",
    "loc": "a geographical location with latitude and longitude",
    "lp": "a locator pointer",
    "maila": "a mail agent in an obsolete mailbox query",
    "mailb": "mailbox records in an obsolete query",
    "max": "the upper bound sentinel of record type values",
    "mb": "a mailbox domain name",
    "md": "an obsolete mail destination",
    "mf": "an obsolete mail forwarder",
    "mg": "a mail group member",
    "minfo": "mailbox or mail list information",
    "mr": "a mail rename mailbox",
    "mrr_p": "a private mail record range marker",
    "mx": "a mail exchange server",
    "naptr": "a naming authority pointer for service discovery",
    "nid": "a node identifier for the identifier locator protocol",
    "nimloc": "a Nimrod locator",
    "ninfo": "node information",
    "ns": "an authoritative name server",
    "nsap": "an NSAP address",
    "nsap_ptr": "an NSAP pointer for reverse lookup",
    "nsec": "proof that a name or type does not exist in DNSSEC",
    "nsec3": "hashed proof of nonexistence in DNSSEC",
    "nsec3param": "parameters for hashed proof of nonexistence",
    "null": "experimental null data",
    "nxt": "an obsolete next domain proof in early DNSSEC",
    "openpgpkey": "an OpenPGP public key",
    "opt": "EDNS extension options in a pseudo record",
    "ptr": "a pointer for reverse name lookup",
    "px": "an X.400 to RFC822 address mapping",
    "qt_p": "a private query type range marker",
    "rkey": "an experimental resolver key",
    "rp": "a responsible person mailbox",
    "rr_p": "a private record type range marker",
    "rrsig": "a DNSSEC signature over a record set",
    "rt": "a route through host for mail relaying",
    "sig": "a signature over a record set",
    "sink": "experimental sink data",
    "smimea": "an S/MIME certificate association",
    "soa": "the start of authority for a zone",
    "spf": "a sender policy framework text policy",
    "srv": "a service location with priority and port",
    "sshfp": "an SSH host key fingerprint",
    "ta": "a DNSSEC trust anchor",
    "talink": "a trust anchor link",
    "tkey": "a transaction key for secret key exchange",
    "tlsa": "a TLS certificate association for DANE",
    "tsig": "a transaction signature authenticating a DNS message",
    "txt": "text data",
    "udp_p": "a private UDP record range marker",
    "uid": "a user identifier",
    "uinfo": "user information",
    "unspec": "unspecified experimental data",
    "uri": "a uniform resource identifier for a service",
    "wks": "a well known service description",
    "x25": "an X.25 address",
    "xfr_p": "a private zone transfer range marker",
    "zxfr": "an obsolete zone transfer marker",
}

# One authored description per DNS response code value.
RCODE = {
    "badkey": "a TSIG key was not recognized",
    "badsig": "a TSIG signature failed verification",
    "badtime": "a TSIG timestamp was outside the allowed window",
    "badvers": "the EDNS version was not supported",
    "formerr": "the query format was malformed",
    "max": "the upper bound sentinel of response code values",
    "noerror": "the query completed without error",
    "notauth": "the server is not authoritative for the zone",
    "notimpl": "the requested operation is not implemented",
    "notzone": "the name is not inside the zone being updated",
    "nxdomain": "the queried domain name does not exist",
    "nxrrset": "the prerequisite record set does not exist",
    "refused": "the server refused to answer the query",
    "servfail": "the server failed to answer the query",
    "yxdomain": "the name exists when it should not in an update",
    "yxrrset": "the prerequisite record set exists in an update",
}

# One authored description per DNS class / opcode / section value.
CLASS = {
    "2": "an unassigned class value",
    "any": "any class in a wildcard query",
    "chaos": "the Chaosnet class for server diagnostics",
    "hs": "the Hesiod class for local information service",
    "in": "the Internet class used by ordinary DNS records",
    "invalid": "an invalid class sentinel",
    "max": "the upper bound sentinel of class values",
    "none": "no class in a dynamic update prerequisite",
}
OPCODE = {
    "iquery": "an obsolete inverse query operation",
    "max": "the upper bound sentinel of opcode values",
    "notify": "a zone change notification operation",
    "query": "a standard query operation",
    "status": "a server status operation",
    "update": "a dynamic update operation",
}
SECT = {
    "an": "the answer section of a DNS message",
    "ar": "the additional section of a DNS message",
    "max": "the upper bound sentinel of section values",
    "ns": "the authority name server section of a DNS message",
    "pr": "the prerequisite section of a dynamic update",
    "qd": "the question section of a DNS message",
    "ud": "the update section of a dynamic update",
    "zn": "the zone section of a dynamic update",
}
FLAG = {
    "aa": "the authoritative answer flag in a DNS header",
    "ad": "the authenticated data flag in a DNS header",
    "cd": "the checking disabled flag in a DNS header",
    "max": "the upper bound sentinel of header flag values",
    "opcode": "the operation code field selector in a DNS header",
    "qr": "the query or response flag in a DNS header",
    "ra": "the recursion available flag in a DNS header",
    "rcode": "the response code field selector in a DNS header",
    "rd": "the recursion desired flag in a DNS header",
    "tc": "the truncated message flag in a DNS header",
    "z": "the reserved zero flag in a DNS header",
}

_GLOSS = """
ADD|Legacy update operation adding a record to a zone
DELETE|Legacy update operation deleting a record from a zone
GETLONG|Legacy macro reading a 32 bit value from a DNS message
GETSHORT|Legacy macro reading a 16 bit value from a DNS message
HEADER|Structure of a DNS message header with flags and section counts
HFIXEDSZ|Legacy size in bytes of a fixed DNS message header
IN6ADDRSZ|Legacy size in bytes of an IPv6 address in DNS data
INADDRSZ|Legacy size in bytes of an IPv4 address in DNS data
INDIR_MASK|Mask marking a compressed domain name pointer offset
INT16SZ|Legacy size in bytes of a 16 bit integer in DNS data
INT32SZ|Legacy size in bytes of a 32 bit integer in DNS data
INT8SZ|Legacy size in bytes of an 8 bit integer in DNS data
MAXCDNAME|Legacy maximum length of a compressed domain name
MAXDNAME|Legacy maximum length of a domain name
MAXLABEL|Legacy maximum length of one domain name label
NAMESERVER_PORT|Legacy well known UDP and TCP port of a name server
NS_CMPRSFLGS|Flags marking domain name compression pointers
NS_DEFAULTPORT|Default UDP and TCP port of a DNS name server
NS_GET16|Macro reading a 16 bit value from a DNS message buffer
NS_GET32|Macro reading a 32 bit value from a DNS message buffer
NS_HFIXEDSZ|Size in bytes of a fixed DNS message header
NS_IN6ADDRSZ|Size in bytes of an IPv6 address in DNS data
NS_INADDRSZ|Size in bytes of an IPv4 address in DNS data
NS_INT16SZ|Size in bytes of a 16 bit integer in DNS data
NS_INT32SZ|Size in bytes of a 32 bit integer in DNS data
NS_INT8SZ|Size in bytes of an 8 bit integer in DNS data
NS_MAXCDNAME|Maximum length of a compressed domain name
NS_MAXDNAME|Maximum length of a domain name
NS_MAXLABEL|Maximum length of one domain name label
NS_MAXMSG|Maximum size of a DNS message
NS_NOTIFY_OP|Opcode value of a zone change notification
NS_PACKETSZ|Maximum size of a DNS packet message
NS_PUT16|Macro writing a 16 bit value into a DNS message buffer
NS_PUT32|Macro writing a 32 bit value into a DNS message buffer
NS_QFIXEDSZ|Size in bytes of a fixed DNS question entry
NS_RRFIXEDSZ|Size in bytes of a fixed DNS resource record header
NS_UPDATE_OP|Opcode value of a dynamic update operation
PACKETSZ|Legacy maximum size of a DNS packet message
PUTLONG|Legacy macro writing a 32 bit value into a DNS message
PUTSHORT|Legacy macro writing a 16 bit value into a DNS message
QFIXEDSZ|Legacy size in bytes of a fixed DNS question entry
RRFIXEDSZ|Legacy size in bytes of a fixed resource record header
S_ADDT|Legacy section index of additional records in an update
S_PREREQ|Legacy section index of prerequisites in an update
S_UPDATE|Legacy section index of update records in an update
S_ZONE|Legacy section index of the zone in an update
NS_ALG_DH|DNSSEC algorithm number for Diffie Hellman keys
NS_ALG_DSA|DNSSEC algorithm number for DSA signatures
NS_ALG_DSS|DNSSEC algorithm number for DSS signatures
NS_ALG_EXPIRE_ONLY|Flag marking a key used only until expiry
NS_ALG_MD5RSA|DNSSEC algorithm number for RSA with MD5 signatures
NS_ALG_PRIVATE_OID|DNSSEC algorithm number for a private OID algorithm
NS_DSA_MAX_BYTES|Maximum byte length of a DSA key in DNS data
NS_DSA_MIN_SIZE|Minimum bit size of a DSA key in DNS data
NS_DSA_SIG_SIZE|Byte size of a DSA signature in DNS data
NS_KEY_EXTENDED_FLAGS|Flag marking extended KEY record flags
NS_KEY_NAME_ENTITY|KEY record name type for an entity key
NS_KEY_NAME_RESERVED|Reserved KEY record name type value
NS_KEY_NAME_TYPE|Mask selecting the name type bits of a KEY record
NS_KEY_NAME_USER|KEY record name type for a user key
NS_KEY_NAME_ZONE|KEY record name type for a zone key
NS_KEY_NO_AUTH|Flag marking a KEY record not for authentication
NS_KEY_NO_CONF|Flag marking a KEY record not for confidentiality
NS_KEY_PROT_ANY|KEY record protocol value for any protocol
NS_KEY_PROT_DNSSEC|KEY record protocol value for DNSSEC
NS_KEY_PROT_EMAIL|KEY record protocol value for email security
NS_KEY_PROT_IPSEC|KEY record protocol value for IPsec
NS_KEY_PROT_TLS|KEY record protocol value for TLS
NS_KEY_RESERVED10|Reserved bit 10 of KEY record flags
NS_KEY_RESERVED11|Reserved bit 11 of KEY record flags
NS_KEY_RESERVED2|Reserved bit 2 of KEY record flags
NS_KEY_RESERVED4|Reserved bit 4 of KEY record flags
NS_KEY_RESERVED5|Reserved bit 5 of KEY record flags
NS_KEY_RESERVED8|Reserved bit 8 of KEY record flags
NS_KEY_RESERVED9|Reserved bit 9 of KEY record flags
NS_KEY_RESERVED_BITMASK|Mask of reserved bits in KEY record flags
NS_KEY_RESERVED_BITMASK2|Second mask of reserved bits in KEY record flags
NS_KEY_SIGNATORYMASK|Mask selecting the signatory bits of a KEY record
NS_KEY_TYPEMASK|Mask selecting the key type bits of a KEY record
NS_KEY_TYPE_AUTH_CONF|KEY record type for authentication and confidentiality
NS_KEY_TYPE_AUTH_ONLY|KEY record type for authentication only
NS_KEY_TYPE_CONF_ONLY|KEY record type for confidentiality only
NS_KEY_TYPE_NO_KEY|KEY record type meaning no key is present
NS_MD5RSA_MAX_BASE64|Maximum base64 length of an RSA MD5 key
NS_MD5RSA_MAX_BITS|Maximum bit size of an RSA MD5 key
NS_MD5RSA_MAX_BYTES|Maximum byte length of an RSA MD5 key
NS_MD5RSA_MAX_SIZE|Maximum encoded size of an RSA MD5 key
NS_MD5RSA_MIN_BITS|Minimum bit size of an RSA MD5 key
NS_MD5RSA_MIN_SIZE|Minimum encoded size of an RSA MD5 key
NS_NXT_BITS|Number of type bits in an obsolete NXT record bitmap
NS_NXT_BIT_CLEAR|Macro clearing a type bit in an NXT bitmap
NS_NXT_BIT_ISSET|Macro testing a type bit in an NXT bitmap
NS_NXT_BIT_SET|Macro setting a type bit in an NXT bitmap
NS_NXT_MAX|Maximum type value covered by an NXT bitmap
NS_OPT_DNSSEC_OK|EDNS option flag asking for DNSSEC records
NS_OPT_NSID|EDNS option code requesting a name server identifier
NS_SIG_ALG|Byte offset of the algorithm field in a SIG record
NS_SIG_EXPIR|Byte offset of the expiration field in a SIG record
NS_SIG_FOOT|Byte size of the fixed footer of a SIG record
NS_SIG_LABELS|Byte offset of the labels field in a SIG record
NS_SIG_OTTL|Byte offset of the original TTL field in a SIG record
NS_SIG_SIGNED|Byte offset of the inception field in a SIG record
NS_SIG_SIGNER|Byte offset of the signer name in a SIG record
NS_SIG_TYPE|Byte offset of the type covered field in a SIG record
NS_TSIG_ALG_HMAC_MD5|TSIG algorithm name for HMAC MD5 authentication
NS_TSIG_ERROR_FORMERR|TSIG error code for a malformed signed message
NS_TSIG_ERROR_NO_SPACE|TSIG error code for no space to sign a message
NS_TSIG_ERROR_NO_TSIG|TSIG error code for a missing TSIG record
NS_TSIG_FUDGE|Allowed clock skew in seconds for TSIG timestamps
NS_TSIG_TCP_COUNT|Number of messages signed per TSIG over TCP
cert_t_oid|CERT record type for an object identifier certificate
cert_t_pgp|CERT record type for a PGP certificate
cert_t_pkix|CERT record type for a PKIX X.509 certificate
cert_t_spki|CERT record type for a simple public key infrastructure certificate
cert_t_url|CERT record type for a certificate fetched from a URL
ns_cert_types|Enum of CERT record certificate types
ns_class|Enum of DNS record classes
ns_flag|Enum of DNS header flag selectors
ns_get16|Function reading a 16 bit value from a DNS message
ns_get32|Function reading a 32 bit value from a DNS message
ns_initparse|Function initializing parsing of a received DNS message buffer
ns_key_types|Enum of KEY record key types
ns_kt_dh|KEY record key type for a Diffie Hellman key
ns_kt_dsa|KEY record key type for a DSA key
ns_kt_private|KEY record key type for a private algorithm key
ns_kt_rsa|KEY record key type for an RSA key
ns_msg|Parsed DNS message handle with section counts and cursors
ns_msg_base|Macro giving the start pointer of a parsed DNS message
ns_msg_count|Macro giving the record count of a message section
ns_msg_end|Macro giving the end pointer of a parsed DNS message
ns_msg_getflag|Macro reading one header flag of a parsed DNS message
ns_msg_id|Macro giving the transaction identifier of a DNS message
ns_msg_size|Macro giving the byte size of a parsed DNS message
ns_name_uncompress|Function expanding a compressed DNS domain name
ns_opcode|Enum of DNS operation codes
ns_parserr|Function parsing the next resource record of a section
ns_put16|Function writing a 16 bit value into a DNS message
ns_put32|Function writing a 32 bit value into a DNS message
ns_rcode|Enum of DNS response codes
ns_rr|Parsed DNS resource record with name type class and data
ns_rr_class|Macro giving the class of a parsed resource record
ns_rr_name|Macro giving the owner name of a parsed resource record
ns_rr_rdata|Macro giving the data pointer of a parsed resource record
ns_rr_rdlen|Macro giving the data length of a parsed resource record
ns_rr_ttl|Macro giving the time to live of a parsed resource record
ns_rr_type|Macro giving the type of a parsed resource record
ns_sect|Enum of DNS message sections
ns_skiprr|Function skipping one resource record in a DNS message
ns_tcp_tsig_state|State of TSIG signing over a TCP connection
ns_tsig_key|TSIG shared secret key with its algorithm name
ns_type|Enum of DNS record types
ns_uop_add|Dynamic update operation adding a record
ns_uop_delete|Dynamic update operation deleting a record
ns_uop_max|Upper bound sentinel of update operation values
ns_update_operation|Enum of dynamic update operations
"""

GLOSS = {}


def add(name, text):
    assert name not in GLOSS, name
    GLOSS[name] = text


# Record types with no legacy T_ macro in this header.
_NO_LEGACY_T = {"apl", "cert", "invalid", "kx", "max", "mrr_p",
                "opt", "qt_p", "rr_p", "sink", "udp_p", "xfr_p",
                "zxfr"}
for _k, _v in RECT.items():
    add(f"ns_t_{_k}", f"DNS record type constant standing for {_v} record")
    if _k not in _NO_LEGACY_T:
        add(f"T_{_k.upper()}",
            f"Legacy macro for the DNS record type of {_v}")
for _k, _v in RCODE.items():
    add(f"ns_r_{_k}", f"DNS response code meaning {_v}")
    if _k == "notimpl":
        add("NOTIMP",
            f"Legacy macro for the DNS response code meaning {_v}")
    elif _k not in ("badkey", "badsig", "badtime", "badvers", "max"):
        add(_k.upper(), f"Legacy macro for the DNS response code meaning {_v}")
for _k, _v in CLASS.items():
    add(f"ns_c_{_k}", f"DNS class constant for {_v}")
    if _k in ("any", "chaos", "hs", "in", "none"):
        add(f"C_{_k.upper()}", f"Legacy macro for the DNS class of {_v}")
for _k, _v in OPCODE.items():
    add(f"ns_o_{_k}", f"DNS opcode constant for {_v}")
    if _k in ("iquery", "query", "status"):
        add(_k.upper(), f"Legacy macro for the DNS opcode of {_v}")
for _k, _v in SECT.items():
    add(f"ns_s_{_k}", f"DNS section constant for {_v}")
for _k, _v in FLAG.items():
    add(f"ns_f_{_k}", f"DNS header flag constant for {_v}")
for _line in _GLOSS.strip().splitlines():
    _name, _text = _line.split("|", 1)
    add(_name, _text)

# Already glossed in an earlier cycle: outside this tranche.
ALREADY = {f"ns_t_{k}" for k in
           ("a", "aaaa", "caa", "cname", "mx", "ns", "ptr",
            "soa", "srv", "txt")}
for _name in ALREADY:
    del GLOSS[_name]

if SCOPE == "modern":
    GLOSS = {k: v for k, v in GLOSS.items() if k.startswith("ns_")}
elif SCOPE == "legacy":
    GLOSS = {k: v for k, v in GLOSS.items()
             if not k.startswith("ns_")}


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    want = {f"arpa::nameser::{k}": v for k, v in GLOSS.items()}
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in want:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(want), (
        sorted(set(want) - set(title_alias)),
        sorted(set(title_alias) - set(want)))
    out = list(rows)
    for subj in sorted(want):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {want[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss74-c: base={len(rows)} gloss={len(want)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
