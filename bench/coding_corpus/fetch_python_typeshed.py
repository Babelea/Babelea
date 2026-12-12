#!/usr/bin/env python3
"""Fetch typeshed stdlib stubs at a pinned commit (cycle 34).

Sparse clone of python/typeshed (Apache-2.0), stdlib/ only, into
typeshed-src/ (source not copied into the patch; manifest records
the commit). Usage: fetch_python_typeshed.py [commit]
"""
import subprocess
import sys
from pathlib import Path

PINNED = "6bdc5e9f89d36b2b4d4c25781709adc8c8591963"  # 2026-12-11
commit = sys.argv[1] if len(sys.argv) > 1 else PINNED
dest = Path(__file__).parent / "typeshed-src"
if not dest.exists():
    subprocess.run(
        ["git", "clone", "--filter=blob:none", "--sparse",
         "https://github.com/python/typeshed.git", str(dest)],
        check=True)
    subprocess.run(["git", "-C", str(dest), "sparse-checkout", "set", "stdlib"],
                   check=True)
subprocess.run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin", commit],
               check=True)
subprocess.run(["git", "-C", str(dest), "checkout", commit], check=True)
print(subprocess.run(["git", "-C", str(dest), "log", "-1", "--format=%H %cs"],
                     capture_output=True, text=True).stdout.strip())
