#!/usr/bin/env python3
"""Cycle 74 mechanical enumeration (SPEC 12.74).

Gloss candidate populations after cycle 73 adoptions: Java
class-level subjects without purpose by package
(java.util.function / javax.net.ssl named scopes), C subjects
without purpose by header (arpa/nameser named scope, split
modern ns_ vs legacy/NS_ forms), and the nameser duplicated
record-type surface (T_x legacy macro vs ns_t_x enum).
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
for pkg in ("java.util.function", "javax.net.ssl",
            "java.util.concurrent", "java.util"):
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
ss = sorted(s for s, (h, _t) in kind_subj.items()
            if h == "arpa/nameser" and s not in purpose_subj)
kinds = collections.Counter()
for s in ss:
    m = re.match(r"^\S+ is an? (\S+)", kind_subj[s][1])
    kinds[m.group(1) if m else "?"] += 1
modern = [s for s in ss if s.split("::")[-1].startswith("ns_")]
legacy = [s for s in ss if s not in set(modern)]
print(f"-- arpa/nameser ({len(ss)}), by kind: {dict(kinds)}")
print(f"   modern ns_ form: {len(modern)}; "
      f"legacy+NS_ form: {len(legacy)}")
print(" ".join(ss))
