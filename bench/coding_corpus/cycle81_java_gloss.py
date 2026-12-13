#!/usr/bin/env python3
"""Cycle 81 Java gloss (SPEC 12.81).

Self-authored gloss, same rule as cycles 47-80: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).

Bounded scope, stated: the class-level subjects without a
purpose fact in java.lang.foreign (14) +
javax.security.auth.login (13) + java.lang.annotation (12) +
java.lang.constant (11) = 50 (mechanical enumeration in
cycle81_audit.py). Nothing outside the named scope is
glossed. Sealed fresh40 (8 symptom inside the scope) prices
it; in-set prices dilution. Forms: all (50),
foreignlogin (27), annconst (23), and per-package
combinations (foreign/login/ann/const substrings).

Usage: cycle81_java_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss81{FORM}" / "facts.tsv"

_GLOSS = """
java.lang.foreign::AddressLayout|Layout of a memory address in foreign memory
java.lang.foreign::Arena|Controls the lifetime of off heap memory allocations
java.lang.foreign::FunctionDescriptor|Signature of a foreign function with argument and return layouts
java.lang.foreign::GroupLayout|Layout grouping several member layouts together
java.lang.foreign::Linker|Links Java code to native functions and libraries
java.lang.foreign::MemoryLayout|Description of the layout of data in memory
java.lang.foreign::MemorySegment|Contiguous region of memory outside the heap
java.lang.foreign::PaddingLayout|Layout inserting unused padding space in a structure
java.lang.foreign::SegmentAllocator|Allocates memory segments for foreign data
java.lang.foreign::SequenceLayout|Layout of a repeated sequence of elements
java.lang.foreign::StructLayout|Layout of a native structure with named fields
java.lang.foreign::SymbolLookup|Looks up symbols in native libraries
java.lang.foreign::UnionLayout|Layout where members share the same memory
java.lang.foreign::ValueLayout|Layout of a single primitive value in memory
javax.security.auth.login::AccountException|Exception for a general account problem during login
javax.security.auth.login::AccountExpiredException|Exception when an account has expired
javax.security.auth.login::AccountLockedException|Exception when an account is locked
javax.security.auth.login::AccountNotFoundException|Exception when an account does not exist
javax.security.auth.login::AppConfigurationEntry|Configuration entry naming a login module and its options
javax.security.auth.login::Configuration|Configuration of login modules for an application
javax.security.auth.login::ConfigurationSpi|Provider interface supplying login configuration
javax.security.auth.login::CredentialException|Exception for a general credential problem
javax.security.auth.login::CredentialExpiredException|Exception when a credential has expired
javax.security.auth.login::CredentialNotFoundException|Exception when a credential cannot be found
javax.security.auth.login::FailedLoginException|Exception when authentication fails during login
javax.security.auth.login::LoginContext|Performs authentication of a subject through login modules
javax.security.auth.login::LoginException|Base exception for login failures
java.lang.annotation::Annotation|Common interface implemented by all annotation types
java.lang.annotation::AnnotationFormatError|Error when an annotation is malformed in a class file
java.lang.annotation::AnnotationTypeMismatchException|Exception when an annotation element has the wrong type
java.lang.annotation::Documented|Annotation marking that an annotation appears in documentation
java.lang.annotation::ElementType|Kinds of program element an annotation may apply to
java.lang.annotation::IncompleteAnnotationException|Exception when an annotation element is missing
java.lang.annotation::Inherited|Annotation marking that a class annotation is inherited by subclasses
java.lang.annotation::Native|Annotation marking a field as a native header constant
java.lang.annotation::Repeatable|Annotation marking that an annotation may be repeated
java.lang.annotation::Retention|Annotation saying how long an annotation is kept
java.lang.annotation::RetentionPolicy|Policies for how long annotations are retained
java.lang.annotation::Target|Annotation saying which program elements an annotation may apply to
java.lang.constant::ClassDesc|Symbolic descriptor of a class constant
java.lang.constant::Constable|Type that can describe itself as a constant
java.lang.constant::ConstantDesc|Symbolic descriptor of a loadable constant
java.lang.constant::ConstantDescs|Predefined symbolic descriptors for common constants
java.lang.constant::DirectMethodHandleDesc|Symbolic descriptor of a direct method handle
java.lang.constant::DynamicCallSiteDesc|Symbolic descriptor of a dynamic call site
java.lang.constant::DynamicConstantDesc|Symbolic descriptor of a dynamically computed constant
java.lang.constant::MethodHandleDesc|Symbolic descriptor of a method handle
java.lang.constant::MethodTypeDesc|Symbolic descriptor of a method type
java.lang.constant::ModuleDesc|Symbolic descriptor of a module constant
java.lang.constant::PackageDesc|Symbolic descriptor of a package constant
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        pkg = {"foreign": "lang.foreign::",
               "login": "auth.login::",
               "ann": "lang.annotation::",
               "const": "lang.constant::"}
        if FORM != "all":
            keys = [k for k in pkg if k in FORM]
            if not any(pkg[k] in subj for k in keys):
                continue
        gloss[subj] = text
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), (
        set(gloss) - set(title_alias))
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss81-java-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
