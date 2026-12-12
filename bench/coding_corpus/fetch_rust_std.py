#!/usr/bin/env python3
"""Fetch the Rust std source at the pinned toolchain (cycle 32).

Source: rustup `rust-src` component for the active toolchain
(library/{core,alloc,std}/src), MIT OR Apache-2.0. Unlike the
TypeScript patches, the source tree is not copied into the
bench: rust_atomize.py records a per-file sha256 manifest in
out-rust-std/manifest.json, which pins the exact bytes the
patch was built from; re-running this script plus the atomizer
on the same toolchain version reproduces it.

Usage: fetch_rust_std.py   (prints the library dir to atomize)
"""
import subprocess
import sys
from pathlib import Path

home = Path.home()
cargo_bin = home / ".cargo" / "bin"


def run(*args):
    return subprocess.run(args, capture_output=True, text=True,
                          env={"PATH": f"{cargo_bin}:/usr/bin:/bin",
                               "HOME": str(home)})


ver = run(str(cargo_bin / "rustc"), "--version").stdout.strip()
print(ver, file=sys.stderr)
r = run(str(cargo_bin / "rustup"), "component", "add", "rust-src")
print(r.stderr.strip(), file=sys.stderr)
toolchains = sorted((home / ".rustup" / "toolchains").glob(
    "stable-*/lib/rustlib/src/rust/library"))
if not toolchains:
    sys.exit("rust-src library dir not found after component add")
print(toolchains[0])
