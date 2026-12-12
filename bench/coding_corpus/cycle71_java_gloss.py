#!/usr/bin/env python3
"""Cycle 71 Java lang/util class-level purpose gloss (SPEC 12.71).

Self-authored gloss, same rule as cycles 47-70: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).
Bounded scope, stated: the 107 class-level subjects of
java.lang and the 110 of java.util that carry no purpose fact
yet (mechanical enumeration in cycle71_audit.py). Nothing
outside the named scope is glossed. Sealed fresh19 (8 symptom
queries inside the scope) prices it; in-set prices dilution.

Transform: read src facts, append one purpose fact per subject,
write out dir. Existing facts byte-unchanged; alias column
copied from the kind fact.

Usage: cycle71_java_gloss.py [all|lang|util] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SCOPE = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / "out-java-std-gloss71" / "facts.tsv"

_GLOSS = """
java.lang::AbstractMethodError|Error thrown when an abstract method is invoked because the class changed incompatibly
java.lang::Appendable|Object that character sequences and characters can be appended to
java.lang::ArithmeticException|Exception thrown for exceptional arithmetic conditions such as dividing an integer by zero
java.lang::ArrayIndexOutOfBoundsException|Exception thrown when an array is accessed with an index outside its bounds
java.lang::ArrayStoreException|Exception thrown when storing an object of the wrong type into an array
java.lang::AssertionError|Error thrown to indicate that an assertion has failed
java.lang::AutoCloseable|Resource that is closed automatically when leaving a try with resources block
java.lang::Boolean|Wrapper object holding a boolean true or false value
java.lang::BootstrapMethodError|Error thrown when a bootstrap method for a dynamic call site fails
java.lang::Byte|Wrapper object holding a byte value with parsing and conversion utilities
java.lang::CharSequence|Readable sequence of char values such as a string or a character buffer
java.lang::Character|Wrapper object holding a char value with classification utilities for letters digits and case
java.lang::Class|Representation of a loaded class or interface used for reflection and type checks
java.lang::ClassCastException|Exception thrown when casting an object to a type it is not an instance of
java.lang::ClassCircularityError|Error thrown when a class hierarchy contains a cycle
java.lang::ClassFormatError|Error thrown when a class file is malformed or cannot be parsed
java.lang::ClassLoader|Object responsible for loading classes from bytes or resources
java.lang::ClassNotFoundException|Exception thrown when a class cannot be found by name at runtime
java.lang::ClassValue|Computed value lazily associated with each class
java.lang::CloneNotSupportedException|Exception thrown when cloning an object whose class does not support cloning
java.lang::Cloneable|Marker interface indicating that cloning an object is permitted
java.lang::Comparable|Interface imposing a natural ordering so objects can be compared and sorted
java.lang::Deprecated|Annotation marking a program element as deprecated and discouraged for use
java.lang::Double|Wrapper object holding a double precision floating point value
java.lang::Enum|Base class for enumeration types with a fixed set of named constants
java.lang::EnumConstantNotPresentException|Exception thrown when an enum constant named at compile time no longer exists
java.lang::Error|Serious problem that applications should not try to catch
java.lang::Exception|Checked condition that applications may want to catch and handle
java.lang::ExceptionInInitializerError|Error thrown when a static initializer fails with an exception
java.lang::Float|Wrapper object holding a single precision floating point value
java.lang::FunctionalInterface|Annotation marking an interface with exactly one abstract method for lambda use
java.lang::IllegalAccessError|Error thrown when code accesses a member it has no access to after an incompatible change
java.lang::IllegalAccessException|Exception thrown when reflective access to a member is denied
java.lang::IllegalArgumentException|Exception thrown when a method receives an argument that is illegal or inappropriate
java.lang::IllegalCallerException|Exception thrown when a caller sensitive method is called by an illegal caller
java.lang::IllegalMonitorStateException|Exception thrown when waiting or notifying on a monitor the thread does not own
java.lang::IllegalStateException|Exception thrown when a method is called at an inappropriate time for the object state
java.lang::IllegalThreadStateException|Exception thrown when a thread operation is not allowed for its current state
java.lang::IncompatibleClassChangeError|Error thrown when a class definition changed incompatibly after compilation
java.lang::IndexOutOfBoundsException|Exception thrown when an index is outside the valid range
java.lang::InheritableThreadLocal|Thread local variable whose value is inherited by child threads
java.lang::InstantiationError|Error thrown when instantiating an abstract class or interface after a change
java.lang::InstantiationException|Exception thrown when reflective instantiation of an abstract class is attempted
java.lang::Integer|Wrapper object holding an int value with parsing and conversion utilities
java.lang::InternalError|Error thrown for an unexpected internal failure in the runtime
java.lang::InterruptedException|Exception thrown when a thread is interrupted while waiting sleeping or joining
java.lang::Iterable|Collection of elements that can be iterated with an enhanced for loop
java.lang::LayerInstantiationException|Exception thrown when a module layer cannot be created
java.lang::LinkageError|Error thrown when class loading or linking fails
java.lang::Long|Wrapper object holding a long value with parsing and conversion utilities
java.lang::MatchException|Exception thrown when pattern matching fails unexpectedly
java.lang::Math|Utility class of numeric methods such as absolute value maximum rounding and trigonometry
java.lang::Module|Named self describing collection of code and data with explicit dependencies
java.lang::ModuleLayer|Layer of modules resolved together above a parent layer
java.lang::NegativeArraySizeException|Exception thrown when creating an array with a negative size
java.lang::NoClassDefFoundError|Error thrown when a class present at compile time is missing at runtime
java.lang::NoSuchFieldError|Error thrown when a field present at compile time is missing at runtime
java.lang::NoSuchFieldException|Exception thrown when reflective lookup of a named field fails
java.lang::NoSuchMethodError|Error thrown when a method present at compile time is missing at runtime
java.lang::NoSuchMethodException|Exception thrown when reflective lookup of a named method fails
java.lang::NullPointerException|Exception thrown when using a null reference where an object is required
java.lang::Number|Abstract superclass of the numeric wrapper classes
java.lang::NumberFormatException|Exception thrown when parsing a string that is not a valid number
java.lang::Object|Root class of the hierarchy providing equality hashing and monitor methods
java.lang::OutOfMemoryError|Error thrown when the runtime runs out of heap or other memory
java.lang::Override|Annotation indicating a method overrides a supertype method
java.lang::Package|Runtime representation of a package with specification and implementation information
java.lang::Process|Running native process that can be waited on and whose streams can be read
java.lang::ProcessBuilder|Builder for creating operating system processes with command and environment
java.lang::ProcessHandle|Handle to a native process for querying and terminating it
java.lang::Readable|Source from which characters can be read into a buffer
java.lang::Record|Base class for record classes that are transparent carriers of immutable data
java.lang::ReflectiveOperationException|Superclass of exceptions thrown by reflective operations
java.lang::Runnable|Task with a run method that can execute in a thread
java.lang::Runtime|Object representing the runtime environment for memory and process operations
java.lang::RuntimeException|Unchecked exception that need not be declared in a throws clause
java.lang::RuntimePermission|Permission for runtime operations checked by a security manager
java.lang::SafeVarargs|Annotation asserting that a variable arity method does not perform unsafe operations
java.lang::ScopedValue|Value bound for a bounded scope and shared with callees and child threads
java.lang::SecurityException|Exception thrown when a security check denies an operation
java.lang::SecurityManager|Object enforcing security policy checks on sensitive operations
java.lang::Short|Wrapper object holding a short value with parsing and conversion utilities
java.lang::StackOverflowError|Error thrown when recursion exhausts the thread stack
java.lang::StackTraceElement|One frame of a stack trace with class method and line information
java.lang::StackWalker|Walker traversing the current thread stack frames lazily
java.lang::StrictMath|Utility class of numeric methods with strictly reproducible results
java.lang::String|Immutable sequence of characters representing text
java.lang::StringBuffer|Thread safe mutable sequence of characters built by appending
java.lang::StringBuilder|Mutable sequence of characters built efficiently by appending pieces
java.lang::StringIndexOutOfBoundsException|Exception thrown when a string index is outside the valid range
java.lang::StringTemplate|Template combining text fragments with embedded values for processing
java.lang::SuppressWarnings|Annotation suppressing named compiler warnings
java.lang::System|Utility class for standard input output error environment and system properties
java.lang::Thread|Thread of execution running code concurrently with other threads
java.lang::ThreadDeath|Error thrown into a thread when it is stopped
java.lang::ThreadGroup|Group of threads managed together for priority and interruption
java.lang::ThreadLocal|Variable holding a separate copy of a value for each thread
java.lang::Throwable|Superclass of all errors and exceptions that can be thrown
java.lang::TypeNotPresentException|Exception thrown when a type named in an annotation cannot be found
java.lang::UnknownError|Error thrown for an unknown serious failure in the runtime
java.lang::UnsatisfiedLinkError|Error thrown when a native library or native method cannot be found
java.lang::UnsupportedClassVersionError|Error thrown when a class file version is newer than the runtime supports
java.lang::UnsupportedOperationException|Exception thrown when an optional operation is not supported by the object
java.lang::VerifyError|Error thrown when bytecode verification finds a class invalid
java.lang::VirtualMachineError|Superclass of errors indicating the virtual machine is broken or out of resources
java.lang::Void|Placeholder class representing the void return type reflectively
java.lang::WrongThreadException|Exception thrown when an operation is called from a thread other than the owner
java.util::AbstractCollection|Skeleton implementation of a collection based on iterator and size
java.util::AbstractList|Skeleton implementation of a list backed by random or sequential access
java.util::AbstractMap|Skeleton implementation of a map based on its entry set
java.util::AbstractQueue|Skeleton implementation of a queue based on offer poll and peek
java.util::AbstractSequentialList|Skeleton list implementation backed by a list iterator
java.util::AbstractSet|Skeleton implementation of a set based on iterator and size
java.util::ArrayDeque|Resizable array implementation of a deque usable as a stack or queue
java.util::ArrayList|Resizable array implementation of a list with fast random access
java.util::Arrays|Utility class of static methods for searching sorting and comparing arrays
java.util::Base64|Encoder and decoder for base64 text representation of binary data
java.util::BitSet|Vector of bits that grows as needed for compact boolean flags
java.util::Calendar|Abstract calendar for converting between dates and fields such as year and month
java.util::Collection|Group of objects known as elements with iteration and containment operations
java.util::Collections|Utility class of static methods operating on collections such as sorting and wrapping
java.util::Comparator|Comparison function imposing a custom ordering on objects for sorting
java.util::ConcurrentModificationException|Exception thrown when a collection is modified during iteration
java.util::Currency|Representation of a currency identified by its ISO code
java.util::Date|Instant in time represented as milliseconds since the epoch
java.util::Deque|Double ended queue supporting insertion and removal at both ends
java.util::Dictionary|Abstract key value mapping class superseded by map
java.util::DoubleSummaryStatistics|Statistics summarizing double values with count sum minimum maximum and average
java.util::DuplicateFormatFlagsException|Exception thrown when a format specifier repeats a flag
java.util::EmptyStackException|Exception thrown when popping or peeking an empty stack
java.util::EnumMap|Map implementation specialized for enum keys
java.util::EnumSet|Set implementation specialized for enum values
java.util::Enumeration|Legacy interface for iterating elements one at a time
java.util::EventListener|Marker interface for event listener objects
java.util::EventListenerProxy|Proxy wrapping an event listener with additional information
java.util::EventObject|Base class for event objects carrying the event source
java.util::FormatFlagsConversionMismatchException|Exception thrown when a format flag is incompatible with the conversion
java.util::FormatProcessor|Processor interpolating a string template with formatting
java.util::Formattable|Object that can format itself into a formatter output
java.util::FormattableFlags|Flags passed to formattable objects during formatting
java.util::Formatter|Interpreter for printf style format strings writing formatted output
java.util::FormatterClosedException|Exception thrown when using a formatter after it is closed
java.util::GregorianCalendar|Calendar implementation for the Gregorian and Julian calendar systems
java.util::HashMap|Hash table map from keys to values allowing one null key
java.util::HashSet|Set backed by a hash map storing unique elements
java.util::Hashtable|Synchronized hash table map not allowing null keys or values
java.util::HexFormat|Formatter and parser converting between bytes and hexadecimal text
java.util::IdentityHashMap|Map using reference equality and identity hash codes for keys
java.util::IllegalFormatCodePointException|Exception thrown when a format conversion receives an invalid code point
java.util::IllegalFormatConversionException|Exception thrown when an argument type does not match the format conversion
java.util::IllegalFormatException|Superclass of exceptions thrown for illegal format strings
java.util::IllegalFormatFlagsException|Exception thrown when format flags are combined illegally
java.util::IllegalFormatPrecisionException|Exception thrown when a format precision value is illegal
java.util::IllegalFormatWidthException|Exception thrown when a format width value is illegal
java.util::IllformedLocaleException|Exception thrown when a locale tag is ill formed
java.util::InputMismatchException|Exception thrown when scanned input does not match the expected type
java.util::IntSummaryStatistics|Statistics summarizing int values with count sum minimum maximum and average
java.util::InvalidPropertiesFormatException|Exception thrown when an XML properties document is malformed
java.util::Iterator|Cursor iterating elements of a collection with removal support
java.util::LinkedHashMap|Hash map preserving insertion or access order of entries
java.util::LinkedHashSet|Hash set preserving insertion order of elements
java.util::LinkedList|Doubly linked list implementing list and deque operations
java.util::List|Ordered collection with positional access to elements by index
java.util::ListIterator|Bidirectional cursor over a list with element replacement and insertion
java.util::ListResourceBundle|Resource bundle defined by a subclass returning key value pairs
java.util::Locale|Geographical political or cultural region for language and formatting conventions
java.util::LongSummaryStatistics|Statistics summarizing long values with count sum minimum maximum and average
java.util::Map|Mapping from keys to values with at most one value per key
java.util::MissingFormatArgumentException|Exception thrown when a format specifier has no corresponding argument
java.util::MissingFormatWidthException|Exception thrown when a format specifier lacks a required width
java.util::MissingResourceException|Exception thrown when a resource bundle or key cannot be found
java.util::NavigableMap|Sorted map with navigation methods for closest matches
java.util::NavigableSet|Sorted set with navigation methods for closest matches
java.util::NoSuchElementException|Exception thrown when requesting an element that does not exist
java.util::Objects|Utility class of null safe equality hashing and requirement checks
java.util::Observable|Deprecated observable object notifying registered observers of changes
java.util::Observer|Deprecated observer notified when an observable object changes
java.util::Optional|Container that may or may not hold a non-null value instead of returning null
java.util::OptionalDouble|Container that may or may not hold a double value
java.util::OptionalInt|Container that may or may not hold an int value
java.util::OptionalLong|Container that may or may not hold a long value
java.util::PrimitiveIterator|Iterator specialized for primitive values avoiding boxing
java.util::PriorityQueue|Queue ordering elements by natural ordering or comparator with the least first
java.util::Properties|Persistent key value properties loadable from and storable to streams
java.util::PropertyPermission|Permission controlling access to system properties
java.util::PropertyResourceBundle|Resource bundle backed by a properties file of strings
java.util::Queue|Collection holding elements prior to processing in first in first out order
java.util::Random|Generator of pseudorandom numbers from a seed
java.util::RandomAccess|Marker interface indicating fast random access by index
java.util::ResourceBundle|Locale specific resources such as strings loaded by base name
java.util::Scanner|Text scanner parsing primitive types and strings from input using delimiters
java.util::SequencedCollection|Collection with a defined encounter order and first and last access
java.util::SequencedMap|Map with a defined encounter order and first and last entry access
java.util::SequencedSet|Set with a defined encounter order and first and last access
java.util::ServiceConfigurationError|Error thrown when a service provider cannot be loaded or instantiated
java.util::ServiceLoader|Loader discovering service provider implementations at runtime
java.util::Set|Collection containing no duplicate elements
java.util::SimpleTimeZone|Time zone with a fixed offset and daylight saving rules
java.util::SortedMap|Map maintaining keys in sorted order
java.util::SortedSet|Set maintaining elements in sorted order
java.util::Spliterator|Iterator for traversing and partitioning elements for parallel processing
java.util::Spliterators|Utility class creating spliterators from arrays and collections
java.util::SplittableRandom|Random generator designed for splitting into independent streams
java.util::Stack|Last in first out stack of objects with push and pop
java.util::StringJoiner|Builder joining strings with a delimiter prefix and suffix
java.util::StringTokenizer|Legacy tokenizer splitting a string into tokens by delimiters
java.util::TimeZone|Time zone offset and daylight saving rules for a region
java.util::Timer|Scheduler running tasks once or repeatedly in a background thread
java.util::TimerTask|Task scheduled for execution by a timer
java.util::TooManyListenersException|Exception thrown when adding a listener beyond a unicast limit
java.util::TreeMap|Sorted map implemented as a red black tree ordered by keys
java.util::TreeSet|Sorted set implemented as a red black tree ordered by elements
java.util::UUID|Universally unique identifier generated randomly or from bytes
java.util::UnknownFormatConversionException|Exception thrown when a format conversion character is unknown
java.util::UnknownFormatFlagsException|Exception thrown when a format flag character is unknown
java.util::Vector|Synchronized resizable array list from the legacy collections
java.util::WeakHashMap|Map whose entries are removed when keys are only weakly reachable
"""

GLOSS = {}
for _line in _GLOSS.strip().splitlines():
    _subj, _text = _line.split("|", 1)
    assert _subj not in GLOSS, _subj
    if SCOPE == "lang" and not _subj.startswith("java.lang::"):
        continue
    if SCOPE == "util" and not _subj.startswith("java.util::"):
        continue
    GLOSS[_subj] = _text


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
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
    print(f"gloss71-java: base={len(rows)} gloss={len(GLOSS)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
