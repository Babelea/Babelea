#!/usr/bin/env python3
"""Cycle 66 Python ssl/http recovered-enum purpose gloss
(SPEC 12.66).

Self-authored gloss, same rule as cycles 47-49/57-65: written
from general library knowledge, no external text copied or
consulted. Bounded scope, stated: exactly the 143 cycle-65
recovered enum members of http.HTTPMethod (9),
http.HTTPStatus (62), ssl.AlertDescription (27), ssl.Options
(17), ssl.Purpose (2), ssl.SSLErrorNumber (9),
ssl.TLSVersion (7), ssl.VerifyFlags (7) and ssl.VerifyMode
(3) -- the ssl/http tranche named in the cycle-65 next
candidates. Their existing purpose fact is the enum class
docstring, identical for every member; this appends one
member-specific symptom-vocabulary purpose fact each. Sealed
fresh17 (8 symptom queries inside the scope) prices it.

Transform: read the adopted patch (out-python-stdlib, the
recalias66 form), append one purpose fact per glossed
subject, write out-python-stdlib-gloss66/facts.tsv. Existing
facts byte-unchanged and keep their order; alias column
copied from the subject's kind fact.
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "out-python-stdlib" / "facts.tsv"
OUT = HERE / "out-python-stdlib-gloss66" / "facts.tsv"

HTTP_METHOD = {
    "CONNECT": "HTTP method that opens a tunnel through a proxy to the target server",
    "DELETE": "HTTP method that deletes the target resource on the server",
    "GET": "HTTP method that retrieves a representation of a resource without changing it",
    "HEAD": "HTTP method like GET but returning only response headers and no body",
    "OPTIONS": "HTTP method that asks which methods and options the server supports for a resource",
    "PATCH": "HTTP method that applies a partial update, modifying only part of a resource",
    "POST": "HTTP method that submits data to be processed, often creating a resource or submitting a form",
    "PUT": "HTTP method that replaces the target resource entirely with the request body, creating it if absent",
    "TRACE": "HTTP method that echoes the request back for diagnostic loop-back testing",
}

HTTP_STATUS = {
    "CONTINUE": "HTTP 100 response telling the client to continue sending the request body",
    "SWITCHING_PROTOCOLS": "HTTP 101 response agreeing to switch protocols, for example to WebSocket",
    "PROCESSING": "HTTP 102 response saying the server is still processing the request",
    "EARLY_HINTS": "HTTP 103 response sending preliminary headers before the final response",
    "OK": "HTTP 200 success response, the request worked",
    "CREATED": "HTTP 201 response, a new resource was created",
    "ACCEPTED": "HTTP 202 response, the request was accepted for later asynchronous processing",
    "NON_AUTHORITATIVE_INFORMATION": "HTTP 203 response, the metadata came from a third party, not the origin server",
    "NO_CONTENT": "HTTP 204 success response with no response body",
    "RESET_CONTENT": "HTTP 205 response telling the client to reset the document view or form",
    "PARTIAL_CONTENT": "HTTP 206 response returning only part of the resource, for a range request",
    "MULTI_STATUS": "HTTP 207 WebDAV response carrying several status codes for sub-requests",
    "ALREADY_REPORTED": "HTTP 208 WebDAV response, the resource was already reported in an earlier part",
    "IM_USED": "HTTP 226 response, the server applied instance manipulations to the response",
    "MULTIPLE_CHOICES": "HTTP 300 redirect offering several choices for the resource",
    "MOVED_PERMANENTLY": "HTTP 301 permanent redirect, the resource has a new URL for good",
    "FOUND": "HTTP 302 temporary redirect to another URL",
    "SEE_OTHER": "HTTP 303 redirect telling the client to fetch another URL with GET",
    "NOT_MODIFIED": "HTTP 304 response, the cached copy is still valid and unchanged",
    "USE_PROXY": "HTTP 305 deprecated response saying the resource must be fetched through a proxy",
    "TEMPORARY_REDIRECT": "HTTP 307 temporary redirect keeping the same request method",
    "PERMANENT_REDIRECT": "HTTP 308 permanent redirect keeping the same request method",
    "BAD_REQUEST": "HTTP 400 error, the server could not understand the malformed request",
    "UNAUTHORIZED": "HTTP 401 error, authentication is required or the credentials were rejected",
    "PAYMENT_REQUIRED": "HTTP 402 error reserved for payment being required",
    "FORBIDDEN": "HTTP 403 error, the server understood the request but refuses to allow it",
    "NOT_FOUND": "HTTP 404 error, the requested page or resource does not exist",
    "METHOD_NOT_ALLOWED": "HTTP 405 error, the HTTP method is not allowed for this resource",
    "NOT_ACCEPTABLE": "HTTP 406 error, no response format matches the Accept headers",
    "PROXY_AUTHENTICATION_REQUIRED": "HTTP 407 error, the client must authenticate with the proxy first",
    "REQUEST_TIMEOUT": "HTTP 408 error, the client took too long to send the request",
    "CONFLICT": "HTTP 409 error, the request conflicts with the current state of the resource",
    "GONE": "HTTP 410 error, the resource was permanently deleted and will not return",
    "LENGTH_REQUIRED": "HTTP 411 error, the request needs a Content-Length header",
    "PRECONDITION_FAILED": "HTTP 412 error, a conditional request precondition such as If-Match failed",
    "REQUEST_ENTITY_TOO_LARGE": "HTTP 413 error, the request body or payload is too large",
    "REQUEST_URI_TOO_LONG": "HTTP 414 error, the request URL is too long",
    "UNSUPPORTED_MEDIA_TYPE": "HTTP 415 error, the request content type or media type is not supported",
    "REQUESTED_RANGE_NOT_SATISFIABLE": "HTTP 416 error, the requested byte range cannot be satisfied",
    "EXPECTATION_FAILED": "HTTP 417 error, the server cannot meet the Expect header",
    "IM_A_TEAPOT": "HTTP 418 joke error, the server is a teapot and refuses to brew coffee",
    "MISDIRECTED_REQUEST": "HTTP 421 error, the request was sent to a server that cannot answer for that authority",
    "UNPROCESSABLE_ENTITY": "HTTP 422 error, the request was well formed but semantically invalid",
    "LOCKED": "HTTP 423 WebDAV error, the resource is locked",
    "FAILED_DEPENDENCY": "HTTP 424 WebDAV error, a depended-on request failed",
    "TOO_EARLY": "HTTP 425 error, the server is unwilling to process a possibly replayed request",
    "UPGRADE_REQUIRED": "HTTP 426 error, the client must upgrade to another protocol such as TLS",
    "PRECONDITION_REQUIRED": "HTTP 428 error, the server requires a conditional request to avoid lost updates",
    "TOO_MANY_REQUESTS": "HTTP 429 error, the client is rate limited and sent too many requests",
    "REQUEST_HEADER_FIELDS_TOO_LARGE": "HTTP 431 error, the request header fields are too large",
    "UNAVAILABLE_FOR_LEGAL_REASONS": "HTTP 451 error, the resource is blocked for legal reasons such as censorship",
    "INTERNAL_SERVER_ERROR": "HTTP 500 generic server error, something broke on the server side",
    "NOT_IMPLEMENTED": "HTTP 501 error, the server does not implement the requested functionality",
    "BAD_GATEWAY": "HTTP 502 error, a gateway or proxy got an invalid response from the upstream server",
    "SERVICE_UNAVAILABLE": "HTTP 503 error, the server is temporarily unavailable, overloaded or down for maintenance",
    "GATEWAY_TIMEOUT": "HTTP 504 error, a gateway or proxy timed out waiting for the upstream server",
    "HTTP_VERSION_NOT_SUPPORTED": "HTTP 505 error, the HTTP version in the request is not supported",
    "VARIANT_ALSO_NEGOTIATES": "HTTP 506 error, transparent content negotiation has a circular reference",
    "INSUFFICIENT_STORAGE": "HTTP 507 WebDAV error, the server has insufficient storage to complete the request",
    "LOOP_DETECTED": "HTTP 508 WebDAV error, an infinite loop was detected",
    "NOT_EXTENDED": "HTTP 510 error, further extensions to the request are required",
    "NETWORK_AUTHENTICATION_REQUIRED": "HTTP 511 error, the client must authenticate to gain network access, as on a captive portal",
}

SSL = {
    "ssl.AlertDescription::ALERT_DESCRIPTION_ACCESS_DENIED": "TLS alert that access was denied by the peer",
    "ssl.AlertDescription::ALERT_DESCRIPTION_BAD_CERTIFICATE": "TLS alert that the peer certificate was corrupt or its signature failed to verify",
    "ssl.AlertDescription::ALERT_DESCRIPTION_BAD_CERTIFICATE_HASH_VALUE": "TLS alert that a certificate hash value in a signed structure did not match",
    "ssl.AlertDescription::ALERT_DESCRIPTION_BAD_CERTIFICATE_STATUS_RESPONSE": "TLS alert that the OCSP certificate status response was invalid",
    "ssl.AlertDescription::ALERT_DESCRIPTION_BAD_RECORD_MAC": "TLS alert that a record message authentication code check failed",
    "ssl.AlertDescription::ALERT_DESCRIPTION_CERTIFICATE_EXPIRED": "TLS alert that the peer certificate has expired or is not yet valid",
    "ssl.AlertDescription::ALERT_DESCRIPTION_CERTIFICATE_REVOKED": "TLS alert that the peer certificate was revoked by its signer",
    "ssl.AlertDescription::ALERT_DESCRIPTION_CERTIFICATE_UNKNOWN": "TLS alert that the certificate was unacceptable for an unspecified reason",
    "ssl.AlertDescription::ALERT_DESCRIPTION_CERTIFICATE_UNOBTAINABLE": "TLS alert that a certificate could not be obtained from the given URL",
    "ssl.AlertDescription::ALERT_DESCRIPTION_CLOSE_NOTIFY": "TLS alert notifying the peer that the sender is closing the connection",
    "ssl.AlertDescription::ALERT_DESCRIPTION_DECODE_ERROR": "TLS alert that a handshake message could not be decoded",
    "ssl.AlertDescription::ALERT_DESCRIPTION_DECOMPRESSION_FAILURE": "TLS alert that decompressing a TLS record failed",
    "ssl.AlertDescription::ALERT_DESCRIPTION_DECRYPT_ERROR": "TLS alert that a cryptographic operation such as signature verification failed",
    "ssl.AlertDescription::ALERT_DESCRIPTION_HANDSHAKE_FAILURE": "TLS alert that the handshake failed, for example no acceptable cipher suite",
    "ssl.AlertDescription::ALERT_DESCRIPTION_ILLEGAL_PARAMETER": "TLS alert that a handshake field was out of range or inconsistent",
    "ssl.AlertDescription::ALERT_DESCRIPTION_INSUFFICIENT_SECURITY": "TLS alert that the negotiated security level is too weak",
    "ssl.AlertDescription::ALERT_DESCRIPTION_INTERNAL_ERROR": "TLS alert that an internal error unrelated to the peer occurred",
    "ssl.AlertDescription::ALERT_DESCRIPTION_NO_RENEGOTIATION": "TLS alert refusing a renegotiation request",
    "ssl.AlertDescription::ALERT_DESCRIPTION_PROTOCOL_VERSION": "TLS alert that the negotiated protocol version is not supported",
    "ssl.AlertDescription::ALERT_DESCRIPTION_RECORD_OVERFLOW": "TLS alert that a record was larger than the maximum allowed length",
    "ssl.AlertDescription::ALERT_DESCRIPTION_UNEXPECTED_MESSAGE": "TLS alert that an inappropriate handshake message arrived",
    "ssl.AlertDescription::ALERT_DESCRIPTION_UNKNOWN_CA": "TLS alert that the certificate chain root is an unknown certificate authority",
    "ssl.AlertDescription::ALERT_DESCRIPTION_UNKNOWN_PSK_IDENTITY": "TLS alert that the pre-shared key identity is not recognized",
    "ssl.AlertDescription::ALERT_DESCRIPTION_UNRECOGNIZED_NAME": "TLS alert that the server name in SNI is not recognized",
    "ssl.AlertDescription::ALERT_DESCRIPTION_UNSUPPORTED_CERTIFICATE": "TLS alert that the certificate type is not supported",
    "ssl.AlertDescription::ALERT_DESCRIPTION_UNSUPPORTED_EXTENSION": "TLS alert that a requested TLS extension is not supported",
    "ssl.AlertDescription::ALERT_DESCRIPTION_USER_CANCELLED": "TLS alert that the user cancelled the handshake",
    "ssl.Options::OP_ALL": "TLS context option enabling all OpenSSL bug workaround options",
    "ssl.Options::OP_CIPHER_SERVER_PREFERENCE": "TLS context option making the server cipher preference order win over the client order",
    "ssl.Options::OP_ENABLE_KTLS": "TLS context option enabling kernel TLS offload when available",
    "ssl.Options::OP_ENABLE_MIDDLEBOX_COMPAT": "TLS context option enabling TLS 1.3 middlebox compatibility mode",
    "ssl.Options::OP_IGNORE_UNEXPECTED_EOF": "TLS context option ignoring unexpected end of file from the peer instead of raising",
    "ssl.Options::OP_LEGACY_SERVER_CONNECT": "TLS context option allowing connection to legacy servers without secure renegotiation",
    "ssl.Options::OP_NO_COMPRESSION": "TLS context option disabling TLS compression",
    "ssl.Options::OP_NO_RENEGOTIATION": "TLS context option disabling TLS renegotiation on the server",
    "ssl.Options::OP_NO_SSLv2": "TLS context option disabling the obsolete SSL version 2 protocol",
    "ssl.Options::OP_NO_SSLv3": "TLS context option disabling the old SSL version 3 protocol",
    "ssl.Options::OP_NO_TICKET": "TLS context option disabling session ticket resumption",
    "ssl.Options::OP_NO_TLSv1": "TLS context option disabling TLS version 1.0",
    "ssl.Options::OP_NO_TLSv1_1": "TLS context option disabling TLS version 1.1",
    "ssl.Options::OP_NO_TLSv1_2": "TLS context option disabling TLS version 1.2",
    "ssl.Options::OP_NO_TLSv1_3": "TLS context option disabling TLS version 1.3",
    "ssl.Options::OP_SINGLE_DH_USE": "TLS context option generating a fresh Diffie-Hellman key for each handshake",
    "ssl.Options::OP_SINGLE_ECDH_USE": "TLS context option generating a fresh elliptic curve Diffie-Hellman key for each handshake",
    "ssl.Purpose::CLIENT_AUTH": "TLS context purpose for a server authenticating clients, created by create_default_context for the server side",
    "ssl.Purpose::SERVER_AUTH": "TLS context purpose for a client authenticating the server certificate, the usual client default context",
    "ssl.SSLErrorNumber::SSL_ERROR_EOF": "TLS error number for an unexpected end of file closing the connection",
    "ssl.SSLErrorNumber::SSL_ERROR_INVALID_ERROR_CODE": "TLS error number placeholder for an invalid or unknown error code",
    "ssl.SSLErrorNumber::SSL_ERROR_SSL": "TLS error number for a failure in the SSL library protocol itself",
    "ssl.SSLErrorNumber::SSL_ERROR_SYSCALL": "TLS error number for an underlying system call I/O error",
    "ssl.SSLErrorNumber::SSL_ERROR_WANT_CONNECT": "TLS error number saying a non-blocking connect operation should be retried",
    "ssl.SSLErrorNumber::SSL_ERROR_WANT_READ": "TLS error number saying the operation needs more data to read and should be retried",
    "ssl.SSLErrorNumber::SSL_ERROR_WANT_WRITE": "TLS error number saying the operation needs to write data and should be retried",
    "ssl.SSLErrorNumber::SSL_ERROR_WANT_X509_LOOKUP": "TLS error number saying the operation waits for a certificate lookup callback",
    "ssl.SSLErrorNumber::SSL_ERROR_ZERO_RETURN": "TLS error number for a clean close_notify shutdown of the TLS connection",
    "ssl.TLSVersion::MAXIMUM_SUPPORTED": "Highest TLS protocol version supported, used as the maximum_version bound of a context",
    "ssl.TLSVersion::MINIMUM_SUPPORTED": "Lowest TLS protocol version supported, used as the minimum_version bound of a context",
    "ssl.TLSVersion::SSLv3": "The obsolete SSL version 3 protocol version",
    "ssl.TLSVersion::TLSv1": "The TLS version 1.0 protocol version",
    "ssl.TLSVersion::TLSv1_1": "The TLS version 1.1 protocol version",
    "ssl.TLSVersion::TLSv1_2": "The TLS version 1.2 protocol version",
    "ssl.TLSVersion::TLSv1_3": "The TLS version 1.3 protocol version",
    "ssl.VerifyFlags::VERIFY_ALLOW_PROXY_CERTS": "Certificate verification flag allowing proxy certificates",
    "ssl.VerifyFlags::VERIFY_CRL_CHECK_CHAIN": "Certificate verification flag checking revocation lists for the whole certificate chain",
    "ssl.VerifyFlags::VERIFY_CRL_CHECK_LEAF": "Certificate verification flag checking the revocation list only for the leaf certificate",
    "ssl.VerifyFlags::VERIFY_DEFAULT": "Default certificate verification flags with no extra checks",
    "ssl.VerifyFlags::VERIFY_X509_PARTIAL_CHAIN": "Certificate verification flag accepting a partial chain ending at a trusted intermediate certificate",
    "ssl.VerifyFlags::VERIFY_X509_STRICT": "Certificate verification flag enabling strict X.509 compliance checks",
    "ssl.VerifyFlags::VERIFY_X509_TRUSTED_FIRST": "Certificate verification flag preferring trusted certificates when building the chain",
    "ssl.VerifyMode::CERT_NONE": "TLS verify mode requesting no peer certificate and performing no validation",
    "ssl.VerifyMode::CERT_OPTIONAL": "TLS verify mode requesting a peer certificate and validating it if one is provided",
    "ssl.VerifyMode::CERT_REQUIRED": "TLS verify mode requiring a valid peer certificate, failing the handshake without one",
}

GLOSS = {}
GLOSS.update({f"http.HTTPMethod::{k}": v
              for k, v in HTTP_METHOD.items()})
GLOSS.update({f"http.HTTPStatus::{k}": v
              for k, v in HTTP_STATUS.items()})
GLOSS.update(SSL)


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is a ", stmt)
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
    print(f"gloss66: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
