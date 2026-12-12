#!/usr/bin/env python3
"""Cycle 60 Java tranche 3 purpose gloss (SPEC 12.60).

Self-authored gloss, same rule as cycles 47/48/57: written from
general Java library knowledge, no external text copied or
consulted. Scope is explicit and bounded -- the tranche cycle 57
left out: java.security core (message digests, secure random,
key pairs and key factories, signatures, key stores, X.509
certificate basics), javax.crypto core (cipher, message
authentication codes, key generation, password-based key
derivation specs), java.text (number/currency/percent
formatting, date formatting and parsing, locale collation,
message formatting, break iteration, unicode normalization),
java.net core (URL/URI remainder, form encoding, host address
resolution, TCP sockets and server sockets, UDP datagrams,
HTTP connections, network interfaces). A java.lang.reflect
tranche (31 entries: methods, fields, constructors, reflective
arrays, modifiers, dynamic proxies) was authored and priced in
the same cycle and rejected: in-set alone reach fell 22/24 ->
18/24 while every other package group priced flat in
ablation, so the reflect entries were removed and this script
generates the adopted bounded form (SPEC 12.60). The rest of
the roughly 12,500 unglossed
subjects (security providers and policy, chrono internals,
foreign, swing, sql, ...) are out of scope this cycle;
coverage claims are limited to the names in PURPOSE below.

Transform: read out-java-std-pregloss60/facts.tsv (the adopted
cycle-57 form, preserved byte-identically), append one
`purpose` fact per PURPOSE subject. Existing facts
byte-unchanged and keep their order.

Usage: cycle60_java_gloss.py [src_facts] [out_dir]
Defaults: out-java-std-pregloss60/facts.tsv ->
out-java-std-gloss60/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
java.security.MessageDigest::getInstance|Creates a digest engine for a named hash algorithm such as SHA-256
java.security.MessageDigest::digest|Finishes the hash computation and returns the fixed-size fingerprint bytes of the input
java.security.MessageDigest::update|Feeds more input bytes into the running hash computation
java.security.MessageDigest::reset|Clears the digest engine so it can hash a new input from scratch
java.security.MessageDigest::isEqual|Compares two digest byte arrays in constant time, for checking a fingerprint without timing leaks
java.security.MessageDigest::getDigestLength|Returns how many bytes the hash fingerprint of this algorithm has
java.security.SecureRandom::nextBytes|Fills a byte array with unpredictable random bytes suitable for keys and security tokens
java.security.SecureRandom::getInstanceStrong|Returns a strong secure random generator that may block waiting for system entropy
java.security.SecureRandom::setSeed|Mixes extra seed material into the secure random generator
java.security.SecureRandom::generateSeed|Returns fresh seed bytes drawn from the system entropy source
java.security.KeyPairGenerator::getInstance|Creates a generator for public and private key pairs of a named algorithm such as RSA or EC
java.security.KeyPairGenerator::initialize|Sets the key size or parameters before generating a key pair
java.security.KeyPairGenerator::generateKeyPair|Generates a fresh public and private key pair
java.security.KeyPair::getPublic|Returns the public key half of a generated key pair
java.security.KeyPair::getPrivate|Returns the private key half of a generated key pair
java.security.KeyFactory::getInstance|Creates a factory that converts between key objects and their encoded or spec forms
java.security.KeyFactory::generatePublic|Builds a public key object from an encoded key specification
java.security.KeyFactory::generatePrivate|Builds a private key object from an encoded key specification
java.security.KeyFactory::getKeySpec|Extracts a specification describing a key, for example its encoded bytes
java.security.Key::getEncoded|Returns the standard encoded byte form of a key, or null if it has none
java.security.Key::getAlgorithm|Returns the name of the algorithm this key belongs to, such as RSA or AES
java.security.Key::getFormat|Returns the name of the encoding format of this key, such as X.509 or PKCS#8
java.security.Signature::getInstance|Creates a signing engine for a named signature algorithm such as SHA256withRSA
java.security.Signature::initSign|Prepares the engine to sign data with a private key
java.security.Signature::initVerify|Prepares the engine to check a signature against a public key
java.security.Signature::update|Feeds data bytes into the signature computation
java.security.Signature::sign|Produces the signature bytes over all data fed in so far
java.security.Signature::verify|Checks whether a signature matches the data fed in and the public key
java.security.KeyStore::getInstance|Creates a key store object of a named type such as PKCS12 for holding keys and certificates
java.security.KeyStore::load|Reads a key store from a stream, unlocking it with its password
java.security.KeyStore::store|Writes the key store to a stream protected by a password
java.security.KeyStore::getKey|Retrieves a private or secret key stored under an alias, unlocked with its password
java.security.KeyStore::getCertificate|Retrieves the certificate stored under an alias
java.security.KeyStore::setKeyEntry|Stores a private key with its certificate chain under an alias, protected by a password
java.security.KeyStore::setCertificateEntry|Stores a trusted certificate under an alias
java.security.KeyStore::aliases|Lists the alias names of all entries in the key store
java.security.KeyStore::containsAlias|Reports whether the key store holds an entry under an alias
java.security.KeyStore::deleteEntry|Removes the entry stored under an alias
java.security.KeyStore::getDefaultType|Returns the default key store type for this platform
java.security.cert.CertificateFactory::getInstance|Creates a factory that parses certificates of a named type such as X.509
java.security.cert.CertificateFactory::generateCertificate|Parses one certificate from its encoded bytes in a stream
java.security.cert.CertificateFactory::generateCertificates|Parses a collection of certificates from a stream
java.security.cert.Certificate::getPublicKey|Returns the public key carried by a certificate
java.security.cert.Certificate::getEncoded|Returns the encoded byte form of a certificate
java.security.cert.Certificate::verify|Checks that a certificate was signed by the given public key
java.security.cert.X509Certificate::getSubjectX500Principal|Returns the distinguished name of the party the certificate was issued to
java.security.cert.X509Certificate::getIssuerX500Principal|Returns the distinguished name of the authority that issued the certificate
java.security.cert.X509Certificate::getNotAfter|Returns the date after which the certificate is no longer valid
java.security.cert.X509Certificate::getNotBefore|Returns the date before which the certificate is not yet valid
java.security.cert.X509Certificate::checkValidity|Throws if the certificate is expired or not yet valid at the given date
java.security.cert.X509Certificate::getSerialNumber|Returns the serial number the issuer assigned to the certificate
java.security.spec.PKCS8EncodedKeySpec::getEncoded|Returns the PKCS#8 encoded bytes of a private key specification
java.security.spec.X509EncodedKeySpec::getEncoded|Returns the X.509 encoded bytes of a public key specification
javax.crypto.Cipher::getInstance|Creates a cipher for a named transformation such as AES/GCM/NoPadding
javax.crypto.Cipher::init|Prepares the cipher for encryption or decryption with a key and parameters such as an IV
javax.crypto.Cipher::update|Encrypts or decrypts a chunk of data, returning any completed output blocks
javax.crypto.Cipher::doFinal|Encrypts or decrypts the final chunk including padding and returns the resulting bytes
javax.crypto.Cipher::updateAAD|Feeds additional authenticated data that is checked but not encrypted, for AEAD modes such as GCM
javax.crypto.Cipher::getIV|Returns the initialization vector the cipher was set up with
javax.crypto.Cipher::wrap|Encrypts a key with this cipher so it can be stored or transported safely
javax.crypto.Cipher::unwrap|Decrypts a wrapped key back into a key object
javax.crypto.Mac::getInstance|Creates a message authentication code engine for a named algorithm such as HmacSHA256
javax.crypto.Mac::init|Prepares the authentication code engine with a secret key
javax.crypto.Mac::update|Feeds data bytes into the authentication code computation
javax.crypto.Mac::doFinal|Finishes and returns the authentication tag bytes over the data fed in
javax.crypto.Mac::reset|Clears the authentication code engine for reuse with the same key
javax.crypto.KeyGenerator::getInstance|Creates a generator for secret keys of a named algorithm such as AES
javax.crypto.KeyGenerator::init|Sets the key size or randomness source before generating a secret key
javax.crypto.KeyGenerator::generateKey|Generates a fresh random secret key
javax.crypto.SecretKeyFactory::getInstance|Creates a factory that derives secret keys, for example from passwords with PBKDF2
javax.crypto.SecretKeyFactory::generateSecret|Derives a secret key from a specification such as a password and salt
javax.crypto.spec.SecretKeySpec::getEncoded|Returns the raw key bytes held by this secret key specification
javax.crypto.spec.IvParameterSpec::getIV|Returns the initialization vector bytes held by this parameter specification
javax.crypto.spec.GCMParameterSpec::getIV|Returns the initialization vector for the GCM authenticated encryption mode
java.text.NumberFormat::getInstance|Returns a general number formatter for a locale, with grouping separators
java.text.NumberFormat::getCurrencyInstance|Returns a formatter that prints money amounts with the currency symbol and grouping of a locale
java.text.NumberFormat::getPercentInstance|Returns a formatter that prints fractions as percentages for a locale
java.text.NumberFormat::getIntegerInstance|Returns a formatter that prints whole numbers with locale grouping
java.text.NumberFormat::format|Formats a number as locale-specific text
java.text.NumberFormat::parse|Parses locale-formatted number text back into a number
java.text.NumberFormat::setMaximumFractionDigits|Limits how many digits after the decimal point the formatter prints
java.text.NumberFormat::setMinimumFractionDigits|Sets the fewest digits after the decimal point the formatter prints, padding with zeros
java.text.NumberFormat::setGroupingUsed|Turns thousands grouping separators in formatted numbers on or off
java.text.DecimalFormat::applyPattern|Sets the pattern controlling digits, grouping and decimal point in formatted numbers
java.text.DecimalFormat::format|Formats a number according to this decimal pattern
java.text.DecimalFormat::parse|Parses text formatted with this decimal pattern back into a number
java.text.DateFormat::getDateInstance|Returns a formatter for dates in a locale style such as short or long
java.text.DateFormat::getTimeInstance|Returns a formatter for times of day in a locale style
java.text.DateFormat::getDateTimeInstance|Returns a formatter for combined date and time in a locale style
java.text.DateFormat::format|Formats a date as locale-specific text
java.text.DateFormat::parse|Parses locale-formatted date text back into a date
java.text.SimpleDateFormat::applyPattern|Sets the pattern of letters such as yyyy-MM-dd used to format and parse dates
java.text.SimpleDateFormat::format|Formats a date according to this pattern
java.text.SimpleDateFormat::parse|Parses date text according to this pattern
java.text.DateFormat::setLenient|Controls whether parsing accepts out-of-range values such as month 13 by rolling over
java.text.Collator::getInstance|Returns a string comparator following the sorting rules of a locale
java.text.Collator::compare|Compares two strings in locale ordering, where accented letters sort near their base letters
java.text.Collator::setStrength|Sets how much difference matters in collation, from base letters only to exact accents and case
java.text.Collator::getCollationKey|Builds a comparable key so many strings can be sorted by locale order repeatedly
java.text.MessageFormat::format|Builds a message by substituting arguments into numbered placeholders in a pattern
java.text.MessageFormat::parse|Extracts the argument values back out of a message built from a pattern
java.text.BreakIterator::getWordInstance|Returns an iterator over word boundaries in text for a locale
java.text.BreakIterator::getSentenceInstance|Returns an iterator over sentence boundaries in text for a locale
java.text.BreakIterator::next|Moves to the next text boundary and returns its index
java.text.Normalizer::normalize|Rewrites unicode text into a standard normalization form, composing or decomposing accented characters
java.text.Normalizer::isNormalized|Reports whether unicode text is already in the given normalization form
java.net.URLEncoder::encode|Percent-encodes a value for an HTML form or query string, turning spaces into plus signs
java.net.URLDecoder::decode|Decodes a form-encoded string, turning plus signs and percent escapes back into text
java.net.URI::resolve|Resolves a relative URI against this base URI to an absolute one
java.net.URI::relativize|Expresses another URI relative to this one when possible
java.net.URI::getHost|Returns the host name part of a URI
java.net.URI::getPath|Returns the path part of a URI
java.net.URI::getQuery|Returns the query part of a URI
java.net.URI::toURL|Converts a URI into a URL object that can open connections
java.net.URL::openConnection|Opens a connection to the resource this URL points at
java.net.URL::getHost|Returns the host name part of a URL
java.net.URL::getPort|Returns the explicit port part of a URL, or -1 if none was given
java.net.URL::getPath|Returns the path part of a URL
java.net.URL::getQuery|Returns the query part of a URL
java.net.InetAddress::getByName|Resolves a host name to its IP address through DNS
java.net.InetAddress::getAllByName|Resolves a host name to all of its IP addresses
java.net.InetAddress::getLocalHost|Returns the IP address of the local machine
java.net.InetAddress::getHostAddress|Returns the textual IP address such as 192.168.0.1
java.net.InetAddress::getHostName|Returns the host name for an IP address, resolving it if needed
java.net.InetAddress::isReachable|Tests whether an address answers within a timeout, like a ping
java.net.InetAddress::getLoopbackAddress|Returns the loopback address that always refers to the local machine
java.net.Socket::connect|Connects this socket to a remote host and port, optionally with a timeout
java.net.Socket::getInputStream|Returns the stream for reading bytes sent by the peer over the socket
java.net.Socket::getOutputStream|Returns the stream for writing bytes to the peer over the socket
java.net.Socket::close|Closes the socket and its streams
java.net.Socket::setSoTimeout|Sets how long socket reads block before timing out
java.net.Socket::setTcpNoDelay|Disables Nagle buffering so small writes go out immediately
java.net.Socket::getRemoteSocketAddress|Returns the address and port of the peer this socket is connected to
java.net.Socket::shutdownOutput|Half-closes the socket so the peer sees end of input while reading can continue
java.net.ServerSocket::accept|Waits for and picks up the next incoming TCP client connection, returning a socket for it
java.net.ServerSocket::bind|Binds the server socket to a local address and port so it can accept connections
java.net.ServerSocket::close|Closes the server socket so it stops accepting connections
java.net.ServerSocket::setSoTimeout|Sets how long accept blocks before timing out
java.net.ServerSocket::getLocalPort|Returns the port this server socket is listening on
java.net.DatagramSocket::send|Sends a UDP datagram packet to its destination address and port
java.net.DatagramSocket::receive|Waits for and receives the next UDP datagram packet
java.net.DatagramSocket::connect|Fixes the peer address so datagrams are only exchanged with that endpoint
java.net.DatagramSocket::close|Closes the UDP socket
java.net.DatagramPacket::getData|Returns the byte buffer holding a datagram payload
java.net.DatagramPacket::getLength|Returns how many payload bytes a received datagram holds
java.net.DatagramPacket::getAddress|Returns the sender address of a received datagram
java.net.DatagramPacket::getPort|Returns the sender port of a received datagram
java.net.HttpURLConnection::getResponseCode|Returns the HTTP status code of the response, such as 200 or 404
java.net.HttpURLConnection::setRequestMethod|Sets the HTTP method such as GET or POST for the connection
java.net.URLConnection::setRequestProperty|Sets a request header on the HTTP connection
java.net.HttpURLConnection::getHeaderField|Returns the value of a named response header
java.net.URLConnection::setConnectTimeout|Sets how long establishing the HTTP connection may take before timing out
java.net.URLConnection::setReadTimeout|Sets how long waiting for response data may take before timing out
java.net.URLConnection::getInputStream|Returns the stream for reading the response body of a connection
java.net.URLConnection::getOutputStream|Returns the stream for writing a request body to a connection
java.net.URLConnection::setDoOutput|Marks the connection as one that will send a request body
java.net.NetworkInterface::getNetworkInterfaces|Lists the network interfaces of the local machine
java.net.NetworkInterface::getInetAddresses|Lists the IP addresses assigned to a network interface
java.net.NetworkInterface::getHardwareAddress|Returns the MAC address bytes of a network interface
java.net.NetworkInterface::isUp|Reports whether a network interface is up and running
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-java-std-pregloss60" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std-gloss60"
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    subjects = {}
    glossed = set()
    for kind, title, stmt, aliases in rows:
        subj = stmt.split(" ", 1)[0]
        subjects.setdefault(subj, (title, aliases))
        if kind == "purpose":
            glossed.add(subj)
    missing = [s for s in PURPOSE if s not in subjects]
    if missing:
        raise SystemExit(f"gloss subjects absent from patch: {missing}")
    dup = [s for s in PURPOSE if s in glossed]
    if dup:
        raise SystemExit(f"gloss subjects already glossed: {dup}")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "facts.tsv", "w") as f:
        for row in rows:
            f.write("\t".join(row) + "\n")
        for subj, gloss in PURPOSE.items():
            title, aliases = subjects[subj]
            f.write("\t".join(
                ("purpose", title, f"{subj} purpose: {gloss}.", aliases)) + "\n")
    print(f"base={len(rows)} gloss={len(PURPOSE)} total={len(rows)+len(PURPOSE)}")


if __name__ == "__main__":
    main()
