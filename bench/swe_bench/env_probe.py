"""Cycle 23 test-environment feasibility probe (SPEC §12.23).

For one instance per (repo, version) in the subset: extract the
base_commit tree, create the repo venv (eval_resolved.ENVS),
and try importing the package from the tree on Python 3.12.
This prices blocker (2) without reading any test patch or
FAIL_TO_PASS list. Compiled-extension repos are expected to
fail import (no built extensions in a source archive).
"""
import json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from eval_resolved import ENVS, ensure_venv, extract, TMP

IMPORTS = {
    "django/django": "import django; print(django.__version__)",
    "sympy/sympy": "import sympy; print(sympy.__version__)",
    "sphinx-doc/sphinx": "import sphinx; print(sphinx.__version__)",
    "matplotlib/matplotlib": "import matplotlib; print(matplotlib.__version__)",
    "scikit-learn/scikit-learn": "import sklearn; print(sklearn.__version__)",
    "astropy/astropy": "import astropy; print(astropy.__version__)",
    "pydata/xarray": "import xarray; print(xarray.__version__)",
    "pytest-dev/pytest": "import pytest; print(pytest.__version__)",
    "pylint-dev/pylint": "import pylint; print(pylint.__version__)",
    "psf/requests": "import requests; print(requests.__version__)",
    "mwaskom/seaborn": "import seaborn; print(seaborn.__version__)",
    "pallets/flask": "import flask; print(flask.__version__)",
}

def main():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    seen = {}
    for s in subset:
        seen.setdefault((s["repo"], s["version"]), s)
    rows = []
    for (repo, version), inst in sorted(seen.items()):
        python, err = ensure_venv(repo)
        if python is None:
            rows.append((repo, version, inst["instance_id"], "venv-fail", err[-120:]))
            continue
        dest = TMP / "probe" / inst["instance_id"]
        extract(inst, dest)
        # src-layout repos
        pp = f"{dest}:{dest}/src:{dest}/lib"
        env = {"PATH": "/usr/bin:/bin", "PYTHONPATH": pp,
               "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(TMP)}
        try:
            p = subprocess.run([str(python), "-c", IMPORTS[repo]],
                               capture_output=True, text=True, cwd=dest,
                               env=env, timeout=120)
            ok = p.returncode == 0
            detail = (p.stdout.strip() if ok
                      else (p.stderr.strip().splitlines() or [""])[-1][:160])
        except subprocess.TimeoutExpired:
            ok, detail = False, "timeout"
        rows.append((repo, version, inst["instance_id"],
                     "import-ok" if ok else "import-fail", detail))
        print(rows[-1], flush=True)
        shutil.rmtree(dest, ignore_errors=True)
    with open(HERE / "env_probe.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"repo": r[0], "version": r[1], "id": r[2],
                                "status": r[3], "detail": r[4]}) + "\n")
    ok = sum(1 for r in rows if r[3] == "import-ok")
    print(f"import-ok {ok}/{len(rows)} (repo,version) groups")

if __name__ == "__main__":
    main()
