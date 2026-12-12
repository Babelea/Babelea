#!/usr/bin/env python3
"""Cycle 46 C purpose-surface pricing variant (SPEC 12.46).

Self-authored purpose gloss for the musl C patch, written for
this patch from general C library knowledge; no external text
(man pages, POSIX prose, glibc docs) was copied or consulted.
Scope is explicit and bounded: ISO C library functions from
stdio/stdlib/string/math/ctype/time/signal/locale/setjmp/
assert/inttypes/wchar/wctype, plus POSIX file/process/directory
basics (unistd/fcntl/dirent/sys-stat level). Sockets, pthread,
mmap and the long tail of the 8,791 patch subjects are out of
scope this cycle; coverage claims are limited to the names in
PURPOSE below. Seven initially drafted names (_Exit, gmtime,
localtime, signal, localeconv, sigsetjmp, readdir) have no
subject in the adopted patch at all (atomizer gaps: leading
underscore skip, struct-pointer and typedef returns, macro
forms), so they are dropped here and recorded as a separate
atomizer-coverage candidate, not silently attached.

Transform: read the pre-purpose out-c-musl-qual45/facts.tsv
(byte-identical to the cycle-45 adopted patch), append one
`purpose` fact per PURPOSE name, attached to a canonical
qualified subject (ISO header owner preferred over duplicate
declarations in other headers), aliases mirroring the subject's
existing registrations. Existing facts are byte-unchanged and
keep their order; purpose facts are appended in table order.

Usage: cycle46_c_purpose.py
Writes out-c-musl-purpose46/facts.tsv.
"""
from pathlib import Path

HERE = Path(__file__).parent
# Pre-purpose adopted form (cycle 45); out-c-musl now
# carries the purpose facts (adopted cycle 46).
SRC = HERE / "out-c-musl-qual45" / "facts.tsv"
OUT = HERE / "out-c-musl-purpose46"

# Canonical-owner preference when a name is declared in several
# headers (malloc in malloc.h and stdlib.h, etc.).
OWNER_PRIORITY = [
    "stdio", "stdlib", "string", "math", "ctype", "time",
    "signal", "locale", "setjmp", "assert", "inttypes",
    "wchar", "wctype", "complex", "fenv", "unistd", "fcntl",
    "dirent", "sys::stat", "sys::types", "errno", "stddef",
    "stdint", "stdarg", "limits", "float",
]

