#!/usr/bin/env python3
"""Cycle 49 C++ recovered-name purpose gloss (SPEC 12.49).

Self-authored gloss, same rule as cycle 48: written from
general C++ library knowledge, no external text (cppreference,
libc++ comments, or other documentation prose) copied or
consulted, so there is no third-party license surface and the
held purpose-prose decision is not taken. Scope is explicit
and bounded: the common stream manipulators and iterator
helpers recovered by the cycle-49 atomizer fixes (implicit-std
stream synopses, inline/unspecified namespace frames), plus
the ranges access CPOs recovered by the same frame fix. The
recovered concept names (input_iterator, sentinel_for, ...);
std::ranges::empty/data/distance/next/prev have no subject
(the ranges synopsis does not declare them) and were dropped,
not silently attached
and the renamed stream/iterator class members are out of
scope.

Transform: read out-cpp-stdlib-cov49gloss48/facts.tsv
(cycle-49 structure + cycle-48 purpose table), append one
`purpose` fact per PURPOSE subject, title/aliases mirroring
that subject's existing registrations. Existing facts are
byte-unchanged and keep their order.

Usage: cycle49_cpp_gloss.py [src_facts] [out_dir]
Defaults: out-cpp-stdlib-cov49gloss48/facts.tsv ->
out-cpp-stdlib-covgloss49/
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent

_RAW = """
std::endl|Ends a line of output and flushes the stream so buffered text is written out
std::flush|Forces buffered output to be written out to the stream right away
std::ends|Writes a null character that terminates a C-style string in the stream
std::ws|Skips leading whitespace before reading from an input stream
std::distance|Counts how many steps an iterator needs to reach another iterator
std::advance|Moves an iterator forward by a given number of positions
std::next|Gives the iterator a few positions after a given iterator
std::prev|Gives the iterator a few positions before a given iterator
std::size|Gives the number of elements in a container or array
std::ssize|Gives the number of elements in a container as a signed value
std::empty|Tests whether a container or array holds no elements
std::data|Gives a pointer to the underlying element storage of a container or array
std::cbegin|Gives a read-only iterator to the first element of a container
std::cend|Gives the read-only past-the-end iterator of a container
std::rbegin|Gives a reverse iterator starting at the last element of a container
std::rend|Gives the reverse past-the-end iterator before the first element
std::crbegin|Gives a read-only reverse iterator starting at the last element
std::crend|Gives the read-only reverse past-the-end iterator
std::back_inserter|Makes an output iterator that appends elements to the end of a container
std::front_inserter|Makes an output iterator that prepends elements to the front of a container
std::inserter|Makes an output iterator that inserts elements into a container at a position
std::make_reverse_iterator|Turns an iterator into one that walks the sequence backwards
std::make_move_iterator|Turns an iterator into one that moves elements out as they are read
std::ostream_iterator|An output iterator that writes each assigned element to an output stream
std::istream_iterator|An input iterator that reads elements one by one from an input stream
std::ostreambuf_iterator|An output iterator that writes characters directly to a stream buffer
std::istreambuf_iterator|An input iterator that reads characters directly from a stream buffer
std::print|Writes formatted text to standard output
std::println|Writes formatted text to standard output followed by a newline
std::ranges::begin|Gives an iterator to the first element of a range
std::ranges::end|Gives the past-the-end iterator of a range
std::ranges::size|Gives the number of elements in a sized range
std::ranges::ssize|Gives the number of elements in a sized range as a signed value
std::ranges::advance|Moves an iterator forward by a given number of positions or to a bound
"""

PURPOSE = {}
for _line in _RAW.strip().splitlines():
    _subj, _gloss = _line.split("|", 1)
    PURPOSE[_subj] = _gloss


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        HERE / "out-cpp-stdlib-cov49gloss48" / "facts.tsv"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        HERE / "out-cpp-stdlib-covgloss49"
    rows = [l.rstrip("\n").split("\t") for l in open(src) if l.strip()]
    subjects = {}
    for kind, title, stmt, aliases in rows:
        subjects.setdefault(stmt.split(" ", 1)[0], (title, aliases))
    missing = [s for s in PURPOSE if s not in subjects]
    if missing:
        raise SystemExit(f"gloss subjects absent from patch: {missing}")
    already = {r[2].split(" ", 1)[0] for r in rows if r[0] == "purpose"}
    dup = [s for s in PURPOSE if s in already]
    if dup:
        raise SystemExit(f"subjects already glossed: {dup}")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "facts.tsv", "w") as f:
        for row in rows:
            f.write("\t".join(row) + "\n")
        for subj, gloss in PURPOSE.items():
            title, aliases = subjects[subj]
            f.write("\t".join(
                ("purpose", title, f"{subj} purpose: {gloss}.",
                 aliases)) + "\n")
    print(f"base={len(rows)} gloss={len(PURPOSE)} "
          f"total={len(rows) + len(PURPOSE)} "
          f"subjects={len(subjects)}")


if __name__ == "__main__":
    main()
