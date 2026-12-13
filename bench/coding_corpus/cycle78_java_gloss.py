#!/usr/bin/env python3
"""Cycle 78 Java gloss (SPEC 12.78).

Self-authored gloss, same rule as cycles 47-77: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).

Bounded scope, stated: the class-level subjects without a
purpose fact in java.time.chrono (21) + java.util.zip (21)
= 42 (mechanical enumeration in cycle78_audit.py).
Nothing outside the named scope is glossed. Sealed fresh34
(8 symptom inside the scope) prices it; in-set prices
dilution. Forms: all (42), chrono (21), zip (21).

Usage: cycle78_java_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss78{FORM}" / "facts.tsv"

_GLOSS = """
java.time.chrono::AbstractChronology|Base implementation of a calendar system for dates
java.time.chrono::ChronoLocalDate|Date without time zone in a particular calendar system
java.time.chrono::ChronoLocalDateTime|Date and time without time zone in a calendar system
java.time.chrono::ChronoPeriod|Period of time in a particular calendar system
java.time.chrono::ChronoZonedDateTime|Date and time with time zone in a calendar system
java.time.chrono::Chronology|Calendar system defining how dates are structured and converted
java.time.chrono::Era|Era of a calendar system such as before or after an epoch
java.time.chrono::HijrahChronology|Islamic Hijrah calendar system based on lunar months
java.time.chrono::HijrahDate|Date in the Islamic Hijrah lunar calendar system
java.time.chrono::HijrahEra|Era of the Islamic Hijrah calendar system
java.time.chrono::IsoChronology|ISO calendar system used by the standard local date types
java.time.chrono::IsoEra|Era of the ISO calendar system such as common era
java.time.chrono::JapaneseChronology|Japanese imperial calendar system with named eras
java.time.chrono::JapaneseDate|Date in the Japanese imperial calendar system
java.time.chrono::JapaneseEra|Named era of the Japanese imperial calendar system
java.time.chrono::MinguoChronology|Minguo calendar system used in Taiwan
java.time.chrono::MinguoDate|Date in the Minguo calendar system
java.time.chrono::MinguoEra|Era of the Minguo calendar system
java.time.chrono::ThaiBuddhistChronology|Thai Buddhist calendar system
java.time.chrono::ThaiBuddhistDate|Date in the Thai Buddhist calendar system
java.time.chrono::ThaiBuddhistEra|Era of the Thai Buddhist calendar system
java.util.zip::Adler32|Checksum computing the Adler 32 value of a stream of bytes
java.util.zip::CRC32|Checksum computing the CRC 32 value of a stream of bytes
java.util.zip::CRC32C|Checksum computing the CRC 32C Castagnoli value of bytes
java.util.zip::CheckedInputStream|Input stream maintaining a checksum of the bytes read
java.util.zip::CheckedOutputStream|Output stream maintaining a checksum of the bytes written
java.util.zip::Checksum|Interface for a checksum value updated with bytes of data
java.util.zip::DataFormatException|Exception thrown when compressed data has a bad format
java.util.zip::Deflater|Compressor using the deflate algorithm on a stream of bytes
java.util.zip::DeflaterInputStream|Input stream compressing data read through it with deflate
java.util.zip::DeflaterOutputStream|Output stream compressing data written to it with deflate
java.util.zip::GZIPInputStream|Input stream decompressing data in the gzip format
java.util.zip::GZIPOutputStream|Output stream compressing data in the gzip format
java.util.zip::Inflater|Decompressor using the inflate algorithm on compressed bytes
java.util.zip::InflaterInputStream|Input stream decompressing deflate compressed data
java.util.zip::InflaterOutputStream|Output stream decompressing deflate data written to it
java.util.zip::ZipEntry|Entry representing a file or directory inside a zip archive
java.util.zip::ZipError|Error thrown for an unrecoverable zip format problem
java.util.zip::ZipException|Exception thrown for a zip format problem
java.util.zip::ZipFile|Reader opening a zip archive file and reading its entries
java.util.zip::ZipInputStream|Input stream reading entries of a zip archive in sequence
java.util.zip::ZipOutputStream|Output stream writing entries into a zip archive
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        if FORM == "chrono" and "chrono::" not in subj:
            continue
        if FORM == "zip" and "zip::" not in subj:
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
    print(f"gloss78-java-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
