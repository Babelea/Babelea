#!/usr/bin/env python3
"""Cycle 75 Java lang.reflect bounded forms (SPEC 12.75).

The full reflect gloss (33, cycle75_java_gloss.py reflect)
flipped the Java in-set alone 22/24 -> 18/24: single generic
English subject names (Field, Method, Type, ...) carry gloss
wording that matches almost any Java query. Two general
bounded forms, no name list:

- compound: gloss only subjects whose name is a compound
  CamelCase word (two or more capitalised parts); the ten
  single-word subjects stay unglossed. Original wording.
- anchored: gloss all 33 with domain-anchored wording (every
  line anchored on reflective access vocabulary).

Sealed fresh27 (8 symptom inside reflect, sealed before
either form was built) prices both; in-set prices dilution.
Self-authored, same rule as cycles 47-74.

Usage: cycle75_java_reflect.py [compound|anchored] [src] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "compound"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss75reflect-{FORM}" / "facts.tsv"

# Original cycle75 reflect wording (compound form subset).
_ORIG = """
java.lang.reflect::AccessFlag|Flag describing access modifiers of a class or member
java.lang.reflect::AccessibleObject|Base class suppressing access checks on reflected members
java.lang.reflect::AnnotatedArrayType|Annotated type of an array component in reflection
java.lang.reflect::AnnotatedElement|Element carrying runtime annotations readable by reflection
java.lang.reflect::AnnotatedParameterizedType|Annotated parameterized type with annotated type arguments
java.lang.reflect::AnnotatedType|Type use carrying annotations in reflection
java.lang.reflect::AnnotatedTypeVariable|Annotated use of a type variable in reflection
java.lang.reflect::AnnotatedWildcardType|Annotated wildcard type with bounds in reflection
java.lang.reflect::Array|Static helpers creating and accessing arrays reflectively
java.lang.reflect::ClassFileFormatVersion|Class file format version a class was compiled to
java.lang.reflect::Constructor|Reflected constructor of a class invocable at runtime
java.lang.reflect::Executable|Common base of reflected methods and constructors
java.lang.reflect::Field|Reflected field of a class readable and writable at runtime
java.lang.reflect::GenericArrayType|Generic array type whose component is a parameterized type
java.lang.reflect::GenericDeclaration|Declaration introducing type variables such as a generic class
java.lang.reflect::GenericSignatureFormatError|Error thrown when a generic type signature is malformed
java.lang.reflect::InaccessibleObjectException|Exception thrown when reflection access to a member is denied
java.lang.reflect::InvocationHandler|Handler receiving method calls dispatched through a dynamic proxy
java.lang.reflect::InvocationTargetException|Exception wrapping an exception thrown by a reflected invocation
java.lang.reflect::MalformedParameterizedTypeException|Exception thrown when a parameterized type is malformed
java.lang.reflect::MalformedParametersException|Exception thrown when reflected parameter metadata is malformed
java.lang.reflect::Member|Reflected member of a class such as a field or method
java.lang.reflect::Method|Reflected method of a class invocable at runtime
java.lang.reflect::Modifier|Decoding of class and member access modifier bits
java.lang.reflect::Parameter|Reflected parameter of a method or constructor
java.lang.reflect::ParameterizedType|Parameterized generic type with actual type arguments
java.lang.reflect::Proxy|Factory creating dynamic proxy instances implementing interfaces
java.lang.reflect::RecordComponent|Reflected component of a record class
java.lang.reflect::ReflectPermission|Permission controlling reflective access operations
java.lang.reflect::Type|Common interface of all types in the Java language
java.lang.reflect::TypeVariable|Type variable declared by a generic class or method
java.lang.reflect::UndeclaredThrowableException|Exception wrapping a checked exception from a proxy invocation
java.lang.reflect::WildcardType|Wildcard type argument with upper and lower bounds
"""

# Domain-anchored wording: every line anchored on reflective
# access vocabulary instead of bare generic class/method words.
_ANCHORED = """
java.lang.reflect::AccessFlag|Reflective access flag naming one access modifier bit
java.lang.reflect::AccessibleObject|Reflective access base suppressing access checks on members
java.lang.reflect::AnnotatedArrayType|Reflective annotated array component type use
java.lang.reflect::AnnotatedElement|Reflective element exposing runtime annotations
java.lang.reflect::AnnotatedParameterizedType|Reflective annotated parameterized type use with arguments
java.lang.reflect::AnnotatedType|Reflective annotated type use carrying annotations
java.lang.reflect::AnnotatedTypeVariable|Reflective annotated type variable use
java.lang.reflect::AnnotatedWildcardType|Reflective annotated wildcard type use with bounds
java.lang.reflect::Array|Reflective array creation and element access helpers
java.lang.reflect::ClassFileFormatVersion|Reflective class file format version of a loaded class
java.lang.reflect::Constructor|Reflective constructor handle invocable to create instances
java.lang.reflect::Executable|Reflective executable handle common to methods and constructors
java.lang.reflect::Field|Reflective field handle readable and writable at runtime
java.lang.reflect::GenericArrayType|Reflective generic array type with parameterized component
java.lang.reflect::GenericDeclaration|Reflective declaration introducing generic type variables
java.lang.reflect::GenericSignatureFormatError|Reflective error for a malformed generic signature
java.lang.reflect::InaccessibleObjectException|Reflective exception when member access is denied
java.lang.reflect::InvocationHandler|Reflective handler receiving dynamic proxy method calls
java.lang.reflect::InvocationTargetException|Reflective exception wrapping a thrown invocation failure
java.lang.reflect::MalformedParameterizedTypeException|Reflective exception for a malformed parameterized type
java.lang.reflect::MalformedParametersException|Reflective exception for malformed parameter metadata
java.lang.reflect::Member|Reflective member handle for a field method or constructor
java.lang.reflect::Method|Reflective method handle invocable at runtime
java.lang.reflect::Modifier|Reflective decoding of access modifier bits
java.lang.reflect::Parameter|Reflective formal parameter handle of an executable
java.lang.reflect::ParameterizedType|Reflective parameterized generic type with actual arguments
java.lang.reflect::Proxy|Reflective factory for dynamic proxy instances
java.lang.reflect::RecordComponent|Reflective record component handle
java.lang.reflect::ReflectPermission|Reflective permission controlling reflective access
java.lang.reflect::Type|Reflective common supertype of all language types
java.lang.reflect::TypeVariable|Reflective generic type variable declaration
java.lang.reflect::UndeclaredThrowableException|Reflective exception wrapping a proxy checked failure
java.lang.reflect::WildcardType|Reflective wildcard type argument with bounds
"""


def compound_name(subj):
    name = subj.split("::")[-1]
    return len(re.findall(r"[A-Z][a-z0-9]*", name)) >= 2


GLOSS = {}
src = _ANCHORED if FORM == "anchored" else _ORIG
for _line in src.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    if FORM == "compound" and not compound_name(_subj):
        continue
    GLOSS[_subj] = _text


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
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
    print(f"gloss75-reflect-{FORM}: base={len(rows)} "
          f"gloss={len(GLOSS)} total={len(out)}")


if __name__ == "__main__":
    main()
