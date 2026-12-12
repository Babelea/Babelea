#!/usr/bin/env python3
"""Cycle 58 C++ long-tail purpose gloss (SPEC 12.58).

Self-authored gloss, same rule as cycles 47-49/57: written from
general C++ library knowledge, no external text copied or
consulted. Scope is explicit and bounded -- the next tranche
past the cycle-48/49 common-API table (385 glossed subjects):
the algorithms remainder (search/copy/partition/heap/set ops,
numeric scans), bit operations, the container-adapter and
set/list/forward_list/unordered_set member remainder, atomic
and condition-variable members plus shared-mutex/latch/
barrier/semaphore basics, the filesystem remainder, and
span/any/variant members. The rest of the roughly 4,500
unglossed subjects (ranges views, chrono calendar/tz, locale,
regex internals, format, ...) are out of scope this cycle;
coverage claims are limited to the names in PURPOSE below.

Transform: read out-cpp-stdlib-pregloss58/facts.tsv (the adopted
cycle-49/56 form, preserved byte-identically), append one
`purpose` fact per PURPOSE subject. Existing facts
byte-unchanged and keep their order.

Usage: cycle58_cpp_gloss.py [src_facts] [out_dir]
Defaults: out-cpp-stdlib-pregloss58/facts.tsv ->
out-cpp-stdlib-gloss58/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
std::adjacent_find|Finds the first place where two equal elements sit next to each other in a range
std::find_end|Finds the last occurrence of a subsequence inside a range
std::find_first_of|Finds the first element that matches any of a set of candidates
std::search|Finds the first occurrence of a subsequence inside a range
std::search_n|Finds a run of a given number of equal values in a range
std::is_permutation|Reports whether one range is a reordering of another
std::for_each_n|Applies a function to the first given number of elements
std::copy_n|Copies a given number of elements to an output range
std::copy_backward|Copies a range backwards so overlapping ranges shift right safely
std::move_backward|Moves a range backwards so overlapping ranges shift right safely
std::swap_ranges|Exchanges the elements of two ranges pairwise
std::replace_copy|Copies a range while substituting one value for another
std::replace_copy_if|Copies a range while substituting values that match a predicate
std::fill_n|Writes a value into the first given number of positions
std::generate_n|Fills the first given number of positions by calling a generator
std::remove_copy|Copies a range leaving out elements equal to a value
std::remove_copy_if|Copies a range leaving out elements that match a predicate
std::unique_copy|Copies a range collapsing runs of equal neighbours to one
std::reverse_copy|Copies a range in reverse order
std::rotate_copy|Copies a range rotated so a chosen element comes first
std::sample|Picks a random subset of elements from a range without repetition
std::shift_left|Shifts elements toward the front of a range, dropping the first ones
std::shift_right|Shifts elements toward the back of a range, dropping the last ones
std::is_partitioned|Reports whether all elements matching a predicate come before the rest
std::partition_copy|Copies elements into two outputs split by a predicate
std::partition_point|Finds where a partitioned range switches from matching to not matching
std::is_sorted_until|Finds the first element that breaks sorted order
std::partial_sort_copy|Copies the smallest elements of a range into an output in sorted order
std::set_symmetric_difference|Builds the sorted elements that are in either of two sorted ranges but not both
std::is_heap|Reports whether a range already satisfies the heap property
std::is_heap_until|Finds the first element that breaks the heap property
std::minmax_element|Finds both the smallest and the largest element of a range at once
std::adjacent_difference|Writes the differences between neighbouring elements
std::exclusive_scan|Writes running totals that exclude the current element
std::inclusive_scan|Writes running totals that include the current element
std::transform_reduce|Maps each element then combines the results into one value
std::popcount|Counts how many bits are set in an unsigned integer
std::countl_zero|Counts leading zero bits in an unsigned integer
std::countr_zero|Counts trailing zero bits in an unsigned integer
std::has_single_bit|Reports whether an unsigned integer is an exact power of two
std::bit_width|Returns how many bits are needed to represent an unsigned integer
std::bit_floor|Rounds an unsigned integer down to the largest power of two not above it
std::bit_ceil|Rounds an unsigned integer up to the next power of two
std::rotl|Rotates the bits of an unsigned integer to the left
std::rotr|Rotates the bits of an unsigned integer to the right
std::bit_cast|Reinterprets the bits of a value as another type of the same size
std.priority_queue::top|Looks at the largest element waiting in the priority queue without removing it
std.priority_queue::push|Adds an element to the priority queue keeping the largest on top
std.priority_queue::pop|Removes the largest element from the priority queue
std.priority_queue::emplace|Builds an element in place inside the priority queue
std.priority_queue::empty|Reports whether the priority queue holds nothing
std.priority_queue::size|Returns how many elements wait in the priority queue
std.queue::push|Adds an element to the back of the queue
std.queue::pop|Removes the element at the front of the queue
std.queue::front|Looks at the oldest element at the front of the queue
std.queue::back|Looks at the newest element at the back of the queue
std.queue::emplace|Builds an element in place at the back of the queue
std.queue::empty|Reports whether the queue holds nothing
std.queue::size|Returns how many elements are in the queue
std.stack::push|Puts an element on top of the stack
std.stack::pop|Removes the element on top of the stack
std.stack::top|Looks at the element on top of the stack without removing it
std.stack::emplace|Builds an element in place on top of the stack
std.stack::empty|Reports whether the stack holds nothing
std.stack::size|Returns how many elements are on the stack
std.set::insert|Adds an element to the ordered set if it is not already present
std.set::emplace|Builds an element in place in the ordered set if absent
std.set::erase|Removes elements from the ordered set
std.set::find|Finds an element in the ordered set, or reports it absent
std.set::contains|Reports whether the ordered set holds an element
std.set::count|Returns how many elements equal a key in the ordered set
std.set::lower_bound|Finds the first element not less than a key in the ordered set
std.set::upper_bound|Finds the first element greater than a key in the ordered set
std.set::equal_range|Finds the range of elements equal to a key in the ordered set
std.set::clear|Removes every element from the ordered set
std.set::empty|Reports whether the ordered set holds nothing
std.set::size|Returns how many elements the ordered set holds
std.set::extract|Pulls a node out of the ordered set without destroying its element
std.set::merge|Moves elements from another ordered set into this one
std.unordered_set::insert|Adds an element to the hash set if it is not already present
std.unordered_set::emplace|Builds an element in place in the hash set if absent
std.unordered_set::erase|Removes elements from the hash set
std.unordered_set::find|Finds an element in the hash set, or reports it absent
std.unordered_set::contains|Reports whether the hash set holds an element
std.unordered_set::count|Returns how many elements equal a key in the hash set
std.unordered_set::clear|Removes every element from the hash set
std.unordered_set::empty|Reports whether the hash set holds nothing
std.unordered_set::size|Returns how many elements the hash set holds
std.unordered_set::reserve|Prepares the hash set buckets for a given number of elements
std.unordered_set::rehash|Rebuilds the hash set with at least a given number of buckets
std.unordered_set::load_factor|Returns the average number of elements per bucket in the hash set
std.unordered_set::bucket_count|Returns how many buckets the hash set currently has
std.list::push_front|Adds an element to the front of the linked list
std.list::push_back|Adds an element to the back of the linked list
std.list::pop_front|Removes the element at the front of the linked list
std.list::pop_back|Removes the element at the back of the linked list
std.list::emplace_front|Builds an element in place at the front of the linked list
std.list::emplace_back|Builds an element in place at the back of the linked list
std.list::insert|Inserts elements into the linked list at a position
std.list::erase|Removes elements from the linked list at a position
std.list::front|Looks at the first element of the linked list
std.list::back|Looks at the last element of the linked list
std.list::clear|Removes every element from the linked list
std.list::empty|Reports whether the linked list holds nothing
std.list::size|Returns how many elements the linked list holds
std.list::sort|Sorts the linked list in place without moving elements
std.list::merge|Merges another sorted linked list into this sorted one
std.list::splice|Moves elements from another linked list into this one without copying
std.list::remove|Removes every element equal to a value from the linked list
std.list::remove_if|Removes every element matching a predicate from the linked list
std.list::unique|Removes consecutive duplicate elements from the linked list
std.list::reverse|Reverses the order of the linked list in place
std.list::resize|Changes how many elements the linked list holds
std.forward_list::push_front|Adds an element to the front of the singly linked list
std.forward_list::pop_front|Removes the element at the front of the singly linked list
std.forward_list::emplace_front|Builds an element in place at the front of the singly linked list
std.forward_list::insert_after|Inserts elements after a position in the singly linked list
std.forward_list::erase_after|Removes elements after a position in the singly linked list
std.forward_list::front|Looks at the first element of the singly linked list
std.forward_list::clear|Removes every element from the singly linked list
std.forward_list::empty|Reports whether the singly linked list holds nothing
std.forward_list::sort|Sorts the singly linked list in place
std.forward_list::merge|Merges another sorted singly linked list into this sorted one
std.forward_list::splice_after|Moves elements from another singly linked list in after a position
std.forward_list::remove|Removes every element equal to a value from the singly linked list
std.forward_list::remove_if|Removes every element matching a predicate from the singly linked list
std.forward_list::unique|Removes consecutive duplicate elements from the singly linked list
std.forward_list::reverse|Reverses the order of the singly linked list in place
std.atomic::load|Reads the shared atomic value safely across threads
std.atomic::store|Writes the shared atomic value safely across threads
std.atomic::exchange|Replaces the shared atomic value and returns the previous one
std.atomic::fetch_add|Adds to the shared atomic counter and returns the value it had before the addition
std.atomic::fetch_sub|Subtracts from the shared atomic counter and returns the previous value
std.atomic::fetch_and|Bitwise-ands the shared atomic value and returns the previous value
std.atomic::fetch_or|Bitwise-ors the shared atomic value and returns the previous value
std.atomic::fetch_xor|Bitwise-xors the shared atomic value and returns the previous value
std.atomic::compare_exchange_strong|Replaces the shared atomic value only if it still equals the expected value
std.atomic::compare_exchange_weak|Replaces the shared atomic value only if it still equals the expected value, possibly failing spuriously
std.atomic::is_lock_free|Reports whether operations on this atomic value avoid locks
std.atomic::wait|Blocks the thread until the shared atomic value changes or it is notified
std.atomic::notify_one|Wakes one thread waiting on the shared atomic value
std.atomic::notify_all|Wakes every thread waiting on the shared atomic value
std.condition_variable::wait|Sleeps until another thread signals that a condition may now hold
std.condition_variable::wait_for|Sleeps until signalled or a timeout passes
std.condition_variable::wait_until|Sleeps until signalled or a deadline passes
std.condition_variable::notify_one|Wakes one thread waiting on the condition variable
std.condition_variable::notify_all|Wakes every thread waiting on the condition variable
std::call_once|Runs an initialization function exactly once across threads
std::once_flag|The flag that tracks whether one-time initialization has run
std::shared_mutex|A mutex many readers may hold at once but only one writer
std.shared_mutex::lock|Takes the shared mutex exclusively for writing
std.shared_mutex::unlock|Releases the exclusive write hold on the shared mutex
std.shared_mutex::lock_shared|Takes the shared mutex for reading alongside other readers
std.shared_mutex::unlock_shared|Releases a shared read hold on the shared mutex
std.shared_mutex::try_lock|Tries to take the shared mutex exclusively without blocking
std.shared_mutex::try_lock_shared|Tries to take a shared read hold without blocking
std::shared_lock|A guard that holds a mutex in shared read mode until it goes out of scope
std::latch|A counter threads wait on until it reaches zero
std::barrier|A meeting point where a group of threads wait for each other each round
std::counting_semaphore|A permit counter that limits how many threads proceed at once
std::binary_semaphore|A single-permit semaphore used like a signalling flag between threads
std::filesystem::canonical|Resolves a path to its absolute form with symlinks and dot elements removed
std::filesystem::weakly_canonical|Normalizes a path lexically, resolving the existing part against the filesystem
std::filesystem::absolute|Makes a path absolute against the current directory without resolving links
std::filesystem::relative|Builds the relative path that leads from one path to another
std::filesystem::proximate|Builds a relative path when possible and otherwise keeps the original
std::filesystem::equivalent|Reports whether two paths name the same file
std::filesystem::last_write_time|Returns or sets when a file was last modified
std::filesystem::is_symlink|Reports whether a path is a symbolic link
std::filesystem::is_empty|Reports whether a file is empty or a directory has no entries
std::filesystem::create_symlink|Creates a symbolic link pointing at a target
std::filesystem::create_hard_link|Creates another name for the same file content
std::filesystem::read_symlink|Reads the target a symbolic link points at
std::filesystem::copy_symlink|Copies a symbolic link itself rather than its target
std::filesystem::resize_file|Truncates or extends a file to a given size
std::filesystem::space|Reports free and total space on the filesystem holding a path
std::filesystem::permissions|Changes the permission bits of a file
std::filesystem::hard_link_count|Returns how many names point at the same file content
std::filesystem::status|Reports the type and permissions of the file a path points at
std::filesystem::symlink_status|Reports the type and permissions of a path without following links
std.span::subspan|Takes a view over a slice in the middle of a contiguous range without copying it
std.span::first|Takes a view over the first elements of a contiguous range
std.span::last|Takes a view over the last elements of a contiguous range
std.span::size|Returns how many elements the view covers
std.span::size_bytes|Returns how many bytes the view covers
std.span::empty|Reports whether the view covers nothing
std.span::data|Returns a pointer to the first element the view covers
std.span::front|Looks at the first element of the view
std.span::back|Looks at the last element of the view
std.span::at|Accesses an element of the view with bounds checking
std.any::has_value|Reports whether the type-erased holder currently holds a value
std.any::reset|Empties the type-erased holder
std.any::emplace|Stores a newly built value in the type-erased holder
std.any::type|Reports the type of the value in the type-erased holder
std::any_cast|Extracts a value of a chosen type from a type-erased holder
std::make_any|Builds a type-erased holder containing a value
std.variant::emplace|Replaces the variant content with a newly built alternative
std::holds_alternative|Reports whether the variant currently holds a given alternative type
std::get_if|Returns a pointer to the variant alternative if it is active, otherwise null
std::visit|Calls a visitor with whichever alternative the variant currently holds
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    assert _subj not in PURPOSE, _subj
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-cpp-stdlib-pregloss58" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-cpp-stdlib-gloss58"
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