# name -> self-authored purpose gloss (one sentence, no period).
PURPOSE = {
    # --- stdio: files and streams ---
    "remove": "Deletes a named file, or an empty directory, from the filesystem",
    "rename": "Renames or moves a file or directory to a new path",
    "tmpfile": "Creates a temporary binary file that is deleted automatically when closed",
    "tmpnam": "Generates a name usable for a temporary file",
    "fclose": "Closes a file stream, flushing buffered output, and releases it",
    "fflush": "Flushes buffered output of a stream to the underlying file or device",
    "fopen": "Opens a file by path and mode and returns a stream for reading or writing, or NULL on failure",
    "freopen": "Reopens an existing stream on a different file or with a different mode",
    "setbuf": "Sets the buffering buffer for a stream, or disables buffering with NULL",
    "setvbuf": "Controls a stream buffering mode and buffer size",
    "fprintf": "Writes formatted text to a file stream using a format string and arguments",
    "fscanf": "Reads formatted input from a file stream and converts it into variables",
    "printf": "Writes formatted text to standard output using a format string and arguments",
    "scanf": "Reads formatted input from standard input and converts it into variables",
    "snprintf": "Writes formatted text into a character buffer with a size limit, always null-terminating when the size is nonzero",
    "sprintf": "Writes formatted text into a character buffer with no size limit, so overflow is the caller risk",
    "sscanf": "Parses formatted input from a string and converts it into variables",
    "vfprintf": "Writes formatted text to a file stream taking arguments from a va_list",
    "vfscanf": "Reads formatted input from a file stream taking arguments from a va_list",
    "vprintf": "Writes formatted text to standard output taking arguments from a va_list",
    "vscanf": "Reads formatted input from standard input taking arguments from a va_list",
    "vsnprintf": "Writes formatted text into a size-limited buffer taking arguments from a va_list",
    "vsprintf": "Writes formatted text into a buffer taking arguments from a va_list",
    "vsscanf": "Parses formatted input from a string taking arguments from a va_list",
    "fgetc": "Reads the next single character from a file stream, or EOF at end or error",
    "fgets": "Reads a line of text from a file stream into a buffer, keeping the newline, or returns NULL at end of file",
    "fputc": "Writes a single character to a file stream",
    "fputs": "Writes a string to a file stream without adding a newline",
    "getc": "Reads the next single character from a stream, possibly as a macro",
    "getchar": "Reads the next single character from standard input, or EOF at end or error",
    "gets": "Reads a line from standard input with no bounds checking; removed from C11 as unsafe",
    "putc": "Writes a single character to a stream, possibly as a macro",
    "putchar": "Writes a single character to standard output",
    "puts": "Writes a string to standard output followed by a newline",
    "ungetc": "Pushes a character back onto a stream so the next read returns it again",
    "fread": "Reads a number of fixed-size elements from a file stream into memory",
    "fwrite": "Writes a number of fixed-size elements from memory to a file stream",
    "fgetpos": "Records the current file position of a stream for later restoration",
    "fseek": "Moves the file position of a stream to an offset relative to start, current position, or end",
    "fsetpos": "Restores a stream file position recorded earlier",
    "ftell": "Reports the current file position offset of a stream",
    "rewind": "Moves a stream file position back to the beginning and clears its error indicator",
    "clearerr": "Clears the end-of-file and error indicators of a stream",
    "feof": "Tests whether a stream end-of-file indicator is set",
    "ferror": "Tests whether a stream error indicator is set",
    "perror": "Prints a message plus the description of the current errno error to standard error",
    # --- stdlib: conversion, memory, process, search ---
    "atof": "Converts a numeric string to a double floating-point value",
    "atoi": "Converts a string of digits to an integer value",
    "atol": "Converts a numeric string to a long integer value",
    "atoll": "Converts a numeric string to a long long integer value",
    "strtod": "Parses a string as a double floating-point number and reports where parsing stopped",
    "strtof": "Parses a string as a float floating-point number and reports where parsing stopped",
    "strtold": "Parses a string as a long double floating-point number and reports where parsing stopped",
    "strtol": "Parses a string as a long integer in a given base and reports where parsing stopped",
    "strtoll": "Parses a string as a long long integer in a given base and reports where parsing stopped",
    "strtoul": "Parses a string as an unsigned long integer in a given base",
    "strtoull": "Parses a string as an unsigned long long integer in a given base",
    "rand": "Generates a pseudo-random integer in a fixed range; quality and distribution are implementation-defined",
    "srand": "Seeds the pseudo-random number generator used by rand",
    "calloc": "Allocates zero-initialized memory for an array of elements, or returns NULL on failure",
    "free": "Releases heap memory previously allocated; passing NULL has no effect",
    "malloc": "Allocates uninitialized heap memory of a given byte size at runtime, or returns NULL on failure",
    "realloc": "Resizes a heap allocation, possibly moving the block to a new address, or returns NULL on failure leaving the old block valid",
    "aligned_alloc": "Allocates heap memory aligned to a requested boundary",
    "abort": "Terminates the program abnormally, raising SIGABRT without normal cleanup",
    "atexit": "Registers a function to run at normal program termination",
    "exit": "Terminates the program normally, flushing streams and running registered exit handlers",
    "at_quick_exit": "Registers a function to run at quick program termination",
    "quick_exit": "Terminates the program quickly without flushing streams, running only quick-exit handlers",
    "getenv": "Looks up the value of an environment variable by name, or returns NULL if unset",
    "system": "Runs a shell command string through the system command processor",
    "bsearch": "Binary-searches a sorted array for a key using a comparison function",
    "qsort": "Sorts an array in place using a caller-supplied comparison function; the sort is not stable",
    "abs": "Computes the absolute value of an integer",
    "div": "Computes integer quotient and remainder together",
    "labs": "Computes the absolute value of a long integer",
    "ldiv": "Computes long integer quotient and remainder together",
    "llabs": "Computes the absolute value of a long long integer",
    "lldiv": "Computes long long integer quotient and remainder together",
    "mblen": "Reports the byte length of a multibyte character",
    "mbtowc": "Converts a multibyte character to a wide character",
    "wctomb": "Converts a wide character to its multibyte encoding",
    "mbstowcs": "Converts a multibyte string to a wide-character string",
    "wcstombs": "Converts a wide-character string to a multibyte string",
    # --- string: memory and string handling ---
    "memcpy": "Copies a block of bytes from one memory area to another; overlapping areas are undefined",
    "memmove": "Copies a block of bytes between memory areas that may overlap",
    "strcpy": "Copies a null-terminated string into a destination buffer with no size check",
    "strncpy": "Copies at most a given number of characters of a string into a buffer, padding with zeros",
    "strcat": "Appends a string onto the end of another string in the same buffer",
    "strncat": "Appends at most a given number of characters of a string onto another string",
    "memcmp": "Compares two memory blocks byte by byte",
    "strcmp": "Compares two strings by their contents lexicographically, returning zero when equal",
    "strcoll": "Compares two strings by contents using the current locale collation order",
    "strncmp": "Compares at most a given number of characters of two strings by contents",
    "strxfrm": "Transforms a string so that plain byte comparison matches locale collation order",
    "memchr": "Searches a memory block for the first occurrence of a byte value",
    "strchr": "Finds the first occurrence of a character inside a string",
    "strcspn": "Measures the length of the string prefix containing none of a set of characters",
    "strpbrk": "Finds the first character of a string that belongs to a set of characters",
    "strrchr": "Finds the last occurrence of a character inside a string",
    "strspn": "Measures the length of the string prefix consisting only of a set of characters",
    "strstr": "Finds the first occurrence of a substring inside a string",
    "strtok": "Splits a string into tokens separated by delimiter characters, keeping static state between calls",
    "strtok_r": "Splits a string into tokens with caller-supplied state instead of static state",
    "memset": "Fills a memory block with a repeated byte value",
    "strerror": "Returns a human-readable message describing an errno error code",
    "strerror_r": "Writes the message for an errno error code into a caller buffer",
    "strlen": "Computes the length of a null-terminated string in characters, excluding the terminator",
    "strdup": "Allocates a new copy of a string on the heap",
    "strndup": "Allocates a heap copy of at most a given number of characters of a string",
    "strcasecmp": "Compares two strings by contents ignoring letter case",
    "strncasecmp": "Compares at most a given number of characters of two strings ignoring letter case",
    # --- math ---
    "acos": "Computes the arc cosine, the angle whose cosine is the argument",
    "asin": "Computes the arc sine, the angle whose sine is the argument",
    "atan": "Computes the arc tangent, the angle whose tangent is the argument",
    "atan2": "Computes the angle of a point from its y and x coordinates, using both signs for the quadrant",
    "cos": "Computes the cosine of an angle in radians",
    "sin": "Computes the sine of an angle in radians",
    "tan": "Computes the tangent of an angle in radians",
    "acosh": "Computes the inverse hyperbolic cosine",
    "asinh": "Computes the inverse hyperbolic sine",
    "atanh": "Computes the inverse hyperbolic tangent",
    "cosh": "Computes the hyperbolic cosine",
    "sinh": "Computes the hyperbolic sine",
    "tanh": "Computes the hyperbolic tangent",
    "exp": "Computes e raised to a power",
    "exp2": "Computes two raised to a power",
    "expm1": "Computes e raised to a power minus one, accurately for small arguments",
    "frexp": "Splits a floating-point number into a normalized fraction and a power-of-two exponent",
    "ilogb": "Extracts the exponent of a floating-point number as an integer",
    "ldexp": "Multiplies a floating-point number by a power of two",
    "log": "Computes the natural logarithm",
    "log10": "Computes the base-ten logarithm",
    "log1p": "Computes the natural logarithm of one plus the argument, accurately for small arguments",
    "log2": "Computes the base-two logarithm",
    "logb": "Extracts the exponent of a floating-point number as a floating-point value",
    "modf": "Splits a floating-point number into integer and fractional parts",
    "scalbn": "Multiplies a floating-point number by a power of the radix",
    "scalbln": "Multiplies a floating-point number by a power of the radix with a long exponent",
    "cbrt": "Computes the cube root of a number",
    "fabs": "Computes the absolute value of a floating-point number",
    "hypot": "Computes the hypotenuse length from two sides without undue overflow",
    "pow": "Raises a number to a power",
    "sqrt": "Computes the square root of a number",
    "erf": "Computes the error function used in probability and statistics",
    "erfc": "Computes the complementary error function",
    "lgamma": "Computes the natural logarithm of the absolute gamma function",
    "tgamma": "Computes the gamma function, extending factorial to real numbers",
    "ceil": "Rounds a floating-point number up to the nearest integer value",
    "floor": "Rounds a floating-point number down to the nearest integer value",
    "nearbyint": "Rounds to the nearest integer using the current rounding direction without raising exceptions",
    "rint": "Rounds to the nearest integer using the current rounding direction",
    "lrint": "Rounds to the nearest integer using the current rounding direction, returning a long",
    "llrint": "Rounds to the nearest integer using the current rounding direction, returning a long long",
    "round": "Rounds halfway cases away from zero to the nearest integer value",
    "lround": "Rounds halfway cases away from zero, returning a long",
    "llround": "Rounds halfway cases away from zero, returning a long long",
    "trunc": "Rounds toward zero, discarding the fractional part",
    "fmod": "Computes the floating-point remainder of division with the sign of the dividend",
    "remainder": "Computes the floating-point remainder with round-to-nearest quotient",
    "remquo": "Computes the floating-point remainder and part of the quotient",
    "copysign": "Combines the magnitude of one number with the sign of another",
    "nan": "Produces a quiet not-a-number value",
    "nextafter": "Steps a floating-point number to the next representable value toward a direction",
    "nexttoward": "Steps a floating-point number to the next representable value toward a long double direction",
    "fdim": "Computes the positive difference of two numbers, or zero if negative",
    "fmax": "Returns the larger of two floating-point numbers",
    "fmin": "Returns the smaller of two floating-point numbers",
    "fma": "Computes a fused multiply-add with a single rounding",
    "fpclassify": "Classifies a floating-point number as normal, subnormal, zero, infinite, or NaN",
    "isfinite": "Tests whether a floating-point number is finite, neither infinite nor NaN",
    "isinf": "Tests whether a floating-point number is infinite",
    "isnan": "Tests whether a floating-point number is NaN",
    "isnormal": "Tests whether a floating-point number is normal, neither zero, subnormal, infinite, nor NaN",
    "signbit": "Tests whether the sign bit of a floating-point number is set",
    # --- ctype ---
    "isalnum": "Tests whether a character is a letter or a decimal digit",
    "isalpha": "Tests whether a character is a letter",
    "isblank": "Tests whether a character is a space or tab blank",
    "iscntrl": "Tests whether a character is a control character",
    "isdigit": "Tests whether a character is a decimal digit",
    "isgraph": "Tests whether a character is printable and not a space",
    "islower": "Tests whether a character is a lowercase letter",
    "isprint": "Tests whether a character is printable, including space",
    "ispunct": "Tests whether a character is punctuation, printable but not alphanumeric or space",
    "isspace": "Tests whether a character is whitespace such as space, tab, or newline",
    "isupper": "Tests whether a character is an uppercase letter",
    "isxdigit": "Tests whether a character is a hexadecimal digit",
    "tolower": "Converts an uppercase letter character to lowercase",
    "toupper": "Converts a lowercase letter character to uppercase",
    # --- time ---
    "clock": "Reports processor time consumed by the program",
    "difftime": "Computes the difference in seconds between two calendar times",
    "mktime": "Converts a broken-down local time structure to calendar time",
    "time": "Gets the current calendar time as seconds since the epoch",
    "asctime": "Formats a broken-down time structure as a fixed-format string",
    "ctime": "Formats a calendar time as a fixed-format local time string",
    "strftime": "Formats a broken-down time into a string according to format directives",
    "timespec_get": "Gets the current time with nanosecond resolution into a timespec",
    "clock_gettime": "Reads a clock such as monotonic or realtime with nanosecond resolution",
    "clock_getres": "Reports the resolution of a clock",
    "nanosleep": "Suspends execution for a nanosecond-precision interval",
    # --- signal / locale / setjmp / assert / inttypes ---
    "raise": "Sends a signal to the calling program itself",
    "kill": "Sends a signal to a process or process group",
    "sigaction": "Examines or installs a signal handler with flags and a signal mask",
    "sigemptyset": "Initializes a signal set to contain no signals",
    "sigfillset": "Initializes a signal set to contain all signals",
    "sigaddset": "Adds one signal to a signal set",
    "sigdelset": "Removes one signal from a signal set",
    "sigismember": "Tests whether a signal belongs to a signal set",
    "sigprocmask": "Examines or changes the set of blocked signals",
    "setlocale": "Sets or queries the program locale for categories such as collation and formatting",
    "setjmp": "Saves the execution context so a later longjmp can jump back to this point",
    "longjmp": "Jumps back to a context saved by setjmp, unwinding the call stack",
    "siglongjmp": "Jumps back to a context saved by sigsetjmp, restoring the signal mask if saved",
    "assert": "Aborts with a diagnostic if a condition is false, unless NDEBUG disables it",
    "imaxabs": "Computes the absolute value of a maximum-width integer",
    "imaxdiv": "Computes maximum-width integer quotient and remainder together",
    "strtoimax": "Parses a string as a maximum-width signed integer in a given base",
    "strtoumax": "Parses a string as a maximum-width unsigned integer in a given base",
    "wcstoimax": "Parses a wide string as a maximum-width signed integer in a given base",
    "wcstoumax": "Parses a wide string as a maximum-width unsigned integer in a given base",
    # --- wchar / wctype ---
    "fgetwc": "Reads the next wide character from a file stream",
    "fgetws": "Reads a line of wide characters from a file stream into a buffer",
    "fputwc": "Writes a wide character to a file stream",
    "fputws": "Writes a wide-character string to a file stream",
    "getwc": "Reads the next wide character from a stream",
    "getwchar": "Reads the next wide character from standard input",
    "putwc": "Writes a wide character to a stream",
    "putwchar": "Writes a wide character to standard output",
    "ungetwc": "Pushes a wide character back onto a stream for the next read",
    "wprintf": "Writes formatted wide-character text to standard output",
    "fwprintf": "Writes formatted wide-character text to a file stream",
    "swprintf": "Writes formatted wide-character text into a size-limited wide buffer",
    "wscanf": "Reads formatted wide-character input from standard input",
    "fwscanf": "Reads formatted wide-character input from a file stream",
    "swscanf": "Parses formatted wide-character input from a wide string",
    "wcstod": "Parses a wide string as a double floating-point number",
    "wcstol": "Parses a wide string as a long integer in a given base",
    "wcstoul": "Parses a wide string as an unsigned long integer in a given base",
    "wcscpy": "Copies a wide-character string into a destination buffer",
    "wcsncpy": "Copies at most a given number of wide characters into a buffer",
    "wcscat": "Appends a wide-character string onto another wide string",
    "wcscmp": "Compares two wide-character strings by contents",
    "wcsncmp": "Compares at most a given number of wide characters of two wide strings",
    "wcschr": "Finds the first occurrence of a wide character inside a wide string",
    "wcsrchr": "Finds the last occurrence of a wide character inside a wide string",
    "wcsstr": "Finds the first occurrence of a wide substring inside a wide string",
    "wcstok": "Splits a wide-character string into tokens separated by wide delimiters",
    "wcslen": "Computes the length of a wide-character string in wide characters",
    "wmemcpy": "Copies a block of wide characters between memory areas",
    "wmemmove": "Copies a block of wide characters between possibly overlapping areas",
    "wmemcmp": "Compares two blocks of wide characters",
    "wmemchr": "Searches a block of wide characters for a given wide character",
    "wmemset": "Fills a block of wide characters with a repeated wide character value",
    "wcsftime": "Formats a broken-down time into a wide-character string",
    "btowc": "Converts a single byte to a wide character, or WEOF if invalid",
    "wctob": "Converts a wide character to a single byte if representable",
    "mbsinit": "Tests whether a multibyte conversion state is the initial state",
    "mbrlen": "Reports the byte length of the next multibyte character with conversion state",
    "mbrtowc": "Converts a multibyte character to a wide character with conversion state",
    "wcrtomb": "Converts a wide character to multibyte encoding with conversion state",
    "mbsrtowcs": "Converts a multibyte string to a wide-character string with conversion state",
    "wcsrtombs": "Converts a wide-character string to a multibyte string with conversion state",
    "iswalpha": "Tests whether a wide character is a letter",
    "iswdigit": "Tests whether a wide character is a decimal digit",
    "iswspace": "Tests whether a wide character is whitespace",
    "iswupper": "Tests whether a wide character is an uppercase letter",
    "iswlower": "Tests whether a wide character is a lowercase letter",
    "iswalnum": "Tests whether a wide character is a letter or a digit",
    "iswprint": "Tests whether a wide character is printable",
    "towlower": "Converts an uppercase wide character to lowercase",
    "towupper": "Converts a lowercase wide character to uppercase",
    # --- POSIX file / process / directory basics ---
    "open": "Opens a file by path and flags and returns a file descriptor, or -1 on failure",
    "creat": "Creates or truncates a file and returns a write-only file descriptor",
    "close": "Closes a file descriptor, releasing it for reuse",
    "read": "Reads bytes from a file descriptor into a buffer",
    "write": "Writes bytes from a buffer to a file descriptor",
    "lseek": "Moves the file offset of a file descriptor",
    "access": "Checks whether a file exists and is accessible with given permissions",
    "unlink": "Removes a name from the filesystem, deleting the file when its link count reaches zero",
    "rmdir": "Removes an empty directory",
    "mkdir": "Creates a new directory with given permission bits",
    "link": "Creates a hard link, another name for an existing file",
    "symlink": "Creates a symbolic link pointing to a target path",
    "readlink": "Reads the target path stored in a symbolic link",
    "stat": "Gets file status metadata such as size, permissions, and times by path",
    "lstat": "Gets file status metadata by path without following a final symbolic link",
    "fstat": "Gets file status metadata for an open file descriptor",
    "chmod": "Changes permission bits of a file by path",
    "chown": "Changes owner and group of a file by path",
    "truncate": "Resizes a file by path to a given length, extending with zeros or cutting it",
    "ftruncate": "Resizes an open file to a given length",
    "pipe": "Creates a pipe with a read end and a write end file descriptor pair",
    "dup": "Duplicates a file descriptor to the lowest free descriptor number",
    "dup2": "Duplicates a file descriptor onto a specified descriptor number",
    "fork": "Creates a child process that is a copy of the calling process",
    "execv": "Replaces the current process image with a program given by path and argument array",
    "execve": "Replaces the current process image with a program, arguments, and environment",
    "execl": "Replaces the current process image with a program and a variable argument list",
    "wait": "Waits for a child process to terminate and collects its exit status",
    "waitpid": "Waits for a specific child process to change state and collects its status",
    "getpid": "Returns the process identifier of the calling process",
    "getppid": "Returns the process identifier of the parent process",
    "getuid": "Returns the real user identifier of the calling process",
    "geteuid": "Returns the effective user identifier of the calling process",
    "sleep": "Suspends execution for a number of seconds",
    "usleep": "Suspends execution for a number of microseconds",
    "alarm": "Schedules a SIGALRM signal after a number of seconds",
    "pause": "Suspends execution until a signal arrives",
    "isatty": "Tests whether a file descriptor refers to a terminal",
    "ttyname": "Returns the name of the terminal device for a file descriptor",
    "getcwd": "Gets the current working directory path",
    "chdir": "Changes the current working directory",
    "opendir": "Opens a directory stream for listing its entries",
    "closedir": "Closes a directory stream",
    "rewinddir": "Resets a directory stream to the first entry",
    "seekdir": "Moves a directory stream to a position recorded earlier",
    "telldir": "Reports the current position of a directory stream",
    "fileno": "Returns the file descriptor underlying a stream",
    "fdopen": "Associates a stream with an existing file descriptor",
    "popen": "Starts a shell command as a child process connected by a pipe stream",
    "pclose": "Closes a pipe stream and waits for the child command to finish",
    "mkstemp": "Creates a uniquely named temporary file and opens it",
    "mkdtemp": "Creates a uniquely named temporary directory",
    "realpath": "Resolves a path to its canonical absolute form without symbolic links",
    "getopt": "Parses command-line options one at a time",
    "getopt_long": "Parses command-line options including long options",
}


