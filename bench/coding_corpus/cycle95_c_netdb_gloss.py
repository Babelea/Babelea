#!/usr/bin/env python3
"""Cycle 95 C netdb gloss (SPEC 12.95).
Self-authored from general C/POSIX knowledge, no external text
copied or consulted. Bounded scope: the 60 netdb.h subjects
without purpose (address lookup flags, lookup error codes,
host/service database structures and reentrant functions).
Sealed fresh50 prices it; in-set prices dilution.
Forms: all, macro (38 flags and error codes), rest (22
structures and functions).
Usage: cycle95_c_netdb_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss95n{FORM}" / "facts.tsv"

_MACRO = {
 "AI_ADDRCONFIG": "Address lookup flag returning addresses only for configured address families",
 "AI_ALL": "Address lookup flag returning all IPv4 and IPv6 addresses",
 "AI_CANONNAME": "Address lookup flag asking for the canonical host name",
 "AI_NUMERICHOST": "Address lookup flag requiring a numeric host address string",
 "AI_NUMERICSERV": "Address lookup flag requiring a numeric service port string",
 "AI_PASSIVE": "Address lookup flag asking for a passive socket address for binding a server",
 "AI_V4MAPPED": "Address lookup flag returning IPv4 mapped IPv6 addresses",
 "EAI_ADDRFAMILY": "Lookup error code for an address family not supported for the host",
 "EAI_AGAIN": "Lookup error code for a temporary failure in name resolution, try again later",
 "EAI_ALLDONE": "Lookup error code indicating all requests are done",
 "EAI_BADFLAGS": "Lookup error code for invalid lookup flags",
 "EAI_CANCELED": "Lookup error code for a canceled lookup request",
 "EAI_FAIL": "Lookup error code for a nonrecoverable failure in name resolution",
 "EAI_FAMILY": "Lookup error code for an unsupported address family",
 "EAI_IDN_ENCODE": "Lookup error code for a failure encoding an internationalized domain name",
 "EAI_INPROGRESS": "Lookup error code for a lookup request still in progress",
 "EAI_INTR": "Lookup error code for a lookup interrupted by a signal",
 "EAI_MEMORY": "Lookup error code for memory allocation failure during lookup",
 "EAI_NODATA": "Lookup error code for no address data for the host name",
 "EAI_NONAME": "Lookup error code meaning the host or service name is not known",
 "EAI_NOTCANCELED": "Lookup error code for a request that was not canceled",
 "EAI_OVERFLOW": "Lookup error code for an argument buffer too small",
 "EAI_SERVICE": "Lookup error code for a service not available for the socket type",
 "EAI_SOCKTYPE": "Lookup error code for an unsupported socket type",
 "EAI_SYSTEM": "Lookup error code for a system error during lookup",
 "HOST_NOT_FOUND": "Host lookup error for an unknown host name",
 "NI_DGRAM": "Name lookup flag treating the service as a datagram UDP service",
 "NI_MAXHOST": "Maximum size of a host name buffer for name lookup",
 "NI_MAXSERV": "Maximum size of a service name buffer for name lookup",
 "NI_NAMEREQD": "Name lookup flag requiring a resolvable host name",
 "NI_NOFQDN": "Name lookup flag returning only the local part of the host name",
 "NI_NUMERICHOST": "Name lookup flag asking numeric host address output instead of a name",
 "NI_NUMERICSCOPE": "Name lookup flag asking numeric scope identifier output",
 "NI_NUMERICSERV": "Name lookup flag asking numeric service port output instead of a name",
 "NO_ADDRESS": "Host lookup error for a valid name with no address",
 "NO_DATA": "Host lookup error for a valid name with no data of the requested type",
 "NO_RECOVERY": "Host lookup error for a nonrecoverable name server failure",
 "TRY_AGAIN": "Host lookup error for a temporary name server failure, try again",
}
_REST = {
 "addrinfo": "Structure holding address information for a socket lookup result",
 "endhostent": "Function closing the host database after enumeration",
 "endnetent": "Function closing the network database after enumeration",
 "endprotoent": "Function closing the protocol database after enumeration",
 "endservent": "Function closing the service database after enumeration",
 "gethostbyaddr_r": "Reentrant function looking up a host entry by address",
 "gethostbyname2_r": "Reentrant function looking up a host entry by name and address family",
 "gethostbyname_r": "Reentrant function looking up a host entry by name",
 "getservbyname_r": "Reentrant function looking up a service entry by name",
 "getservbyport_r": "Reentrant function looking up a service entry by port number",
 "h_addr": "Macro naming the first address in a host entry",
 "h_errno": "Variable holding the error number from host lookup functions",
 "herror": "Function printing a host lookup error message",
 "hostent": "Structure describing a host entry with its name and addresses",
 "hstrerror": "Function returning a string describing a host lookup error",
 "netent": "Structure describing a network entry with its number",
 "protoent": "Structure describing a protocol entry with its number",
 "servent": "Structure describing a service entry with its port",
 "sethostent": "Function opening the host database for enumeration",
 "setnetent": "Function opening the network database for enumeration",
 "setprotoent": "Function opening the protocol database for enumeration",
 "setservent": "Function opening the service database for enumeration",
}

def main():
    groups = {"macro": _MACRO, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"netdb::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 60, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss95-c-netdb-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
