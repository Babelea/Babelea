#!/usr/bin/env python3
"""Cycle 77 Java gloss (SPEC 12.77).

Self-authored gloss, same rule as cycles 47-76: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).

Bounded scope, stated: the class-level subjects without a
purpose fact in java.text (25) + java.nio.file.attribute
(24) = 49 (mechanical enumeration in cycle77_audit.py).
Nothing outside the named scope is glossed. Sealed fresh32
(8 symptom inside the scope) prices it; in-set prices
dilution. Forms: all (49), text (25), attr (24).

Usage: cycle77_java_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss77{FORM}" / "facts.tsv"

_GLOSS = """
java.text::Annotation|Wrapper marking an attribute value as an annotation on text
java.text::AttributedCharacterIterator|Character iterator carrying attributes over ranges of text
java.text::AttributedString|String holding attributes over ranges of its characters
java.text::Bidi|Bidirectional algorithm ordering mixed left to right and right to left text
java.text::BreakIterator|Iterator finding word sentence line and character boundaries in text
java.text::CharacterIterator|Iterator moving forward and backward over characters of text
java.text::ChoiceFormat|Format choosing a text segment by numeric range for plural messages
java.text::CollationElementIterator|Iterator over collation elements of a string for locale comparison
java.text::CollationKey|Key comparing strings quickly under locale collation rules
java.text::Collator|Locale sensitive comparison of strings for sorting text
java.text::CompactNumberFormat|Number format with compact decimal notation such as thousands and millions
java.text::DateFormat|Format and parse dates and times for a locale
java.text::DateFormatSymbols|Locale symbols such as month names and weekday names for date formatting
java.text::DecimalFormat|Format decimal numbers with patterns grouping and rounding
java.text::DecimalFormatSymbols|Locale symbols such as decimal separator and grouping separator for numbers
java.text::FieldPosition|Position identifying a field within formatted output text
java.text::Format|Base type formatting objects to text and parsing text back
java.text::MessageFormat|Format messages with placeholders for arguments in locale order
java.text::Normalizer|Normalize Unicode text into composed or decomposed canonical forms
java.text::NumberFormat|Format and parse numbers currency and percent for a locale
java.text::ParseException|Exception thrown when parsing text fails at an error offset
java.text::ParsePosition|Position tracking progress and error index while parsing text
java.text::RuleBasedCollator|Collator driven by explicit tailoring rules for string ordering
java.text::SimpleDateFormat|Date format using a pattern of letters for year month day and time fields
java.text::StringCharacterIterator|Character iterator over the characters of a string
java.nio.file.attribute::AclEntry|Access control list entry granting or denying permissions to a principal
java.nio.file.attribute::AclEntryFlag|Flag controlling inheritance of an access control list entry
java.nio.file.attribute::AclEntryPermission|Permission granted or denied by an access control list entry
java.nio.file.attribute::AclEntryType|Type of an access control entry such as allow or deny
java.nio.file.attribute::AclFileAttributeView|File attribute view reading and writing access control lists
java.nio.file.attribute::AttributeView|View of a named set of file attributes
java.nio.file.attribute::BasicFileAttributeView|File attribute view for basic attributes common to file systems
java.nio.file.attribute::BasicFileAttributes|Basic file attributes such as size creation time and modification time
java.nio.file.attribute::DosFileAttributeView|File attribute view for DOS attributes such as readonly hidden and system
java.nio.file.attribute::DosFileAttributes|DOS file attributes such as readonly hidden system and archive flags
java.nio.file.attribute::FileAttribute|Named file attribute value set when creating a file or directory
java.nio.file.attribute::FileAttributeView|View reading or updating attributes of a file
java.nio.file.attribute::FileOwnerAttributeView|File attribute view reading and setting the file owner
java.nio.file.attribute::FileStoreAttributeView|Attribute view of a file store such as its space usage
java.nio.file.attribute::FileTime|Timestamp value of a file attribute with nanosecond precision
java.nio.file.attribute::GroupPrincipal|Principal representing a group identity for file access checks
java.nio.file.attribute::PosixFileAttributeView|File attribute view for POSIX owner group and permissions
java.nio.file.attribute::PosixFileAttributes|POSIX file attributes including owner group and permission set
java.nio.file.attribute::PosixFilePermission|Single POSIX permission bit for owner group or others access
java.nio.file.attribute::PosixFilePermissions|Utility converting POSIX permission sets to and from strings and modes
java.nio.file.attribute::UserDefinedFileAttributeView|File attribute view for user defined named attributes on a file
java.nio.file.attribute::UserPrincipal|Principal representing a user identity for file access checks
java.nio.file.attribute::UserPrincipalLookupService|Service looking up user and group principals by name
java.nio.file.attribute::UserPrincipalNotFoundException|Exception thrown when a named user principal does not exist
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        if FORM == "text" and not subj.startswith("java.text::"):
            continue
        if FORM == "attr" and "attribute::" not in subj:
            continue
        gloss[subj] = text
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), (
        set(gloss) - set(title_alias))
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss77-java-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
