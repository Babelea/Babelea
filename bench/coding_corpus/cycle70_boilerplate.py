#!/usr/bin/env python3
"""Cycle 70 boilerplate-template audit + variant transforms (SPEC 12.70).

Audit (mechanical enumeration, all eight adopted patches):
kind/deprecated template suffixes and duplicated purpose texts.
Findings priced this cycle:
- Rust: 2,509 kind facts end "in the standard library" (the
  since_clause fallback in rust_atomize.py when no since version);
  standard/library df 2,509 in kind facts alone.
- TS-ES: 38 deprecated facts carry the identical note
  "A legacy feature for browser compatibility" (36 bare + 2 with a
  trailing replacement sentence); legacy/browser/compatibility
  are rare tokens shared by exactly those facts.
- Python: 5,105 purpose facts share their text with >=10 subjects
  (int docstring x2,665, str x459, "An enumeration." x412, ...):
  add_purposes() reads __doc__ off the resolved object, and for
  constants/enum members that is the *type's* docstring, not the
  subject's. 4,360 of them sit on instance subjects
  (variable/enum member/class variable).
Other patches: DOM/Java/C++/Go/C kind templates carry the
package/namespace/header name (discriminating, df large);
deprecated forms are already bare or subject-specific.

Variants (transforms of the adopted patches; atomizer rules are
updated to match only if a variant is adopted):
  rust-bare70   strip " in the standard library" from kind facts
  ts-bare70     deprecated boilerplate note -> bare form, keeping
                a trailing replacement sentence when present
  py-dedup70    drop purpose facts whose text is shared by >=10
                subjects and whose subject is an instance subject
                (variable / enum member / class variable)
  py-dedup70all same, but drop on every subject except
                class/function subjects (also drops inherited
                method docstrings such as "Return self==value.")
Sealed fresh sets (cycle70_fresh_seal.log) were written before
any variant was built.
"""
import collections
import re
import sys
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


def save(d, rows):
    out = HERE / d
    out.mkdir(exist_ok=True)
    with open(out / "facts.tsv", "w", encoding="utf-8") as f:
        for r in rows:
            f.write("\t".join(r) + "\n")
    print(d, len(rows))


def audit():
    for name, d in PATCHES.items():
        rows = load(d)
        purp = [r for r in rows if r[0] == "purpose"]
        texts = collections.Counter(
            re.sub(r"^.+? purpose: ", "", r[2]) for r in purp)
        dup = sum(c for c in texts.values() if c >= 10)
        dep = collections.Counter(
            re.sub(r"^.+? is deprecated", "X is deprecated", r[2])
            for r in rows if r[0] == "deprecated")
        top_dep = dep.most_common(1)[0] if dep else ("-", 0)
        print(f"{name}: facts={len(rows)} purpose={len(purp)} "
              f"purpose-in-dup>=10={dup} "
              f"top-deprecated-template={top_dep[1]} {top_dep[0][:80]}")


def rust_bare():
    rows = load("out-rust-std")
    n = 0
    out = []
    for r in rows:
        if r[0] == "kind" and r[2].endswith(" in the standard library."):
            r = [r[0], r[1],
                 r[2][:-len(" in the standard library.")] + ".", r[3]]
            n += 1
        out.append(r)
    print("rust kind statements stripped:", n)
    save("out-rust-std-bare70", out)


def ts_bare():
    rows = load("out-ts-es-alias")
    n = 0
    out = []
    for r in rows:
        m = re.match(r"^(.+? is deprecated): A legacy feature for "
                     r"browser compatibility\.(.*)$", r[2])
        if r[0] == "deprecated" and m:
            rest = m.group(2).strip()
            stmt = m.group(1) + (f". {rest}" if rest else ".")
            r = [r[0], r[1], stmt, r[3]]
            n += 1
        out.append(r)
    print("ts deprecated statements normalized:", n)
    save("out-ts-es-bare70", out)


def python_dedup(all_subjects):
    rows = load("out-python-stdlib")
    kind = {}
    for r in rows:
        m = re.match(r"^(.+?) is (?:a|an) (.+?)(?:\.| inheriting| of type)",
                     r[2])
        if r[0] == "kind" and m:
            kind.setdefault(m.group(1), m.group(2))
    texts = collections.Counter(
        re.sub(r"^.+? purpose: ", "", r[2])
        for r in rows if r[0] == "purpose")
    out, dropped = [], 0
    for r in rows:
        if r[0] == "purpose":
            subj = re.match(r"^(.+?) purpose:", r[2]).group(1)
            text = re.sub(r"^.+? purpose: ", "", r[2])
            k = kind.get(subj, "?")
            instance = (k == "variable" or k.startswith("enum member")
                        or k.startswith("class variable"))
            drop = texts[text] >= 10 and (
                instance or (all_subjects
                             and k not in ("class", "function")))
            if drop:
                dropped += 1
                continue
        out.append(r)
    print("python purpose facts dropped:", dropped)
    save("out-python-stdlib-dedup70all" if all_subjects
         else "out-python-stdlib-dedup70", out)


if __name__ == "__main__":
    audit()
    rust_bare()
    ts_bare()
    python_dedup(False)
    python_dedup(True)
