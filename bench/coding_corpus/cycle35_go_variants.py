#!/usr/bin/env python3
"""Cycle 35 Go patch variant: dotted-surface alias registration.

Diagnosis (cycle35_go_diag.log): named queries in Go's written
form (`strings.Contains`, `strconv.Atoi`) share only one content
token with the gold fact — o200k tokenizes `.Contains` as one
token, distinct from both `::Contains` in the statement and
` Contains` in the spaced alias — so the relevance gate empties
the pack (best_gate=0.0) even when the gold fact is candidate
rank 0. The patch-side fix registers the surface form Go users
actually write as an additional alias: `package.Name` for
top-level names (package = last path segment), and both
`package.Type.Member` and `Type.Member` for members. Statements
unchanged; index surface only, same shape as alias_expand.py.

Usage: cycle35_go_variants.py <in facts.tsv> <out facts.tsv>
"""
import sys
from pathlib import Path


def dotted_forms(subject: str) -> list[str]:
    if "::" not in subject:
        return []
    left, right = subject.split("::", 1)
    pkg = left.split("/")[-1]
    forms = [f"{pkg}.{right}"]
    if "." in pkg:
        forms.append(f"{pkg.rsplit('.', 1)[-1]}.{right}")
    return forms


def main() -> None:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for line in src.read_text().splitlines():
        f = line.split("\t")
        if len(f) < 4:
            out.append(line)
            continue
        subject = f[3].split(";", 1)[0].split("=", 1)[0]
        extra = [f"{subject}={d}" for d in dotted_forms(subject)]
        f[3] = ";".join([f[3]] + [e for e in extra if e not in f[3].split(";")])
        out.append("\t".join(f))
    dst.write_text("\n".join(out) + "\n")
    print(f"{len(out)} facts -> {dst}")


if __name__ == "__main__":
    main()
