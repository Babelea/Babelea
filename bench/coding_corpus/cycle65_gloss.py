#!/usr/bin/env python3
"""Cycle 65 recovered-subject purpose gloss (SPEC 12.65).

Self-authored gloss, same rule as cycles 47-49/57-64: written
from general library knowledge, no external text copied or
consulted. Bounded scopes, stated per language; nothing outside
the cycle-65 recovered set is glossed:

- Rust: all 36 recovered #[macro_export] macros (a second,
  symptom-vocabulary purpose fact; the doc purpose stays).
- Go: all 83 recovered multi-name field/grouped subjects
  (color-channel and coordinate fields by stated derivation).
- Python: recovered enum members of signal (41), re (18),
  calendar (19), and socket.AddressFamily/SocketKind common
  forms (AF_INET, AF_INET6, AF_UNIX, AF_UNSPEC, AF_PACKET,
  AF_NETLINK, AF_BLUETOOTH, AF_CAN, AF_VSOCK, SOCK_STREAM,
  SOCK_DGRAM, SOCK_RAW, SOCK_SEQPACKET).
- C: recovered subjects outside the arpa/nameser, netinet/tcp
  and elf long tails (32), plus ten common DNS record types.
- Java: no gloss this cycle (coverage alone prices 7/8).

Transform: read out-<lang>-cov65/facts.tsv, append one purpose
fact per glossed subject, write out-<lang>-gloss65/facts.tsv.
Existing facts byte-unchanged and keep their order.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

RUST = {
    "println!": "Prints a line of formatted text to standard output, adding a newline at the end",
    "print!": "Prints formatted text to standard output without adding a newline",
    "eprintln!": "Prints a line of formatted text to standard error, adding a newline",
    "eprint!": "Prints formatted text to standard error without adding a newline",
    "vec!": "Creates a growable Vec list literal containing the given initial elements, or repeated copies of one value",
    "format!": "Builds a formatted String from a format string and arguments without printing it",
    "panic!": "Aborts the current thread with an error message when an invariant is broken, unwinding the stack",
    "assert!": "Checks that a boolean condition is true and panics with a message if it is false, in tests and runtime checks",
    "assert_eq!": "Checks in a test that two values are equal and shows both values on failure, panicking if they differ",
    "assert_ne!": "Checks in a test that two values are not equal, panicking and showing both if they are equal",
    "debug_assert!": "Checks a boolean condition only in debug builds and panics if it is false; removed in release builds",
    "debug_assert_eq!": "Checks two values are equal only in debug builds, panicking and showing both on failure",
    "debug_assert_ne!": "Checks two values are not equal only in debug builds, panicking if they are equal",
    "matches!": "Tests whether a value matches a pattern and returns a boolean, optionally with a guard condition",
    "todo!": "Marks a function body as not yet implemented so it panics with a not-implemented message if called",
    "unimplemented!": "Marks code as not implemented so it panics if reached, for a branch that is planned but missing",
    "unreachable!": "Marks a code path that should never be reached and panics if it is, telling the compiler it cannot happen",
    "thread_local!": "Declares a static variable that has a separate copy per thread, thread-local storage",
    "write!": "Writes formatted text into a writer or buffer, returning a result instead of printing",
    "writeln!": "Writes formatted text plus a newline into a writer or buffer, returning a result",
    "dbg!": "Prints the value of an expression with its file and line for quick debugging and returns the value",
    "env!": "Reads an environment variable at compile time and embeds its value as a string, failing the build if unset",
    "option_env!": "Reads an environment variable at compile time as an option, None if it was not set",
    "concat!": "Concatenates string literals and literal values into one string at compile time",
    "include_str!": "Embeds the contents of a text file into the program as a string at compile time",
    "include_bytes!": "Embeds the contents of a file into the program as a byte array at compile time",
    "include!": "Includes the contents of another Rust source file at this point as if written here",
    "cfg!": "Evaluates a configuration condition like target operating system at compile time and yields a boolean",
    "line!": "Expands to the current source line number where it is invoked",
    "column!": "Expands to the current source column number where it is invoked",
    "file!": "Expands to the name of the current source file where it is invoked",
    "module_path!": "Expands to the current module path as a string",
    "stringify!": "Turns the given tokens into a string literal of their source text without evaluating them",
    "compile_error!": "Fails compilation with the given error message when reached, for unsupported configurations",
    "format_args!": "Builds the formatting arguments value passed to print and write macros without allocating a string",
    "r!": "Deprecated macro that unwraps a result or propagates its error; use the question mark operator instead",
}

GO = {
    "crypto/dsa.Parameters::P": "The prime modulus parameter of a DSA key parameter set",
    "crypto/dsa.Parameters::Q": "The subgroup order parameter of a DSA key parameter set",
    "crypto/dsa.Parameters::G": "The generator parameter of a DSA key parameter set",
    "crypto/ecdsa.PublicKey::X": "The x coordinate of the elliptic curve public key point",
    "crypto/ecdsa.PublicKey::Y": "The y coordinate of the elliptic curve public key point",
    "crypto/elliptic.CurveParams::Gx": "The x coordinate of the elliptic curve base point generator",
    "crypto/elliptic.CurveParams::Gy": "The y coordinate of the elliptic curve base point generator",
    "crypto/rsa.PrecomputedValues::Dp": "The precomputed CRT exponent d mod p minus 1 for faster RSA private key operations",
    "crypto/rsa.PrecomputedValues::Dq": "The precomputed CRT exponent d mod q minus 1 for faster RSA private key operations",
    "crypto/tls::VersionTLS13": "The TLS version constant for TLS 1.3, used to set minimum and maximum protocol versions",
    "crypto/x509.Certificate::NotBefore": "The start of the certificate validity period; the certificate is not valid before this time",
    "crypto/x509.Certificate::NotAfter": "The end of the certificate validity period; the certificate expires after this time",
    "crypto/x509/pkix.Name::Country": "The country names in a certificate subject or issuer name, two-letter codes",
    "crypto/x509/pkix.Name::Organization": "The organization names in a certificate subject or issuer name",
    "crypto/x509/pkix.Name::OrganizationalUnit": "The organizational unit names in a certificate subject or issuer name",
    "crypto/x509/pkix.Name::Locality": "The locality or city names in a certificate subject or issuer name",
    "crypto/x509/pkix.Name::Province": "The province or state names in a certificate subject or issuer name",
    "crypto/x509/pkix.Name::StreetAddress": "The street addresses in a certificate subject or issuer name",
    "crypto/x509/pkix.Name::PostalCode": "The postal codes in a certificate subject or issuer name",
    "crypto/x509/pkix.Name::SerialNumber": "The serial number in a certificate subject or issuer name",
    "crypto/x509/pkix.Name::CommonName": "The common name in a certificate subject or issuer name, historically the host name",
    "debug/elf.Symbol::Info": "The symbol type and binding packed into one byte in an ELF symbol table entry",
    "debug/elf.Symbol::Other": "The symbol visibility byte in an ELF symbol table entry",
    "debug/elf.Symbol::Size": "The size in bytes of the object the ELF symbol refers to",
    "debug/elf.Symbol::Value": "The value or address of the ELF symbol",
    "encoding/asn1.RawValue::Class": "The ASN.1 tag class of a raw encoded value, such as universal or context-specific",
    "encoding/asn1.RawValue::Tag": "The ASN.1 tag number of a raw encoded value identifying its type",
    "encoding/xml.Name::Space": "The namespace URL of an XML element or attribute name",
    "encoding/xml.Name::Local": "The local element or attribute name without its namespace in XML",
    "encoding/xml.TagPathError::Field1": "The first struct field name in the conflicting XML tag path of a tag error",
    "encoding/xml.TagPathError::Tag1": "The first XML tag in the conflicting tag path of a tag error",
    "encoding/xml.TagPathError::Field2": "The second struct field name in the conflicting XML tag path of a tag error",
    "encoding/xml.TagPathError::Tag2": "The second XML tag in the conflicting tag path of a tag error",
    "go/ast.File::FileStart": "The position of the start of the file, its package keyword, in a parsed Go syntax tree",
    "go/ast.File::FileEnd": "The position of the end of the file in a parsed Go syntax tree",
    "go/build/constraint.AndExpr::X": "The left operand expression of an AND build constraint",
    "go/build/constraint.AndExpr::Y": "The right operand expression of an AND build constraint",
    "go/build/constraint.OrExpr::X": "The left operand expression of an OR build constraint",
    "go/build/constraint.OrExpr::Y": "The right operand expression of an OR build constraint",
    "go/doc.Note::Pos": "The position where a documentation note marker appears in the source",
    "go/doc.Note::End": "The end position of a documentation note in the source",
    "image.Config::Width": "The width in pixels of an image from its configuration header",
    "image.Config::Height": "The height in pixels of an image from its configuration header",
    "image.Point::X": "The horizontal x coordinate of a point in an image",
    "image.Point::Y": "The vertical y coordinate of a point in an image",
    "image.Rectangle::Min": "The top-left corner point of an image rectangle, inclusive",
    "image.Rectangle::Max": "The bottom-right corner point of an image rectangle, exclusive",
    "image.YCbCr::Y": "The luma brightness plane of a YCbCr image",
    "image.YCbCr::Cb": "The blue-difference chroma plane of a YCbCr image",
    "image.YCbCr::Cr": "The red-difference chroma plane of a YCbCr image",
    "math/big.Point::X": "The x coordinate of a point in the big number test graph data",
    "math/big.Point::Y": "The y coordinate of a point in the big number test graph data",
    "math/big.SVGPoint::X": "The x coordinate of a point in the SVG graph output data",
    "math/big.SVGPoint::Y": "The y coordinate of a point in the SVG graph output data",
    "regexp/syntax.Regexp::Min": "The minimum repeat count of a counted repetition in a parsed regular expression",
    "regexp/syntax.Regexp::Max": "The maximum repeat count of a counted repetition in a parsed regular expression, negative for unbounded",
    "runtime.MemProfileRecord::AllocBytes": "The total bytes allocated by a memory profile record stack trace",
    "runtime.MemProfileRecord::FreeBytes": "The total bytes freed by a memory profile record stack trace",
    "runtime.MemProfileRecord::AllocObjects": "The number of objects allocated by a memory profile record stack trace",
    "runtime.MemProfileRecord::FreeObjects": "The number of objects freed by a memory profile record stack trace",
}
# Derived: color channel fields (stated derivation).
for _owner, _bits in (("RGBA", "8-bit"), ("NRGBA", "8-bit non-alpha-premultiplied"),
                      ("RGBA64", "16-bit"), ("NRGBA64", "16-bit non-alpha-premultiplied")):
    for _ch, _name in (("R", "red"), ("G", "green"), ("B", "blue"), ("A", "alpha opacity")):
        GO[f"image/color.{_owner}::{_ch}"] = \
            f"The {_name} channel value of a {_bits} {_owner} color"
for _ch, _name in (("C", "cyan"), ("M", "magenta"), ("Y", "yellow"), ("K", "black key")):
    GO[f"image/color.CMYK::{_ch}"] = f"The {_name} channel value of a CMYK color"
GO["image/color.YCbCr::Y"] = "The luma brightness value of a YCbCr color"
GO["image/color.YCbCr::Cb"] = "The blue-difference chroma value of a YCbCr color"
GO["image/color.YCbCr::Cr"] = "The red-difference chroma value of a YCbCr color"

SIGNALS = {
    "SIGINT": "interrupt from the keyboard, Ctrl-C, asking the program to stop",
    "SIGTERM": "termination request asking the program to exit gracefully",
    "SIGKILL": "force kill that cannot be caught, blocked or ignored",
    "SIGSTOP": "stop and suspend the process, cannot be caught or ignored",
    "SIGCONT": "continue a stopped process",
    "SIGHUP": "hangup of the controlling terminal or session leader exit",
    "SIGQUIT": "quit from the keyboard, Ctrl-backslash, with a core dump",
    "SIGABRT": "abort signal raised by the abort function",
    "SIGSEGV": "segmentation fault from an invalid memory access",
    "SIGBUS": "bus error from a misaligned or nonexistent memory access",
    "SIGFPE": "floating point exception such as integer division by zero",
    "SIGILL": "illegal instruction executed",
    "SIGPIPE": "broken pipe when writing to a closed socket or pipe",
    "SIGALRM": "alarm clock timer expiration",
    "SIGCHLD": "child process stopped or terminated",
    "SIGCLD": "child process status change, synonym of SIGCHLD",
    "SIGUSR1": "first user-defined signal for application use",
    "SIGUSR2": "second user-defined signal for application use",
    "SIGWINCH": "terminal window size changed",
    "SIGTSTP": "terminal stop from the keyboard, Ctrl-Z",
    "SIGTTIN": "background process tried to read from the terminal",
    "SIGTTOU": "background process tried to write to the terminal",
    "SIGTRAP": "trace trap from a breakpoint or debugger",
    "SIGSYS": "bad system call argument",
    "SIGXCPU": "CPU time limit exceeded",
    "SIGXFSZ": "file size limit exceeded",
    "SIGVTALRM": "virtual timer expiration counting process CPU time",
    "SIGPROF": "profiling timer expiration",
    "SIGIO": "asynchronous input output is ready on a descriptor",
    "SIGPOLL": "pollable event occurred on a descriptor",
    "SIGURG": "urgent data arrived on a socket",
    "SIGPWR": "power failure or restart",
    "SIGSTKFLT": "stack fault on a coprocessor",
    "SIGIOT": "IOT instruction trap, synonym of SIGABRT",
    "SIGRTMIN": "lowest numbered real-time signal",
    "SIGRTMAX": "highest numbered real-time signal",
}
PYTHON = {
    "signal.Handlers::SIG_DFL": "Restores the default handler for a signal, the operating system default action",
    "signal.Handlers::SIG_IGN": "Ignores a signal so it has no effect when delivered",
    "signal.Sigmasks::SIG_BLOCK": "Blocks the given set of signals in the signal mask so they are held pending",
    "signal.Sigmasks::SIG_UNBLOCK": "Unblocks the given set of signals in the signal mask so pending ones are delivered",
    "signal.Sigmasks::SIG_SETMASK": "Replaces the whole signal mask with the given set of blocked signals",
    "re.RegexFlag::IGNORECASE": "Makes a regular expression match case-insensitively, ignoring letter case",
    "re.RegexFlag::I": "Short form flag that makes a regular expression match case-insensitively",
    "re.RegexFlag::DOTALL": "Makes the dot in a regular expression match any character including newline",
    "re.RegexFlag::S": "Short form flag that makes dot match newline characters too in a regular expression",
    "re.RegexFlag::MULTILINE": "Makes caret and dollar match at line boundaries in a multiline string regular expression",
    "re.RegexFlag::M": "Short form flag for multiline regular expression matching at line boundaries",
    "re.RegexFlag::VERBOSE": "Allows whitespace and comments inside a regular expression pattern for readability",
    "re.RegexFlag::X": "Short form flag for verbose regular expression patterns with whitespace and comments",
    "re.RegexFlag::ASCII": "Makes word character and digit classes in a regular expression match ASCII only",
    "re.RegexFlag::A": "Short form flag for ASCII-only regular expression character classes",
    "re.RegexFlag::UNICODE": "Makes word character classes in a regular expression match Unicode characters",
    "re.RegexFlag::U": "Short form flag for Unicode regular expression character classes",
    "re.RegexFlag::LOCALE": "Makes character classes in a bytes regular expression depend on the current locale",
    "re.RegexFlag::L": "Short form flag for locale-dependent bytes regular expression matching",
    "re.RegexFlag::DEBUG": "Shows debug information about the compiled regular expression pattern",
    "re.RegexFlag::TEMPLATE": "Deprecated template flag for regular expression matching, unused",
    "re.RegexFlag::T": "Short form of the deprecated template regular expression flag",
    "re.RegexFlag::NOFLAG": "The empty regular expression flag set with no options enabled",
    "socket.AddressFamily::AF_INET": "Address family for IPv4 sockets using internet protocol version 4 addresses",
    "socket.AddressFamily::AF_INET6": "Address family for IPv6 sockets using internet protocol version 6 addresses",
    "socket.AddressFamily::AF_UNIX": "Address family for Unix domain sockets communicating through a filesystem path",
    "socket.AddressFamily::AF_UNSPEC": "Unspecified address family, letting the system choose for name resolution",
    "socket.AddressFamily::AF_PACKET": "Address family for raw packet sockets at the link layer",
    "socket.AddressFamily::AF_NETLINK": "Address family for netlink sockets talking to the Linux kernel",
    "socket.AddressFamily::AF_BLUETOOTH": "Address family for Bluetooth sockets",
    "socket.AddressFamily::AF_CAN": "Address family for Controller Area Network CAN bus sockets",
    "socket.AddressFamily::AF_VSOCK": "Address family for virtual machine sockets between host and guest",
    "socket.SocketKind::SOCK_STREAM": "Stream socket type providing a reliable ordered byte stream, used by TCP",
    "socket.SocketKind::SOCK_DGRAM": "Datagram socket type providing unreliable unordered messages, used by UDP",
    "socket.SocketKind::SOCK_RAW": "Raw socket type giving direct access to lower protocol layers",
    "socket.SocketKind::SOCK_SEQPACKET": "Sequenced packet socket type with reliable ordered message boundaries",
}
for _name, _desc in SIGNALS.items():
    PYTHON[f"signal.Signals::{_name}"] = \
        f"The {_name} signal: {_desc}, passed to signal handling functions"
for _i, _m in enumerate(("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY",
                         "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER",
                         "NOVEMBER", "DECEMBER"), 1):
    PYTHON[f"calendar.Month::{_m}"] = \
        f"Enum member representing {_m.title()}, month number {_i} of the year, in calendar calculations"
for _d in ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY",
           "SATURDAY", "SUNDAY"):
    PYTHON[f"calendar.Day::{_d}"] = \
        f"Enum member representing {_d.title()} as a day of the week in calendar calculations"

C = {
    "threads::thrd_success": "Return value from a C11 thread function meaning it succeeded",
    "threads::thrd_busy": "Return value from a C11 thread function meaning the resource was busy and the operation would block",
    "threads::thrd_error": "Return value from a C11 thread function meaning an error occurred",
    "threads::thrd_nomem": "Return value from a C11 thread function meaning memory allocation failed",
    "threads::thrd_timedout": "Return value from a C11 thread function meaning the wait timed out",
    "threads::mtx_plain": "Mutex type constant for a plain C11 mutex that is neither recursive nor timed",
    "threads::mtx_recursive": "Mutex type constant making a C11 mutex recursive so the same thread can lock it again",
    "threads::mtx_timed": "Mutex type constant making a C11 mutex support timed locking with a deadline",
    "sys::wait::P_ALL": "Idtype constant for waitid that waits for any child process",
    "sys::wait::P_PID": "Idtype constant for waitid that selects a specific child process by pid",
    "sys::wait::P_PGID": "Idtype constant for waitid that selects child processes by process group id",
    "sys::wait::P_PIDFD": "Idtype constant for waitid that selects a child process by pid file descriptor",
    "search::FIND": "Action constant telling hsearch to look up an entry in the hash table without inserting",
    "search::ENTER": "Action constant telling hsearch to insert a new entry into the hash table",
    "search::preorder": "Tree traversal order visiting a node before its children in twalk",
    "search::postorder": "Tree traversal order visiting a node after its children in twalk",
    "search::endorder": "Tree traversal order visiting a node after its right child in twalk",
    "search::leaf": "Tree traversal visit marker for a leaf node with no children in twalk",
    "netinet::in::in6addr_any": "Extern variable holding the IPv6 wildcard address that binds a socket to all interfaces",
    "unistd::opterr": "Extern variable controlling whether getopt prints error messages for unknown options",
    "getopt::opterr": "Extern variable controlling whether getopt prints error messages for unknown options",
    "unistd::optind": "Extern variable holding the index of the next argument getopt will process",
    "getopt::optind": "Extern variable holding the index of the next argument getopt will process",
    "getopt::optopt": "Extern variable holding the unknown option character getopt encountered",
    "sys::types::u_short": "Typedef naming an unsigned short in the BSD compatibility types",
    "sys::types::u_int": "Typedef naming an unsigned int in the BSD compatibility types",
    "sys::types::u_long": "Typedef naming an unsigned long in the BSD compatibility types",
    "netinet::in_systm::n_long": "Typedef for a 32-bit network byte order long value in BSD headers",
    "errno::program_invocation_short_name": "Extern variable holding the short program name without its directory path",
    "link::RT_CONSISTENT": "Dynamic linker audit state meaning the link map is in a consistent state",
    "link::RT_ADD": "Dynamic linker audit state meaning objects are being added to the link map",
    "link::RT_DELETE": "Dynamic linker audit state meaning objects are being removed from the link map",
}
for _t, _desc in (("a", "an IPv4 host address"), ("aaaa", "an IPv6 host address"),
                  ("cname", "a canonical name alias"), ("mx", "a mail exchange server"),
                  ("txt", "text data"), ("ns", "an authoritative name server"),
                  ("soa", "the start of authority for a zone"),
                  ("ptr", "a pointer for reverse name lookup"),
                  ("srv", "a service location record"),
                  ("caa", "a certification authority authorization record")):
    C[f"arpa::nameser::ns_t_{_t}"] = \
        f"DNS record type constant standing for {_desc} record"

TABLES = {
    "rust-std": RUST,
    "go-std": GO,
    "python-stdlib": PYTHON,
    "c-musl": C,
}


def main():
    for lang, table in TABLES.items():
        src = HERE / f"out-{lang}-cov65" / "facts.tsv"
        out_dir = HERE / f"out-{lang}-gloss65"
        out_dir.mkdir(exist_ok=True)
        rows = [ln.rstrip("\n").split("\t") for ln in src.open()]
        by_subject = {}
        for r in rows:
            by_subject.setdefault(r[2].split(" ")[0], r)
        missing = [s for s in table if s not in by_subject]
        if missing:
            sys.exit(f"{lang}: gloss subjects absent: {missing}")
        out = list(rows)
        for subject, gloss in table.items():
            r = by_subject[subject]
            out.append(["purpose", r[1],
                        f"{subject} purpose: {gloss}.", r[3]])
        (out_dir / "facts.tsv").write_text(
            "".join("\t".join(r) + "\n" for r in out))
        print(f"{lang}: base={len(rows)} gloss={len(table)} "
              f"total={len(out)}")


if __name__ == "__main__":
    main()
