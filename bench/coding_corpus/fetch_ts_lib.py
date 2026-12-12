"""Fetch TypeScript lib .d.ts files at a pinned tag (cycle 30).

Source: github.com/microsoft/TypeScript, src/lib/*.d.ts.
License: Apache-2.0 (LICENSE.txt fetched alongside; the lib files
carry no separate license header beyond the repo license).
Scope: ECMAScript core only — es5 + es2015..es2025 leaf files.
Excluded: esnext (unstable), dom/webworker/scripthost/decorators
(separate future patches), *.full.d.ts and bare es20XX.d.ts
aggregators (reference-only, no declarations).

Usage: python3 fetch_ts_lib.py [tag] [surface]   (default v7.0.2 es)
surface=dom fetches the generated DOM lib files instead
(dom.generated.d.ts + iterable/asynciterable stubs) into
ts-lib-dom-<tag>/ for the coding-ts-dom patch (cycle 31).
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

TAG = sys.argv[1] if len(sys.argv) > 1 else "v7.0.2"
SURFACE = sys.argv[2] if len(sys.argv) > 2 else "es"
OUT = Path(__file__).parent / (
    f"ts-lib-{TAG}" if SURFACE == "es" else f"ts-lib-{SURFACE}-{TAG}")
OUT.mkdir(parents=True, exist_ok=True)
BASE = f"https://raw.githubusercontent.com/microsoft/TypeScript/{TAG}"


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "babelea-bench"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


listing = json.loads(get(
    "https://api.github.com/repos/microsoft/TypeScript/contents/src/lib"
    f"?ref={TAG}"))
names = [f["name"] for f in listing]

if SURFACE == "dom":
    keep = [n for n in names if n.startswith("dom.") and n.endswith(".d.ts")]
else:
    leaf = re.compile(r"^es(5|20(1[5-9]|2[0-5]))(\.[a-z0-9]+)*\.d\.ts$")
    keep = []
    for n in names:
        if not leaf.match(n):
            continue
        if n.endswith(".full.d.ts"):
            continue
        if re.match(r"^es20\d\d\.d\.ts$", n):  # aggregator, references only
            continue
        keep.append(n)
keep.sort()

manifest = {"tag": TAG, "source": "microsoft/TypeScript src/lib",
            "license": "Apache-2.0", "files": {}}
for n in keep:
    data = get(f"{BASE}/src/lib/{n}")
    (OUT / n).write_bytes(data)
    manifest["files"][n] = len(data)
    print(n, len(data))
lic = get(f"{BASE}/LICENSE.txt")
(OUT / "LICENSE.txt").write_bytes(lic)
print("LICENSE.txt", len(lic))
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
print(f"kept {len(keep)} files, {sum(manifest['files'].values())} bytes")
