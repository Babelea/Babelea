#!/usr/bin/env python3
"""Fetch Go standard library source at a pinned tag (cycle 35).

Sparse clone of golang/go (BSD-3-Clause), src/ only, into
go-src/ (source not copied into the patch; manifest records the
tag/commit). Usage: fetch_go_std.py [tag]
"""
import subprocess
import sys
from pathlib import Path

PINNED = "go1.27.5"  # latest patch tag at cycle 35 (2026-12-12)
tag = sys.argv[1] if len(sys.argv) > 1 else PINNED
dest = Path(__file__).parent / "go-src"
if not dest.exists():
    subprocess.run(
        ["git", "clone", "--filter=blob:none", "--sparse",
         "https://github.com/golang/go.git", str(dest)],
        check=True)
    subprocess.run(["git", "-C", str(dest), "sparse-checkout", "set", "src"],
                   check=True)
subprocess.run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin",
                "tag", tag], check=True)
subprocess.run(["git", "-C", str(dest), "checkout", tag], check=True)
print(subprocess.run(["git", "-C", str(dest), "log", "-1",
                      "--format=%H %cs %D"], capture_output=True,
                     text=True).stdout.strip())
