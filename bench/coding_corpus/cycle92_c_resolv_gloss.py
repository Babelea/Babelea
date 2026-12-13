#!/usr/bin/env python3
"""Cycle 92 C resolv gloss (SPEC 12.92).
Self-authored from general DNS resolver knowledge, no external
text copied or consulted. Bounded scope: the 65 resolv.h subjects
without purpose (RES_* resolver options, size limits, print
flags, dn_*/res_* functions, res_sym struct), chained on the
adopted stdlib form. Sealed fresh45 prices it; in-set prices
dilution. Forms: all, fn (functions and struct), opt (macros).
Usage: cycle92_c_resolv_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl-gloss92all" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss92r{FORM}" / "facts.tsv"

_FN = {
 "dn_comp": "Function compressing a DNS domain name into a message packet",
 "dn_expand": "Function expanding a compressed DNS domain name from a message",
 "dn_skipname": "Function skipping over a compressed DNS domain name in a message",
 "res_init": "Function initializing the DNS resolver state from configuration",
 "res_mkquery": "Function building a DNS query message packet for a name and record type",
 "res_query": "Function querying a DNS name server for a record of a given type",
 "res_querydomain": "Function querying a DNS name server under a specified domain",
 "res_search": "Function searching DNS using the resolver search list of domains",
 "res_send": "Function sending a prebuilt DNS query packet and receiving the reply",
 "res_sym": "Structure pairing a resolver option name with its numeric value",
}
_OPT = {
 "LOCALDOMAINPARTS": "Resolver limit on domain parts considered for local names",
 "MAXDFLSRCH": "Resolver limit on default search list entries",
 "MAXDNSRCH": "Resolver limit on search list domains",
 "MAXNS": "Resolver limit on name servers used",
 "MAXRESOLVSORT": "Resolver limit on sort list entries",
 "RES_AAONLY": "Resolver option accepting only authoritative answers",
 "RES_BLAST": "Resolver option querying all name servers at once",
 "RES_DEBUG": "Resolver option printing debug information for queries",
 "RES_DEFAULT": "Resolver option set of default flags",
 "RES_DEFNAMES": "Resolver option appending the default domain to names",
 "RES_DFLRETRY": "Resolver default number of query retries",
 "RES_DNSRCH": "Resolver option searching the domain search list",
 "RES_EXHAUSTIVE": "Resolver option trying every search domain exhaustively",
 "RES_F_CONN": "Resolver state flag marking a connected virtual circuit socket",
 "RES_F_EDNS0ERR": "Resolver state flag marking an EDNS0 error from a server",
 "RES_F_VC": "Resolver state flag marking virtual circuit mode",
 "RES_IGNTC": "Resolver option ignoring truncated DNS responses",
 "RES_INIT": "Resolver state flag marking initialization completed",
 "RES_INSECURE1": "Resolver option allowing insecure DNSSEC validation first form",
 "RES_INSECURE2": "Resolver option allowing insecure DNSSEC validation second form",
 "RES_KEEPTSIG": "Resolver option keeping transaction signatures on queries",
 "RES_MAXNDOTS": "Resolver limit on dots before trying a name as absolute",
 "RES_MAXRETRANS": "Resolver limit on retransmission timeout for queries",
 "RES_MAXRETRY": "Resolver limit on query retry count",
 "RES_MAXTIME": "Resolver limit on total time spent on a query",
 "RES_NOALIASES": "Resolver option disabling host alias file lookups",
 "RES_NOCHECKNAME": "Resolver option disabling domain name syntax checking",
 "RES_NOIP6DOTINT": "Resolver option disabling reverse IPv6 nibble lookups",
 "RES_PRF_ADD": "Resolver print flag for added resource records",
 "RES_PRF_ANS": "Resolver print flag for answer section records",
 "RES_PRF_AUTH": "Resolver print flag for authority section records",
 "RES_PRF_CLASS": "Resolver print flag for the record class field",
 "RES_PRF_CMD": "Resolver print flag for update command records",
 "RES_PRF_HEAD1": "Resolver print flag for the first header line",
 "RES_PRF_HEAD2": "Resolver print flag for the second header line",
 "RES_PRF_HEADX": "Resolver print flag for extra header fields",
 "RES_PRF_INIT": "Resolver print flag initial value set",
 "RES_PRF_QUERY": "Resolver print flag for question section records",
 "RES_PRF_QUES": "Resolver print flag for question records short form",
 "RES_PRF_REPLY": "Resolver print flag for reply packet printing",
 "RES_PRF_STATS": "Resolver print flag for statistics printing",
 "RES_PRF_TTLID": "Resolver print flag for time to live and identifier fields",
 "RES_PRF_UPDATE": "Resolver print flag for update section records",
 "RES_PRIMARY": "Resolver option querying only the primary name server",
 "RES_RECURSE": "Resolver option requesting recursive DNS resolution",
 "RES_ROTATE": "Resolver option rotating among name servers for load balance",
 "RES_SNGLKUP": "Resolver option doing single lookups without parallel queries",
 "RES_SNGLKUPREOP": "Resolver option reopening the socket for single lookups",
 "RES_STAYOPEN": "Resolver option keeping the name server socket open",
 "RES_TIMEOUT": "Resolver default query timeout in seconds",
 "RES_USEBSTRING": "Resolver option using binary string labels in names",
 "RES_USEVC": "Resolver option using a virtual circuit TCP connection",
 "RES_USE_DNSSEC": "Resolver option enabling DNSSEC validation records",
 "RES_USE_EDNS0": "Resolver option enabling EDNS0 extensions in queries",
 "RES_USE_INET6": "Resolver option preferring IPv6 addresses in answers",
}

def main():
    groups = {"fn": _FN, "opt": _OPT}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"resolv::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 65, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss92-c-resolv-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
