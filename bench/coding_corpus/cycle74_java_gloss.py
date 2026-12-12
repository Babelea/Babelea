#!/usr/bin/env python3
"""Cycle 74 Java util.function + javax.net.ssl class-level purpose
gloss (SPEC 12.74).

Self-authored gloss, same rule as cycles 47-73: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scope, stated: the 43 class-level subjects of
java.util.function and the 41 of javax.net.ssl that carry no
purpose fact yet (mechanical enumeration in cycle74_audit.py).
Nothing outside the named scope is glossed. Sealed fresh23
(8 symptom queries inside the scope) prices it; in-set prices
dilution.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle74_java_gloss.py [all|function|ssl] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / "out-java-std-gloss74" / "facts.tsv"

_GLOSS = """
java.util.function::BiConsumer|Functional interface performing an operation on two inputs returning nothing
java.util.function::BiFunction|Functional interface transforming two input arguments into a result value
java.util.function::BiPredicate|Functional interface testing two inputs against a condition returning boolean
java.util.function::BinaryOperator|Functional interface combining two operands of the same type into one result
java.util.function::BooleanSupplier|Functional interface producing a primitive boolean value with no argument
java.util.function::Consumer|Functional interface performing an operation on one input returning nothing
java.util.function::DoubleBinaryOperator|Functional interface combining two primitive double operands into a double result
java.util.function::DoubleConsumer|Functional interface performing an operation on one primitive double returning nothing
java.util.function::DoubleFunction|Functional interface transforming a primitive double argument into a result value
java.util.function::DoublePredicate|Functional interface testing a primitive double against a condition returning boolean
java.util.function::DoubleSupplier|Functional interface producing a primitive double value with no argument
java.util.function::DoubleToIntFunction|Functional interface converting a primitive double argument into an int result
java.util.function::DoubleToLongFunction|Functional interface converting a primitive double argument into a long result
java.util.function::DoubleUnaryOperator|Functional interface transforming one primitive double operand into a double result
java.util.function::Function|Functional interface transforming one input argument into a result value
java.util.function::IntBinaryOperator|Functional interface combining two primitive int operands into an int result
java.util.function::IntConsumer|Functional interface performing an operation on one primitive int returning nothing
java.util.function::IntFunction|Functional interface transforming a primitive int argument into a result value
java.util.function::IntPredicate|Functional interface testing a primitive int against a condition returning boolean
java.util.function::IntSupplier|Functional interface producing a primitive int value with no argument
java.util.function::IntToDoubleFunction|Functional interface converting a primitive int argument into a double result
java.util.function::IntToLongFunction|Functional interface converting a primitive int argument into a long result
java.util.function::IntUnaryOperator|Functional interface transforming one primitive int operand into an int result
java.util.function::LongBinaryOperator|Functional interface combining two primitive long operands into a long result
java.util.function::LongConsumer|Functional interface performing an operation on one primitive long returning nothing
java.util.function::LongFunction|Functional interface transforming a primitive long argument into a result value
java.util.function::LongPredicate|Functional interface testing a primitive long against a condition returning boolean
java.util.function::LongSupplier|Functional interface producing a primitive long value with no argument
java.util.function::LongToDoubleFunction|Functional interface converting a primitive long argument into a double result
java.util.function::LongToIntFunction|Functional interface converting a primitive long argument into an int result
java.util.function::LongUnaryOperator|Functional interface transforming one primitive long operand into a long result
java.util.function::ObjDoubleConsumer|Functional interface performing an operation on an object and a primitive double
java.util.function::ObjIntConsumer|Functional interface performing an operation on an object and a primitive int
java.util.function::ObjLongConsumer|Functional interface performing an operation on an object and a primitive long
java.util.function::Predicate|Functional interface testing one input against a condition returning boolean
java.util.function::Supplier|Functional interface producing a result value with no argument
java.util.function::ToDoubleBiFunction|Functional interface transforming two inputs into a primitive double result
java.util.function::ToDoubleFunction|Functional interface transforming one input into a primitive double result
java.util.function::ToIntBiFunction|Functional interface transforming two inputs into a primitive int result
java.util.function::ToIntFunction|Functional interface transforming one input into a primitive int result
java.util.function::ToLongBiFunction|Functional interface transforming two inputs into a primitive long result
java.util.function::ToLongFunction|Functional interface transforming one input into a primitive long result
java.util.function::UnaryOperator|Functional interface transforming one operand into a result of the same type
javax.net.ssl::CertPathTrustManagerParameters|Trust manager parameters carrying certification path validation settings
javax.net.ssl::ExtendedSSLSession|SSL session exposing extended handshake and server name information
javax.net.ssl::HandshakeCompletedEvent|Event signalling a TLS handshake finished on a socket
javax.net.ssl::HandshakeCompletedListener|Listener notified when a TLS handshake completes
javax.net.ssl::HostnameVerifier|Verifier checking a hostname matches the peer certificate
javax.net.ssl::HttpsURLConnection|HTTPS connection over TLS with hostname verification
javax.net.ssl::KeyManager|Manager choosing which key and certificate chain to present
javax.net.ssl::KeyManagerFactory|Factory creating key managers from a key store
javax.net.ssl::KeyManagerFactorySpi|Provider interface behind key manager factory creation
javax.net.ssl::KeyStoreBuilderParameters|Parameters building key stores for a manager factory
javax.net.ssl::ManagerFactoryParameters|Marker parameters configuring a manager factory
javax.net.ssl::SNIHostName|Server name indication host name sent in a TLS handshake
javax.net.ssl::SNIMatcher|Matcher testing server name indication values in a handshake
javax.net.ssl::SNIServerName|Abstract server name indication value of a given type
javax.net.ssl::SSLContext|Entry point for a TLS protocol implementation creating sockets and engines
javax.net.ssl::SSLContextSpi|Provider interface behind TLS context implementation
javax.net.ssl::SSLEngine|Non blocking TLS engine encrypting and decrypting byte buffers
javax.net.ssl::SSLEngineResult|Result of an engine wrap or unwrap operation with status
javax.net.ssl::SSLException|Base exception for TLS protocol and handshake failures
javax.net.ssl::SSLHandshakeException|Exception thrown when a TLS handshake fails
javax.net.ssl::SSLKeyException|Exception thrown when a key cannot be used for TLS
javax.net.ssl::SSLParameters|Parameters configuring TLS protocols cipher suites and server names
javax.net.ssl::SSLPeerUnverifiedException|Exception thrown when the peer identity cannot be verified
javax.net.ssl::SSLPermission|Permission controlling TLS configuration operations
javax.net.ssl::SSLProtocolException|Exception thrown when a TLS protocol error occurs
javax.net.ssl::SSLServerSocket|Server socket accepting secure TLS connections
javax.net.ssl::SSLServerSocketFactory|Factory creating secure TLS server sockets
javax.net.ssl::SSLSession|Negotiated TLS session with cipher suite and peer certificates
javax.net.ssl::SSLSessionBindingEvent|Event signalling an object bound to or unbound from a session
javax.net.ssl::SSLSessionBindingListener|Listener notified of session binding and unbinding
javax.net.ssl::SSLSessionContext|Cache of resumable TLS sessions for client or server
javax.net.ssl::SSLSocket|Secure TLS socket with encrypted input and output streams
javax.net.ssl::SSLSocketFactory|Factory creating secure TLS client sockets
javax.net.ssl::StandardConstants|Constants naming standard TLS algorithm and protocol values
javax.net.ssl::TrustManager|Manager deciding whether a peer certificate chain is trusted
javax.net.ssl::TrustManagerFactory|Factory creating trust managers from a key store
javax.net.ssl::TrustManagerFactorySpi|Provider interface behind trust manager factory creation
javax.net.ssl::X509ExtendedKeyManager|X509 key manager with socket and engine aware selection
javax.net.ssl::X509ExtendedTrustManager|X509 trust manager with socket and engine aware checking
javax.net.ssl::X509KeyManager|Key manager choosing X509 certificate chains by key type
javax.net.ssl::X509TrustManager|Trust manager checking X509 certificate chains against issuers
"""

GLOSS = {}
for _line in _GLOSS.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    if SCOPE == "function" and \
            not _subj.startswith("java.util.function::"):
        continue
    if SCOPE == "ssl" and not _subj.startswith("javax.net.ssl::"):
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
    print(f"gloss74-java: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
