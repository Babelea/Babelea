#!/usr/bin/env python3
"""Cycle 73 Java security.cert/nio.file class-level purpose gloss
(SPEC 12.73).

Self-authored gloss, same rule as cycles 47-72: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scope, stated: the 49 class-level subjects of
java.security.cert and the 44 of java.nio.file that carry no
purpose fact yet (mechanical enumeration in cycle73_audit.py).
Nothing outside the named scope is glossed. Sealed fresh21
(8 symptom queries inside the scope) prices it; in-set prices
dilution.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle73_java_gloss.py [all|cert|nio] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / "out-java-std-gloss73" / "facts.tsv"

_GLOSS = """
java.security.cert::CRL|Certificate revocation list naming certificates revoked before expiry
java.security.cert::CRLException|Exception thrown when a certificate revocation list operation fails
java.security.cert::CRLReason|Reason a certificate was revoked such as key compromise or cessation
java.security.cert::CRLSelector|Selector criteria choosing which revocation lists match a query
java.security.cert::CertPath|Ordered chain of certificates from end entity to trust anchor
java.security.cert::CertPathBuilder|Builder constructing a certification path to a trust anchor
java.security.cert::CertPathBuilderException|Exception thrown when certification path building fails
java.security.cert::CertPathBuilderResult|Result of certification path building with the built path
java.security.cert::CertPathBuilderSpi|Provider interface behind certification path building
java.security.cert::CertPathChecker|Checker verifying one aspect of each certificate in a path
java.security.cert::CertPathParameters|Parameters configuring certification path building or validation
java.security.cert::CertPathValidator|Validator verifying a certification path chain against trust anchors
java.security.cert::CertPathValidatorException|Exception thrown when certification path validation fails
java.security.cert::CertPathValidatorResult|Result of certification path validation with policy tree
java.security.cert::CertPathValidatorSpi|Provider interface behind certification path validation
java.security.cert::CertSelector|Selector criteria choosing which certificates match a query
java.security.cert::CertStore|Repository retrieving certificates and revocation lists by selector
java.security.cert::CertStoreException|Exception thrown when certificate store retrieval fails
java.security.cert::CertStoreParameters|Parameters configuring a certificate store instance
java.security.cert::CertStoreSpi|Provider interface behind certificate store retrieval
java.security.cert::Certificate|Public key certificate binding an identity to a public key
java.security.cert::CertificateEncodingException|Exception thrown when encoding a certificate fails
java.security.cert::CertificateException|Base exception for certificate parsing and handling failures
java.security.cert::CertificateExpiredException|Exception thrown when a certificate validity period has ended
java.security.cert::CertificateFactory|Factory parsing X.509 certificates and revocation lists from encoded data
java.security.cert::CertificateFactorySpi|Provider interface behind certificate parsing
java.security.cert::CertificateNotYetValidException|Exception thrown when a certificate validity period has not begun
java.security.cert::CertificateParsingException|Exception thrown when parsing certificate contents fails
java.security.cert::CertificateRevokedException|Exception thrown when a certificate appears on a revocation list
java.security.cert::CollectionCertStoreParameters|Certificate store parameters backed by an in memory collection
java.security.cert::Extension|Named X.509 extension value carried in a certificate or revocation list
java.security.cert::LDAPCertStoreParameters|Certificate store parameters naming an LDAP directory server
java.security.cert::PKIXBuilderParameters|PKIX parameters for certification path building with trust anchors
java.security.cert::PKIXCertPathBuilderResult|PKIX path building result with trust anchor and policy tree
java.security.cert::PKIXCertPathChecker|Additional PKIX checker run during certification path validation
java.security.cert::PKIXCertPathValidatorResult|PKIX validation result with trust anchor policy tree and subject public key
java.security.cert::PKIXParameters|PKIX validation parameters with trust anchors and revocation settings
java.security.cert::PKIXReason|PKIX reason code why certification path validation failed
java.security.cert::PKIXRevocationChecker|PKIX checker verifying certificate revocation status via OCSP or revocation lists
java.security.cert::PolicyNode|Node of the valid policy tree built during path validation
java.security.cert::PolicyQualifierInfo|Qualifier information attached to a certificate policy identifier
java.security.cert::TrustAnchor|Trusted root certificate or public key anchoring path validation
java.security.cert::URICertStoreParameters|Certificate store parameters naming a URI to fetch from
java.security.cert::X509CRL|X.509 certificate revocation list of revoked certificate entries
java.security.cert::X509CRLEntry|Single revoked certificate entry inside a revocation list
java.security.cert::X509CRLSelector|Selector criteria matching X.509 revocation lists by issuer
java.security.cert::X509CertSelector|Selector criteria matching X.509 certificates by subject issuer and key usage
java.security.cert::X509Certificate|X.509 public key certificate with subject issuer validity and extensions
java.security.cert::X509Extension|Interface exposing X.509 extension values by object identifier
java.nio.file::AccessDeniedException|Exception thrown when file access is denied by permissions
java.nio.file::AccessMode|Access mode checked for a file such as read write or execute
java.nio.file::AtomicMoveNotSupportedException|Exception thrown when an atomic file move is not supported
java.nio.file::ClosedDirectoryStreamException|Exception thrown when iterating a closed directory stream
java.nio.file::ClosedFileSystemException|Exception thrown when using a closed file system
java.nio.file::ClosedWatchServiceException|Exception thrown when using a closed watch service
java.nio.file::CopyOption|Option controlling how a file copy or move is performed
java.nio.file::DirectoryIteratorException|Exception wrapping an IO failure while iterating a directory
java.nio.file::DirectoryNotEmptyException|Exception thrown when deleting a directory that still has entries
java.nio.file::DirectoryStream|Iterable stream over the entries of a directory
java.nio.file::FileAlreadyExistsException|Exception thrown when creating a file that already exists
java.nio.file::FileStore|Storage volume holding files with space and type information
java.nio.file::FileSystem|File system providing paths file stores and watch services
java.nio.file::FileSystemAlreadyExistsException|Exception thrown when creating an already open file system
java.nio.file::FileSystemException|Base exception for file system operation failures with file names
java.nio.file::FileSystemLoopException|Exception thrown when a symbolic link loop is detected
java.nio.file::FileSystemNotFoundException|Exception thrown when a named file system does not exist
java.nio.file::FileSystems|Factory locating the default and installed file system providers
java.nio.file::FileVisitOption|Option controlling file tree walking such as following symbolic links
java.nio.file::FileVisitResult|Result controlling whether file tree walking continues or skips a subtree
java.nio.file::FileVisitor|Visitor receiving callbacks while walking a file tree
java.nio.file::Files|Utility class for copying moving reading writing and inspecting files
java.nio.file::InvalidPathException|Exception thrown when a path string cannot be converted to a path
java.nio.file::LinkOption|Option controlling whether symbolic links are followed
java.nio.file::LinkPermission|Permission controlling symbolic link creation operations
java.nio.file::NoSuchFileException|Exception thrown when a file does not exist at the given path
java.nio.file::NotDirectoryException|Exception thrown when a path expected to be a directory is not one
java.nio.file::NotLinkException|Exception thrown when a path expected to be a symbolic link is not one
java.nio.file::OpenOption|Option controlling how a file is opened for reading or writing
java.nio.file::Path|File or directory location in a file system with name elements
java.nio.file::PathMatcher|Matcher testing whether a path matches a glob or regex pattern
java.nio.file::Paths|Factory converting strings and URIs to path objects
java.nio.file::ProviderMismatchException|Exception thrown when a path belongs to a different file system provider
java.nio.file::ProviderNotFoundException|Exception thrown when no provider is installed for a URI scheme
java.nio.file::ReadOnlyFileSystemException|Exception thrown when modifying a read only file system
java.nio.file::SecureDirectoryStream|Directory stream with operations relative to an open directory handle
java.nio.file::SimpleFileVisitor|File visitor base class with default continue behaviour
java.nio.file::StandardCopyOption|Standard copy options such as replace existing and atomic move
java.nio.file::StandardOpenOption|Standard open options such as create append truncate and write
java.nio.file::StandardWatchEventKinds|Standard watch event kinds for entry creation modification and deletion
java.nio.file::WatchEvent|Event reporting a change to a watched directory entry
java.nio.file::WatchKey|Token representing a watch registration that signals queued events
java.nio.file::WatchService|Service watching directories for file creation modification and deletion events
java.nio.file::Watchable|Object that can be registered with a watch service
"""

GLOSS = {}
for _line in _GLOSS.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    if SCOPE == "cert" and not _subj.startswith("java.security.cert::"):
        continue
    if SCOPE == "nio" and not _subj.startswith("java.nio.file::"):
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
    print(f"gloss73-java: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
