#!/usr/bin/env python3
"""Cycle 102 C sys/personality gloss (SPEC 12.102).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 35 sys/personality.h
subjects without purpose (execution domain personalities,
personality flag bits and the personality function). Sealed
fresh65 prices it; in-set prices dilution. Chained on the
adopted packet form when priced second.
Forms: all, per (23 execution domain personality values and
mask), rest (12 flag bits and the personality function).
Usage: cycle102_c_personality_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss102s{FORM}" / "facts.tsv"

_PER = {
 "PER_BSD": "Execution domain personality emulating BSD process behavior",
 "PER_HPUX": "Execution domain personality emulating HP-UX process behavior",
 "PER_IRIX32": "Execution domain personality emulating 32 bit IRIX process behavior",
 "PER_IRIX64": "Execution domain personality emulating 64 bit IRIX process behavior",
 "PER_IRIXN32": "Execution domain personality emulating IRIX n32 process behavior",
 "PER_ISCR4": "Execution domain personality emulating Interactive Unix System V release 4 behavior",
 "PER_LINUX": "Execution domain personality for standard native Linux process behavior",
 "PER_LINUX32": "Execution domain personality for 32 bit Linux process behavior on a 64 bit kernel",
 "PER_LINUX32_3GB": "Execution domain personality for 32 bit Linux with a three gigabyte user address space",
 "PER_LINUX_32BIT": "Execution domain personality combining native Linux with the 32 bit address limit flag",
 "PER_LINUX_FDPIC": "Execution domain personality for Linux with FDPIC function pointer descriptors",
 "PER_MASK": "Mask extracting the execution domain part of a personality value",
 "PER_OSF4": "Execution domain personality emulating OSF/1 release 4 process behavior",
 "PER_OSR5": "Execution domain personality emulating SCO OpenServer release 5 behavior",
 "PER_RISCOS": "Execution domain personality emulating RISC OS process behavior",
 "PER_SCOSVR3": "Execution domain personality emulating SCO System V release 3 behavior",
 "PER_SOLARIS": "Execution domain personality emulating Solaris process behavior",
 "PER_SUNOS": "Execution domain personality emulating SunOS process behavior",
 "PER_SVR3": "Execution domain personality emulating System V release 3 process behavior",
 "PER_SVR4": "Execution domain personality emulating System V release 4 process behavior",
 "PER_UW7": "Execution domain personality emulating UnixWare 7 process behavior",
 "PER_WYSEV386": "Execution domain personality emulating Wyse System V for 386 behavior",
 "PER_XENIX": "Execution domain personality emulating Xenix process behavior",
}
_REST = {
 "ADDR_COMPAT_LAYOUT": "Personality flag using the legacy compatible virtual memory layout",
 "ADDR_LIMIT_32BIT": "Personality flag limiting the process address space to 32 bits",
 "ADDR_LIMIT_3GB": "Personality flag limiting the user address space to three gigabytes",
 "ADDR_NO_RANDOMIZE": "Personality flag disabling address space layout randomization for the process",
 "FDPIC_FUNCPTRS": "Personality flag indicating function pointers are FDPIC descriptors",
 "MMAP_PAGE_ZERO": "Personality flag allowing memory mapping at address zero",
 "READ_IMPLIES_EXEC": "Personality flag making readable memory mappings also executable",
 "SHORT_INODE": "Personality flag truncating inode numbers to 16 bits for old binaries",
 "STICKY_TIMEOUTS": "Personality flag keeping timeout values unchanged across system calls",
 "UNAME26": "Personality flag making uname report a 2.6 kernel release version",
 "WHOLE_SECONDS": "Personality flag rounding timeout values up to whole seconds",
 "personality": "Function setting or querying the execution domain personality of the calling process",
}

def main():
    groups = {"per": _PER, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::personality::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 35, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss102-c-personality-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
