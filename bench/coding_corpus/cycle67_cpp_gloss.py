#!/usr/bin/env python3
"""Cycle 67 C++ regex/locale purpose gloss (SPEC 12.67).

Self-authored gloss, same rule as cycles 47-49/57-66: written
from general C++ library knowledge, no external text copied
or consulted. Bounded scope, stated: the regex and locale
remainder named in the cycle-66 next candidates -- top-level
regex types and aliases (basic_regex, match_results,
sub_match, regex_error, regex_iterator, regex_token_iterator,
regex_traits, wregex, the char/wchar iterator and sub-match
aliases, regex_constants enums), the non-alias, non-operator,
non-constructor members of basic_regex / match_results /
sub_match / regex_error / regex_traits, and the locale
surface (locale and its classic/combine/facet/global/id/name/
none members, collate/ctype/codecvt/messages/money/num/time
facets and byname forms, get_money/put_money, use_facet/
has_facet, setlocale/localeconv/lconv, chars_format).
std::format itself has no subject in the patch, so the format
remainder is only chars_format here. Type aliases inside
classes, operators, constructors/destructors and assignment
are out of scope. Sealed fresh11 (8 symptom queries inside
the scope) prices it; base 0/8 alone and in prod mix.

Transform: read the preserved pre-67 adopted patch
(out-cpp-stdlib-pre67), append
one purpose fact per glossed subject, write
out-cpp-stdlib-gloss67/facts.tsv. Existing facts
byte-unchanged and keep their order; alias column copied
from the subject's kind fact.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-cpp-stdlib-pre67" / "facts.tsv"
OUT = (Path(sys.argv[2]) / "facts.tsv") if len(sys.argv) > 2 else HERE / "out-cpp-stdlib-gloss67" / "facts.tsv"

_RAW = """
std::basic_regex|Class template holding a compiled regular expression pattern used for matching text
std::match_results|Container holding the results of a regex match, the whole match plus each capture group
std::sub_match|One captured group of a regex match, a range of characters with a matched flag
std::regex_error|Exception thrown when a regular expression pattern is invalid or matching fails
std::regex_iterator|Iterator that walks through every regex match in a text sequence one by one
std::regex_token_iterator|Iterator over regex sub-matches or over the text pieces between matches, for splitting
std::regex_traits|Traits class supplying character classification and collation rules to basic_regex
std::wregex|Regular expression type for wide character strings
std::cregex_iterator|Regex match iterator over a C-style character string
std::sregex_iterator|Regex match iterator over a std::string, iterating every match in the string
std::wcregex_iterator|Regex match iterator over a wide C-style character string
std::wsregex_iterator|Regex match iterator over a wide std::wstring
std::cregex_token_iterator|Token iterator splitting a C-style string by regex matches
std::sregex_token_iterator|Token iterator splitting a std::string by regex matches or extracting capture groups
std::wcregex_token_iterator|Token iterator splitting a wide C-style string by regex matches
std::wsregex_token_iterator|Token iterator splitting a wide std::wstring by regex matches
std::csub_match|Capture group result for a C-style character string match
std::ssub_match|Capture group result for a std::string match
std::wcsub_match|Capture group result for a wide C-style character string match
std::wssub_match|Capture group result for a wide std::wstring match
std::regex_constants::error_type|Enumeration of regex error codes reported by regex_error
std::regex_constants::match_flag_type|Enumeration of flags controlling how regex matching is performed
std::regex_constants::syntax_option_type|Enumeration of flags selecting regex grammar and syntax options
std.basic_regex::ECMAScript|Regex syntax flag selecting the ECMAScript JavaScript style pattern grammar, the default
std.basic_regex::assign|Replaces the compiled pattern of a basic_regex with a new pattern string
std.basic_regex::awk|Regex syntax flag selecting the POSIX awk pattern grammar
std.basic_regex::basic|Regex syntax flag selecting the POSIX basic regular expression grammar
std.basic_regex::collate|Regex syntax flag making character ranges and classes follow locale collation order
std.basic_regex::egrep|Regex syntax flag selecting the POSIX egrep pattern grammar
std.basic_regex::extended|Regex syntax flag selecting the POSIX extended regular expression grammar
std.basic_regex::flags|Returns the syntax option flags the basic_regex pattern was compiled with
std.basic_regex::getloc|Returns the locale imbued into a basic_regex
std.basic_regex::grep|Regex syntax flag selecting the POSIX grep pattern grammar
std.basic_regex::icase|Regex syntax flag making pattern matching ignore letter case, case-insensitive matching
std.basic_regex::imbue|Sets the locale a basic_regex uses for character classification and collation
std.basic_regex::mark_count|Returns how many capture groups, parenthesized subexpressions, a pattern contains
std.basic_regex::multiline|Regex syntax flag making caret and dollar match at line boundaries in multiline text
std.basic_regex::nosubs|Regex syntax flag saying capture groups need not be stored, only whether text matches
std.basic_regex::optimize|Regex syntax flag asking for faster matching at the cost of slower pattern compilation
std.basic_regex::swap|Exchanges the compiled patterns of two basic_regex objects
std.match_results::begin|Iterator to the first capture group result in match_results
std.match_results::cbegin|Const iterator to the first capture group result in match_results
std.match_results::cend|Const iterator past the last capture group result in match_results
std.match_results::empty|Reports whether match_results holds no match result at all
std.match_results::end|Iterator past the last capture group result in match_results
std.match_results::format|Builds a replacement string from a regex match using dollar references to capture groups
std.match_results::get_allocator|Returns the allocator used by match_results
std.match_results::length|Returns the character length of a capture group or of the whole regex match
std.match_results::max_size|Returns the maximum number of capture group results match_results can hold
std.match_results::position|Returns the starting offset of a capture group or of the whole regex match in the text
std.match_results::prefix|Returns the text before the regex match as a sub_match
std.match_results::ready|Reports whether match_results holds a completed match attempt result
std.match_results::size|Returns how many capture group results match_results holds, including the whole match
std.match_results::str|Returns the text of a capture group or of the whole regex match as a string
std.match_results::suffix|Returns the text after the regex match as a sub_match
std.match_results::swap|Exchanges the contents of two match_results objects
std.sub_match::compare|Compares the captured text of a sub_match with a string or another sub_match
std.sub_match::length|Returns the character length of the captured text in a sub_match
std.sub_match::matched|Flag in sub_match saying whether that capture group actually participated in the match
std.sub_match::str|Returns the text captured by one parenthesized group of a regex match as a string
std.sub_match::swap|Exchanges the contents of two sub_match objects
std.regex_error::code|Returns the error code describing why regex compilation or matching failed
std.regex_traits::getloc|Returns the locale imbued into regex_traits
std.regex_traits::imbue|Sets the locale regex_traits uses for character classification
std.regex_traits::isctype|Tests whether a character belongs to a named character class such as digit or alpha
std.regex_traits::length|Returns the length of a null-terminated character string for regex_traits
std.regex_traits::lookup_classname|Looks up a character class name such as alpha or digit for a bracket expression
std.regex_traits::lookup_collatename|Looks up a collating element name for a bracket expression in a regex pattern
std.regex_traits::transform|Produces a sort key string for locale collation comparison of a character sequence
std.regex_traits::transform_primary|Produces a primary sort key ignoring case and accents for collation comparison
std.regex_traits::translate|Maps a character to its canonical form for regex matching
std.regex_traits::translate_nocase|Maps a character to a case-folded form for case-insensitive regex matching
std.regex_traits::value|Converts a digit character in a given radix to its numeric value for back references
std::locale|Set of locale facets describing language and regional conventions for formatting and collation
std.locale::classic|Returns the classic C locale with default English conventions
std.locale::combine|Builds a locale copying one named facet category from another locale
std.locale::facet|Base class for locale facets, the replaceable convention components of a locale
std.locale::global|Installs a locale as the global default locale for streams and returns the previous one
std.locale::id|Identifier object naming one locale facet type for lookup in a locale
std.locale::name|Returns the name of a locale, or an asterisk for a combined unnamed locale
std.locale::none|Locale category constant selecting no facet categories
std::collate|Locale facet comparing strings for locale-aware alphabetical ordering and hashing
std::collate_byname|Collate facet loaded by name from a named locale for string ordering
std::ctype|Locale facet classifying and converting characters, such as upper case and digit tests
std::ctype_byname|Ctype facet loaded by name from a named locale for character classification
std::ctype_base|Base class holding character classification category constants for ctype facets
std::codecvt|Locale facet converting between character encodings, such as wide and multibyte text
std::codecvt_byname|Codecvt facet loaded by name from a named locale for encoding conversion
std::codecvt_base|Base class holding result codes for codecvt encoding conversion
std::codecvt_mode|Enumeration of options controlling codecvt Unicode conversion byte order and headers
std::codecvt_utf8|Facet converting between UTF-8 bytes and wide characters
std::codecvt_utf16|Facet converting between UTF-16 bytes and wide characters
std::codecvt_utf8_utf16|Facet converting between UTF-8 and UTF-16 encodings
std::messages|Locale facet retrieving localized message catalog strings by set and message id
std::messages_byname|Messages facet loaded by name from a named locale for message catalogs
std::messages_base|Base class holding the catalog handle type for messages facets
std::money_base|Base class holding the pattern type describing monetary amount layout
std::money_get|Locale facet parsing a monetary amount from a character sequence
std::money_put|Locale facet formatting a monetary amount as text with currency conventions
std::moneypunct|Locale facet holding monetary punctuation conventions such as currency symbol and decimal point
std::moneypunct_byname|Moneypunct facet loaded by name from a named locale for currency conventions
std::num_get|Locale facet parsing numbers from text according to locale conventions
std::num_put|Locale facet formatting numbers as text according to locale conventions such as thousands separators
std::time_base|Base class holding date and time ordering constants for time facets
std::time_get|Locale facet parsing dates and times from text according to locale conventions
std::time_get_byname|Time_get facet loaded by name from a named locale for date parsing
std::time_put|Locale facet formatting dates and times as text according to locale conventions
std::time_put_byname|Time_put facet loaded by name from a named locale for date formatting
std::get_money|Stream manipulator reading a monetary amount from a stream using locale rules
std::put_money|Stream manipulator writing a monetary amount to a stream using locale rules
std::use_facet|Retrieves a named facet type from a locale, throwing if the facet is absent
std::has_facet|Tests whether a locale contains a named facet type
std::setlocale|Sets or queries the C locale for a category such as numeric or time formatting
std::localeconv|Returns the numeric and monetary formatting conventions of the current C locale
std::lconv|Struct holding C locale numeric and monetary formatting conventions such as decimal point
std::chars_format|Enumeration selecting fixed, scientific, hex, or general format for to_chars number conversion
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
    print(f"gloss67: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