def main():
    rows = [line.split("\t", 3) for line in SRC.read_text().splitlines()]
    # name -> {qualified subject: (title, aliases)}
    subjects = {}
    for kind, title, stmt, aliases in rows:
        subject = stmt.split(" ", 1)[0]
        if "::" not in subject:
            continue
        name = subject.rsplit("::", 1)[1]
        subjects.setdefault(name, {})[subject] = (title, aliases)

    def canonical(name):
        cands = subjects.get(name, {})
        if not cands:
            return None
        for owner in OWNER_PRIORITY:
            q = f"{owner}::{name}"
            if q in cands:
                return q
        return sorted(cands)[0]

    missing = [n for n in PURPOSE if canonical(n) is None]
    if missing:
        raise SystemExit(f"gloss names absent from patch: {missing}")

    out_rows = list(rows)
    for name, gloss in PURPOSE.items():
        q = canonical(name)
        title, aliases = subjects[name][q]
        out_rows.append(
            ["purpose", title, f"{q} purpose: {gloss}.", aliases])
    OUT.mkdir(exist_ok=True)
    (OUT / "facts.tsv").write_text(
        "\n".join("\t".join(r) for r in out_rows) + "\n")
    print(f"base={len(rows)} purpose_added={len(PURPOSE)} "
          f"total={len(out_rows)} distinct_subjects="
          f"{len({s for m in subjects.values() for s in m})}")


if __name__ == "__main__":
    main()
