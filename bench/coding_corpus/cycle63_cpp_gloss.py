#!/usr/bin/env python3
"""Cycle 63 C++ modern-remainder purpose gloss (SPEC 12.63).

Self-authored gloss, same rule as cycles 47-49/57/58: written
from general C++ library knowledge, no external text copied or
consulted. Scope is explicit and bounded -- the modern surface
the cycle-48/49/58 tables left unglossed: ranges views and the
ranges algorithms present in the patch, chrono durations,
clocks, calendar types and time-zone lookup, the
thread/future/promise/packaged_task/shared_future remainder,
and optional's monadic operations plus make_optional. Concepts,
traits, result types, operators, constructors/destructors and
assignment, literals, and the remaining roughly 4,200 unglossed
subjects (locale, regex internals, format internals, ...) are
out of scope this cycle; coverage claims are limited to the
names in PURPOSE below. Note the patch itself carries only part
of the views adaptor objects (no views::transform / take / drop
subjects), so those written forms stay uncovered by this tranche.

Transform: read out-cpp-stdlib-pregloss63/facts.tsv (the adopted
cycle-58 form, preserved byte-identically), append one
`purpose` fact per PURPOSE subject. Existing facts
byte-unchanged and keep their order.

Usage: cycle63_cpp_gloss.py [src_facts] [out_dir]
Defaults: out-cpp-stdlib-pregloss63/facts.tsv ->
out-cpp-stdlib-gloss63/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
std::ranges::elements_view|View that projects one numbered component out of each tuple-like element
std::ranges::keys_view|View over the keys of a range of key-value pairs
std::ranges::values_view|View over the values of a range of key-value pairs
std::ranges::views::keys|Adaptor that views only the keys of a range of pairs
std::ranges::views::values|Adaptor that views only the values of a range of pairs
std::ranges::empty_view|View over no elements at all, an always-empty range
std::ranges::views::all|Adaptor that wraps a range as a view, borrowing it when possible
std::ranges::ref_view|View that borrows an existing range by reference without owning it
std::ranges::owning_view|View that owns the range it wraps, taking it by move
std::ranges::filter_view|Lazy view that skips elements failing a predicate while iterating
std::ranges::views::filter|Adaptor keeping only elements that satisfy a predicate, evaluated lazily
std::ranges::drop_view|View that skips a fixed number of leading elements
std::ranges::drop_while_view|View that skips leading elements while a predicate keeps holding
std::ranges::views::drop_while|Adaptor skipping leading elements while a predicate holds
std::ranges::transform_view|Lazy view that applies a function to each element as it is read
std::ranges::views::counted|Adaptor making a view from an iterator plus an element count
std::ranges::reverse_view|View that iterates a bidirectional range back to front
std::ranges::take_view|View over at most the first given number of elements
std::ranges::take_while_view|View over leading elements while a predicate keeps holding
std::ranges::views::take_while|Adaptor keeping leading elements while a predicate holds
std::ranges::single_view|View holding exactly one element
std::ranges::views::repeat|Adaptor producing the same value over and over, optionally bounded
std::ranges::join_view|View that flattens a range of ranges into one sequence
std::ranges::split_view|View that breaks a range into subranges at a delimiter
std::ranges::views::lazy_split|Adaptor splitting a range at a delimiter, computed on demand
std::ranges::views::split|Adaptor splitting a range into pieces at a delimiter pattern
std::ranges::istream_view|View that reads successive values from an input stream
std::ranges::views::istream|Adaptor viewing values extracted one by one from a stream
std::ranges::views::zip|Adaptor iterating several ranges together as tuples of corresponding elements
std::ranges::as_rvalue_view|View that yields elements as rvalues so they can be moved out
std::ranges::chunk_by_view|View grouping consecutive elements while a relation between neighbours holds
std::ranges::views::chunk_by|Adaptor grouping runs of adjacent elements by a binary predicate
std::ranges::copy|Copies elements from a range to an output, returning where both ended
std::ranges::copy_n|Copies a counted number of elements from a range to an output
std::ranges::copy_backward|Copies a range so its last element lands at the end of the destination
std::ranges::reverse|Reverses the order of elements in a range in place
std::ranges::fill|Assigns one value to every element of a range
std::ranges::fill_n|Assigns one value to a counted number of elements
std::ranges::generate|Fills a range by repeatedly calling a generator function
std::ranges::generate_n|Fills a counted number of elements from a generator function
std::ranges::move|Moves elements from a range to an output range
std::ranges::move_backward|Moves a range so its last element lands at the end of the destination
std::ranges::reverse_copy|Copies a range into another in reverse order
std::ranges::rotate|Rotates a range so a chosen element becomes the first
std::ranges::rotate_copy|Copies a range into another starting from a chosen element and wrapping around
std::ranges::shuffle|Randomly reorders the elements of a range using a random engine
std::ranges::fold_left|Reduces a range to one value by folding left from a starting seed
std::ranges::fold_left_with_iter|Left fold that also reports the iterator where folding stopped
std::ranges::swap_ranges|Exchanges the elements of two ranges pairwise
std::ranges::iter_move|Moves the value an iterator points at, for range algorithms
std::ranges::uninitialized_copy|Copies elements into raw uninitialized storage, constructing them there
std::ranges::uninitialized_fill|Constructs copies of one value in raw uninitialized storage
std::ranges::construct_at|Constructs an object at a given address in raw storage
std::ranges::destroy_at|Destroys the object at a given address without freeing storage
std::ranges::destroy|Destroys every object in a range without freeing storage
std::ranges::destroy_n|Destroys a counted number of objects starting at an iterator
std::ranges::cbegin|Constant iterator to the first element of a range
std::ranges::cend|Constant iterator one past the last element of a range
std::ranges::to|Materializes a range into a container of a chosen type
std.chrono.duration::count|Number of ticks a duration holds in its own unit
std.chrono.duration::zero|A duration of length zero
std.chrono.duration::min|Smallest representable duration value
std.chrono.duration::max|Largest representable duration value
std::chrono::nanoseconds|Duration type measured in billionths of a second
std::chrono::microseconds|Duration type measured in millionths of a second
std::chrono::milliseconds|Duration type measured in thousandths of a second
std::chrono::seconds|Duration type measured in whole seconds
std::chrono::minutes|Duration type measured in minutes
std::chrono::hours|Duration type measured in hours
std.chrono.time_point::time_since_epoch|Duration from the clock epoch to this point in time
std::chrono::floor|Rounds a duration or time point down to a coarser unit
std::chrono::ceil|Rounds a duration or time point up to a coarser unit
std::chrono::round|Rounds a duration or time point to the nearest coarser unit
std::chrono::time_point_cast|Converts a time point to a different duration precision
std::chrono::abs|Absolute value of a duration, dropping its sign
std.chrono.system_clock::to_time_t|Converts a system time point to the C time_t count
std.chrono.system_clock::from_time_t|Builds a system time point from a C time_t count
std.chrono.system_clock::is_steady|Whether the system clock ever runs backwards
std::chrono::sys_time|Time point on the system clock with a chosen precision
std::chrono::sys_seconds|System clock time point counted in seconds
std::chrono::sys_days|System clock time point counted in whole days, a calendar date
std::chrono::utc_clock|Clock counting time including leap seconds
std.chrono.utc_clock::now|Current time on the leap-second-aware UTC clock
std.chrono.utc_clock::to_sys|Converts a UTC time point to system clock time
std.chrono.utc_clock::from_sys|Converts a system clock time point to UTC time
std::chrono::utc_time|Time point on the UTC clock with a chosen precision
std::chrono::file_clock|Clock used for filesystem timestamps
std.chrono.file_clock::now|Current time on the filesystem clock
std::chrono::file_time|Time point on the filesystem clock, as in file modification times
std::chrono::high_resolution_clock|Clock with the shortest tick period the implementation offers
std::chrono::local_time|Wall-clock time in an unspecified local zone, not yet tied to a zone
std::chrono::local_seconds|Local wall-clock time counted in seconds
std::chrono::local_days|Local calendar date counted in whole days
std::chrono::day|Day of the month as a calendar type, 1 to 31
std::chrono::month|Calendar month type, January through December
std::chrono::year|Calendar year type
std::chrono::weekday|Day of the week as a calendar type
std::chrono::month_day|A month and day pair, a recurring date without a year
std::chrono::year_month|A year and month pair
std::chrono::year_month_day|Full calendar date of year, month and day
std::chrono::hh_mm_ss|Breaks a duration into hours, minutes, seconds and subseconds for display
std.chrono.hh_mm_ss::hours|Whole hours part of a broken-down duration
std.chrono.hh_mm_ss::minutes|Minutes part of a broken-down duration, under sixty
std.chrono.hh_mm_ss::seconds|Seconds part of a broken-down duration, under sixty
std.chrono.hh_mm_ss::subseconds|Fractional second part of a broken-down duration
std.chrono.hh_mm_ss::to_duration|Reassembles the broken-down parts back into a duration
std::chrono::is_am|Whether an hour of day falls in the morning half
std::chrono::is_pm|Whether an hour of day falls in the afternoon half
std::chrono::make12|Converts a 24-hour clock hour to 12-hour form
std::chrono::make24|Converts a 12-hour clock hour with am or pm to 24-hour form
std::chrono::get_tzdb|Access to the time zone database
std::chrono::locate_zone|Finds a named time zone such as a city zone in the database
std::chrono::current_zone|The local time zone of the running machine
std::chrono::time_zone|One named zone with its offset and daylight saving rules
std::chrono::zoned_seconds|A system time paired with its time zone, in seconds
std::chrono::sys_info|Offset and abbreviation a zone uses over one period
std::chrono::leap_second|One leap second insertion recorded in the time zone database
std::atomic_thread_fence|Memory fence ordering accesses across threads without an atomic object
std::notify_all_at_thread_exit|Wakes all waiters on a condition variable when this thread exits
std::future_status|Outcome of a timed wait on a future: ready, timeout or deferred
std::future_error|Exception thrown for broken promises and other future misuse
std.promise::set_exception|Delivers an exception to the waiting future instead of a value
std.promise::set_value_at_thread_exit|Delivers the value only once the producing thread has exited
std.promise::set_exception_at_thread_exit|Delivers an exception only once the producing thread has exited
std.promise::swap|Exchanges the shared state of two promises
std.future::share|Converts a future into a shared future several waiters can use
std.future::wait_for|Waits up to a duration for the result and reports readiness
std.future::wait_until|Waits until a deadline for the result and reports readiness
std::shared_future|Future whose result many threads can wait for and read repeatedly
std.shared_future::get|Reads the shared result, waiting for it if needed
std.shared_future::valid|Whether the shared future still refers to a shared state
std.shared_future::wait|Blocks until the shared result is ready
std.shared_future::wait_for|Waits up to a duration for the shared result
std.shared_future::wait_until|Waits until a deadline for the shared result
std::packaged_task|Wraps a callable so its result is delivered through a future
std.packaged_task::valid|Whether the packaged task still holds a callable
std.packaged_task::get_future|Future that will receive the packaged task result
std.packaged_task::reset|Rearms a packaged task with a fresh shared state for another run
std.packaged_task::swap|Exchanges the callable and state of two packaged tasks
std.thread::id|Identifier distinguishing one thread from another
std.thread::native_handle|Operating system handle of the thread for platform calls
std.thread::swap|Exchanges which threads two thread objects represent
std::make_optional|Builds an optional holding a value, deducing its type
std.optional::and_then|Runs a fallible step on the held value, or stays empty
std.optional::transform|Maps the held value through a function, or stays empty
std.optional::or_else|Supplies a fallback optional when this one is empty
std.optional::swap|Exchanges the contents of two optionals
std::bad_optional_access|Exception thrown when reading an empty optional with value
std::unexpected|Wrapper marking a value as the error side of an expected
std::bad_expected_access|Exception thrown when reading the value of an error expected
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-cpp-stdlib-pregloss63" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-cpp-stdlib-gloss63"
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    subjects = {}
    glossed = set()
    for kind, title, stmt, aliases in rows:
        subj = stmt.split(" ", 1)[0]
        subjects.setdefault(subj, (title, aliases))
        if kind == "purpose":
            glossed.add(subj)
    missing = [s for s in PURPOSE if s not in subjects]
    if missing:
        raise SystemExit(f"gloss subjects absent from patch: {missing}")
    dup = [s for s in PURPOSE if s in glossed]
    if dup:
        raise SystemExit(f"gloss subjects already glossed: {dup}")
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
