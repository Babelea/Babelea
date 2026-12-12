#!/usr/bin/env python3
"""Cycle 72 Java security/net class-level purpose gloss (SPEC 12.72).

Self-authored gloss, same rule as cycles 47-71: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scope, stated: the 76 class-level subjects of
java.security and the 64 of java.net that carry no purpose fact
yet (mechanical enumeration in cycle72_audit.py). Nothing
outside the named scope is glossed. Sealed fresh20 (8 symptom
queries inside the scope) prices it; in-set prices dilution.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle72_java_gloss.py [all|security|net] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / "out-java-std-gloss72" / "facts.tsv"

_GLOSS = """
java.security::AccessControlContext|Snapshot of protection domains used to decide whether a permission is granted
java.security::AccessControlException|Exception thrown when a requested access or permission is denied
java.security::AccessController|Legacy entry point for privileged actions and permission checks
java.security::AlgorithmConstraints|Rules restricting which cryptographic algorithms and key sizes are allowed
java.security::AlgorithmParameterGenerator|Generator creating parameters for a cryptographic algorithm such as Diffie Hellman
java.security::AlgorithmParameterGeneratorSpi|Provider interface behind algorithm parameter generation
java.security::AlgorithmParameters|Encoded parameters of a cryptographic algorithm that can be stored and reloaded
java.security::AlgorithmParametersSpi|Provider interface behind algorithm parameter encoding
java.security::AllPermission|Permission granting every permission without restriction
java.security::AuthProvider|Security provider that also supports login and logout operations
java.security::BasicPermission|Base class for named permissions without actions
java.security::Certificate|Legacy identity certificate binding a public key to a principal
java.security::CodeSigner|Signer of code together with the timestamp of signing
java.security::CodeSource|Location and signers from which a class was loaded
java.security::CryptoPrimitive|Kind of cryptographic operation such as message digest or key agreement
java.security::DigestException|Exception thrown when a message digest operation fails
java.security::DigestInputStream|Input stream updating a message digest as bytes are read through it
java.security::DigestOutputStream|Output stream updating a message digest as bytes are written through it
java.security::DomainCombiner|Combiner merging protection domains for an access control context
java.security::DomainLoadStoreParameter|Keystore parameter selecting a domain of keystores to load or store
java.security::DrbgParameters|Parameters configuring a deterministic random bit generator instantiation
java.security::GeneralSecurityException|Base exception for security related failures such as bad keys or algorithms
java.security::Guard|Object protecting access to another object by checking permission
java.security::GuardedObject|Object whose access is guarded by a permission check
java.security::Identity|Legacy named identity with public keys and certificates
java.security::IdentityScope|Legacy scope managing a set of identities
java.security::InvalidAlgorithmParameterException|Exception thrown when algorithm parameters are invalid or inappropriate
java.security::InvalidKeyException|Exception thrown when a key is invalid for the requested operation
java.security::InvalidParameterException|Exception thrown when a parameter value is invalid
java.security::Key|Cryptographic key with an algorithm name format and encoded form
java.security::KeyException|Base exception for key related failures
java.security::KeyFactory|Factory converting between key specifications and key objects
java.security::KeyFactorySpi|Provider interface behind key factory conversion
java.security::KeyManagementException|Exception thrown when key management operations fail
java.security::KeyPair|Pair of a public key and its matching private key
java.security::KeyPairGenerator|Generator creating a public and private key pair for asymmetric cryptography
java.security::KeyPairGeneratorSpi|Provider interface behind key pair generation
java.security::KeyRep|Serialized representation of a key for safe transport
java.security::KeyStore|Repository of cryptographic keys and trusted certificates protected by a password
java.security::KeyStoreException|Exception thrown when keystore operations fail
java.security::KeyStoreSpi|Provider interface behind keystore storage
java.security::MessageDigest|Engine computing a cryptographic hash digest such as SHA-256 of input bytes
java.security::MessageDigestSpi|Provider interface behind message digest computation
java.security::NoSuchAlgorithmException|Exception thrown when a requested cryptographic algorithm is not available
java.security::NoSuchProviderException|Exception thrown when a named security provider is not installed
java.security::PKCS12Attribute|Attribute entry stored inside a PKCS12 keystore
java.security::Permission|Abstract access right to a resource that can be checked and implied
java.security::PermissionCollection|Collection of permission objects of one type
java.security::Permissions|Heterogeneous collection of permissions grouped by type
java.security::Policy|System policy deciding which permissions code sources are granted
java.security::PolicySpi|Provider interface behind security policy decisions
java.security::Principal|Identity of an entity such as a user or a certificate subject
java.security::PrivateKey|Private half of an asymmetric key pair kept secret for signing and decryption
java.security::PrivilegedAction|Action run with privileges enabled inside a privileged block
java.security::PrivilegedActionException|Exception wrapping a checked exception from a privileged action
java.security::PrivilegedExceptionAction|Privileged action that may throw a checked exception
java.security::ProtectionDomain|Domain grouping code source permissions and class loader for access checks
java.security::Provider|Security provider supplying implementations of cryptographic services
java.security::ProviderException|Runtime exception thrown when a security provider fails internally
java.security::PublicKey|Public half of an asymmetric key pair shared for verification and encryption
java.security::SecureClassLoader|Class loader defining classes with an associated protection domain
java.security::SecureRandom|Generator of cryptographically strong random numbers for keys and tokens
java.security::SecureRandomParameters|Parameters configuring a secure random generator instance
java.security::SecureRandomSpi|Provider interface behind secure random generation
java.security::Security|Central registry of security providers and their properties
java.security::SecurityPermission|Permission controlling access to security configuration operations
java.security::Signature|Engine creating and verifying digital signatures over data with a key pair
java.security::SignatureException|Exception thrown when signing or verification fails
java.security::SignatureSpi|Provider interface behind digital signature operations
java.security::SignedObject|Serialized object signed so tampering can be detected
java.security::Signer|Legacy identity able to sign data with a private key
java.security::Timestamp|Trusted timestamp proving when a signature was created
java.security::URIParameter|Parameter carrying a URI that configures an algorithm or keystore
java.security::UnrecoverableEntryException|Exception thrown when a keystore entry cannot be recovered
java.security::UnrecoverableKeyException|Exception thrown when a key cannot be recovered from a keystore
java.security::UnresolvedPermission|Placeholder permission whose class was not available when granted
java.net::Authenticator|Callback supplying user name and password when a server requests authentication
java.net::BindException|Exception thrown when binding a socket to a local address or port fails
java.net::CacheRequest|Request object writing a response into the response cache
java.net::CacheResponse|Cached response read back from the response cache
java.net::ConnectException|Exception thrown when connecting a socket to a remote address is refused
java.net::ContentHandler|Handler converting a stream of a content type into an object
java.net::ContentHandlerFactory|Factory creating content handlers for MIME types
java.net::CookieHandler|Handler storing and sending HTTP cookies for URL connections
java.net::CookieManager|Cookie handler managing a cookie store with a cookie policy
java.net::CookiePolicy|Policy deciding which cookies may be accepted and stored
java.net::CookieStore|Store holding HTTP cookies keyed by URI
java.net::DatagramPacket|Packet of data sent or received over a datagram UDP socket
java.net::DatagramSocket|Socket sending and receiving connectionless datagram UDP packets
java.net::DatagramSocketImpl|Provider implementation behind datagram socket operations
java.net::DatagramSocketImplFactory|Factory creating datagram socket implementations
java.net::FileNameMap|Mapping from file names to MIME content types by extension
java.net::HttpCookie|HTTP cookie with name value domain path and expiry attributes
java.net::HttpRetryException|Exception thrown when an HTTP request must be retried but cannot be resent
java.net::HttpURLConnection|URL connection speaking HTTP with methods headers and status codes
java.net::IDN|Converter between unicode domain names and punycode ASCII form
java.net::Inet4Address|IPv4 internet protocol address of four bytes
java.net::Inet6Address|IPv6 internet protocol address of sixteen bytes
java.net::InetAddress|IP address representing a host resolved from a host name
java.net::InetSocketAddress|Socket address combining an IP address and a port number
java.net::InterfaceAddress|Address assigned to a network interface with its broadcast address
java.net::JarURLConnection|URL connection reading entries from a jar archive file
java.net::MalformedURLException|Exception thrown when a URL string has an unknown protocol or bad syntax
java.net::MulticastSocket|Datagram socket joining multicast groups to receive group packets
java.net::NetPermission|Permission controlling network operations such as setting socket factories
java.net::NetworkInterface|Network interface of the machine with its addresses and hardware address
java.net::NoRouteToHostException|Exception thrown when no route to a remote host can be reached
java.net::PasswordAuthentication|User name and password pair supplied for authentication
java.net::PortUnreachableException|Exception thrown when an ICMP port unreachable message arrives for a datagram
java.net::ProtocolException|Exception thrown when a protocol error occurs such as a bad HTTP method
java.net::ProtocolFamily|Family of communication protocols such as internet or unix domain
java.net::Proxy|Proxy server setting through which connections are routed
java.net::ProxySelector|Selector choosing which proxy to use for a given URI
java.net::ResponseCache|Cache storing URL connection responses for reuse
java.net::SecureCacheResponse|Cached response carrying the security attributes of its origin
java.net::ServerSocket|Socket listening on a port and accepting incoming TCP client connections
java.net::Socket|Client socket endpoint of a TCP connection for reading and writing streams
java.net::SocketAddress|Abstract address to which a socket can be bound or connected
java.net::SocketException|Exception thrown when a socket operation fails
java.net::SocketImpl|Provider implementation behind stream socket operations
java.net::SocketImplFactory|Factory creating socket implementations
java.net::SocketOption|Named socket option that can be set and queried on a channel
java.net::SocketOptions|Legacy interface of socket option constants
java.net::SocketPermission|Permission controlling socket connect listen accept and resolve operations
java.net::SocketTimeoutException|Exception thrown when a socket read or accept operation times out
java.net::StandardProtocolFamily|Standard protocol families for internet and unix domain sockets
java.net::StandardSocketOptions|Standard socket options such as reuse address and keep alive
java.net::URI|Uniform resource identifier parsed into scheme authority path and query parts
java.net::URISyntaxException|Exception thrown when a URI string violates URI syntax
java.net::URL|Uniform resource locator pointing at a resource that can be opened as a stream
java.net::URLClassLoader|Class loader loading classes and resources from URLs and jar files
java.net::URLConnection|Connection to a resource named by a URL for reading and writing
java.net::URLDecoder|Decoder converting HTML form encoded text back to plain text
java.net::URLEncoder|Encoder converting text to HTML form encoding percent-encoding special characters
java.net::URLPermission|Permission controlling access to a URL with a request method and headers
java.net::URLStreamHandler|Handler opening connections for one URL protocol such as http or file
java.net::URLStreamHandlerFactory|Factory creating stream handlers for URL protocols
java.net::UnixDomainSocketAddress|Socket address naming a unix domain socket by filesystem path
java.net::UnknownHostException|Exception thrown when a host name cannot be resolved to an IP address
java.net::UnknownServiceException|Exception thrown when a URL connection does not support the requested service
"""

GLOSS = {}
for _line in _GLOSS.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    if SCOPE == "security" and not _subj.startswith("java.security::"):
        continue
    if SCOPE == "net" and not _subj.startswith("java.net::"):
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
    print(f"gloss72-java: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
