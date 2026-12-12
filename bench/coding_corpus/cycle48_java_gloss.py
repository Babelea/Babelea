#!/usr/bin/env python3
"""Cycle 48 Java recovered-name purpose gloss (SPEC 12.48).

Self-authored gloss, same rule as cycle 47: written from
general Java library knowledge, no external text copied or
consulted. Scope: the common names recovered by the cycle-48
atomizer fixes (lexer, annotation-array braces, inherited
members from non-public supertypes) that a working programmer
reaches for first -- String, Collections, StringBuilder /
StringBuffer inherited members, FileSystems. The rest of the
120 recovered subjects (Cipher/Signature/DecimalFormat
machinery etc.) are out of scope.

Transform: read out-java-std-cov48gloss47/facts.tsv (cycle-48
structure + cycle-47 purpose table), append one `purpose`
fact per PURPOSE subject. Existing facts byte-unchanged.

Usage: cycle48_java_gloss.py [src_facts] [out_dir]
Defaults: out-java-std-cov48gloss47/facts.tsv ->
out-java-std-covgloss48/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
java.lang.String::repeat|Builds a text by repeating this string a given number of times
java.lang.String::format|Builds a text from a template with placeholders filled by values
java.lang.String::formatted|Fills the placeholders of this template string with given values
java.lang.String::valueOf|Turns a value of any type into its text form
java.lang.String::copyValueOf|Builds a string from the characters in a character array
java.lang.String::toCharArray|Returns the characters of the string as a new character array
java.lang.String::transform|Applies a function to the whole string and returns its result
java.lang.String::chars|Streams the character codes of the string as integers
java.lang.String::codePoints|Streams the Unicode code points of the string
java.lang.String::intern|Returns the canonical pooled instance of this string
java.lang.String::toString|Returns the string itself as its text form
java.util.Collections::reverse|Flips the order of elements in a list in place
java.util.Collections::swap|Exchanges the elements at two positions in a list
java.lang.StringBuilder::length|Returns how many characters the builder currently holds
java.lang.StringBuilder::capacity|Returns how many characters fit before the storage must grow
java.lang.StringBuilder::charAt|Returns the character at a given index position
java.lang.StringBuilder::setCharAt|Replaces the character at a given index position
java.lang.StringBuilder::setLength|Changes the length, truncating or padding with null characters
java.lang.StringBuilder::ensureCapacity|Grows the storage so at least a given capacity fits
java.lang.StringBuilder::trimToSize|Shrinks the storage to fit the current contents exactly
java.lang.StringBuilder::substring|Extracts a slice of the built text between two index positions
java.lang.StringBuilder::subSequence|Returns a view over a slice of the built text
java.lang.StringBuilder::getChars|Copies a range of characters into a character array
java.lang.StringBuilder::codePointAt|Returns the Unicode code point at a given index position
java.lang.StringBuilder::chars|Streams the character codes of the built text as integers
java.lang.StringBuilder::codePoints|Streams the Unicode code points of the built text
java.lang.StringBuffer::chars|Streams the character codes of the built text as integers
java.lang.StringBuffer::codePoints|Streams the Unicode code points of the built text
java.nio.file.FileSystems::getDefault|Returns the default file system of the running platform
java.nio.file.FileSystems::getFileSystem|Returns the file system identified by a URI
java.nio.file.FileSystems::newFileSystem|Creates a new file system identified by a URI, such as inside a zip archive
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-java-std-cov48gloss47" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std-covgloss48"
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    subjects = {}
    for kind, title, stmt, aliases in rows:
        subjects.setdefault(stmt.split(" ", 1)[0], (title, aliases))
    missing = [s for s in PURPOSE if s not in subjects]
    if missing:
        raise SystemExit(f"gloss subjects absent from patch: {missing}")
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
