#!/usr/bin/env python3
"""Cycle 68 C++ recovered-header purpose gloss (SPEC 12.68).

Self-authored gloss, same rule as cycles 47-49/57-67: written
from general C++ library knowledge, no external text copied
or consulted. Bounded scope, stated: the 50 subjects the
cycle-68 atomizer coverage fix recovered from the execution /
format / print / stop_token synopses that carry no purpose
fact yet (std::print / std::println already had one from the
ostream overload and are excluded). Nothing outside the
recovered set is glossed. Sealed fresh12 (8 symptom queries
inside the recovered scope) prices coverage alone vs
coverage+gloss; in-set prices dilution.

Transform: read out-cpp-stdlib-cov68 (coverage form with the
48/49/58/63/64/67 gloss chain re-applied), append one
purpose fact per subject, write out-cpp-stdlib-gloss68.
Existing facts byte-unchanged and keep their order; alias
column copied from the subject's kind fact.

Usage: cycle68_cpp_gloss.py [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else \
    HERE / "out-cpp-stdlib-cov68" / "facts.tsv"
OUT = (Path(sys.argv[2]) / "facts.tsv") if len(sys.argv) > 2 else \
    HERE / "out-cpp-stdlib-gloss68" / "facts.tsv"

_RAW = """
std.basic_format_string::basic_format_string|Constructor checking a format string literal against the argument types at compile time
std.format_to_n_result::out|Output iterator position after the last character written by format_to_n
std.format_to_n_result::size|Number of characters format_to_n would have written without the limit
std.nostopstate_t::nostopstate_t|Constructor of the tag type meaning a stop_source has no shared stop state
std::basic_format_arg|Type-erased holder for one argument passed to a formatting function
std::basic_format_args|Type-erased view over the whole argument list of a formatting call
std::basic_format_context|Context object a formatter writes formatted output through during std::format
std::basic_format_parse_context|Context object a formatter parses its format specification from
std::basic_format_string|Compile-time checked format string type pairing a literal with argument types
std::enable_nonlocking_formatter_optimization|Flag allowing a formatter to be used without locking in print functions
std::execution::par|Execution policy object requesting parallel execution of an algorithm on multiple threads
std::execution::par_unseq|Execution policy object requesting parallel and vectorized unsequenced execution
std::execution::parallel_policy|Policy type indicating an algorithm may run in parallel on multiple threads
std::execution::parallel_unsequenced_policy|Policy type indicating parallel execution with unsequenced vectorized operations
std::execution::seq|Execution policy object requesting sequential execution of an algorithm in order
std::execution::sequenced_policy|Policy type indicating an algorithm runs sequentially in the calling thread
std::execution::unseq|Execution policy object requesting unsequenced vectorized execution in one thread
std::execution::unsequenced_policy|Policy type indicating operations may be vectorized and interleaved in one thread
std::format|Builds a string from a format string with brace placeholders filled by argument values
std::format_args|Type-erased formatting arguments for the character format context
std::format_context|Formatting context for char output used by std::format
std::format_error|Exception thrown when a format string or argument is invalid at runtime
std::format_kind|Variable template selecting how a range is rendered by formatting, map set sequence or string
std::format_parse_context|Parse context for char format specifications inside braces
std::format_string|Checked format string type for char text with brace placeholders
std::format_to|Writes formatted text with brace placeholders to an output iterator
std::format_to_n|Writes at most a given number of formatted characters to an output iterator
std::format_to_n_result|Result of format_to_n holding the output iterator and the full formatted size
std::formatted_size|Returns how many characters formatting the arguments would produce
std::formatter|Customization point type that renders a value inside std::format brace placeholders
std::is_execution_policy|Trait detecting whether a type is a standard execution policy
std::is_execution_policy_v|Boolean value of the is_execution_policy trait for a type
std::make_format_args|Packages arguments into type-erased format_args for vformat
std::make_wformat_args|Packages arguments into type-erased wide format arguments for vformat
std::nostopstate|Tag object constructing a stop_source with no shared stop state, never stoppable
std::nostopstate_t|Tag type meaning a stop_source has no shared stop state
std::range_format|Enumeration selecting how a range is formatted, disabled map set sequence string or debug string
std::range_formatter|Formatter base that renders a range element by element with separators
std::stop_callback|Registers a callback invoked when a stop is requested through a stop token
std::stop_source|Object that requests cooperative cancellation observed through its stop token
std::stop_token|Handle a thread checks to learn whether cooperative cancellation was requested
std::vformat|Formats text from a runtime format string and prepackaged type-erased arguments
std::vformat_to|Writes runtime-format-string output with prepackaged arguments to an output iterator
std::visit_format_arg|Deprecated visitor dispatch over one type-erased format argument
std::vprint_nonunicode|Writes formatted text to a stream without unicode transcoding using prepackaged arguments
std::vprint_unicode|Writes formatted text to a stream with unicode transcoding using prepackaged arguments
std::wformat_args|Type-erased formatting arguments for the wide character format context
std::wformat_context|Formatting context for wide character output used by std::format
std::wformat_parse_context|Parse context for wide character format specifications inside braces
std::wformat_string|Checked format string type for wide character text with brace placeholders
"""

GLOSS = {}
for _line in _RAW.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    GLOSS[_subj] = _text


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
    print(f"gloss68: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
