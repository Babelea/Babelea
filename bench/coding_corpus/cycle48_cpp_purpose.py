#!/usr/bin/env python3
"""Cycle 48 C++ purpose-surface pricing variant (SPEC 12.48).

Self-authored purpose gloss for the C++ patch, written for this
patch from general C++ library knowledge; no external text
(cppreference, libc++ comments, or other documentation prose)
was copied or consulted, so there is no third-party license
surface and the held purpose-prose decision is not taken.
Scope is explicit and bounded: common algorithms, containers,
string, memory/smart pointers, optional/variant, chrono,
threading basics, filesystem, streams, regex, random, numeric
and C-library basics a working programmer reaches for first.
The long tail of the 4,864 patch subjects (locale, valarray,
mdspan, type-traits machinery, ...) is out of scope; coverage
claims are limited to the names in PURPOSE.

Transform: read the pre-purpose out-cpp-stdlib-prepurpose48/
facts.tsv (structure only; out-cpp-stdlib carries the adopted
purpose facts after adoption), append one `purpose` fact per
PURPOSE subject, title/aliases mirroring that subject's
existing registrations. Existing facts are byte-unchanged and
keep their order; purpose facts are appended in table order.

Usage: cycle48_cpp_purpose.py [src_facts] [out_dir]
Defaults: out-cpp-stdlib-prepurpose48/facts.tsv ->
out-cpp-stdlib-purpose48/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

# qualified subject -> self-authored purpose gloss (one sentence).
_RAW = """
std::sort|Orders the elements of a range into increasing order
std::stable_sort|Orders a range while keeping equal elements in their original relative order
std::partial_sort|Orders only the first part of a range, leaving the rest unordered
std::nth_element|Rearranges a range so the element at a given position is the one that would be there if fully sorted
std::is_sorted|Tests whether a range is already in increasing order
std::binary_search|Tests whether a value exists in a sorted range by halving the search space
std::lower_bound|Finds the first position where a value could be inserted into a sorted range before existing equal values
std::upper_bound|Finds the first position where a value could be inserted into a sorted range after existing equal values
std::equal_range|Finds the span of elements equal to a value in a sorted range
std::find|Finds the first element equal to a given value in a range
std::find_if|Finds the first element satisfying a condition in a range
std::find_if_not|Finds the first element not satisfying a condition in a range
std::count|Counts how many elements equal a given value in a range
std::count_if|Counts how many elements satisfy a condition in a range
std::all_of|Tests whether every element in a range satisfies a condition
std::any_of|Tests whether at least one element in a range satisfies a condition
std::none_of|Tests whether no element in a range satisfies a condition
std::for_each|Applies a function to every element of a range
std::transform|Applies a function to each element and writes the results to another range
std::copy|Copies elements from one range into another
std::copy_if|Copies only the elements satisfying a condition into another range
std::fill|Assigns the same value to every element of a range
std::generate|Fills a range by repeatedly calling a function for each element
std::remove|Moves elements equal to a value to the end so they can be erased
std::remove_if|Moves elements satisfying a condition to the end so they can be erased
std::replace|Swaps every element equal to an old value for a new value
std::replace_if|Swaps every element satisfying a condition for a new value
std::reverse|Flips the order of elements in a range in place
std::rotate|Shifts a range so a chosen element becomes the first
std::unique|Collapses runs of consecutive duplicate values into one each
std::shuffle|Randomly reorders the elements of a range using a random engine
std::min|Returns the smaller of two values
std::max|Returns the larger of two values
std::minmax|Returns both the smaller and the larger of two values
std::clamp|Limits a value to lie between a low and a high bound
std::min_element|Finds the smallest element in a range
std::max_element|Finds the largest element in a range
std::swap|Exchanges the values held by two variables
std::move|Marks a value so its resources can be transferred instead of copied
std::forward|Passes an argument onward preserving whether it was an lvalue or rvalue
std::next_permutation|Rearranges a range into its next lexicographic ordering
std::prev_permutation|Rearranges a range into its previous lexicographic ordering
std::merge|Combines two sorted ranges into one sorted range
std::inplace_merge|Merges two adjacent sorted halves of one range in place
std::partition|Moves elements satisfying a condition before those that do not
std::stable_partition|Partitions a range while keeping relative order inside each part
std::set_union|Builds the sorted union of two sorted ranges
std::set_intersection|Builds the sorted intersection of two sorted ranges
std::set_difference|Builds the elements of one sorted range that are absent from another
std::includes|Tests whether one sorted range contains every element of another
std::equal|Tests whether two ranges hold equal elements in the same order
std::mismatch|Finds the first position where two ranges differ
std::lexicographical_compare|Orders two ranges element by element like dictionary words
std::make_heap|Rearranges a range into a heap where the largest element is first
std::push_heap|Adds an element at the end of a heap and restores the heap order
std::pop_heap|Moves the largest heap element to the end and restores the heap order
std::sort_heap|Turns a heap into a fully sorted range
std::accumulate|Sums or folds all elements of a range into one value
std::reduce|Folds a range into one value, possibly in parallel order
std::inner_product|Multiplies corresponding elements of two ranges and sums the products
std::partial_sum|Writes the running totals of a range
std::iota|Fills a range with increasing values starting from a given one
std::gcd|Returns the greatest common divisor of two integers
std::lcm|Returns the least common multiple of two integers
std::midpoint|Returns the value halfway between two numbers without overflow
std::vector|An owning resizable array that keeps its elements contiguous
std.vector::push_back|Appends one element to the end of the vector
std.vector::pop_back|Removes the last element of the vector
std.vector::emplace_back|Constructs a new element directly at the end of the vector
std.vector::insert|Inserts elements at a chosen position in the vector
std.vector::erase|Removes elements at a chosen position from the vector
std.vector::clear|Removes every element from the vector
std.vector::size|Returns how many elements the vector currently holds
std.vector::empty|Tests whether the vector holds no elements
std.vector::capacity|Returns how many elements fit before the storage must grow
std.vector::reserve|Grows the storage so at least a given number of elements fit without reallocation
std.vector::resize|Changes the number of elements, adding value-initialized ones or dropping extras
std.vector::at|Returns the element at an index, throwing when the index is out of range
std.vector::front|Returns the first element of the vector
std.vector::back|Returns the last element of the vector
std.vector::data|Returns a pointer to the underlying contiguous element array
std.vector::begin|Returns an iterator to the first element
std.vector::end|Returns an iterator one past the last element
std.vector::assign|Replaces the contents with copies of a value or another range
std::string|An owning text string of characters
std.basic_string::size|Returns how many characters the string holds
std.basic_string::length|Returns how many characters the string holds
std.basic_string::empty|Tests whether the string holds no characters
std.basic_string::append|Adds text onto the end of the string
std.basic_string::push_back|Appends one character to the end of the string
std.basic_string::pop_back|Removes the last character of the string
std.basic_string::insert|Inserts text at a chosen position in the string
std.basic_string::erase|Removes characters at a chosen position from the string
std.basic_string::clear|Removes every character from the string
std.basic_string::substr|Extracts a slice of the string starting at a position
std.basic_string::find|Finds the first position where a substring or character occurs, or npos when absent
std.basic_string::rfind|Finds the last position where a substring or character occurs
std.basic_string::compare|Orders two strings lexicographically, returning negative, zero, or positive
std.basic_string::c_str|Returns a pointer to a null-terminated character array view of the string
std.basic_string::data|Returns a pointer to the underlying character array
std.basic_string::at|Returns the character at an index, throwing when out of range
std.basic_string::front|Returns the first character of the string
std.basic_string::back|Returns the last character of the string
std.basic_string::replace|Swaps a slice of the string for other text
std.basic_string::resize|Changes the length, padding with a character or truncating
std.basic_string::reserve|Grows the storage so at least a given length fits without reallocation
std.basic_string::starts_with|Tests whether the string begins with a given prefix
std.basic_string::ends_with|Tests whether the string finishes with a given suffix
std.basic_string::contains|Tests whether a substring or character occurs inside the string
std::string_view|A non-owning view over a contiguous run of characters
std.basic_string_view::size|Returns how many characters the view covers
std.basic_string_view::empty|Tests whether the view covers no characters
std.basic_string_view::substr|Returns a narrower view over a slice of the characters
std.basic_string_view::find|Finds the first position where a substring occurs inside the view
std.basic_string_view::starts_with|Tests whether the viewed text begins with a given prefix
std.basic_string_view::ends_with|Tests whether the viewed text finishes with a given suffix
std.basic_string_view::remove_prefix|Shrinks the view from the front by a number of characters
std.basic_string_view::remove_suffix|Shrinks the view from the back by a number of characters
std::stoi|Converts a string of digits into an integer
std::stol|Converts a string of digits into a long integer
std::stoll|Converts a string of digits into a long long integer
std::stod|Converts a string into a double-precision floating point number
std::stof|Converts a string into a single-precision floating point number
std::to_string|Converts a number into its text form
std::getline|Reads a whole line of text from a stream up to a delimiter
std::map|An ordered key-value container sorted by key
std.map::insert|Adds a key-value pair if the key is not already present
std.map::emplace|Constructs a key-value pair in place if the key is absent
std.map::find|Finds the entry with a given key, or the end iterator when absent
std.map::contains|Tests whether the map holds a given key
std.map::count|Counts entries with a given key
std.map::erase|Removes the entry with a given key or at an iterator
std.map::clear|Removes every entry from the map
std.map::size|Returns how many entries the map holds
std.map::empty|Tests whether the map holds no entries
std.map::lower_bound|Finds the first entry whose key is not less than a given key
std::unordered_map|A hash-table key-value container with average constant-time lookup
std.unordered_map::insert|Adds a key-value pair if the key is not already present
std.unordered_map::emplace|Constructs a key-value pair in place if the key is absent
std.unordered_map::find|Finds the entry with a given key, or the end iterator when absent
std.unordered_map::contains|Tests whether the map holds a given key
std.unordered_map::erase|Removes the entry with a given key
std.unordered_map::clear|Removes every entry from the map
std.unordered_map::size|Returns how many entries the map holds
std.unordered_map::empty|Tests whether the map holds no entries
std.unordered_map::reserve|Grows the hash table so at least a given number of entries fit
std.unordered_map::bucket_count|Returns how many buckets the hash table currently has
std::set|An ordered container of unique keys sorted by value
std::unordered_set|A hash-table container of unique keys
std::deque|A double-ended queue with fast insertion at both ends
std.deque::push_back|Appends one element to the end of the deque
std.deque::push_front|Prepends one element to the front of the deque
std.deque::pop_back|Removes the last element of the deque
std.deque::pop_front|Removes the first element of the deque
std::list|A doubly linked list with fast insertion anywhere given an iterator
std::forward_list|A singly linked list
std::array|A fixed-size contiguous array whose length is part of its type
std.array::size|Returns the fixed number of elements in the array
std.array::at|Returns the element at an index, throwing when out of range
std.array::fill|Assigns the same value to every element of the array
std.array::data|Returns a pointer to the underlying element array
std::queue|A first-in first-out adapter over another container
std::stack|A last-in first-out adapter over another container
std::priority_queue|A container that always exposes its largest element first
std::bitset|A fixed-size sequence of bits
std.bitset::count|Counts how many bits are set
std.bitset::set|Sets bits to one
std.bitset::reset|Clears bits to zero
std.bitset::flip|Inverts bits
std.bitset::test|Tests whether a given bit is set
std.bitset::any|Tests whether at least one bit is set
std.bitset::none|Tests whether no bit is set
std.bitset::all|Tests whether every bit is set
std.bitset::to_string|Converts the bits into a text of zeros and ones
std::unique_ptr|A smart pointer that solely owns its object and deletes it on destruction
std.unique_ptr::get|Returns the raw pointer without giving up ownership
std.unique_ptr::reset|Deletes the owned object and optionally takes a new one
std.unique_ptr::release|Gives up ownership and returns the raw pointer without deleting
std.unique_ptr::swap|Exchanges ownership with another unique pointer
std::shared_ptr|A reference-counted smart pointer sharing ownership of its object
std.shared_ptr::get|Returns the raw pointer without changing the count
std.shared_ptr::use_count|Reports how many shared pointers currently share ownership
std.shared_ptr::reset|Drops this share of ownership, deleting the object if it was the last
std.shared_ptr::unique|Tests whether this is the only owner
std::weak_ptr|A non-owning reference to an object managed by shared pointers
std.weak_ptr::lock|Returns a shared pointer to the object if it still exists
std.weak_ptr::expired|Tests whether the observed object has already been destroyed
std.weak_ptr::use_count|Reports how many shared pointers own the observed object
std::make_unique|Creates an object and returns a unique pointer owning it
std::make_shared|Creates an object and returns a shared pointer owning it
std::optional|A value that may or may not be present
std.optional::value|Returns the held value, throwing when empty
std.optional::value_or|Returns the held value or a fallback when empty
std.optional::has_value|Tests whether a value is present
std.optional::reset|Destroys the held value, leaving the optional empty
std.optional::emplace|Constructs a value in place inside the optional
std::nullopt|The empty state marker for an optional
std::variant|A type-safe union holding one of several alternative types
std.variant::index|Returns which alternative is currently held
std.variant::valueless_by_exception|Tests whether the variant holds nothing after a failed assignment
std::any|A type-erased container holding a value of any copyable type
std::pair|Two values bundled together as first and second
std::make_pair|Builds a pair from two values, deducing their types
std::tuple|A fixed bundle of values of possibly different types
std::make_tuple|Builds a tuple from given values, deducing their types
std::tie|Bundles references into a tuple so a tuple can be unpacked into variables
std::function|A wrapper that can hold any callable with a given signature
std::bind|Binds arguments to a callable, producing a new callable
std::ref|Wraps a reference so it can be stored where copies are made
std::cref|Wraps a const reference so it can be stored where copies are made
std::hash|Computes a hash value for a key, as used by unordered containers
std::less|A comparison that orders values with the less-than operator
std::greater|A comparison that orders values with the greater-than operator
std::chrono::system_clock|The wall clock reporting calendar time
std.chrono.system_clock::now|Returns the current point in time from the wall clock
std::chrono::steady_clock|A monotonic clock that never jumps backward, for measuring intervals
std.chrono.steady_clock::now|Returns the current point in time from the monotonic clock
std::chrono::duration|A span of time measured in some unit
std::chrono::duration_cast|Converts a duration from one time unit to another
std::chrono::time_point|A point in time measured from a clock epoch
std::thread|A handle to a separate thread of execution
std.thread::join|Waits until the thread finishes running
std.thread::detach|Lets the thread run independently without waiting for it
std.thread::joinable|Tests whether the thread can still be joined
std.thread::get_id|Returns the identifier of the thread
std.thread::hardware_concurrency|Reports how many hardware threads the machine offers
std::this_thread::sleep_for|Pauses the current thread for a given duration
std::this_thread::sleep_until|Pauses the current thread until a given point in time
std::this_thread::get_id|Returns the identifier of the calling thread
std::this_thread::yield|Hints that the current thread can give up its time slice
std::mutex|A lock that only one thread can hold at a time
std.mutex::lock|Acquires the lock, waiting until it is free
std.mutex::unlock|Releases the lock
std.mutex::try_lock|Tries to acquire the lock without waiting
std::lock_guard|Holds a lock for a scope and releases it on destruction
std::unique_lock|A movable lock holder that can be released and reacquired
std::scoped_lock|Locks several mutexes at once without deadlock
std::condition_variable|Lets threads wait until another thread signals a condition
std::atomic|A value whose operations are indivisible across threads
std::future|A handle to a result that a separate task will produce
std.future::get|Waits for the task and returns its result or rethrows its exception
std.future::wait|Waits until the result is ready without taking it
std.future::valid|Tests whether the future still refers to a shared state
std::promise|The producing end that supplies a value to a future
std.promise::set_value|Supplies the result value to the waiting future
std.promise::get_future|Returns the future paired with this promise
std::filesystem::exists|Tests whether a path exists on disk
std::filesystem::is_directory|Tests whether a path points to a directory
std::filesystem::is_regular_file|Tests whether a path points to an ordinary file
std::filesystem::file_size|Returns the size of a file in bytes
std::filesystem::create_directory|Creates one new directory
std::filesystem::create_directories|Creates nested directories that do not exist yet
std::filesystem::remove|Deletes a file or an empty directory
std::filesystem::remove_all|Deletes a path and everything under it, returning how much was removed
std::filesystem::rename|Moves or renames a file or directory
std::filesystem::copy|Copies a file or directory tree
std::filesystem::copy_file|Copies the contents of one file to another path
std::filesystem::current_path|Returns or sets the folder the program is currently running in
std::filesystem::temp_directory_path|Returns the folder used for temporary files
std::filesystem::directory_iterator|Iterates over the entries inside a directory
std::filesystem::recursive_directory_iterator|Iterates over a directory and all its subdirectories
std::filesystem::path|A filesystem path made of components
std::ifstream|A stream for reading from a file
std::ofstream|A stream for writing to a file
std::fstream|A stream for both reading and writing a file
std::stringstream|A stream that reads and writes an in-memory string
std::istringstream|A stream that reads from an in-memory string
std::ostringstream|A stream that writes into an in-memory string
std::cout|The standard output stream for normal program output
std::cin|The standard input stream for reading user input
std::cerr|The standard error stream for diagnostics
std::setw|Sets the field width for the next formatted output
std::setprecision|Sets how many digits formatted floating point output uses
std::fixed|Formats floating point output in fixed decimal notation
std::hex|Formats integers in hexadecimal in a stream
std::dec|Formats integers in decimal in a stream
std::boolalpha|Formats booleans as the words true and false in a stream
std::quoted|Reads or writes a quoted string in a stream, handling escapes
std::regex|A compiled regular expression pattern
std::regex_match|Tests whether a whole text matches a regular expression pattern
std::regex_search|Tests whether any part of a text matches a regular expression pattern
std::regex_replace|Replaces every regular-expression match in a text with other text
std::smatch|The result of matching a regular expression against a string
std::mt19937|A Mersenne Twister random number engine
std::random_device|A source of non-deterministic random numbers from the system
std::uniform_int_distribution|Produces random whole numbers evenly within a range
std::uniform_real_distribution|Produces random floating point numbers evenly within a range
std::normal_distribution|Produces random numbers following a bell curve
std::bernoulli_distribution|Produces random true or false outcomes with a given probability
std::sqrt|Returns the square root of a number
std::pow|Raises a number to a given power
std::exp|Returns the exponential of a number
std::log|Returns the natural logarithm of a number
std::log10|Returns the base-ten logarithm of a number
std::log2|Returns the base-two logarithm of a number
std::sin|Returns the sine of an angle in radians
std::cos|Returns the cosine of an angle in radians
std::tan|Returns the tangent of an angle in radians
std::asin|Returns the arc sine, an angle in radians
std::acos|Returns the arc cosine, an angle in radians
std::atan|Returns the arc tangent, an angle in radians
std::atan2|Returns the angle of a point from the origin, using both coordinates
std::floor|Rounds a number down to the nearest whole number
std::ceil|Rounds a number up to the nearest whole number
std::round|Rounds a number to the nearest whole number, halves away from zero
std::trunc|Drops the fractional part of a number toward zero
std::abs|Returns the absolute value of a number
std::fabs|Returns the absolute value of a floating point number
std::fmod|Returns the remainder of dividing one floating point number by another
std::isnan|Tests whether a floating point value is not a number
std::isinf|Tests whether a floating point value is infinite
std::isfinite|Tests whether a floating point value is neither infinite nor not-a-number
std::hypot|Returns the length of the hypotenuse from two sides
std::lerp|Interpolates linearly between two values by a fraction
std::numbers::pi|The circle constant pi as a compile-time value
std::numeric_limits|Reports the range and properties of an arithmetic type
std::from_chars|Parses a number from a character range without locale or allocation
std::to_chars|Formats a number into a character range without locale or allocation
std::exit|Ends the program immediately, running cleanup handlers
std::abort|Ends the program abnormally without cleanup
std::atexit|Registers a function to run when the program exits normally
std::malloc|Allocates a block of uninitialized memory
std::calloc|Allocates a zero-filled block of memory
std::realloc|Resizes a previously allocated block of memory
std::free|Releases a block of memory obtained from allocation functions
std::memcpy|Copies a block of bytes from one address to another
std::memmove|Copies a block of bytes, safe when the ranges overlap
std::memset|Fills a block of memory with a repeated byte value
std::memcmp|Compares two blocks of bytes lexicographically
std::strlen|Returns the length of a null-terminated character string
std::strcmp|Compares two null-terminated strings lexicographically
std::strcpy|Copies a null-terminated string into a buffer
std::strcat|Appends one null-terminated string onto another
std::isdigit|Tests whether a character is a decimal digit
std::isalpha|Tests whether a character is a letter
std::isspace|Tests whether a character is whitespace
std::tolower|Converts a character to lowercase
std::toupper|Converts a character to uppercase
std::exception|The base class of standard exceptions, carrying a message
std::runtime_error|An exception for errors detected while the program runs
std::logic_error|An exception for errors in program logic detectable in principle beforehand
std::invalid_argument|An exception thrown when an argument value is not acceptable
std::out_of_range|An exception thrown when an index or value is outside the valid range
std::length_error|An exception thrown when a size would exceed the maximum allowed
std::bad_alloc|The exception thrown when memory allocation fails
std::span|A non-owning view over a contiguous run of elements
std::expected|A value that holds either a result or an error
std::source_location|Captures the file, line, and function where it is created
std::iterator_traits|Reports the category and value type of an iterator type
std::begin|Returns an iterator to the first element of a container or array
std::end|Returns an iterator one past the last element of a container or array
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-cpp-stdlib-prepurpose48" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-cpp-stdlib-purpose48"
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
