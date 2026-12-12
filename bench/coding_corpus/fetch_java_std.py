#!/usr/bin/env python3
"""Fetch OpenJDK java.base source at a pinned tag (cycle 37).

Sparse clone of openjdk/jdk (GPL-2.0 WITH Classpath-exception-2.0),
src/java.base/share/classes/{java,javax} only, into jdk-src/
(source not copied into the patch; manifest records tag/commit).
Only factual API structure/signatures are atomized; javadoc prose
(purpose facts) is a held license decision, not extracted.
Usage: fetch_java_std.py [tag]
"""
import subprocess
import sys
from pathlib import Path

PINNED = "jdk-21-ga"  # JDK 21 LTS GA (cycle 37, 2026-12-12)
tag = sys.argv[1] if len(sys.argv) > 1 else PINNED
dest = Path(__file__).parent / "jdk-src"
if not dest.exists():
    subprocess.run(
        ["git", "clone", "--filter=blob:none", "--sparse", "--depth", "1",
         "--branch", tag, "https://github.com/openjdk/jdk.git", str(dest)],
        check=True)
    subprocess.run(
        ["git", "sparse-checkout", "set",
         "src/java.base/share/classes/java",
         "src/java.base/share/classes/javax"],
        cwd=dest, check=True)
print(subprocess.run(["git", "-C", str(dest), "log", "-1",
                      "--format=%H %cs %D"], capture_output=True,
                     text=True).stdout.strip())
