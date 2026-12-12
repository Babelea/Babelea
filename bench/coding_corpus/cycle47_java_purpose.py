#!/usr/bin/env python3
"""Cycle 47 Java purpose-surface pricing variant (SPEC 12.47).

Self-authored purpose gloss for the Java patch, written for this
patch from general Java library knowledge; no external text
(javadoc or other documentation prose) was copied or consulted,
so there is no third-party license surface and the held
GPL+CE purpose-prose decision is not taken. Scope is explicit
and bounded: common java.lang / java.util / java.io /
java.nio.file / java.time / java.util.stream /
java.util.regex APIs a working programmer reaches for first.
The long tail of the 12,904 patch subjects (networking, AWT,
reflection internals, concurrency machinery, ...) is out of
scope; coverage claims are limited to the names in PURPOSE.
Five initially drafted names (String.repeat/format/valueOf/
toCharArray, StringBuilder.length) have no subject in the
patch at all (atomizer gaps) and were dropped, not silently
attached.

Transform: read the pre-purpose out-java-std-prepurpose47/
facts.tsv (structure + name-split aliases; out-java-std now
carries the adopted purpose facts), append one `purpose` fact per PURPOSE
subject, title/aliases mirroring that subject's existing
registrations. Existing facts are byte-unchanged and keep
their order; purpose facts are appended in table order.

Usage: cycle47_java_purpose.py [src_facts] [out_dir]
Defaults: out-java-std-prepurpose47/facts.tsv ->
out-java-std-purpose47/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

# qualified subject -> self-authored purpose gloss (one sentence).
_RAW = """
java.lang.String::length|Returns how many UTF-16 code units the text holds
java.lang.String::isEmpty|Tests whether the text holds no characters at all
java.lang.String::isBlank|Tests whether the text is empty or only whitespace
java.lang.String::charAt|Returns the character at a given index position
java.lang.String::substring|Extracts a slice of the text between two index positions
java.lang.String::contains|Tests whether a given sequence of characters occurs inside the text
java.lang.String::startsWith|Tests whether the text begins with a given prefix
java.lang.String::endsWith|Tests whether the text finishes with a given suffix
java.lang.String::indexOf|Finds the first position where a character or substring occurs, or -1 when absent
java.lang.String::lastIndexOf|Finds the last position where a character or substring occurs, or -1 when absent
java.lang.String::equals|Compares two texts for exactly the same sequence of characters
java.lang.String::equalsIgnoreCase|Compares two texts for equality while ignoring letter case
java.lang.String::compareTo|Orders two texts lexicographically, returning negative, zero, or positive
java.lang.String::toLowerCase|Returns a copy of the text with letters converted to lowercase
java.lang.String::toUpperCase|Returns a copy of the text with letters converted to uppercase
java.lang.String::trim|Returns a copy with leading and trailing ASCII whitespace removed
java.lang.String::strip|Returns a copy with leading and trailing Unicode whitespace removed
java.lang.String::split|Breaks the text into pieces around matches of a regular expression separator
java.lang.String::join|Glues several texts together with a separator between them
java.lang.String::replace|Returns a copy with every occurrence of a target sequence swapped for a replacement
java.lang.String::replaceAll|Returns a copy with every regular-expression match swapped for a replacement
java.lang.String::matches|Tests whether the whole text matches a regular expression
java.lang.String::concat|Returns a new text formed by appending another text to the end
java.lang.String::getBytes|Encodes the text into bytes using a character encoding
java.lang.String::lines|Splits the text into a stream of its lines
java.lang.StringBuilder::append|Adds text or a value to the end of a mutable character buffer; not thread-safe
java.lang.StringBuilder::insert|Inserts text into a mutable character buffer at a given position
java.lang.StringBuilder::delete|Removes a range of characters from a mutable character buffer
java.lang.StringBuilder::reverse|Flips the order of characters in a mutable character buffer
java.lang.StringBuilder::toString|Materializes the current contents of a mutable character buffer as an immutable string
java.lang.StringBuffer::append|Adds text to a synchronized mutable character buffer that is safe to share between threads
java.lang.Math::abs|Returns the absolute value, the magnitude without its sign
java.lang.Math::max|Returns the larger of two numbers
java.lang.Math::min|Returns the smaller of two numbers
java.lang.Math::sqrt|Returns the square root of a number
java.lang.Math::pow|Raises a base number to a given exponent power
java.lang.Math::ceil|Rounds a fractional number up to the next whole number
java.lang.Math::floor|Rounds a fractional number down to the previous whole number
java.lang.Math::round|Rounds to the nearest whole number; a double argument gives a long result
java.lang.Math::random|Returns a pseudo-random double between zero inclusive and one exclusive
java.lang.Math::sin|Returns the sine of an angle given in radians
java.lang.Math::cos|Returns the cosine of an angle given in radians
java.lang.Math::log|Returns the natural logarithm of a number
java.lang.Math::exp|Returns Euler's number raised to a given power
java.lang.Integer::parseInt|Converts a string of digits into an int value, throwing on malformed input
java.lang.Integer::valueOf|Converts text or a primitive int into an Integer object
java.lang.Integer::toString|Converts an integer value into its decimal text form
java.lang.Integer::MAX_VALUE|The largest value an int can hold, 2147483647
java.lang.Integer::MIN_VALUE|The smallest value an int can hold, -2147483648
java.lang.Long::parseLong|Converts a string of digits into a long value
java.lang.Double::parseDouble|Converts numeric text into a double floating-point value
java.lang.Double::isNaN|Tests whether a double value is the not-a-number value
java.lang.Boolean::parseBoolean|Converts the text true, ignoring case, into boolean true and anything else into false
java.lang.Character::isDigit|Tests whether a character is a decimal digit
java.lang.Character::isLetter|Tests whether a character is a letter
java.lang.Character::isWhitespace|Tests whether a character is whitespace such as space, tab, or newline
java.lang.System::currentTimeMillis|Returns the current wall-clock time in milliseconds since the epoch
java.lang.System::nanoTime|Returns a high-resolution timer value for measuring elapsed intervals, not wall-clock time
java.lang.System::getProperty|Looks up a system property such as the operating system name or user home directory
java.lang.System::getenv|Looks up an environment variable by name
java.lang.System::exit|Terminates the running virtual machine with a status code
java.lang.System::arraycopy|Copies a range of elements from one array into another array
java.lang.Thread::sleep|Pauses the current thread for a given number of milliseconds
java.lang.Thread::start|Begins executing a thread's run method on a new thread of execution
java.lang.Thread::join|Waits for another thread to finish executing
java.lang.Thread::currentThread|Returns the thread object for the currently executing thread
java.lang.Thread::interrupt|Signals a thread to stop waiting or sleeping by setting its interrupt status
java.lang.Object::equals|Tests whether two references point to the same object unless a class overrides it
java.lang.Object::hashCode|Returns an integer hash value used by hash-based collections
java.lang.Object::toString|Returns a text representation of an object
java.lang.Class::forName|Loads a class by its fully qualified name at runtime
java.lang.Runtime::getRuntime|Returns the runtime object associated with the current application
java.lang.ProcessBuilder::start|Launches an external operating-system process from a command
java.util.ArrayList::add|Appends an element to the end of a resizable array-backed list; null elements are allowed
java.util.ArrayList::get|Returns the element stored at a given index in a list
java.util.ArrayList::set|Replaces the element at a given index in a list
java.util.ArrayList::remove|Removes an element from a list by index or by value, shifting later elements
java.util.ArrayList::size|Returns how many elements a list currently holds
java.util.ArrayList::contains|Tests whether a list holds a given element
java.util.ArrayList::clear|Removes every element from a list, leaving it empty
java.util.ArrayList::isEmpty|Tests whether a list holds no elements
java.util.LinkedList::addFirst|Inserts an element at the head of a doubly linked list
java.util.LinkedList::addLast|Appends an element at the tail of a doubly linked list
java.util.List::of|Creates an immutable list from given elements; null elements are rejected and it cannot be modified
java.util.List::copyOf|Creates an immutable copy of a collection as a list
java.util.List::subList|Returns a view over a range of a list, backed by the original list
java.util.List::indexOf|Finds the first index of a given element in a list, or -1 when absent
java.util.List::sort|Sorts the elements of a list in place using a comparator
java.util.List::contains|Tests whether a list holds a given element
java.util.List::get|Returns the element at a given index in a list
java.util.List::size|Returns how many elements a list holds
java.util.Map::get|Looks up the value associated with a key, returning null when the key is absent
java.util.Map::put|Associates a value with a key in a map, replacing any previous value
java.util.Map::containsKey|Tests whether a map holds a given key
java.util.Map::containsValue|Tests whether a map holds a given value
java.util.Map::remove|Deletes the mapping for a given key from a map
java.util.Map::keySet|Returns a set view of all keys in a map
java.util.Map::values|Returns a collection view of all values in a map
java.util.Map::entrySet|Returns a set view of the key-value pairs in a map
java.util.Map::getOrDefault|Looks up a map value with a fallback default when the key is absent
java.util.Map::putIfAbsent|Associates a value with a key only when the key is not already present
java.util.Map::computeIfAbsent|Computes and stores a value for a key only when it is missing, useful for caches
java.util.Map::of|Creates an immutable map from given key-value pairs; null keys and values are rejected
java.util.HashMap::get|Looks up the value for a key in a hash table map; a null key is allowed
java.util.HashMap::put|Stores a key-value pair in a hash table map; one null key and null values are allowed
java.util.HashSet::add|Adds an element to a hash set only when it is not already present
java.util.HashSet::contains|Tests whether a set holds a given element
java.util.Set::of|Creates an immutable set from given elements, rejecting duplicates and nulls
java.util.Collections::sort|Sorts the elements of a list into their natural ordering
java.util.Collections::shuffle|Randomly permutes the order of elements in a list
java.util.Collections::max|Returns the largest element of a collection by natural ordering
java.util.Collections::min|Returns the smallest element of a collection by natural ordering
java.util.Collections::frequency|Counts how many times a given element occurs in a collection
java.util.Collections::unmodifiableList|Wraps a list in a read-only view that rejects modification
java.util.Collections::emptyList|Returns an immutable empty list
java.util.Collections::singletonList|Returns an immutable list holding exactly one element
java.util.Collections::binarySearch|Searches a sorted list for a key using binary search
java.util.Arrays::sort|Sorts the elements of an array in place into ascending order
java.util.Arrays::toString|Renders the elements of an array as printable bracketed text
java.util.Arrays::copyOf|Copies an array into a new array of a given length, truncating or padding
java.util.Arrays::equals|Tests whether two arrays hold the same elements in the same order
java.util.Arrays::fill|Sets every element of an array to a given value
java.util.Arrays::binarySearch|Searches a sorted array for a key using binary search
java.util.Arrays::stream|Creates a stream over the elements of an array
java.util.Arrays::asList|Wraps an array as a fixed-size list backed by that array
java.util.Optional::of|Wraps a non-null value in an optional container, throwing on null
java.util.Optional::ofNullable|Wraps a possibly null value in an optional container, empty when null
java.util.Optional::empty|Returns an optional container holding no value
java.util.Optional::get|Returns the contained value, throwing NoSuchElementException when empty
java.util.Optional::isPresent|Tests whether an optional container holds a value
java.util.Optional::isEmpty|Tests whether an optional container holds no value
java.util.Optional::orElse|Returns the contained value or a given fallback when empty
java.util.Optional::orElseThrow|Returns the contained value or throws an exception when empty
java.util.Optional::map|Transforms the contained value with a function when present
java.util.Optional::ifPresent|Runs an action with the contained value when present
java.util.Objects::requireNonNull|Returns its argument or throws NullPointerException when it is null, for argument checking
java.util.Objects::equals|Compares two possibly null objects for equality without throwing
java.util.Objects::isNull|Tests whether a reference is null
java.util.Objects::nonNull|Tests whether a reference is not null
java.util.Random::nextInt|Generates a pseudo-random whole number, optionally below a given bound
java.util.Random::nextDouble|Generates a pseudo-random double between zero inclusive and one exclusive
java.util.Random::nextBoolean|Generates a pseudo-random true or false value
java.util.UUID::randomUUID|Generates a random universally unique identifier
java.util.UUID::fromString|Parses a universally unique identifier from its text form
java.util.Scanner::nextLine|Reads the next whole line of text from an input source
java.util.Scanner::nextInt|Reads the next token of input and converts it to an int
java.util.Iterator::hasNext|Tests whether an iteration has more elements
java.util.Iterator::next|Returns the next element of an iteration and advances
java.util.Comparator::comparing|Builds a comparator that orders objects by an extracted key
java.util.Comparator::naturalOrder|Returns a comparator using the natural ordering of elements
java.util.ArrayDeque::push|Pushes an element onto the head of a double-ended queue used as a stack
java.util.ArrayDeque::pop|Removes and returns the head element of a double-ended queue used as a stack
java.util.ArrayDeque::offer|Adds an element to the tail of a queue
java.util.ArrayDeque::poll|Removes and returns the head of a queue, or null when empty
java.util.Queue::offer|Inserts an element into a queue when capacity allows
java.util.Queue::poll|Retrieves and removes the head of a queue, or null when empty
java.util.Queue::peek|Looks at the head of a queue without removing it, or null when empty
java.util.Stack::push|Pushes an element onto the top of a last-in first-out stack
java.util.Stack::pop|Removes and returns the top element of a stack
java.util.stream.Stream::filter|Keeps only the stream elements matching a predicate condition
java.util.stream.Stream::map|Transforms each stream element with a function into a new stream
java.util.stream.Stream::collect|Accumulates stream elements into a collection or other result container
java.util.stream.Stream::count|Counts how many elements a stream holds
java.util.stream.Stream::sorted|Returns a stream with elements in sorted order
java.util.stream.Stream::distinct|Returns a stream with duplicate elements removed
java.util.stream.Stream::limit|Truncates a stream to at most a given number of elements
java.util.stream.Stream::forEach|Performs an action for each element of a stream
java.util.stream.Stream::reduce|Combines stream elements into a single value with an accumulator function
java.util.stream.Stream::findFirst|Returns the first element of a stream wrapped in an optional
java.util.stream.Stream::anyMatch|Tests whether any stream element matches a predicate condition
java.util.stream.Collectors::toList|Collects stream elements into a list
java.util.stream.Collectors::toSet|Collects stream elements into a set
java.util.stream.Collectors::joining|Concatenates stream text elements with a separator into one string
java.util.stream.Collectors::groupingBy|Groups stream elements into a map keyed by a classifier function
java.util.regex.Pattern::compile|Compiles a regular expression pattern for repeated matching
java.util.regex.Pattern::matcher|Creates a matcher that applies a pattern to a given text
java.util.regex.Matcher::find|Searches for the next subsequence of text matching a pattern
java.util.regex.Matcher::group|Returns the text matched by a capturing group of a pattern
java.util.regex.Matcher::matches|Tests whether a pattern matches the entire input text
java.io.File::exists|Tests whether a file or directory exists at a path
java.io.File::isDirectory|Tests whether a path points to a directory
java.io.File::listFiles|Lists the files and subdirectories inside a directory
java.io.File::mkdir|Creates a single directory at a path
java.io.File::mkdirs|Creates a directory together with any missing parent directories
java.io.File::delete|Deletes a file or an empty directory
java.io.File::length|Returns the size of a file in bytes
java.io.BufferedReader::readLine|Reads one line of text from a buffered character stream, or null at end
java.io.BufferedWriter::write|Writes text to a buffered character stream
java.io.BufferedWriter::newLine|Writes a platform line separator to a buffered character stream
java.io.InputStream::read|Reads bytes from an input stream, returning -1 at end of stream
java.io.InputStream::readAllBytes|Reads all remaining bytes from an input stream into a byte array
java.io.OutputStream::write|Writes bytes to an output stream
java.io.OutputStream::flush|Forces buffered output bytes to be written out
java.io.Closeable::close|Closes a stream or resource and releases its underlying handle
java.nio.file.Files::readString|Reads the entire contents of a text file into a string
java.nio.file.Files::writeString|Writes text to a file, creating or truncating it by default
java.nio.file.Files::readAllLines|Reads every line of a text file into a list of strings
java.nio.file.Files::readAllBytes|Reads the entire contents of a file into a byte array
java.nio.file.Files::write|Writes bytes or lines to a file, creating it when it does not exist by default
java.nio.file.Files::exists|Tests whether a file or directory is present at a path
java.nio.file.Files::isDirectory|Tests whether a path points to a directory
java.nio.file.Files::isRegularFile|Tests whether a path points to a regular file
java.nio.file.Files::copy|Copies a file or directory to a target path
java.nio.file.Files::move|Moves or renames a file or directory to a target path
java.nio.file.Files::delete|Deletes a file, throwing when it does not exist
java.nio.file.Files::createDirectory|Creates a single new directory, failing when the parent is missing
java.nio.file.Files::createDirectories|Creates a directory together with any missing parent directories
java.nio.file.Files::createFile|Creates a new empty file, failing when it already exists
java.nio.file.Files::createTempFile|Creates a uniquely named temporary file in a directory
java.nio.file.Files::list|Lists the entries directly inside a directory as a stream
java.nio.file.Files::walk|Walks a directory tree recursively as a stream of paths
java.nio.file.Files::size|Returns the size of a file in bytes
java.nio.file.Path::resolve|Resolves a relative path against a base path to form a combined path
java.nio.file.Path::getFileName|Returns the final name component of a path
java.nio.file.Path::getParent|Returns the parent directory path, or null when there is none
java.nio.file.Path::toAbsolutePath|Converts a path into an absolute path from the working directory
java.nio.file.Path::of|Builds a path object from a path string or name pieces
java.nio.file.Paths::get|Builds a path object from a path string or name pieces
java.time.LocalDate::now|Returns the current date from the system clock in the default time zone
java.time.LocalDate::parse|Parses a date from ISO text such as 2026-12-12
java.time.LocalDate::of|Builds a date from year, month, and day numbers
java.time.LocalDate::plusDays|Adds a number of days to a date, returning a new date
java.time.LocalDate::plusMonths|Adds a number of months to a date, returning a new date
java.time.LocalDate::plusYears|Adds a number of years to a date, returning a new date
java.time.LocalDate::minusDays|Subtracts a number of days from a date, returning a new date
java.time.LocalDate::getDayOfWeek|Returns the day of the week for a date
java.time.LocalDate::isBefore|Tests whether a date falls earlier than another date
java.time.LocalDate::isAfter|Tests whether a date falls later than another date
java.time.LocalTime::now|Returns the current time of day from the system clock
java.time.LocalDateTime::now|Returns the current date and time from the system clock
java.time.LocalDateTime::parse|Parses a date-time from ISO text
java.time.Instant::now|Returns the current instant on the UTC timeline
java.time.Instant::toEpochMilli|Converts an instant to milliseconds since the epoch
java.time.Duration::between|Computes the time duration between two temporal points
java.time.Duration::ofMinutes|Builds a duration lasting a given number of minutes
java.time.Period::between|Computes the calendar period in years, months, and days between two dates
java.time.format.DateTimeFormatter::ofPattern|Builds a formatter from a pattern such as yyyy-MM-dd for dates and times
java.time.LocalDate::format|Formats a date into text using a formatter
java.net.URI::create|Builds a uniform resource identifier from its text form
java.net.URL::openStream|Opens an input stream reading from a network resource location
java.lang.String::codePointAt|Returns the Unicode code point at a given index in the text
java.lang.Integer::compare|Compares two int values numerically, returning negative, zero, or positive
java.lang.Math::incrementExact|Adds one to a number, throwing on overflow instead of wrapping
java.util.Base64.Encoder::encodeToString|Encodes bytes into Base64 text
java.util.Base64.Decoder::decode|Decodes Base64 text back into bytes
java.nio.charset.StandardCharsets::UTF_8|The UTF-8 character encoding constant used to convert between text and bytes
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-java-std-prepurpose47" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std-purpose47"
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
    print(f"base={len(rows)} gloss={len(PURPOSE)} total={len(rows)+len(PURPOSE)} "
          f"subjects={len(subjects)} coverage={len(PURPOSE)}/{len(subjects)}")


if __name__ == "__main__":
    main()
