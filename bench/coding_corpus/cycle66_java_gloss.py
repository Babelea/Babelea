#!/usr/bin/env python3
"""Cycle 66 Java recovered-constant purpose gloss (SPEC 12.66).

Self-authored gloss, same rule as cycles 47-49/57-65: written
from general library knowledge, no external text copied or
consulted. Bounded scope: exactly the four AccessFlag enum
constants recovered by the cycle-66 switch-label fix
(ANNOTATION/ENUM/MANDATED/MODULE), nothing else. Coverage
alone prices sealed fresh13 6/8 (ENUM misses both forms: the
bare word enum matches the whole enum surface); the gloss
gives each constant a symptom-vocabulary purpose fact.

Transform: read out-java-std-cov66/facts.tsv, append one
purpose fact per glossed subject, write
out-java-std-gloss66/facts.tsv. Existing facts byte-unchanged
and keep their order; alias column copied from the subject's
kind fact.
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "out-java-std-cov66" / "facts.tsv"
OUT = HERE / "out-java-std-gloss66" / "facts.tsv"

GLOSS = {
    "java.lang.reflect.AccessFlag::ANNOTATION":
        "Access flag marking a class file as an annotation type "
        "declaration, the ACC_ANNOTATION modifier bit",
    "java.lang.reflect.AccessFlag::ENUM":
        "Access flag marking a class or field as an enum type "
        "or enum constant, the ACC_ENUM modifier bit checked "
        "when asking whether a class is an enum",
    "java.lang.reflect.AccessFlag::MANDATED":
        "Access flag marking a formal parameter or module "
        "requirement as mandated by the language specification, "
        "the ACC_MANDATED modifier bit",
    "java.lang.reflect.AccessFlag::MODULE":
        "Access flag marking a class file as a module "
        "declaration, the ACC_MODULE modifier bit",
}


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is a ", stmt)
        if kind == "kind" and m and m.group(1) in GLOSS:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(GLOSS), title_alias.keys()
    out = list(rows)
    for subj in sorted(GLOSS):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {GLOSS[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss66: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
