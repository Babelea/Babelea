"""Cycle 23 resolved-rate evaluation, venv fallback (SPEC §12.23).

SCORING SIDE ONLY. This script is the only place that reads the
test_patch and FAIL_TO_PASS/PASS_TO_PASS columns, and it runs
after patch generation: for each generated patch it extracts the
repository at base_commit, applies the model patch, then applies
the test patch (official SWE-bench harness order), then runs the
FAIL_TO_PASS tests in a per-repo venv. Nothing from here is fed
back to any reader condition (test-feedback repack would be a
separate factor and was not run this cycle).

No Docker on this machine, so environments are venvs on Python
3.12 with era-appropriate pure-Python deps where possible.
Compiled/old repos (matplotlib, scikit-learn, astropy, old
xarray/seaborn) are expected infeasible; the failure is recorded
per instance instead of silently dropping it. Resolved here =
all FAIL_TO_PASS pass; PASS_TO_PASS is not run (deviation from
the official harness, stated wherever the number is reported).
"""
import json, os, re, shutil, subprocess, sys, tarfile
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).parent
TMP = HERE / ".tmp_resolved"  # /tmp is a 512MB tmpfs here
sys.path.insert(0, str(HERE))
from score_patches import extract_diff, strict_repair

# repo -> (venv name, pip deps). One venv per repo; version-era
# incompatibility on Python 3.12 is recorded as infeasible.
ENVS = {
    "django/django": ("dj", ["asgiref", "sqlparse", "pytz", "tzdata", "setuptools"]),
    "sympy/sympy": ("sympy", ["mpmath", "pytest", "setuptools"]),
    "pallets/flask": ("flask", ["werkzeug", "jinja2", "itsdangerous",
                               "click", "blinker", "pytest"]),
    "psf/requests": ("requests", ["urllib3", "certifi", "charset-normalizer",
                                  "idna", "pytest"]),
    "pytest-dev/pytest": ("pytest", ["py", "packaging", "attrs",
                                     "iniconfig", "pluggy", "toml"]),
    "pylint-dev/pylint": ("pylint", ["astroid", "isort", "mccabe",
                                     "toml", "pytest"]),
    "sphinx-doc/sphinx": ("sphinx", ["docutils", "jinja2", "pygments",
                                     "babel", "alabaster", "imagesize",
                                     "requests", "packaging", "pytest"]),
    "pydata/xarray": ("xarray", ["numpy<2", "pandas", "pytest", "setuptools"]),
    "mwaskom/seaborn": ("seaborn", ["numpy", "pandas", "matplotlib",
                                    "pytest"]),
    "matplotlib/matplotlib": ("mpl", ["numpy", "pytest"]),
    "scikit-learn/scikit-learn": ("sklearn", ["numpy", "scipy", "pytest"]),
    "astropy/astropy": ("astropy", ["numpy", "pytest"]),
}

def ensure_venv(repo):
    name, deps = ENVS[repo]
    venv = TMP / f"venv_{name}"
    if not (venv / "bin" / "python").exists():
        subprocess.run(["/usr/bin/python3", "-m", "venv", str(venv)], check=True)
        r = subprocess.run([str(venv / "bin" / "pip"), "-q", "install"] + deps,
                           capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            return None, f"pip install failed: {r.stderr[-300:]}"
    return venv / "bin" / "python", ""

def extract(inst, dest):
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    repo_dir = HERE / "repos" / inst["repo"].replace("/", "_")
    arc = subprocess.Popen(
        ["git", "-C", str(repo_dir), "archive", inst["base_commit"]],
        stdout=subprocess.PIPE)
    with tarfile.open(fileobj=arc.stdout, mode="r|") as tf:
        tf.extractall(dest)
    arc.wait()
    assert arc.returncode == 0

def apply_patch(dest, diff):
    if not diff:
        return False
    # GIT_CEILING_DIRECTORIES: work dirs live inside this repo;
    # without it git skips patch paths outside the cwd prefix
    # and exits 0 without applying (found cycle 28, §12.28).
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(TMP))
    p = subprocess.run(["git", "apply", "-v", "-"], input=diff,
                       capture_output=True, text=True, cwd=dest, env=env)
    if p.returncode == 0 and "Skipped patch" in p.stderr:
        return False
    if p.returncode != 0:  # official harness falls back to patch -p1
        p = subprocess.run(["patch", "-p1", "--forward"], input=diff,
                           capture_output=True, text=True, cwd=dest)
    return p.returncode == 0

