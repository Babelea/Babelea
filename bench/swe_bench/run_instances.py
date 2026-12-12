"""Cycle 23 per-instance corpus build + pack export (SPEC §12.23).

For each subset instance: extract the repository at base_commit
(git archive from the blobless clone in repos/), keep *.py files
excluding tests (any tests/ or test/ path component, test_*.py,
*_test.py, conftest.py), atomize with tools/py_atomize.py, export
Babelea packs with examples/swe_bench_export.rs. The query is the
issue text only. No gold/test patch material is read here; gold
files live in gold.json and are used by score.py only.

Outputs per instance under instances/<instance_id>/:
facts.tsv, units.jsonl, symbols.tsv, packs.jsonl, stats.json
(atomizer stats + timings + file/symbol/fact counts).
Resumable: instances with stats.json are skipped.
"""
import json, subprocess, sys, tarfile, time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
TMP = HERE / ".tmp_src"

def is_test(f):
    parts = f.split("/")
    return ("tests" in parts or "test" in parts
            or parts[-1].startswith("test_") or parts[-1].endswith("_test.py")
            or parts[-1] == "conftest.py")

def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)

def one(inst):
    iid = inst["instance_id"]
    out = HERE / "instances" / iid
    if (out / "stats.json").exists():
        print(f"skip {iid}")
        return
    out.mkdir(parents=True, exist_ok=True)
    repo_dir = HERE / "repos" / inst["repo"].replace("/", "_")
    src = TMP / iid
    src.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    files = run(["git", "-C", str(repo_dir), "ls-tree", "-r", "--name-only",
                 inst["base_commit"]]).stdout.splitlines()
    py = [f for f in files if f.endswith(".py") and not is_test(f)]
    # extract only the kept .py files at base_commit
    arc = subprocess.Popen(
        ["git", "-C", str(repo_dir), "archive", inst["base_commit"], "--"] + py,
        stdout=subprocess.PIPE)
    with tarfile.open(fileobj=arc.stdout, mode="r|") as tf:
        tf.extractall(src)
    arc.wait()
    assert arc.returncode == 0
    extract_s = time.time() - t0

    t0 = time.time()
    r = run([sys.executable, str(ROOT / "tools" / "py_atomize.py"),
             str(src), str(out)] + py)
    atomize_s = time.time() - t0
    atom_stats = json.loads(r.stdout)

    query = out / "query.tsv"
    issue = " ".join(inst["problem_statement"].split())
    query.write_text(f"{iid}\t{issue}\n")
    t0 = time.time()
    r = run([str(ROOT / "target" / "release" / "examples" / "swe_bench_export"),
             str(out / "facts.tsv"), str(query), str(out / "packs.jsonl")])
    export_s = time.time() - t0
    stats = {
        "instance_id": iid, "repo": inst["repo"],
        "base_commit": inst["base_commit"], "py_files": len(py),
        "extract_s": round(extract_s, 2), "atomize_s": round(atomize_s, 2),
        "export_s": round(export_s, 2), "export_stderr": r.stderr.strip(),
        "atomizer": atom_stats,
    }
    (out / "stats.json").write_text(json.dumps(stats, indent=1))
    print(f"{iid}: files={len(py)} extract={extract_s:.1f}s "
          f"atomize={atomize_s:.1f}s export={export_s:.1f}s "
          f"{r.stderr.strip().splitlines()[0] if r.stderr.strip() else ''}")

def main():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    only = sys.argv[1:] or None
    for inst in subset:
        if only and inst["instance_id"] not in only and inst["repo"] not in only:
            continue
        one(inst)

if __name__ == "__main__":
    main()
