#!/usr/bin/env python3
"""Fetch libc++ headers at a pinned LLVM tag (cycle 38).

Sparse clone of llvm/llvm-project (Apache-2.0 WITH
LLVM-exception), libcxx/include only, into libcxx-src/
(source not copied into the patch; manifest records
tag/commit). License split recorded before atomizer work
(SPEC §12.38): libc++ is Apache-2.0 WITH LLVM-exception, so
both factual API structure and header doc comments (purpose
facts) may be atomized -- unlike libstdc++ (GPL-3.0 WITH
GCC-exception-3.1, held: not used) and unlike the held
MDN CC-BY-SA / OpenJDK GPL+CE prose decisions. The C
standard library surface is a separate future patch (glibc
LGPL / musl MIT split to record first); libc++'s C-wrapper
headers are included only as they declare std:: names.
Usage: fetch_cpp_std.py [tag]
"""
import subprocess
import sys
from pathlib import Path

PINNED = "llvmorg-20.1.0"  # libc++ 20 (cycle 38, 2026-12-12)
tag = sys.argv[1] if len(sys.argv) > 1 else PINNED
dest = Path(__file__).parent / "libcxx-src"
if not dest.exists():
    subprocess.run(
        ["git", "clone", "--filter=blob:none", "--sparse", "--depth", "1",
         "--branch", tag, "https://github.com/llvm/llvm-project.git",
         str(dest)],
        check=True)
    subprocess.run(
        ["git", "sparse-checkout", "set", "libcxx/include"],
        cwd=dest, check=True)
print(subprocess.run(["git", "-C", str(dest), "log", "-1",
                      "--format=%H %cs %D"], capture_output=True,
                     text=True).stdout.strip())