def run_f2p(inst, dest, python, f2p):
    repo = inst["repo"]
    # src-layout repos (flask): package lives under dest/src,
    # without it imports fail and F2P records a spurious fail
    # (found cycle 91, SPEC 12.91).
    pypath = str(dest)
    if (dest / "src").is_dir():
        pypath = f"{dest}:{dest}/src"
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin",
           "PYTHONPATH": pypath, "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": str(TMP)}
    if repo == "django/django":
        labels = []
        for t in f2p:
            m = re.match(r"(\S+) \(([\w.]+)\)", t)
            if m:
                labels.append(f"{m.group(2)}.{m.group(1)}")
            else:
                labels.append(t)
        cmd = [str(python), "runtests.py"] + labels + ["-v", "0"]
        cwd = dest / "tests"
        env["PYTHONPATH"] = f"{dest}:{dest}/tests"
    elif repo == "sympy/sympy":
        # FAIL_TO_PASS entries look like
        # "sympy/core/tests/test_arit.py::test_Add" or bare names in
        # old versions; use sympy's own test runner on files.
        files = sorted({t.split("::")[0] for t in f2p if "::" in t})
        if not files:
            return None, "no file-scoped F2P entries"
        cmd = [str(python), "-c",
               "import sympy; import sys; "
               f"sys.exit(0 if sympy.test({files!r}, verbose=False) else 1)"]
        cwd = dest
    else:
        # Era filterwarnings=error configs turn Python-3.12
        # DeprecationWarnings (pytest/pkgutil) into collection
        # errors; suppress that class only (cycle 91, flask).
        cmd = [str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "--no-header", "-W", "ignore::DeprecationWarning",
               "-o", "filterwarnings="] + f2p
        cwd = dest
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd,
                           env=env, timeout=900)
        return p.returncode == 0, (p.stdout + p.stderr)[-500:]
    except subprocess.TimeoutExpired:
        return False, "timeout 900s"

def main():
    results_path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "patch_results.jsonl"
    subset = {s["instance_id"]: s for s in
              (json.loads(l) for l in open(HERE / "subset.jsonl"))}
    table = pq.read_table(HERE / "data" / "verified.parquet",
                          columns=["instance_id", "test_patch",
                                   "FAIL_TO_PASS", "PASS_TO_PASS"])
    scoring = {r["instance_id"]: r for r in table.to_pylist()}
    best = {}
    for l in open(results_path):
        r = json.loads(l)
        if r.get("answer"):
            best[(r["id"], r["condition"])] = r
    repair = os.environ.get("REPAIR") == "strict"
    out_path = HERE / ("resolved_strict.jsonl" if repair
                       else "resolved.jsonl")
    done = set()
    if out_path.exists():
        for l in open(out_path):
            d = json.loads(l)
            done.add((d["id"], d["condition"]))
    out = open(out_path, "a")
    for (iid, cond), r in sorted(best.items()):
        if (iid, cond) in done:
            continue
        inst = subset[iid]
        rec = {"id": iid, "condition": cond, "repo": inst["repo"],
               "version": inst["version"], "env_ok": False,
               "model_patch_applies": False, "test_patch_applies": False,
               "f2p_pass": None, "note": ""}
        python, err = ensure_venv(inst["repo"])
        if python is None:
            rec["note"] = err
            out.write(json.dumps(rec) + "\n"); out.flush()
            print(iid, cond, "ENV-FAIL", err[:100], flush=True)
            continue
        dest = TMP / "work" / f"{iid}__{cond}"
        extract(inst, dest)
        diff = extract_diff(r["answer"])
        if repair and diff:
            # Adopted strict repair stage (§12.28); resolved is
            # reported raw and strict-repaired separately.
            repaired, diag = strict_repair(diff, dest)
            rec["repair_reason"] = diag["reason"]
            if repaired is not None:
                diff = repaired
        rec["model_patch_applies"] = apply_patch(dest, diff) if diff else False
        if rec["model_patch_applies"]:
            rec["test_patch_applies"] = apply_patch(
                dest, scoring[iid]["test_patch"])
        if rec["model_patch_applies"] and rec["test_patch_applies"]:
            f2p = json.loads(scoring[iid]["FAIL_TO_PASS"])
            ok, tail = run_f2p(inst, dest, python, f2p)
            rec["env_ok"] = ok is not None
            rec["f2p_pass"] = ok
            rec["note"] = tail[-300:] if not ok else ""
        else:
            # env feasibility probe: can the package import at all?
            rec["note"] = "patch did not apply; env not probed"
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(iid, cond, "apply", rec["model_patch_applies"],
              "testapply", rec["test_patch_applies"],
              "f2p", rec["f2p_pass"], flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    out.close()

if __name__ == "__main__":
    main()
