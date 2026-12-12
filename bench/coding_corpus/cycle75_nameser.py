#!/usr/bin/env python3
"""Cycle 75 nameser legacy split forms (SPEC 12.75).

The legacy half (213) priced in cycle 74 flipped the C in-set
24/24 -> 23/24 and was not adopted. This reprices it split by
general prefix class only (no name list): T_* record-type
macros (79), NS_* macros (85), and the remaining plain legacy
names (49), plus the pairwise unions. Gloss text is the
cycle-74 self-authored legacy gloss, unchanged; this script
only partitions its appended purpose rows.

Usage: cycle75_nameser.py  (reads out-c-musl + the legacy
variant built by cycle74_c_gloss.py legacy into
out-c-musl-gloss75legacy-all, writes out-c-musl-gloss75legacy-<form>)
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
base = (HERE / "out-c-musl" / "facts.tsv").read_text().splitlines()
legacy = (HERE / "out-c-musl-gloss75legacy-all" / "facts.tsv") \
    .read_text().splitlines()
assert legacy[:len(base)] == base
appended = legacy[len(base):]
print(f"base={len(base)} legacy appended={len(appended)}")


def tail(line):
    stmt = line.split("\t")[2]
    m = re.match(r"^arpa::nameser::(\S+) purpose:", stmt)
    assert m, line
    return m.group(1)


forms = {
    "t": [l for l in appended if tail(l).startswith("T_")],
    "ns": [l for l in appended if tail(l).startswith("NS_")],
    "plain": [l for l in appended
              if not tail(l).startswith(("T_", "NS_"))],
}
forms["t-ns"] = forms["t"] + forms["ns"]
forms["t-plain"] = forms["t"] + forms["plain"]
forms["ns-plain"] = forms["ns"] + forms["plain"]
for name, part in forms.items():
    out = HERE / f"out-c-musl-gloss75legacy-{name}" / "facts.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(l + "\n" for l in base + part))
    print(f"{name}: gloss={len(part)} total={len(base) + len(part)}")
