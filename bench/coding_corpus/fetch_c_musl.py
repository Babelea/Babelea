#!/usr/bin/env python3
"""Fetch musl headers at a pinned tag (cycle 39).

License split recorded before atomizer work (SPEC §12.39,
cycle39_c_seal.log): musl is MIT, so factual API structure and
any header comments may be atomized. glibc (LGPL) is not used;
the held MDN CC-BY-SA / OpenJDK GPL+CE prose decisions are
unchanged. Sparse clone of the official musl repo, include/
only, into musl-src/ (source not copied into the patch;
manifest records tag/commit).
Usage: fetch_c_musl.py [tag]
"""
import subprocess
import sys
from pathlib import Path

PINNED = "v1.2.5"  # musl 1.2.5 (cycle 39, 2026-12-12)
tag = sys.argv[1] if len(sys.argv) > 1 else PINNED
dest = Path(__file__).parent / "musl-src"
if not dest.exists():
    subprocess.run(
        ["git", "clone", "--filter=blob:none", "--sparse", "--depth", "1",
         "--branch", tag, "https://git.musl-libc.org/git/musl",
         str(dest)],
        check=True)
    subprocess.run(
        ["git", "sparse-checkout", "set", "include", "arch/generic"],
        cwd=dest, check=True)
print(subprocess.run(["git", "-C", str(dest), "log", "-1",
                      "--format=%H %cs %D"], capture_output=True,
                     text=True).stdout.strip())
