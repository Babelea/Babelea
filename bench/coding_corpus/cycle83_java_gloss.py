#!/usr/bin/env python3
"""Cycle 83 Java gloss (SPEC 12.83). Self-authored, no external
text copied or consulted (OpenJDK prose held). Bounded scope:
class-level subjects without purpose in java.time.format (8) +
javax.security.auth (8) + java.nio.charset (7) + java.util.jar
(7) + javax.security.cert (7) + java.lang.ref (6) = 43.
Sealed fresh44 prices it; in-set prices dilution.
Usage: cycle83_java_gloss.py [form] [src_facts] [out_dir]
Forms: all, or package substrings (format/auth/charset/jar/cert/ref).
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-java-std-gloss83{FORM}" / "facts.tsv"

_GLOSS = """
java.time.format::DateTimeFormatter|Formatter that prints and parses date time values with a pattern
java.time.format::DateTimeFormatterBuilder|Builder that assembles a date time formatter from fields and patterns
java.time.format::DateTimeParseException|Exception when text cannot be parsed as a date time
java.time.format::DecimalStyle|Locale specific decimal point sign and digit characters for numbers
java.time.format::FormatStyle|Enumeration of short medium long and full date time format styles
java.time.format::ResolverStyle|Enumeration controlling strict smart or lenient date field resolution
java.time.format::SignStyle|Enumeration controlling when a numeric sign is printed
java.time.format::TextStyle|Enumeration of full short and narrow text styles for names
javax.security.auth::AuthPermission|Permission controlling access to authentication operations
javax.security.auth::DestroyFailedException|Exception when destroying a credential fails
javax.security.auth::Destroyable|Interface for credentials that can be destroyed to clear secrets
javax.security.auth::PrivateCredentialPermission|Permission controlling access to private credentials of a subject
javax.security.auth::RefreshFailedException|Exception when refreshing a credential fails
javax.security.auth::Refreshable|Interface for credentials that can be refreshed before expiry
javax.security.auth::Subject|Authenticated user or service with principals and credentials
javax.security.auth::SubjectDomainCombiner|Combiner that adds subject principals to an access control context
java.nio.charset::Charset|Named mapping between bytes and characters for a character encoding
java.nio.charset::CoderMalfunctionError|Error when an encoder or decoder fails unexpectedly
java.nio.charset::CoderResult|Result state of an encoding or decoding operation
java.nio.charset::CodingErrorAction|Action taken on malformed input or unmappable characters
java.nio.charset::MalformedInputException|Exception when input bytes are not valid for a charset
java.nio.charset::StandardCharsets|Constants for standard character encodings such as UTF-8
java.nio.charset::UnmappableCharacterException|Exception when a character cannot be encoded in a charset
java.util.jar::Attributes|Name value attributes stored in a jar manifest
java.util.jar::JarEntry|Entry representing one file inside a jar archive
java.util.jar::JarException|Exception for errors reading or writing a jar archive
java.util.jar::JarFile|Reader for entries and manifest of a jar archive file
java.util.jar::JarInputStream|Stream reading jar archive entries sequentially
java.util.jar::JarOutputStream|Stream writing jar archive entries and manifest
java.util.jar::Manifest|Manifest metadata describing a jar archive and its entries
javax.security.cert::Certificate|Deprecated certificate abstraction for public key identity
javax.security.cert::CertificateEncodingException|Exception when a certificate cannot be encoded
javax.security.cert::CertificateException|Base exception for certificate errors
javax.security.cert::CertificateExpiredException|Exception when a certificate has expired
javax.security.cert::CertificateNotYetValidException|Exception when a certificate is not yet valid
javax.security.cert::CertificateParsingException|Exception when a certificate cannot be parsed
javax.security.cert::X509Certificate|Deprecated X509 certificate with subject issuer and public key
java.lang.ref::Cleaner|Registry running cleanup actions when objects become phantom reachable
java.lang.ref::PhantomReference|Reference enqueued after finalization for cleanup of unreachable objects
java.lang.ref::Reference|Base class for reference objects with a referent and queue
java.lang.ref::ReferenceQueue|Queue receiving references whose referents were collected
java.lang.ref::SoftReference|Reference cleared only under memory pressure for caches
java.lang.ref::WeakReference|Reference that does not prevent garbage collection of its referent
"""

def main():
    pkg = {"format": "time.format::", "auth": "security.auth::",
           "charset": "nio.charset::", "jar": "util.jar::",
           "cert": "security.cert::", "ref": "lang.ref::"}
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        if FORM != "all":
            keys = [k for k in pkg if k in FORM]
            if not any(pkg[k] in subj for k in keys):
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
    print(f"gloss83-java-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
