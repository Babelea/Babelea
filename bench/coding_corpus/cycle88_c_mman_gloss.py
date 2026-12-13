#!/usr/bin/env python3
"""Cycle 88 C sys/mman gloss (SPEC 12.88).
Self-authored from general mmap knowledge, no external text
copied or consulted. Bounded scope: the 84 sys/mman.h
subjects without purpose (MAP flags, MADV advice, PROT
protection, MCL/MFD/MREMAP/MS flags, mlock2/mmap64/
remap_file_pages/off64_t). Sealed fresh37 prices it; in-set
prices dilution. Forms: all, map (MAP flags), rest.
Usage: cycle88_c_mman_gloss.py [form] [src_facts] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl-gloss88all" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss88m{FORM}" / "facts.tsv"

_MAP = {
 "MAP_ANON": "Mmap flag anonymous memory not backed by file alias",
 "MAP_ANONYMOUS": "Mmap flag anonymous memory not backed by any file",
 "MAP_DENYWRITE": "Mmap flag deny write access to mapped file denywrite",
 "MAP_EXECUTABLE": "Mmap flag executable mapping legacy",
 "MAP_FAILED": "Mmap failure return value error sentinel",
 "MAP_FILE": "Mmap flag file backed mapping",
 "MAP_FIXED": "Mmap flag force mapping at exactly requested address replacing existing",
 "MAP_FIXED_NOREPLACE": "Mmap flag fixed address without replacing existing mapping noreplace",
 "MAP_GROWSDOWN": "Mmap flag stack like mapping grows down on fault",
 "MAP_HUGETLB": "Mmap flag use huge pages hugetlb",
 "MAP_HUGE_16GB": "Mmap flag huge page size 16gb",
 "MAP_HUGE_16KB": "Mmap flag huge page size 16kb",
 "MAP_HUGE_16MB": "Mmap flag huge page size 16mb",
 "MAP_HUGE_1GB": "Mmap flag huge page size 1gb",
 "MAP_HUGE_1MB": "Mmap flag huge page size 1mb",
 "MAP_HUGE_256MB": "Mmap flag huge page size 256mb",
 "MAP_HUGE_2GB": "Mmap flag huge page size 2gb",
 "MAP_HUGE_2MB": "Mmap flag huge page size 2mb",
 "MAP_HUGE_32MB": "Mmap flag huge page size 32mb",
 "MAP_HUGE_512KB": "Mmap flag huge page size 512kb",
 "MAP_HUGE_512MB": "Mmap flag huge page size 512mb",
 "MAP_HUGE_64KB": "Mmap flag huge page size 64kb",
 "MAP_HUGE_8MB": "Mmap flag huge page size 8mb",
 "MAP_HUGE_MASK": "Mmap flag mask extracting huge page size bits",
 "MAP_HUGE_SHIFT": "Mmap flag shift encoding huge page size bits",
 "MAP_LOCKED": "Mmap flag lock pages in memory locked",
 "MAP_NONBLOCK": "Mmap flag nonblocking populate do not read ahead",
 "MAP_NORESERVE": "Mmap flag no reserve swap space for mapping",
 "MAP_POPULATE": "Mmap flag populate page tables prefault pages",
 "MAP_PRIVATE": "Mmap flag private copy on write mapping not shared",
 "MAP_SHARED": "Mmap flag shared mapping writes visible other processes file",
 "MAP_SHARED_VALIDATE": "Mmap flag shared mapping validate unknown flags",
 "MAP_STACK": "Mmap flag stack mapping for thread stack",
 "MAP_SYNC": "Mmap flag synchronous shared file mapping dax sync",
 "MAP_TYPE": "Mmap flag mask extracting mapping type bits",
}
_REST = {
 "MADV_COLD": "Madvise advice pages cold deprioritize reclaim",
 "MADV_DODUMP": "Madvise advice include pages in core dump dodump",
 "MADV_DOFORK": "Madvise advice restore mapping in child after fork dofork",
 "MADV_DONTDUMP": "Madvise advice exclude pages from core dump dontdump",
 "MADV_DONTFORK": "Madvise advice do not inherit mapping across fork dontfork",
 "MADV_DONTNEED": "Madvise advice pages no longer needed can be dropped dontneed",
 "MADV_FREE": "Madvise advice free pages lazily reclaimable",
 "MADV_HUGEPAGE": "Madvise advice use transparent huge pages hugepage",
 "MADV_HWPOISON": "Madvise advice poison page simulate hardware memory error hwpoison",
 "MADV_KEEPONFORK": "Madvise advice keep mapping contents across fork keeponfork",
 "MADV_MERGEABLE": "Madvise advice pages mergeable kernel samepage merging ksm",
 "MADV_NOHUGEPAGE": "Madvise advice do not use transparent huge pages nohugepage",
 "MADV_NORMAL": "Madvise advice normal default readahead behavior",
 "MADV_PAGEOUT": "Madvise advice page out reclaim pages to swap",
 "MADV_RANDOM": "Madvise advice random access pattern disable readahead",
 "MADV_REMOVE": "Madvise advice remove pages punch hole file mapping",
 "MADV_SEQUENTIAL": "Madvise advice sequential access pattern aggressive readahead",
 "MADV_SOFT_OFFLINE": "Madvise advice soft offline migrate page off failing memory",
 "MADV_UNMERGEABLE": "Madvise advice pages unmergeable stop samepage merging",
 "MADV_WILLNEED": "Madvise advice pages will be needed soon prefetch willneed",
 "MADV_WIPEONFORK": "Madvise advice zero mapping in child after fork wipeonfork",
 "MCL_CURRENT": "Mlockall flag lock all currently mapped pages current",
 "MCL_FUTURE": "Mlockall flag lock future mappings future",
 "MCL_ONFAULT": "Mlockall flag lock pages only when faulted onfault",
 "MFD_ALLOW_SEALING": "Memfd flag allow file sealing allow_sealing",
 "MFD_CLOEXEC": "Memfd flag close on exec cloexec descriptor",
 "MFD_HUGETLB": "Memfd flag back file with huge pages hugetlb",
 "MLOCK_ONFAULT": "Mlock2 flag lock pages only when faulted onfault",
 "MREMAP_DONTUNMAP": "Mremap flag do not unmap old mapping dontunmap",
 "MREMAP_FIXED": "Mremap flag move mapping to fixed new address",
 "MREMAP_MAYMOVE": "Mremap flag may move mapping to new address maymove",
 "MS_ASYNC": "Msync flag asynchronous write back async",
 "MS_INVALIDATE": "Msync flag invalidate cached copies invalidate",
 "MS_SYNC": "Msync flag synchronous write back wait completion sync",
 "POSIX_MADV_DONTNEED": "Posix madvise advice pages no longer needed dontneed",
 "POSIX_MADV_NORMAL": "Posix madvise advice normal default behavior",
 "POSIX_MADV_RANDOM": "Posix madvise advice random access pattern",
 "POSIX_MADV_SEQUENTIAL": "Posix madvise advice sequential access pattern",
 "POSIX_MADV_WILLNEED": "Posix madvise advice pages will be needed soon willneed",
 "PROT_EXEC": "Memory protection flag pages executable as code exec",
 "PROT_GROWSDOWN": "Memory protection flag grows down stack protection",
 "PROT_GROWSUP": "Memory protection flag grows up stack protection",
 "PROT_NONE": "Memory protection flag pages inaccessible no access none",
 "PROT_READ": "Memory protection flag pages readable read",
 "PROT_WRITE": "Memory protection flag pages writable write",
 "mlock2": "Function locking memory pages with flags variant of mlock",
 "mmap64": "Function mapping memory with 64 bit file offset variant of mmap",
 "off64_t": "Type 64 bit file offset signed integer",
 "remap_file_pages": "Function remapping file pages nonlinear mapping legacy",
}

def main():
    groups = {"map": _MAP, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::mman::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 84, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss88-c-mman-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
