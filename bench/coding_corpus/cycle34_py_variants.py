#!/usr/bin/env python3
"""Cycle 34 Python symptom-flood variant transforms (SPEC §12.34).

A: purpose facts truncated to their first sentence.
C: signature facts with type annotations stripped (parameter
   names and defaults kept), re-parsed with ast.
Usage: cycle34_py_variants.py <in facts.tsv> <outA> <outC>
"""
import ast
import re
import sys
from pathlib import Path


def first_sentence(statement):
    m = re.match(r"^(\S+ purpose: )(.*)$", statement)
    if not m:
        return statement
    body = m.group(2)
    idx = body.find(". ")
    if idx > 0:
        body = body[: idx + 1]
    return m.group(1) + body


def strip_annotations(statement):
    m = re.match(r"^(\S+) signature: (.+)\.$", statement)
    if not m:
        return statement
    subject, sig = m.group(1), m.group(2)
    try:
        tree = ast.parse(f"def {sig}: ...")
    except SyntaxError:
        return statement
    fn = tree.body[0]
    fn.returns = None
    for a in (list(fn.args.posonlyargs) + list(fn.args.args)
              + list(fn.args.kwonlyargs)):
        a.annotation = None
    if fn.args.vararg:
        fn.args.vararg.annotation = None
    if fn.args.kwarg:
        fn.args.kwarg.annotation = None
    line = " ".join(ast.unparse(fn).split())
    if not (line.startswith("def ") and line.endswith(": ...")):
        return statement
    return f"{subject} signature: {line[4:-5]}."


def main():
    rows = [line.split("\t") for line in
            Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
    for out_path, kind, fn in ((sys.argv[2], "purpose", first_sentence),
                               (sys.argv[3], "signature", strip_annotations)):
        changed = 0
        with Path(out_path).open("w", encoding="utf-8") as f:
            for row in rows:
                row = list(row)
                if row[0] == kind:
                    new = fn(row[2])
                    changed += new != row[2]
                    row[2] = new
                f.write("\t".join(row) + "\n")
        print(f"{out_path}: {changed} {kind} facts changed")


if __name__ == "__main__":
    main()
