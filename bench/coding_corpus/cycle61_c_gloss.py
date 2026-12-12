#!/usr/bin/env python3
"""Cycle 61 C remainder purpose gloss (SPEC 12.61).

Self-authored gloss, same rule as cycles 46-49/57-60: written
from general C/POSIX library knowledge, no external text copied
or consulted. Scope is explicit and bounded -- the remainder
cycle 59 left out, function subjects only: math float/long-double
variants and remainder (Bessel, exp10/pow10, scalb, significand,
sincos, comparison macros), complex core, tgmath type-generic
forms, wchar remainder plus wctype classification, termios
terminal control, and sched CPU sets / scheduling / namespaces.
Constants and types (FP_*, M_*, CLONE_*, SCHED_*, cc_t, cpu_set_t,
...) and stray header subjects (sched::calloc etc.) are out of
scope; coverage claims are limited to the subjects glossed here.

Two gloss sources, both self-authored:
1. PURPOSE below: explicit per-subject gloss for base functions.
2. Derived variants: a variant subject (float/long-double suffix,
   _unlocked, _l locale form, CPU_*_S sized form, tgmath
   type-generic form) reuses its base function's gloss -- authored
   here or already in the patch from earlier cycles -- with a
   stated precision/form suffix. The derivation rules and the
   exclusion set are explicit in code; every derived subject is
   asserted present and previously unglossed.

Transform: read out-c-musl/facts.tsv (the adopted cycle-59 form),
append one `purpose` fact per glossed subject. Existing facts
byte-unchanged and keep their order.

Usage: cycle61_c_gloss.py [src_facts] [out_dir]
Defaults: out-c-musl-gloss59/facts.tsv -> out-c-musl-gloss61/ (cycle 62: adopted form copied to out-c-musl/facts.tsv)
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
complex::CMPLX|Builds a complex number from its real and imaginary parts
complex::cabs|Computes the magnitude, the absolute value, of a complex number
complex::cacos|Computes the arc cosine of a complex number
complex::cacosh|Computes the inverse hyperbolic cosine of a complex number
complex::carg|Computes the phase angle, the argument, of a complex number
complex::casin|Computes the arc sine of a complex number
complex::casinh|Computes the inverse hyperbolic sine of a complex number
complex::catan|Computes the arc tangent of a complex number
complex::catanh|Computes the inverse hyperbolic tangent of a complex number
complex::ccos|Computes the cosine of a complex number
complex::ccosh|Computes the hyperbolic cosine of a complex number
complex::cexp|Computes the exponential of a complex number
complex::cimag|Extracts the imaginary part of a complex number
complex::clog|Computes the natural logarithm of a complex number
complex::conj|Returns the complex conjugate, flipping the sign of the imaginary part
complex::cpow|Raises a complex number to a complex power
complex::cproj|Projects a complex number onto the Riemann sphere, mapping infinities to a single point
complex::creal|Extracts the real part of a complex number
complex::csin|Computes the sine of a complex number
complex::csinh|Computes the hyperbolic sine of a complex number
complex::csqrt|Computes the square root of a complex number
complex::ctan|Computes the tangent of a complex number
complex::ctanh|Computes the hyperbolic tangent of a complex number
math::acosf|Computes the arc cosine, the angle whose cosine is the argument, in float precision
math::acosl|Computes the arc cosine, the angle whose cosine is the argument, in long double precision
math::drem|Computes the IEEE remainder of a division, rounded to nearest
math::exp10|Computes ten raised to the given power
math::finite|Reports whether a value is finite, neither infinite nor NaN
math::isgreater|Reports whether the first value is greater than the second, without raising on NaN
math::isgreaterequal|Reports whether the first value is greater than or equal to the second, without raising on NaN
math::isless|Reports whether the first value is less than the second, without raising on NaN
math::islessequal|Reports whether the first value is less than or equal to the second, without raising on NaN
math::islessgreater|Reports whether the two values are ordered, one strictly less than the other, without raising on NaN
math::isunordered|Reports whether either value is NaN so the pair has no ordering
math::j0|Computes the Bessel function of the first kind of order zero
math::j1|Computes the Bessel function of the first kind of order one
math::jn|Computes the Bessel function of the first kind of a chosen order
math::lgamma_r|Computes the logarithm of the gamma function, reporting the sign through a pointer instead of a global
math::pow10|Computes ten raised to the given power
math::scalb|Scales a value by a power of two given as a floating exponent
math::significand|Extracts the significand, the mantissa scaled into the range one to two
math::sincos|Computes both the sine and the cosine of an angle in one call
math::y0|Computes the Bessel function of the second kind of order zero
math::y1|Computes the Bessel function of the second kind of order one
math::yn|Computes the Bessel function of the second kind of a chosen order
wchar::fwide|Sets or queries whether a stream is byte-oriented or wide-oriented
wchar::iswblank|Reports whether a wide character is a blank, a space or tab
wchar::iswcntrl|Reports whether a wide character is a control character
wchar::iswctype|Reports whether a wide character belongs to a named character class
wchar::iswgraph|Reports whether a wide character has a visible glyph, printable and not a space
wchar::iswpunct|Reports whether a wide character is punctuation
wchar::iswxdigit|Reports whether a wide character is a hexadecimal digit
wchar::mbsnrtowcs|Converts a bounded multibyte string into wide characters, at most a given number of bytes
wchar::open_wmemstream|Opens a wide-character stream that writes into a dynamically grown memory buffer
wchar::vfwprintf|Writes formatted wide output to a stream, taking arguments from a va_list
wchar::vfwscanf|Reads formatted wide input from a stream, taking arguments from a va_list
wchar::vswprintf|Writes formatted wide output into a bounded wide string buffer, taking arguments from a va_list
wchar::vswscanf|Reads formatted wide input from a wide string, taking arguments from a va_list
wchar::vwprintf|Writes formatted wide output to standard output, taking arguments from a va_list
wchar::vwscanf|Reads formatted wide input from standard input, taking arguments from a va_list
wchar::wcpcpy|Copies a wide string and returns a pointer to its terminating null, for chaining appends
wchar::wcpncpy|Copies a bounded number of wide characters and returns a pointer past the last one written
wchar::wcscasecmp|Compares two wide strings ignoring letter case
wchar::wcscoll|Compares two wide strings by the collation order of the current locale
wchar::wcscspn|Measures the initial span of a wide string containing none of a set of wide characters
wchar::wcsdup|Duplicates a wide string into newly allocated memory
wchar::wcsncasecmp|Compares a bounded number of wide characters ignoring letter case
wchar::wcsncat|Appends a bounded number of wide characters to the end of a wide string
wchar::wcsnlen|Measures the length of a wide string, looking at no more than a given number of characters
wchar::wcsnrtombs|Converts a bounded wide string into multibyte characters, at most a given number of wide characters
wchar::wcspbrk|Finds the first wide character in a string that belongs to a given set
wchar::wcsspn|Measures the initial span of a wide string made only of characters from a given set
wchar::wcswcs|Finds a wide substring inside another wide string
wchar::wcswidth|Measures how many terminal columns a wide string occupies when printed
wchar::wcsxfrm|Transforms a wide string so plain comparison gives locale collation order
wchar::wctype|Looks up a named wide character class for use with iswctype
wchar::wcwidth|Finds how many terminal columns a single wide character occupies when printed
wctype::iswalnum|Reports whether a wide character is alphanumeric, a letter or a digit
wctype::iswalpha|Reports whether a wide character is a letter
wctype::iswblank|Reports whether a wide character is a blank, a space or tab
wctype::iswcntrl|Reports whether a wide character is a control character
wctype::iswctype|Reports whether a wide character belongs to a named character class
wctype::iswdigit|Reports whether a wide character is a decimal digit
wctype::iswgraph|Reports whether a wide character has a visible glyph, printable and not a space
wctype::iswlower|Reports whether a wide character is a lowercase letter
wctype::iswprint|Reports whether a wide character is printable, including the space
wctype::iswpunct|Reports whether a wide character is punctuation
wctype::iswspace|Reports whether a wide character is whitespace
wctype::iswupper|Reports whether a wide character is an uppercase letter
wctype::iswxdigit|Reports whether a wide character is a hexadecimal digit
wctype::towctrans|Applies a named wide character mapping, such as case conversion, to a character
wctype::towlower|Converts a wide character to lowercase
wctype::towupper|Converts a wide character to uppercase
wctype::wctrans|Looks up a named wide character mapping for use with towctrans
wctype::wctype|Looks up a named wide character class for use with iswctype
termios::cfgetispeed|Reads the input baud rate stored in a terminal settings structure
termios::cfgetospeed|Reads the output baud rate stored in a terminal settings structure
termios::cfmakeraw|Puts terminal settings into raw mode so keystrokes arrive immediately without echo or line editing
termios::cfsetispeed|Sets the input baud rate in a terminal settings structure
termios::cfsetospeed|Sets the output baud rate in a terminal settings structure
termios::cfsetspeed|Sets both the input and output baud rates in a terminal settings structure
termios::tcdrain|Waits until all output written to a terminal has actually been transmitted
termios::tcflow|Suspends or resumes terminal output, or sends start and stop characters
termios::tcflush|Discards terminal input or output that has been received or written but not yet processed
termios::tcgetattr|Reads the current settings of a terminal, such as echo and canonical mode
termios::tcgetsid|Returns the session identifier of the process group controlling a terminal
termios::tcgetwinsize|Reads the terminal window size, its rows and columns
termios::tcsendbreak|Sends a break signal, a stream of zero bits, on a terminal line
termios::tcsetattr|Applies new settings to a terminal, such as raw mode or a changed baud rate
termios::tcsetwinsize|Sets the terminal window size, its rows and columns
sched::CPU_ALLOC|Allocates a CPU set large enough for a chosen number of CPUs
sched::CPU_ALLOC_SIZE|Computes the byte size of a CPU set for a chosen number of CPUs
sched::CPU_AND|Intersects two CPU sets, keeping only CPUs present in both
sched::CPU_CLR|Removes one CPU from a CPU set
sched::CPU_COUNT|Counts how many CPUs are set in a CPU set
sched::CPU_EQUAL|Reports whether two CPU sets contain exactly the same CPUs
sched::CPU_FREE|Frees a CPU set allocated with CPU_ALLOC
sched::CPU_ISSET|Reports whether a given CPU is present in a CPU set
sched::CPU_OR|Unions two CPU sets, keeping CPUs present in either
sched::CPU_SET|Adds one CPU to a CPU set
sched::CPU_XOR|Symmetric-differences two CPU sets, keeping CPUs present in exactly one
sched::CPU_ZERO|Empties a CPU set, clearing every CPU
sched::clone|Creates a child thread or process sharing chosen parts of the parent, such as memory and file descriptors
sched::sched_get_priority_max|Returns the highest scheduling priority available under a policy
sched::sched_get_priority_min|Returns the lowest scheduling priority available under a policy
sched::sched_getaffinity|Reads the set of CPU cores a process or thread is allowed to run on
sched::sched_getcpu|Returns the number of the CPU core the calling thread is currently running on
sched::sched_getparam|Reads the scheduling parameters, such as priority, of a process or thread
sched::sched_getscheduler|Reads the scheduling policy, such as FIFO or round-robin, of a process or thread
sched::sched_rr_get_interval|Reads the round-robin time quantum granted to a process or thread
sched::sched_setaffinity|Pins a process or thread to run only on the CPU cores in a given set
sched::sched_setparam|Sets the scheduling parameters, such as priority, of a process or thread
sched::sched_setscheduler|Sets the scheduling policy and priority of a process or thread
sched::sched_yield|Voluntarily gives up the CPU so other runnable threads can run
sched::setns|Moves the calling thread into an existing namespace, such as a network or mount namespace
sched::unshare|Detaches parts of the execution context, such as namespaces, so later changes do not affect the parent
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss

AREAS = ("math", "complex", "tgmath", "wchar", "wctype", "termios", "sched")

# Unglossed subjects in scope areas that stay unglossed: constants,
# types, and stray subjects pulled in from other headers.
EXCLUDE = {
    "sched::calloc", "sched::free", "sched::memcmp",
    "sched::memcpy", "sched::memset", "sched::cpu_set_t",
    "sched::sched_param", "sched::CPU_SETSIZE", "sched::CSIGNAL",
    "termios::NCCS", "termios::cc_t", "termios::speed_t",
    "termios::tcflag_t", "wchar::NULL", "wchar::WCHAR_MAX",
    "wchar::WCHAR_MIN", "wchar::WEOF", "wchar::tm",
    "wctype::WEOF", "wctype::wctrans_t",
    "complex::I", "complex::complex",
    "math::HUGE", "math::HUGE_VAL", "math::HUGE_VALF",
    "math::HUGE_VALL", "math::INFINITY", "math::MAXFLOAT",
    "math::NAN", "math::math_errhandling", "math::signgam",
}

# Variant subject -> (base subject, suffix appended to base gloss).
SPECIAL = {
    "complex::CMPLXF": ("complex::CMPLX", ", in float precision"),
    "complex::CMPLXL": ("complex::CMPLX", ", in long double precision"),
    "math::lgammaf_r": ("math::lgamma_r", ", computed in float precision"),
    "math::lgammal_r": ("math::lgamma_r", ", computed in long double precision"),
    "wchar::wcstof": ("wchar::wcstod", ", returning a float"),
    "wchar::wcstold": ("wchar::wcstod", ", returning a long double"),
    "wchar::wcstoll": ("wchar::wcstol", ", returning a long long"),
    "wchar::wcstoull": ("wchar::wcstoul", ", returning an unsigned long long"),
}


def is_excluded(subj):
    if subj in EXCLUDE:
        return True
    name = subj.split("::")[-1]
    # Constants: all-caps names other than the CPU set operations.
    if name.isupper() and not name.startswith("CPU_"):
        return True
    return False


def derive(subj, gloss_of):
    """Return derived gloss for a variant subject, or None."""
    area, _, name = subj.partition("::")
    if subj in SPECIAL:
        base, suffix = SPECIAL[subj]
        return gloss_of(base) + suffix
    if area == "tgmath":
        for base_area in ("math", "complex"):
            base = f"{base_area}::{name}"
            g = gloss_of(base, required=False)
            if g:
                return ("Type-generic form that selects the variant "
                        "matching the argument type: "
                        + g[0].lower() + g[1:])
        return None
    if name.endswith("_unlocked"):
        return (gloss_of(f"{area}::{name[:-9]}")
                + ", without locking the stream")
    if name.endswith("_l"):
        return (gloss_of(f"{area}::{name[:-2]}")
                + ", using an explicit locale object")
    if name.endswith("_S") and name.startswith("CPU_"):
        return (gloss_of(f"{area}::{name[:-2]}")
                + ", with an explicit set size")
    if name.endswith("f") and area in ("math", "complex"):
        g = gloss_of(f"{area}::{name[:-1]}", required=False)
        if g:
            return g + ", computed in float precision"
    if name.endswith("l") and area in ("math", "complex"):
        g = gloss_of(f"{area}::{name[:-1]}", required=False)
        if g:
            return g + ", computed in long double precision"
    return None


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-c-musl-gloss59" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl-gloss61"
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    subjects = {}
    existing_gloss = {}
    for kind, title, stmt, aliases in rows:
        subj = stmt.split(" ", 1)[0]
        subjects.setdefault(subj, (title, aliases))
        if kind == "purpose":
            existing_gloss[subj] = stmt.split(" purpose: ", 1)[1].rstrip(".")

    def gloss_of(subj, required=True):
        if subj in PURPOSE:
            return PURPOSE[subj]
        if subj in existing_gloss:
            return existing_gloss[subj]
        if required:
            raise SystemExit(f"base gloss missing for {subj}")
        return None

    gloss = dict(PURPOSE)
    skipped = []
    for subj in sorted(subjects):
        area = subj.split("::")[0]
        if area not in AREAS or subj in existing_gloss or subj in gloss:
            continue
        if subj not in SPECIAL and is_excluded(subj):
            skipped.append(subj)
            continue
        g = derive(subj, gloss_of)
        if g is None:
            skipped.append(subj)
        else:
            gloss[subj] = g

    missing = [s for s in gloss if s not in subjects]
    if missing:
        raise SystemExit(f"gloss subjects absent from patch: {missing}")
    dup = [s for s in gloss if s in existing_gloss]
    if dup:
        raise SystemExit(f"gloss subjects already glossed: {dup}")

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "facts.tsv", "w") as f:
        for row in rows:
            f.write("\t".join(row) + "\n")
        for subj in sorted(gloss):
            title, aliases = subjects[subj]
            f.write("\t".join(
                ("purpose", title, f"{subj} purpose: {gloss[subj]}.", aliases)) + "\n")
    from collections import Counter
    by_area = Counter(s.split("::")[0] for s in gloss)
    print(f"base={len(rows)} gloss={len(gloss)} "
          f"(authored={len(PURPOSE)} derived={len(gloss)-len(PURPOSE)}) "
          f"total={len(rows)+len(gloss)} by_area={dict(sorted(by_area.items()))}")
    print(f"skipped_in_scope={len(skipped)}: {' '.join(skipped)}")


if __name__ == "__main__":
    main()
