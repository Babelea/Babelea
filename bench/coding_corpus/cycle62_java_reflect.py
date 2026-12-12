#!/usr/bin/env python3
"""Cycle 62 Java reflect purpose gloss, re-authored (SPEC 12.62).

The cycle-60 reflect tranche (31 entries) was rejected for
in-set dilution and its gloss text was removed from
cycle60_java_gloss.py without being retained, so this is a
fresh self-authored tranche over the same declared scope --
java.lang.reflect methods, fields, constructors, reflective
arrays, modifiers, dynamic proxies, and accessible-object
access control -- written from general Java library knowledge,
no external text copied or consulted. It is priced under the
cycle-62 code-shaped short-token drop; it is not the cycle-60
text and no claim is made that the two price identically.

Transform: read out-java-std-gloss60/facts.tsv (the adopted cycle-60
bounded form), append one `purpose` fact per PURPOSE subject.
Existing facts byte-unchanged and keep their order.

Usage: cycle62_java_reflect.py [src_facts] [out_dir]
Defaults: out-java-std-gloss60/facts.tsv -> out-java-std-reflect62/ (adopted form copied to out-java-std/facts.tsv)
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
java.lang.reflect.Method::invoke|Calls the underlying method on a target object with the given arguments and returns its result
java.lang.reflect.Method::getParameterTypes|Returns the declared parameter types of the method in order
java.lang.reflect.Method::getReturnType|Returns the declared return type of the method
java.lang.reflect.Method::getDeclaringClass|Returns the class or interface that declares this method
java.lang.reflect.Method::getName|Returns the simple name of the method
java.lang.reflect.Method::getModifiers|Returns the modifier bits declared on the method, such as public or static
java.lang.reflect.Field::get|Reads the current value of the field from the given object
java.lang.reflect.Field::set|Writes a new value into the field on the given object
java.lang.reflect.Field::getType|Returns the declared type of the field
java.lang.reflect.Field::getName|Returns the simple name of the field
java.lang.reflect.Field::getDeclaringClass|Returns the class or interface that declares this field
java.lang.reflect.Field::getModifiers|Returns the modifier bits declared on the field, such as private or final
java.lang.reflect.Constructor::newInstance|Creates a new object by calling the constructor with the given arguments
java.lang.reflect.Constructor::getParameterTypes|Returns the declared parameter types of the constructor in order
java.lang.reflect.Constructor::getParameterCount|Returns how many parameters the constructor declares
java.lang.reflect.Constructor::getDeclaringClass|Returns the class that declares this constructor
java.lang.reflect.Array::newInstance|Allocates a new array with the given component type and length at runtime
java.lang.reflect.Array::getLength|Returns how many elements the given array object holds
java.lang.reflect.Array::get|Reads the element at the given index from an array object
java.lang.reflect.Array::set|Writes a value into the element at the given index of an array object
java.lang.reflect.Modifier::isPublic|Tests whether the given modifier bits include public
java.lang.reflect.Modifier::isPrivate|Tests whether the given modifier bits include private
java.lang.reflect.Modifier::isStatic|Tests whether the given modifier bits include static
java.lang.reflect.Modifier::isFinal|Tests whether the given modifier bits include final
java.lang.reflect.Modifier::isAbstract|Tests whether the given modifier bits include abstract
java.lang.reflect.Proxy::newProxyInstance|Creates a dynamic proxy object implementing the given interfaces, routing every call to an invocation handler
java.lang.reflect.Proxy::isProxyClass|Tests whether the given class is a dynamic proxy class
java.lang.reflect.Proxy::getInvocationHandler|Returns the invocation handler behind a dynamic proxy object
java.lang.reflect.AccessibleObject::setAccessible|Suppresses access checks so a private or package member can be used reflectively
java.lang.reflect.AccessibleObject::trySetAccessible|Attempts to suppress access checks, reporting success instead of throwing
java.lang.reflect.AccessibleObject::canAccess|Tests whether the member can be accessed reflectively on the given object
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-java-std-gloss60" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std-reflect62"
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    subjects = {}
    glossed = set()
    for kind, title, stmt, aliases in rows:
        subj = stmt.split(" ", 1)[0]
        subjects.setdefault(subj, (title, aliases))
        if kind == "purpose":
            glossed.add(subj)
    missing = [s for s in PURPOSE if s not in subjects]
    if missing:
        raise SystemExit(f"gloss subjects absent from patch: {missing}")
    dup = [s for s in PURPOSE if s in glossed]
    if dup:
        raise SystemExit(f"gloss subjects already glossed: {dup}")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "facts.tsv", "w") as f:
        for row in rows:
            f.write("\t".join(row) + "\n")
        for subj, gloss in PURPOSE.items():
            title, aliases = subjects[subj]
            f.write("\t".join(
                ("purpose", title, f"{subj} purpose: {gloss}.", aliases)) + "\n")
    print(f"base={len(rows)} gloss={len(PURPOSE)} total={len(rows)+len(PURPOSE)}")


if __name__ == "__main__":
    main()
