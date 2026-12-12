#!/usr/bin/env python3
"""Cycle 45 C subject-convention pricing variants (SPEC 12.45).

Transforms the cycle-44 musl pricing artifact
out-c-musl-bare44/facts.tsv (bare subjects: `malloc is a
function declared in malloc.h.`, alias `malloc=malloc`; the
adopted out-c-musl/facts.tsv now carries the qual45 form)
into qualified-subject variants, one
change at a time. Statements keep the bare C name inside
signatures (actual C syntax); only the leading subject token and
the alias registrations change.

- qual45: header-derived owner, title path segments joined by
  `::` (stdlib::malloc, sys::types::...). Aliases mirror the
  C++/Go convention: qualified=bare, qualified=spaced owner+bare,
  qualified=qualified.
- cowner45: uniform language owner (c::malloc), same alias forms.
  No header fragmentation of duplicate declarations.

Usage: cycle45_c_variants.py
Writes out-c-musl-qual45/facts.tsv and out-c-musl-cowner45/facts.tsv.
"""
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "out-c-musl-bare44" / "facts.tsv"


def emit(out_dir, owner_of):
    rows = []
    for line in SRC.read_text().splitlines():
        kind, title, stmt, aliases = line.split("\t", 3)
        subject = aliases.split("=", 1)[0]
        owner = owner_of(title)
        qualified = f"{owner}::{subject}"
        assert stmt.startswith(subject + " "), stmt
        stmt = qualified + stmt[len(subject):]
        spaced = owner.replace("::", " ") + " " + subject
        new_aliases = ";".join(
            f"{qualified}={a}" for a in (subject, spaced, qualified))
        rows.append("\t".join((kind, title, stmt, new_aliases)))
    out = HERE / out_dir
    out.mkdir(exist_ok=True)
    (out / "facts.tsv").write_text("\n".join(rows) + "\n")
    print(out_dir, len(rows))


if __name__ == "__main__":
    emit("out-c-musl-qual45", lambda t: t.replace("/", "::"))
    emit("out-c-musl-cowner45", lambda t: "c")
