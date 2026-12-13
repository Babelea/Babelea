#!/usr/bin/env python3
"""Cycle 86 Java small-package gloss (SPEC 12.86).
Self-authored, no external text copied or consulted (OpenJDK
prose held). Bounded scope: the 21 class-level subjects
without purpose in java.math (4), java.util.regex (4),
javax.crypto.interfaces (4), java.lang.runtime (3),
java.net.spi (3), java.nio (3). Sealed fresh47 prices it;
in-set prices dilution. Wording anchored with decimal,
regex, Diffie-Hellman, bootstrap, resolver, and buffer
vocabulary. Forms: all, math, regex, crypto, rest
(runtime+net.spi+nio). Usage: cycle86_java_gloss.py [form]
[src] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-java-std-gloss86{FORM}" / "facts.tsv"

_GLOSS = """
java.math::BigDecimal|Arbitrary precision signed decimal number arithmetic with scale
java.math::BigInteger|Arbitrary precision signed integer arithmetic beyond primitive long range
java.math::MathContext|Precision and rounding settings context for decimal arithmetic operations
java.math::RoundingMode|Rounding behaviour enum for discarding decimal digits half up ceiling floor
java.util.regex::MatchResult|Result interface of a regular expression match with group positions
java.util.regex::Matcher|Engine performing pattern match operations against input character sequence
java.util.regex::Pattern|Compiled regular expression pattern for matching text sequences
java.util.regex::PatternSyntaxException|Exception for syntax error in a regular expression pattern
javax.crypto.interfaces::DHKey|Diffie Hellman key interface exposing algorithm parameters
javax.crypto.interfaces::DHPrivateKey|Diffie Hellman private key interface for key agreement
javax.crypto.interfaces::DHPublicKey|Diffie Hellman public key interface for key agreement
javax.crypto.interfaces::PBEKey|Password based encryption key interface with password and salt access
java.lang.runtime::ObjectMethods|Bootstrap methods for record object methods equals hashCode toString generation
java.lang.runtime::SwitchBootstraps|Bootstrap methods for pattern matching switch invokedynamic linkage
java.lang.runtime::TemplateRuntime|Bootstrap runtime support for string template processor linkage
java.net.spi::InetAddressResolver|Resolver interface looking up host names to internet addresses
java.net.spi::InetAddressResolverProvider|Service provider supplying internet address resolver implementations
java.net.spi::URLStreamHandlerProvider|Service provider supplying url stream handler protocol implementations
java.nio::Buffer|Base container for data elements with position limit capacity mark
java.nio::ByteOrder|Enum for byte order endianness big endian little endian buffers
java.nio::MappedByteBuffer|Memory mapped file region byte buffer backed by file mapping
"""

def main():
    groups = {"math": {"java.math"}, "regex": {"java.util.regex"},
              "crypto": {"javax.crypto.interfaces"},
              "rest": {"java.lang.runtime", "java.net.spi", "java.nio"}}
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        pkg = subj.split("::")[0]
        if FORM in groups and pkg not in groups[FORM]:
            continue
        gloss[subj] = text
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss86-java-smallpkg-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
