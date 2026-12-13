#!/usr/bin/env python3
"""Cycle 84 Java foreign gloss (SPEC 12.84). Self-authored, no
external text copied or consulted (OpenJDK prose held).
Bounded scope: the 14 class-level java.lang.foreign subjects
without purpose. Sealed fresh45 prices it; in-set prices
dilution. Usage: cycle84_java_gloss.py [form] [src] [out_dir]
Forms: all, core (Arena/Linker/Segment/Descriptor/Allocator/
SymbolLookup), layout (the 8 layout interfaces), or a comma
list of subject names. Linker wording is anchored: the first
wording (generic java/code/function words) flipped in-set
alone 23/24 -> 19/24 by itself; anchored wording is flat.
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-java-std-gloss84{FORM}" / "facts.tsv"

_GLOSS = """
java.lang.foreign::AddressLayout|Layout describing a native memory address pointer value
java.lang.foreign::Arena|Scope controlling lifetime of off-heap memory segments freed together on close
java.lang.foreign::FunctionDescriptor|Description of native function argument and return value layouts
java.lang.foreign::GroupLayout|Layout grouping member layouts such as struct or union fields
java.lang.foreign::Linker|Foreign function interface downcall and upcall method handles for native library symbols
java.lang.foreign::MemoryLayout|Description of size alignment and structure of data in native memory
java.lang.foreign::MemorySegment|Contiguous region of memory outside the heap holding native data
java.lang.foreign::PaddingLayout|Layout of padding bytes inserted for alignment in native structures
java.lang.foreign::SegmentAllocator|Allocator that creates memory segments for native data and calls
java.lang.foreign::SequenceLayout|Layout of a repeated sequence of elements in native memory
java.lang.foreign::StructLayout|Layout of a C struct with named member fields in order
java.lang.foreign::SymbolLookup|Lookup finding native symbol addresses by name in libraries
java.lang.foreign::UnionLayout|Layout of a C union whose members overlap at the same offset
java.lang.foreign::ValueLayout|Layout of a single primitive value such as int long or address
"""

def main():
    core = {"Arena", "Linker", "MemorySegment", "FunctionDescriptor",
            "SegmentAllocator", "SymbolLookup"}
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        name = subj.split("::")[-1]
        if FORM == "core" and name not in core:
            continue
        if FORM == "layout" and name in core:
            continue
        if FORM not in ("all", "core", "layout") and name not in FORM.split(","):
            continue
        gloss[subj] = text
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss84-java-foreign-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
