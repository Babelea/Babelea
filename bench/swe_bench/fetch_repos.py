"""Fetch only the subset's base_commits (cycle 23, SPEC §12.23).

Full blobless clones of matplotlib/scikit-learn/astropy history are
slow; GitHub allows fetching a reachable commit by SHA, so each
repo dir is a blobless partial clone containing exactly the
base_commit trees the subset needs (git archive then fetches the
blobs). Repos already fully cloned (django, sympy, sphinx) are
left as-is; fetching into them is a no-op check.
"""
import json, subprocess
from pathlib import Path

HERE = Path(__file__).parent
subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
by_repo = {}
for s in subset:
    by_repo.setdefault(s["repo"], set()).add(s["base_commit"])

for repo, commits in sorted(by_repo.items()):
    d = HERE / "repos" / repo.replace("/", "_")
    if not (d / ".git").exists():
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        subprocess.run(["git", "-C", str(d), "remote", "add", "origin",
                        f"https://github.com/{repo}.git"], check=True)
    have = []
    for c in sorted(commits):
        r = subprocess.run(["git", "-C", str(d), "cat-file", "-e",
                            f"{c}^{{tree}}"], capture_output=True)
        if r.returncode != 0:
            have.append(c)
    if have:
        print(f"{repo}: fetching {len(have)} commits", flush=True)
        subprocess.run(["git", "-C", str(d), "fetch", "-q",
                        "--filter=blob:none", "--depth", "1", "origin"] + have,
                       check=True)
    else:
        print(f"{repo}: all {len(commits)} base_commits present")
print("done")
