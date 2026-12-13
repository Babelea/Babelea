#!/usr/bin/env python3
"""Cycle 76 Java gloss forms (SPEC 12.76).

Self-authored gloss, same rule as cycles 47-75: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).

Forms, each a bounded named scope, nothing outside it glossed:
- util-anchored / conc-anchored / both-anchored: the cycle-71
  java.util (110) and cycle-70 java.util.concurrent (62)
  class-level subjects without a purpose fact, repriced with
  domain-anchored wording against their shared Optional.get
  in-set flip (SPEC 12.70/12.71). Anchoring is a general
  transform of the earlier self-authored wording, mirroring
  the cycle-75 reflect anchored form: every line is anchored
  on the domain adjective (Utility / Concurrent) and generic
  sentence scaffolding ("Exception thrown when ...",
  "Skeleton implementation of a ...", "Utility class of
  static methods ...") is stripped, so bare generic words
  carry less of the match.
- util-compound / conc-compound / both-compound: the anchored
  wording restricted by the general compound-name rule of
  cycle 75 (subjects whose name has two or more capitalised
  parts; single generic English names stay unglossed).
- util-noexc / conc-noexc / both-noexc: the anchored
  wording with exception/error subjects excluded by the
  general name-suffix rule (the exception gloss band matches
  constraint-query vocabulary such as when/empty).
- channels-crypto: java.nio.channels (28) + javax.crypto
  (27) class-level subjects without a purpose fact, plain
  self-authored wording below.

Sealed fresh28 (util), fresh29 (concurrent) and fresh30
(channels/crypto) price the forms; in-set prices dilution.
Transform: read src facts, append one purpose fact per
subject, write out dir. Existing facts byte-unchanged; alias
column copied from the kind fact.

Usage: cycle76_java_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "both-anchored"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss76{FORM}" / "facts.tsv"


def load_prior(fname, prefix):
    """Earlier self-authored wording for one package scope."""
    gloss = {}
    for line in (HERE / fname).read_text().splitlines():
        if line.startswith(prefix) and "|" in line:
            subj, text = line.split("|", 1)
            gloss[subj] = text
    return gloss


_STRIP = [
    ("Exception thrown when ", "exception for "),
    ("Exception thrown for ", "exception for "),
    ("Exception wrapping ", "exception wrapping "),
    ("Error thrown when ", "error for "),
    ("Error thrown to indicate that ", "error for "),
    ("Utility class of static methods ", "static helper methods "),
    ("Utility class ", "static helper "),
    ("Skeleton implementation of a ", "skeleton "),
    ("Skeleton implementation of an ", "skeleton "),
    ("Skeleton list implementation ", "skeleton list "),
    ("Base class ", "base type "),
    ("Abstract ", "abstract "),
    (" implementation of a ", " "),
    (" implementation of an ", " "),
    (" implementation ", " "),
]


def anchored(text, anchor):
    t = text
    for old, new in _STRIP:
        t = t.replace(old, new)
    if t and t[0].isupper() and not t[1:2].isupper():
        t = t[0].lower() + t[1:]
    return f"{anchor} {t}"


def compound_name(subj):
    name = subj.split("::")[-1]
    return len(re.findall(r"[A-Z][a-z0-9]*", name)) >= 2


_CHANNELS_CRYPTO = """
java.nio.channels::AsynchronousByteChannel|Channel for asynchronous byte oriented input and output operations
java.nio.channels::AsynchronousChannel|Channel supporting asynchronous input and output operations
java.nio.channels::AsynchronousChannelGroup|Group of threads sharing asynchronous channel completion handling
java.nio.channels::AsynchronousFileChannel|Channel for asynchronous reading and writing of a file
java.nio.channels::AsynchronousServerSocketChannel|Channel accepting incoming connections asynchronously
java.nio.channels::AsynchronousSocketChannel|Channel for an asynchronous stream oriented socket connection
java.nio.channels::ByteChannel|Channel that reads and writes bytes
java.nio.channels::Channel|Nexus for input and output operations such as a file or socket connection
java.nio.channels::Channels|Utility methods bridging channels with streams readers and writers
java.nio.channels::CompletionHandler|Handler invoked when an asynchronous channel operation completes or fails
java.nio.channels::DatagramChannel|Channel sending and receiving UDP datagram packets
java.nio.channels::FileChannel|Channel reading writing mapping and locking a file with a position
java.nio.channels::FileLock|Lock held on a region of a file through its channel
java.nio.channels::GatheringByteChannel|Channel writing bytes from a sequence of buffers in one operation
java.nio.channels::InterruptibleChannel|Channel that closes when its operating thread is interrupted
java.nio.channels::MembershipKey|Token representing membership of a multicast group on a channel
java.nio.channels::MulticastChannel|Channel joining multicast groups to receive datagram packets
java.nio.channels::NetworkChannel|Channel bound to a network socket address
java.nio.channels::Pipe|Unidirectional pipe with a source channel and a sink channel
java.nio.channels::ReadableByteChannel|Channel that bytes can be read from
java.nio.channels::ScatteringByteChannel|Channel reading bytes into a sequence of buffers in one operation
java.nio.channels::SeekableByteChannel|Byte channel maintaining a position that can be queried and changed
java.nio.channels::SelectableChannel|Channel that can be registered with a selector for readiness
java.nio.channels::SelectionKey|Token representing registration of a channel with a selector
java.nio.channels::Selector|Multiplexer of selectable channels reporting readiness events
java.nio.channels::ServerSocketChannel|Channel listening for incoming stream socket connections
java.nio.channels::SocketChannel|Channel for a stream oriented socket connection
java.nio.channels::WritableByteChannel|Channel that bytes can be written to
javax.crypto::AEADBadTagException|Exception thrown when an authenticated encryption tag fails verification
javax.crypto::BadPaddingException|Exception thrown when decrypted data has invalid padding
javax.crypto::Cipher|Engine encrypting and decrypting data with a cryptographic algorithm
javax.crypto::CipherInputStream|Input stream decrypting or encrypting bytes as they are read
javax.crypto::CipherOutputStream|Output stream encrypting or decrypting bytes as they are written
javax.crypto::CipherSpi|Service provider interface behind cipher implementations
javax.crypto::DecapsulateException|Exception thrown when key decapsulation fails
javax.crypto::EncryptedPrivateKeyInfo|Encrypted private key information in a standard encoded form
javax.crypto::ExemptionMechanism|Mechanism exempting an application from cryptographic strength limits
javax.crypto::ExemptionMechanismException|Exception thrown when an exemption mechanism operation fails
javax.crypto::ExemptionMechanismSpi|Service provider interface behind exemption mechanisms
javax.crypto::IllegalBlockSizeException|Exception thrown when data length does not match the cipher block size
javax.crypto::KEM|Key encapsulation mechanism deriving a shared secret from a key pair
javax.crypto::KEMSpi|Service provider interface behind key encapsulation mechanisms
javax.crypto::KeyAgreement|Protocol where parties derive a shared secret key from key pairs
javax.crypto::KeyAgreementSpi|Service provider interface behind key agreement protocols
javax.crypto::KeyGenerator|Generator of secret keys for a symmetric cryptographic algorithm
javax.crypto::KeyGeneratorSpi|Service provider interface behind secret key generators
javax.crypto::Mac|Engine computing a message authentication code with a secret key
javax.crypto::MacSpi|Service provider interface behind message authentication code engines
javax.crypto::NoSuchPaddingException|Exception thrown when a requested padding scheme is unavailable
javax.crypto::NullCipher|Cipher that leaves data unchanged for testing
javax.crypto::SealedObject|Serializable object encrypted with a cipher for protected storage
javax.crypto::SecretKey|Secret symmetric key used by cryptographic algorithms
javax.crypto::SecretKeyFactory|Factory converting secret key specifications into secret keys
javax.crypto::SecretKeyFactorySpi|Service provider interface behind secret key factories
javax.crypto::ShortBufferException|Exception thrown when an output buffer is too small for the result
"""


def build_gloss():
    if FORM == "channels-crypto":
        gloss = {}
        for line in _CHANNELS_CRYPTO.strip().splitlines():
            subj, text = line.split("|", 1)
            gloss[subj] = text
        return gloss
    util = load_prior("cycle71_java_gloss.py", "java.util::")
    conc = load_prior("cycle70_java_gloss.py",
                      "java.util.concurrent::")
    assert len(util) == 110, len(util)
    assert len(conc) == 62, len(conc)
    gloss = {}
    if FORM.startswith(("util", "both")):
        for subj, text in util.items():
            gloss[subj] = anchored(text, "Utility")
    if FORM.startswith(("conc", "both")):
        for subj, text in conc.items():
            gloss[subj] = anchored(text, "Concurrent")
    if FORM.endswith("compound"):
        gloss = {s: t for s, t in gloss.items()
                 if compound_name(s)}
    if FORM.endswith("noexc"):
        gloss = {s: t for s, t in gloss.items()
                 if not s.split("::")[-1].endswith(
                     ("Exception", "Error"))}
    return gloss


def main() -> None:
    gloss = build_gloss()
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
    print(f"gloss76-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
