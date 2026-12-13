#!/usr/bin/env python3
"""Cycle 81 mechanical enumeration (SPEC 12.81).

Gloss candidate populations after cycle 80 adoptions: Java
class-level subjects without purpose by package (java.text /
java.nio.file.attribute / java.time.chrono / java.util.zip /
java.lang.invoke named scopes, plus java.util /
java.util.concurrent recount), C subjects without purpose
by header (sys/prctl, fcntl, netinet/icmp6, signal named
scopes), and the nameser T_*/plain remainder (128) split by
general prefix class.
"""
import collections
import re
from pathlib import Path

HERE = Path(__file__).parent


def load(d):
    return [l.rstrip("\n").split("\t")
            for l in open(HERE / d / "facts.tsv", encoding="utf-8")]


def subject(stmt):
    m = re.match(r"^(\S+) (?:is |signature:|purpose:|deprecated)", stmt)
    return m.group(1) if m else None


rows = load("out-java-std")
purpose_subj = {subject(r[2]) for r in rows if r[0] == "purpose"}
class_re = re.compile(
    r"^(\S+) is an? (class|interface|enum|record|annotation) "
    r"in package (\S+)\.$")
by_pkg = collections.defaultdict(list)
all_class = 0
for r in rows:
    if r[0] == "kind":
        m = class_re.match(r[2])
        if m:
            all_class += 1
            if m.group(1) not in purpose_subj:
                by_pkg[m.group(3)].append(m.group(1))
print("== Java class-level without purpose, by package (top 12) ==")
for pkg in sorted(by_pkg, key=lambda p: -len(by_pkg[p]))[:12]:
    print(f"{pkg}: {len(by_pkg[pkg])}")
print(f"java class-level total={all_class} "
      f"glossed={all_class - sum(len(v) for v in by_pkg.values())}")
for pkg in ("java.util", "java.util.concurrent",
            "java.lang.foreign", "javax.security.auth.login",
            "java.lang.annotation", "java.lang.constant"):
    print(f"-- {pkg} ({len(by_pkg[pkg])}):")
    print(" ".join(sorted(by_pkg[pkg])))

rows = load("out-c-musl")
purpose_subj = {subject(r[2]) for r in rows if r[0] == "purpose"}
kind_subj = {}
for r in rows:
    if r[0] == "kind":
        s = subject(r[2])
        if s:
            kind_subj[s] = (r[1], r[2])
by_hdr = collections.Counter(
    h for s, (h, _t) in kind_subj.items() if s not in purpose_subj)
print("\n== C subjects without purpose, by header (top 12) ==")
for hdr, n in by_hdr.most_common(12):
    print(f"{hdr}: {n}")
print(f"c subjects total={len(kind_subj)} "
      f"glossed={sum(1 for s in kind_subj if s in purpose_subj)}")
for hdr in ("netinet/icmp6", "unistd", "netinet/if_ether", "sys/mtio"):
    ss = sorted(s for s, (h, _t) in kind_subj.items()
                if h == hdr and s not in purpose_subj)
    kinds = collections.Counter()
    for s in ss:
        m = re.match(r"^\S+ is an? (\S+)", kind_subj[s][1])
        kinds[m.group(1) if m else "?"] += 1
    print(f"-- {hdr} ({len(ss)}), by kind: {dict(kinds)}")
    print(" ".join(ss))

ss = sorted(s for s, (h, _t) in kind_subj.items()
            if h == "arpa/nameser" and s not in purpose_subj)
def tail(s):
    return s.split("::")[-1]
t_form = [s for s in ss if tail(s).startswith("T_")]
ns_form = [s for s in ss if tail(s).startswith("NS_")]
plain = [s for s in ss if s not in set(t_form) and s not in set(ns_form)]
print(f"\n-- arpa/nameser legacy remaining ({len(ss)}): "
      f"T_* {len(t_form)}, NS_* {len(ns_form)}, plain {len(plain)}")
for name, part in (("T_*", t_form), ("NS_*", ns_form), ("plain", plain)):
    print(f"   {name} ({len(part)}): " + " ".join(part))
