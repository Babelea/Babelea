#!/usr/bin/env python3
"""Cycle 72 mechanical enumeration (SPEC 12.72).

Gloss candidate populations after cycle 71 adoptions: Java
class-level subjects without purpose by package (java.security /
java.net named scopes), C subjects without purpose by header
(sys/socket named scope, by kind), and the TS-ES duplicated
purpose surface (>=10 subjects sharing one text).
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
for r in rows:
    if r[0] == "kind":
        m = class_re.match(r[2])
        if m and m.group(1) not in purpose_subj:
            by_pkg[m.group(3)].append(m.group(1))
print("== Java class-level without purpose, by package (top 12) ==")
for pkg in sorted(by_pkg, key=lambda p: -len(by_pkg[p]))[:12]:
    print(f"{pkg}: {len(by_pkg[pkg])}")
for pkg in ("java.security", "java.net"):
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
ss = sorted(s for s, (h, _t) in kind_subj.items()
            if h == "sys/socket" and s not in purpose_subj)
kinds = collections.Counter()
for s in ss:
    m = re.match(r"^\S+ is an? (\S+)", kind_subj[s][1])
    kinds[m.group(1) if m else "?"] += 1
print(f"-- sys/socket ({len(ss)}), by kind: {dict(kinds)}")
print(" ".join(ss))

rows = load("out-ts-es-alias")
texts = collections.Counter()
for r in rows:
    if r[0] == "purpose":
        m = re.match(r"^\S+ purpose: (.*)$", r[2])
        if m:
            texts[m.group(1)] += 1
dup = {t: n for t, n in texts.items() if n >= 10}
print(f"\n== TS-ES duplicated purpose (>=10): "
      f"{sum(dup.values())} facts in {len(dup)} texts ==")
for t, n in sorted(dup.items(), key=lambda kv: -kv[1]):
    print(f"   x{n}: {t[:100]}")
