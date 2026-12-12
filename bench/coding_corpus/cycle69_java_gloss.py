#!/usr/bin/env python3
"""Cycle 69 Java class-level purpose gloss (SPEC 12.69).

Self-authored gloss, same rule as cycles 47-68: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scopes, stated, priced as two separate tranches:
  time-stream: the 19 java.time and 8 java.util.stream
    class-level subjects (java.time::X / java.util.stream::X),
    none glossed before.
  io: the 81 java.io class-level subjects, none glossed before.
Nothing outside the named scope is glossed. Sealed fresh15
(time-stream) / fresh16 (io), 8 symptom queries each inside
the scope, price them; in-set prices dilution.

Transform: read src facts, append one purpose fact per
subject, write out dir. Existing facts byte-unchanged; alias
column copied from the kind fact.

Usage: cycle69_java_gloss.py <time-stream|io> [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1]
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss69-{SCOPE}" / "facts.tsv"

_TIME_STREAM = """
java.time::Clock|Source of the current instant date and time using a time zone
java.time::DateTimeException|Exception thrown when a date time operation cannot be completed
java.time::DayOfWeek|Day of the week such as Monday or Tuesday
java.time::Duration|Amount of time measured in seconds and nanoseconds between two instants
java.time::Instant|Moment on the timeline in UTC counted from the epoch
java.time::InstantSource|Source that supplies the current instant
java.time::LocalDate|Date without a time or time zone such as a birthday
java.time::LocalDateTime|Date and time without a time zone
java.time::LocalTime|Time of day without a date or time zone
java.time::Month|Month of the year such as January or December
java.time::MonthDay|Month and day of month without a year such as a birthday
java.time::OffsetDateTime|Date and time with an offset from UTC
java.time::OffsetTime|Time of day with an offset from UTC
java.time::Period|Period of years months and days between two dates
java.time::Year|Year without a month or day
java.time::YearMonth|Year and month without a day such as a credit card expiry
java.time::ZoneId|Time zone region identifier such as Europe Paris
java.time::ZoneOffset|Fixed offset from UTC in hours minutes and seconds
java.time::ZonedDateTime|Date and time with a time zone region and daylight saving rules
java.util.stream::BaseStream|Base interface for streams supporting sequential and parallel aggregate operations
java.util.stream::Collector|Mutable reduction operation accumulating stream elements into a result container
java.util.stream::Collectors|Factory class providing common collector implementations for streams
java.util.stream::DoubleStream|Stream of primitive double values supporting aggregate operations
java.util.stream::IntStream|Stream of primitive int values supporting aggregate operations
java.util.stream::LongStream|Stream of primitive long values supporting aggregate operations
java.util.stream::Stream|Sequence of elements supporting aggregate operations such as filter map and reduce
java.util.stream::StreamSupport|Factory for creating streams from spliterators
"""

_IO = """
java.io::BufferedInputStream|Input stream buffering bytes from another stream for efficient reading
java.io::BufferedOutputStream|Output stream buffering bytes before writing them out
java.io::BufferedReader|Reader buffering characters from a character stream for efficient reading of text and lines
java.io::BufferedWriter|Writer buffering characters before writing text out
java.io::ByteArrayInputStream|Input stream reading bytes from an in memory byte array
java.io::ByteArrayOutputStream|Output stream collecting written bytes into an in memory byte array
java.io::CharArrayReader|Reader reading characters from an in memory character array
java.io::CharArrayWriter|Writer collecting written characters into an in memory character array
java.io::CharConversionException|Exception for character conversion errors during reading or writing
java.io::Closeable|Interface for a resource that can be closed to release it
java.io::Console|Access to the system console for reading lines and passwords and writing formatted output
java.io::DataInput|Interface for reading primitive data types from a binary stream
java.io::DataInputStream|Input stream reading primitive data types such as int and double from binary data
java.io::DataOutput|Interface for writing primitive data types to a binary stream
java.io::DataOutputStream|Output stream writing primitive data types such as int and double as binary data
java.io::EOFException|Exception thrown when the end of a file or stream is reached unexpectedly
java.io::Externalizable|Interface for objects controlling their own serialization format explicitly
java.io::File|Representation of a file or directory path on disk
java.io::FileDescriptor|Handle to an open file socket or pipe at the operating system level
java.io::FileFilter|Filter deciding which files a directory listing accepts
java.io::FileInputStream|Input stream reading bytes from a file
java.io::FileNotFoundException|Exception thrown when a named file does not exist or cannot be opened
java.io::FileOutputStream|Output stream writing bytes to a file
java.io::FilePermission|Permission controlling access to files and directories
java.io::FileReader|Reader reading characters from a file using a charset
java.io::FileWriter|Writer writing characters to a file using a charset
java.io::FilenameFilter|Filter deciding which file names a directory listing accepts
java.io::FilterInputStream|Base class wrapping another input stream to add filtering behavior
java.io::FilterOutputStream|Base class wrapping another output stream to add filtering behavior
java.io::FilterReader|Base class wrapping another reader to add filtering behavior
java.io::FilterWriter|Base class wrapping another writer to add filtering behavior
java.io::Flushable|Interface for a destination that can flush buffered output
java.io::IOError|Error wrapping a serious input output failure
java.io::IOException|Exception for input output failures such as reading or writing errors
java.io::InputStream|Base class for reading bytes from a source such as a file or network
java.io::InputStreamReader|Reader decoding bytes from an input stream into characters using a charset
java.io::InterruptedIOException|Exception thrown when an input output operation is interrupted
java.io::InvalidClassException|Exception thrown when serialization finds an invalid class
java.io::InvalidObjectException|Exception thrown when a deserialized object fails validation
java.io::LineNumberInputStream|Deprecated input stream tracking line numbers while reading bytes
java.io::LineNumberReader|Reader tracking the current line number while reading text
java.io::NotActiveException|Exception thrown when serialization methods are called outside their valid phase
java.io::NotSerializableException|Exception thrown when an object cannot be serialized
java.io::ObjectInput|Interface for reading objects and primitive data from a stream
java.io::ObjectInputFilter|Filter validating classes during deserialization for safety
java.io::ObjectInputStream|Input stream deserializing objects written by object output stream
java.io::ObjectInputValidation|Interface for validating a deserialized object graph
java.io::ObjectOutput|Interface for writing objects and primitive data to a stream
java.io::ObjectOutputStream|Output stream serializing objects so they can be stored or sent
java.io::ObjectStreamClass|Descriptor of a serializable class and its fields
java.io::ObjectStreamConstants|Constants used by the object serialization stream protocol
java.io::ObjectStreamException|Base exception for object serialization stream failures
java.io::ObjectStreamField|Descriptor of one serializable field of a class
java.io::OptionalDataException|Exception for unexpected primitive data during deserialization
java.io::OutputStream|Base class for writing bytes to a destination such as a file or network
java.io::OutputStreamWriter|Writer encoding characters into bytes using a charset
java.io::PipedInputStream|Input stream receiving bytes written to a connected piped output stream between threads
java.io::PipedOutputStream|Output stream sending bytes to a connected piped input stream between threads
java.io::PipedReader|Reader receiving characters written to a connected piped writer between threads
java.io::PipedWriter|Writer sending characters to a connected piped reader between threads
java.io::PrintStream|Output stream writing formatted text representations of values such as to standard output
java.io::PrintWriter|Writer writing formatted text representations of values to a character stream
java.io::PushbackInputStream|Input stream allowing bytes to be pushed back and read again
java.io::PushbackReader|Reader allowing characters to be pushed back and read again
java.io::RandomAccessFile|File access supporting reading and writing at arbitrary positions by seeking
java.io::Reader|Base class for reading characters from a text source
java.io::SequenceInputStream|Input stream concatenating several input streams into one sequence
java.io::Serial|Annotation marking serialization related fields and methods
java.io::Serializable|Marker interface allowing an object to be serialized
java.io::SerializablePermission|Permission controlling serialization operations
java.io::StreamCorruptedException|Exception thrown when a serialization stream is corrupted
java.io::StreamTokenizer|Tokenizer splitting a character stream into tokens such as words and numbers
java.io::StringBufferInputStream|Deprecated input stream reading bytes from a string
java.io::StringReader|Reader reading characters from a string
java.io::StringWriter|Writer collecting written characters into a string
java.io::SyncFailedException|Exception thrown when synchronizing file data to disk fails
java.io::UTFDataFormatException|Exception thrown when modified UTF data in a stream is malformed
java.io::UncheckedIOException|Unchecked exception wrapping an input output exception
java.io::UnsupportedEncodingException|Exception thrown when a named character encoding is not supported
java.io::WriteAbortedException|Exception thrown when writing an object fails during serialization
java.io::Writer|Base class for writing characters to a text destination
"""

GLOSS = {}
for _line in ({"time-stream": _TIME_STREAM, "io": _IO}[SCOPE]).strip().splitlines():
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
    print(f"gloss69-java-{SCOPE}: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
