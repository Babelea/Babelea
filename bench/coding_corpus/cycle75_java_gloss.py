#!/usr/bin/env python3
"""Cycle 75 Java security.spec + lang.reflect class-level purpose
gloss (SPEC 12.75).

Self-authored gloss, same rule as cycles 47-74: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scope, stated: the 35 class-level subjects of
java.security.spec and the 33 of java.lang.reflect that carry
no purpose fact yet (mechanical enumeration in
cycle75_audit.py). Nothing outside the named scope is glossed.
Sealed fresh25 (8 symptom queries inside the scope) prices it;
in-set prices dilution.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle75_java_gloss.py [all|spec|reflect] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / "out-java-std-gloss75" / "facts.tsv"

_GLOSS = """
java.security.spec::AlgorithmParameterSpec|Marker interface for cryptographic algorithm parameter specifications
java.security.spec::DSAGenParameterSpec|Parameters controlling DSA key pair generation size
java.security.spec::DSAParameterSpec|Domain parameters p q and g of a DSA key
java.security.spec::DSAPrivateKeySpec|Specification of a DSA private key value with its domain parameters
java.security.spec::DSAPublicKeySpec|Specification of a DSA public key value with its domain parameters
java.security.spec::ECField|Finite field over which an elliptic curve is defined
java.security.spec::ECFieldF2m|Elliptic curve field of characteristic two with a reduction polynomial
java.security.spec::ECFieldFp|Elliptic curve prime field defined by a prime modulus
java.security.spec::ECGenParameterSpec|Named elliptic curve chosen for key pair generation
java.security.spec::ECParameterSpec|Elliptic curve domain parameters with generator point and order
java.security.spec::ECPoint|Point with affine coordinates on an elliptic curve
java.security.spec::ECPrivateKeySpec|Specification of an elliptic curve private key value
java.security.spec::ECPublicKeySpec|Specification of an elliptic curve public key point
java.security.spec::EdDSAParameterSpec|Named Edwards curve chosen for EdDSA key generation
java.security.spec::EdECPoint|Point on an Edwards elliptic curve with sign bit
java.security.spec::EdECPrivateKeySpec|Specification of an Edwards curve private key bytes
java.security.spec::EdECPublicKeySpec|Specification of an Edwards curve public key point
java.security.spec::EllipticCurve|Elliptic curve equation coefficients over a finite field
java.security.spec::EncodedKeySpec|Specification holding the encoded bytes of a key
java.security.spec::InvalidKeySpecException|Exception thrown when a key specification is invalid
java.security.spec::InvalidParameterSpecException|Exception thrown when an algorithm parameter specification is invalid
java.security.spec::KeySpec|Marker interface for transparent cryptographic key specifications
java.security.spec::MGF1ParameterSpec|Hash function choice for the MGF1 mask generation function
java.security.spec::NamedParameterSpec|Specification naming a standard algorithm parameter set
java.security.spec::PKCS8EncodedKeySpec|Encoded bytes of a private key in PKCS8 format
java.security.spec::PSSParameterSpec|Hash mask generation salt length settings for RSA PSS signatures
java.security.spec::RSAKeyGenParameterSpec|Modulus size and public exponent for RSA key generation
java.security.spec::RSAMultiPrimePrivateCrtKeySpec|Specification of a multi prime RSA private key with CRT values
java.security.spec::RSAOtherPrimeInfo|One extra prime factor of a multi prime RSA key
java.security.spec::RSAPrivateCrtKeySpec|Specification of an RSA private key with Chinese remainder values
java.security.spec::RSAPrivateKeySpec|Specification of an RSA private key modulus and exponent
java.security.spec::RSAPublicKeySpec|Specification of an RSA public key modulus and exponent
java.security.spec::X509EncodedKeySpec|Encoded bytes of a public key in X509 subject public key info format
java.security.spec::XECPrivateKeySpec|Specification of a Montgomery curve private key scalar bytes
java.security.spec::XECPublicKeySpec|Specification of a Montgomery curve public key point coordinate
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

GLOSS = {}
for _line in _GLOSS.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    if SCOPE == "spec" and \
            not _subj.startswith("java.security.spec::"):
        continue
    if SCOPE == "reflect" and \
            not _subj.startswith("java.lang.reflect::"):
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
    print(f"gloss75-java: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
