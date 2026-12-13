#!/usr/bin/env python3
"""Cycle 80 Java gloss (SPEC 12.80).

Self-authored gloss, same rule as cycles 47-79: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).

Bounded scope, stated: the class-level subjects without a
purpose fact in java.time.temporal (16) +
javax.crypto.spec (16) = 32 (mechanical enumeration in
cycle80_audit.py). Nothing outside the named scope is
glossed. Sealed fresh38 (8 symptom inside the scope) prices
it; in-set prices dilution. Forms: all (32), temporal (16),
cryptospec (16).

Usage: cycle80_java_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss80{FORM}" / "facts.tsv"

_GLOSS = """
java.time.temporal::ChronoField|Standard fields of a date or time such as day of month
java.time.temporal::ChronoUnit|Standard units of date and time duration such as days
java.time.temporal::IsoFields|Fields specific to the ISO calendar such as quarter of year
java.time.temporal::JulianFields|Fields based on Julian day counts for date conversion
java.time.temporal::Temporal|Date time object that supports adding and subtracting amounts
java.time.temporal::TemporalAccessor|Read only access to fields of a date or time
java.time.temporal::TemporalAdjuster|Strategy that adjusts a date time to a related value
java.time.temporal::TemporalAdjusters|Common adjusters such as first day of next month
java.time.temporal::TemporalAmount|Amount of time such as a period or duration
java.time.temporal::TemporalField|Field of a date time such as month of year
java.time.temporal::TemporalQueries|Common queries extracting information from a date time
java.time.temporal::TemporalQuery|Query extracting information from a date time object
java.time.temporal::TemporalUnit|Unit of date time duration such as hours or years
java.time.temporal::UnsupportedTemporalTypeException|Exception when a date time does not support a field or unit
java.time.temporal::ValueRange|Range of valid values for a date time field
java.time.temporal::WeekFields|Fields for week based dates with a first day of week
javax.crypto.spec::ChaCha20ParameterSpec|Parameters for ChaCha20 encryption with nonce and counter
javax.crypto.spec::DESKeySpec|Key material for a DES secret key from raw bytes
javax.crypto.spec::DESedeKeySpec|Key material for a triple DES secret key from raw bytes
javax.crypto.spec::DHGenParameterSpec|Parameters for generating Diffie Hellman parameters
javax.crypto.spec::DHParameterSpec|Diffie Hellman parameters with prime and generator
javax.crypto.spec::DHPrivateKeySpec|Diffie Hellman private key from value and parameters
javax.crypto.spec::DHPublicKeySpec|Diffie Hellman public key from value and parameters
javax.crypto.spec::GCMParameterSpec|Parameters for Galois counter mode with tag length and IV
javax.crypto.spec::IvParameterSpec|Initialization vector parameter for a cipher
javax.crypto.spec::OAEPParameterSpec|Parameters for OAEP padding in RSA encryption
javax.crypto.spec::PBEKeySpec|Password based encryption key material from a password
javax.crypto.spec::PBEParameterSpec|Parameters for password based encryption with salt and iterations
javax.crypto.spec::PSource|Source of the encoding input for OAEP padding
javax.crypto.spec::RC2ParameterSpec|Parameters for RC2 encryption with key size and IV
javax.crypto.spec::RC5ParameterSpec|Parameters for RC5 encryption with rounds and IV
javax.crypto.spec::SecretKeySpec|Secret key constructed from raw key bytes
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        if FORM == "temporal" and "time.temporal::" not in subj:
            continue
        if FORM == "cryptospec" and "crypto.spec::" not in subj:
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
    print(f"gloss80-java-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
