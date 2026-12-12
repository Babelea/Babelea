#!/usr/bin/env python3
"""Cycle 68 Java Collectors purpose gloss (SPEC 12.68).

Self-authored gloss, same rule as cycles 47-67: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scope, stated: the 26 java.util.stream.Collectors
factory methods that carry no purpose fact yet (groupingBy,
joining, toList, toSet already had one and are excluded).
Nothing outside Collectors is glossed. Sealed fresh14
(8 symptom queries inside the scope) prices it; in-set
prices dilution.

Transform: read out-java-std, append one purpose fact per
subject, write out-java-std-gloss68. Existing facts
byte-unchanged; alias column copied from the kind fact.

Usage: cycle68_java_gloss.py [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[2]) / "facts.tsv") if len(sys.argv) > 2 else \
    HERE / "out-java-std-gloss68" / "facts.tsv"

_RAW = """
java.util.stream.Collectors::averagingDouble|Collector computing the average of double values extracted from stream elements
java.util.stream.Collectors::averagingInt|Collector computing the average of int values extracted from stream elements
java.util.stream.Collectors::averagingLong|Collector computing the average of long values extracted from stream elements
java.util.stream.Collectors::collectingAndThen|Collector adapting another collector with a finishing transformation of its result
java.util.stream.Collectors::counting|Collector counting how many elements are in a stream
java.util.stream.Collectors::filtering|Collector keeping only elements matching a predicate before a downstream collector
java.util.stream.Collectors::flatMapping|Collector flattening each element into a stream before a downstream collector
java.util.stream.Collectors::groupingByConcurrent|Collector grouping stream elements by a classifier into a concurrent map
java.util.stream.Collectors::mapping|Collector transforming each element with a function before a downstream collector
java.util.stream.Collectors::maxBy|Collector finding the largest stream element according to a comparator
java.util.stream.Collectors::minBy|Collector finding the smallest stream element according to a comparator
java.util.stream.Collectors::partitioningBy|Collector splitting stream elements into two groups by a true false predicate
java.util.stream.Collectors::reducing|Collector reducing stream elements to one value with an accumulator function
java.util.stream.Collectors::summarizingDouble|Collector computing count sum minimum average and maximum of double values in one pass
java.util.stream.Collectors::summarizingInt|Collector computing count sum minimum average and maximum of int values in one pass
java.util.stream.Collectors::summarizingLong|Collector computing count sum minimum average and maximum of long values in one pass
java.util.stream.Collectors::summingDouble|Collector adding up double values extracted from stream elements
java.util.stream.Collectors::summingInt|Collector adding up integer values extracted from stream elements
java.util.stream.Collectors::summingLong|Collector adding up long values extracted from stream elements
java.util.stream.Collectors::teeing|Collector running two downstream collectors over the same elements and merging their results
java.util.stream.Collectors::toCollection|Collector gathering stream elements into a collection supplied by a factory
java.util.stream.Collectors::toConcurrentMap|Collector gathering stream elements into a concurrent map by key and value functions
java.util.stream.Collectors::toMap|Collector gathering stream elements into a map keyed by a classifier function
java.util.stream.Collectors::toUnmodifiableList|Collector gathering stream elements into an unmodifiable list that cannot be changed
java.util.stream.Collectors::toUnmodifiableMap|Collector gathering stream elements into an unmodifiable map
java.util.stream.Collectors::toUnmodifiableSet|Collector gathering stream elements into an unmodifiable set
"""

GLOSS = {}
for _line in _RAW.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    GLOSS[_subj] = _text


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is a ", stmt)
        if kind == "kind" and m and m.group(1) in GLOSS:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(GLOSS), (
        set(GLOSS) - set(title_alias))
    out = list(rows)
    for subj in sorted(GLOSS):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {GLOSS[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss68-java: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
