#!/usr/bin/env python3
"""Cycle 79 Java gloss (SPEC 12.79).

Self-authored gloss, same rule as cycles 47-78: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).

Bounded scope, stated: the class-level subjects without a
purpose fact in java.lang.invoke (19) +
java.security.interfaces (19) = 38 (mechanical enumeration
in cycle79_audit.py). Nothing outside the named scope is
glossed. Sealed fresh36 (8 symptom inside the scope) prices
it; in-set prices dilution. Forms: all (38), invoke (19),
interfaces (19).

Usage: cycle79_java_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss79{FORM}" / "facts.tsv"

_GLOSS = """
java.lang.invoke::CallSite|Holder of a target method handle at a dynamic call site
java.lang.invoke::ConstantBootstraps|Bootstrap methods for dynamic constants in invokedynamic
java.lang.invoke::ConstantCallSite|Call site whose target method handle never changes
java.lang.invoke::LambdaConversionException|Exception when lambda metafactory conversion fails
java.lang.invoke::LambdaMetafactory|Factory creating lambda instances through invokedynamic bootstrap
java.lang.invoke::MethodHandle|Typed reference to a method that can be invoked dynamically
java.lang.invoke::MethodHandleInfo|Decoded information about a method handle member
java.lang.invoke::MethodHandleProxies|Factory wrapping a method handle as an interface instance
java.lang.invoke::MethodHandles|Factory and lookup operations for creating method handles
java.lang.invoke::MethodType|Type signature of a method handle with return and parameters
java.lang.invoke::MutableCallSite|Call site whose target method handle can be changed
java.lang.invoke::SerializedLambda|Serialized form capturing a lambda expression for deserialization
java.lang.invoke::StringConcatException|Exception when string concatenation bootstrap fails
java.lang.invoke::StringConcatFactory|Bootstrap factory for invokedynamic string concatenation
java.lang.invoke::SwitchPoint|Guard invalidating method handle dependencies when switched
java.lang.invoke::TypeDescriptor|Descriptor of a type used by method handles
java.lang.invoke::VarHandle|Access to variables with atomic and ordering semantics
java.lang.invoke::VolatileCallSite|Call site whose target changes with volatile semantics
java.lang.invoke::WrongMethodTypeException|Exception when a method handle is invoked with wrong type
java.security.interfaces::DSAKey|Interface for a DSA key with its parameters
java.security.interfaces::DSAKeyPairGenerator|Generator of DSA key pairs with chosen parameters
java.security.interfaces::DSAParams|Parameters of a DSA key such as prime and generator
java.security.interfaces::DSAPrivateKey|Interface for a DSA private key
java.security.interfaces::DSAPublicKey|Interface for a DSA public key
java.security.interfaces::ECKey|Interface for an elliptic curve key with its parameters
java.security.interfaces::ECPrivateKey|Interface for an elliptic curve private key
java.security.interfaces::ECPublicKey|Interface for an elliptic curve public key
java.security.interfaces::EdECKey|Interface for an Edwards curve key
java.security.interfaces::EdECPrivateKey|Interface for an Edwards curve private key
java.security.interfaces::EdECPublicKey|Interface for an Edwards curve public key
java.security.interfaces::RSAKey|Interface for an RSA key with its modulus
java.security.interfaces::RSAMultiPrimePrivateCrtKey|Interface for a multi prime RSA private key in CRT form
java.security.interfaces::RSAPrivateCrtKey|Interface for an RSA private key in CRT form
java.security.interfaces::RSAPrivateKey|Interface for an RSA private key
java.security.interfaces::RSAPublicKey|Interface for an RSA public key
java.security.interfaces::XECKey|Interface for an X25519 or X448 key
java.security.interfaces::XECPrivateKey|Interface for an X25519 or X448 private key
java.security.interfaces::XECPublicKey|Interface for an X25519 or X448 public key
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        if FORM == "invoke" and "lang.invoke::" not in subj:
            continue
        if FORM == "interfaces" and "security.interfaces::" not in subj:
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
    print(f"gloss79-java-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
