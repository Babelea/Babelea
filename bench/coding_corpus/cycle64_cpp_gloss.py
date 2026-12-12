#!/usr/bin/env python3
"""Cycle 64 C++ recovered-subject purpose gloss (SPEC 12.64).

Self-authored gloss, same rule as cycles 47-49/57/58/63: written
from general C++ library knowledge, no external text copied or
consulted. Scope is explicit and bounded -- 57 of the 76
subjects the cycle-64 atomizer coverage fix recovered from the
libc++ synopses (forward-declared class templates with default
arguments or parenthesized requires clauses, template variables,
brace-initialized constexpr objects, initializer-parenthesized
constants, trailing-unspecified typedefs). Nothing outside the
recovered set is glossed this cycle; the views adaptor objects
the synopsis itself omits (views::transform / take / drop /
reverse / join / single / iota / common) remain uncovered.

Transform: read out-cpp-stdlib-cov64gloss63/facts.tsv (cycle-64
atomizer base with the 48/49/58/63 gloss chain re-applied),
append one `purpose` fact per PURPOSE subject. Existing facts
byte-unchanged and keep their order.

Usage: cycle64_cpp_gloss.py [src_facts] [out_dir]
Defaults: out-cpp-stdlib-cov64gloss63/facts.tsv ->
out-cpp-stdlib-gloss64/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
std::chrono::zoned_time|Time point paired with a time zone, converting between local and system time
std::chrono::last|Tag selecting the last weekday or last day of a month in calendar arithmetic
std::compare_three_way_result|Trait giving the comparison category type produced by comparing two types
std::coroutine_handle|Handle used to resume, destroy, or inspect a suspended coroutine frame
std::unexpect|Tag constructing an expected object holding an error value instead of a result
std::flat_map|Sorted associative container keeping keys and values in flat contiguous storage
std::sorted_unique|Tag asserting a flat container input range is already sorted with unique keys
std::flat_multimap|Sorted associative container allowing duplicate keys in flat contiguous storage
std::sorted_equivalent|Tag asserting a flat container input range is already sorted, duplicates allowed
std::iter_rvalue_reference_t|Type trait naming the rvalue reference type obtained by moving from an iterator
std::iter_common_reference_t|Type trait naming the common reference type of several iterator reference types
std::common_iterator|Iterator adaptor unifying an iterator and a different sentinel type into one type
std::default_sentinel|Sentinel marking the end of a range whose iterator knows when it is done
std::unreachable_sentinel|Sentinel that never compares equal, for unbounded or infinite ranges
std::allocator_arg|Tag selecting the constructor overload that takes an allocator argument
std::out_ptr|Adaptor handing a smart pointer's raw pointer slot to a C API that writes through it
std::inout_ptr|Adaptor exposing a smart pointer's raw pointer to a C API that reads and rewrites it
std::defer_lock|Tag constructing a lock object without locking the mutex yet
std::try_to_lock|Tag constructing a lock object that tries to lock without blocking
std::adopt_lock|Tag constructing a lock object that takes ownership of an already locked mutex
std::destroying_delete|Tag selecting a delete operator that destroys the object itself
std::ranges::range_difference_t|Type trait naming the signed difference type of a range's iterator
std::ranges::range_value_t|Type trait naming the element value type of a range
std::ranges::range_reference_t|Type trait naming the reference type obtained by dereferencing a range iterator
std::ranges::range_rvalue_reference_t|Type trait naming the rvalue reference type of a range's elements
std::ranges::range_common_reference_t|Type trait naming the common reference type of a range's elements
std::ranges::subrange|View packaging an iterator and sentinel pair as a single range object
std::ranges::borrowed_iterator_t|Type trait naming an iterator type that stays valid after the range argument dies
std::ranges::borrowed_subrange_t|Type trait naming a subrange type that stays valid after the range argument dies
std::ranges::views::elements|Adaptor projecting one numbered component out of each tuple-like element
std::ranges::views::empty|Adaptor producing an always-empty view of a given element type
std::ranges::common_view|View converting a range with different iterator and sentinel types to a common type
std::ranges::iota_view|Lazy view generating a counting sequence of values starting from a seed
std::ranges::repeat_view|Lazy view repeating one value a fixed number of times or endlessly
std::ranges::lazy_split_view|Lazy view splitting a range into subranges at a delimiter pattern
std::ranges::basic_istream_view|View reading successive values from an input stream as elements
std::ranges::zip_view|Lazy view iterating several ranges in lockstep as tuples of corresponding elements
std::ranges::views::as_rvalue|Adaptor yielding elements as rvalues so they can be moved out of a range
std::from_range|Tag constructing a container directly from a range of elements
std::dynamic_extent|Extent value marking a span whose element count is known only at runtime
std.basic_string_view::npos|Sentinel position value meaning not found, or the rest of the string view
std::bool_constant|Type alias for an integral constant holding a compile-time boolean
std::enable_if|Trait conditionally exposing a type only when a compile-time condition holds, for SFINAE overload selection
std::extent|Trait reporting the size of one dimension of an array type
std::is_nothrow_convertible_v|Variable template reporting whether a conversion is known not to throw
std::aligned_storage|Trait providing raw storage type with a given size and alignment
std::aligned_storage_t|Type alias for the raw aligned storage type of a given size and alignment
std::extent_v|Variable template holding the size of one dimension of an array type
std.unordered_set::node_type|Node handle type extracted from an unordered set for reinsertion elsewhere
std.unordered_multiset::node_type|Node handle type extracted from an unordered multiset for reinsertion elsewhere
std::piecewise_construct|Tag constructing a pair's two members in place from separate argument tuples
std::index_sequence|Type alias for an integer sequence of size_t indices, used to expand packs by position
std::make_index_sequence|Type alias generating an index sequence of a given length at compile time
std::exchange|Function replacing an object's value and returning its previous value
std::in_place|Tag constructing a contained value in place from constructor arguments without copying
std::in_place_type|Tag selecting in-place construction of a named alternative type in a variant
std::in_place_index|Tag selecting in-place construction of a numbered alternative in a variant
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out-cpp-stdlib-cov64gloss63" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-cpp-stdlib-gloss64"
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
