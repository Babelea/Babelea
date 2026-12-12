#!/usr/bin/env python3
"""Cycle 73 mechanical enumeration (SPEC 12.73).

Gloss candidate populations after cycle 72 adoptions: Java
class-level subjects without purpose by package
(java.security.cert / java.nio.file named scopes), C subjects
without purpose by header (netinet/in / arpa/nameser named
scopes, by kind), and the C AF_UNIX/AF_LOCAL twin surface.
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
for pkg in ("java.security.cert", "java.nio.file"):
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
for hdr in ("netinet/in", "arpa/nameser"):
    ss = sorted(s for s, (h, _t) in kind_subj.items()
                if h == hdr and s not in purpose_subj)
    kinds = collections.Counter()
    for s in ss:
        m = re.match(r"^\S+ is an? (\S+)", kind_subj[s][1])
        kinds[m.group(1) if m else "?"] += 1
    print(f"-- {hdr} ({len(ss)}), by kind: {dict(kinds)}")
    print(" ".join(ss))

# AF_UNIX twin surface: purpose texts shared verbatim in C patch.
texts = collections.defaultdict(list)
for r in rows:
    if r[0] == "purpose":
        m = re.match(r"^(\S+) purpose: (.*)$", r[2])
        if m:
            texts[m.group(2)].append(m.group(1))
dup = {t: ss for t, ss in texts.items() if len(ss) >= 2}
print(f"\n== C duplicated purpose texts: {len(dup)} texts, "
      f"{sum(len(v) for v in dup.values())} facts ==")
for t, ss in sorted(dup.items(), key=lambda kv: -len(kv[1]))[:10]:
    print(f"   x{len(ss)}: {' '.join(sorted(ss)[:6])} :: {t[:80]}")
