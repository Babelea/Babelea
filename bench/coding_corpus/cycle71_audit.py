#!/usr/bin/env python3
"""Cycle 71 mechanical enumeration (SPEC 12.71).

1. Gloss candidate populations: class-level subjects without a
   purpose fact, by package/header/module, for the named scopes
   (Java java.lang / java.util class level, C nameser/tcp long
   tail, Python socket long tail).
2. Remaining boilerplate audit: kind/deprecated template shapes
   and duplicated purpose texts across all eight adopted patches,
   beyond what cycle 70 priced.
"""
import collections
import re
from pathlib import Path

HERE = Path(__file__).parent
PATCHES = {
    "ts-es": "out-ts-es-alias", "ts-dom": "out-ts-dom-alias",
    "rust": "out-rust-std", "python": "out-python-stdlib",
    "go": "out-go-std", "java": "out-java-std",
    "cpp": "out-cpp-stdlib", "c": "out-c-musl",
}


def load(d):
    return [l.rstrip("\n").split("\t")
            for l in open(HERE / d / "facts.tsv", encoding="utf-8")]


def subject(stmt):
    m = re.match(r"^(\S+) (?:is |signature:|purpose:|deprecated)", stmt)
    return m.group(1) if m else None


# ---- Java class-level without purpose, by package ----
rows = load(PATCHES["java"])
purpose_subj = {subject(r[2]) for r in rows if r[0] == "purpose"}
class_re = re.compile(
    r"^(\S+) is an? (class|interface|enum|record|annotation) "
    r"in package (\S+)\.$")
by_pkg = collections.Counter()
unglossed = collections.defaultdict(list)
for r in rows:
    if r[0] != "kind":
        continue
    m = class_re.match(r[2])
    if not m:
        continue
    subj, _kind, pkg = m.groups()
    if subj not in purpose_subj:
        by_pkg[pkg] += 1
        unglossed[pkg].append(subj)
print("== Java class-level subjects without purpose, by package ==")
for pkg, n in by_pkg.most_common(25):
    print(f"{pkg}: {n}")
for pkg in ("java.lang", "java.util"):
    print(f"-- {pkg} ({len(unglossed[pkg])}):")
    print(" ".join(sorted(unglossed[pkg])))

# ---- C subjects without purpose, by header ----
rows = load(PATCHES["c"])
purpose_subj = {subject(r[2]) for r in rows if r[0] == "purpose"}
kind_subj = {}
for r in rows:
    if r[0] == "kind":
        s = subject(r[2])
        if s:
            kind_subj[s] = r[1]
by_hdr = collections.Counter()
unglossed_c = collections.defaultdict(list)
for s, hdr in kind_subj.items():
    if s not in purpose_subj:
        by_hdr[hdr] += 1
        unglossed_c[hdr].append(s)
print("\n== C subjects without purpose, by header (top 25) ==")
for hdr, n in by_hdr.most_common(25):
    print(f"{hdr}: {n}")
for hdr in sorted(by_hdr):
    if "nameser" in hdr or "tcp" in hdr or "resolv" in hdr:
        print(f"-- {hdr} ({by_hdr[hdr]}):")
        print(" ".join(sorted(unglossed_c[hdr])))

# ---- Python socket subjects without purpose ----
rows = load(PATCHES["python"])
purpose_subj = {subject(r[2]) for r in rows if r[0] == "purpose"}
kind_subj = {}
for r in rows:
    if r[0] == "kind":
        s = subject(r[2])
        if s:
            kind_subj[s] = r[2]
sock = sorted(s for s in kind_subj
              if (s.startswith("socket::") or s.startswith("socket."))
              and s not in purpose_subj)
print(f"\n== Python socket subjects without purpose: {len(sock)} ==")
for s in sock:
    print(s, "|", kind_subj[s])

# ---- boilerplate templates, all patches ----
print("\n== kind/deprecated template shapes (subject blanked) ==")
for name, d in PATCHES.items():
    rows = load(d)
    shapes = collections.Counter()
    for r in rows:
        if r[0] in ("kind", "deprecated"):
            s = subject(r[2])
            shape = r[2].replace(s, "X", 1) if s else r[2]
            shapes[(r[0], shape)] += 1
    top = [(k, n) for k, n in shapes.most_common(6) if n >= 20]
    print(f"-- {name} ({len(rows)} facts)")
    for (kind, shape), n in top:
        print(f"   {kind} x{n}: {shape[:110]}")

print("\n== duplicated purpose texts (>=10 subjects), all patches ==")
for name, d in PATCHES.items():
    rows = load(d)
    texts = collections.Counter()
    for r in rows:
        if r[0] == "purpose":
            m = re.match(r"^\S+ purpose: (.*)$", r[2])
            if m:
                texts[m.group(1)] += 1
    dup = {t: n for t, n in texts.items() if n >= 10}
    print(f"-- {name}: {sum(dup.values())} facts in {len(dup)} texts")
    for t, n in sorted(dup.items(), key=lambda kv: -kv[1])[:5]:
        print(f"   x{n}: {t[:100]}")
