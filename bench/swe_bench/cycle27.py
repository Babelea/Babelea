"""Cycle 27 (SPEC §12.27): seed surfacing priced out-of-set on a
second subset + second bridge round; patch A/B quota decision.

Second subset: same stratified allocation as §12.23 (n=40,
proportional, min 1/repo), same Random(23) within-repo shuffle,
taking the *next* allocation after the cycle-23 picks — disjoint
from subset 1 by construction, same distribution, no new tuning
surface. Leakage discipline unchanged: gold/test patches and
FAIL_TO_PASS lists are never ingested or shown to any condition;
gold2.json (diff-header file paths) is scoring-side only.

Corpus per instance: repo at base_commit, *.py, tests excluded,
atomized with mentions on (adopted schema, §12.25), named-symbol
pin (§12.25 rule). Conditions via examples/cycle27_export.rs:
base / seedlen025 / seedlen05 / seedmean05 / bridge2 /
bridge2t64 (main process) and word (env-forced word channel,
separate process, as cycle 26) at 500/1000, code config + pin.
Subset 1 is re-run through the same export for bridge2 (and as a
base-replication check against §12.25/§12.26 numbers); adoption
of seed rules is judged on subset 2.

Usage:
  bench/external/.venv/bin/python bench/swe_bench/cycle27.py prep2
  bench/external/.venv/bin/python bench/swe_bench/cycle27.py fetch2
  bench/external/.venv/bin/python bench/swe_bench/cycle27.py build2
  bench/external/.venv/bin/python bench/swe_bench/cycle27.py prep1
  bench/external/.venv/bin/python bench/swe_bench/cycle27.py run
  bench/external/.venv/bin/python bench/swe_bench/cycle27.py score
Outputs under bench/swe_bench/cycle27/<sub>/<instance_id>/ and
bench/swe_bench/instances2/<instance_id>/ (subset-2 corpora).
"""
import collections
import concurrent.futures
import json
import math
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
OUT = HERE / "cycle27"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))


def is_test(f):
    parts = f.split("/")
    return ("tests" in parts or "test" in parts
            or parts[-1].startswith("test_") or parts[-1].endswith("_test.py")
            or parts[-1] == "conftest.py")


def prep2():
    import pyarrow.parquet as pq
    rows = pq.read_table(HERE / "data" / "verified.parquet").to_pylist()
    assert len(rows) == 500
    sub1 = {json.loads(l)["instance_id"]
            for l in open(HERE / "subset.jsonl")}

    def gold_files(patch):
        files = []
        for m in re.finditer(r"^diff --git a/(.+?) b/(.+)$", patch, re.M):
            if m.group(2) not in files:
                files.append(m.group(2))
        return files

    by_repo = {}
    for r in rows:
        by_repo.setdefault(r["repo"], []).append(r)
    for v in by_repo.values():
        v.sort(key=lambda r: r["instance_id"])
    n = 40
    quota = {repo: n * len(v) / len(rows) for repo, v in by_repo.items()}
    alloc = {repo: max(1, math.floor(q)) for repo, q in quota.items()}
    while sum(alloc.values()) > n:
        repo = max((r for r in alloc if alloc[r] > 1),
                   key=lambda r: alloc[r] - quota[r])
        alloc[repo] -= 1
    while sum(alloc.values()) < n:
        repo = max(alloc, key=lambda r: quota[r] - alloc[r])
        alloc[repo] += 1
    # Flask has exactly 1 Verified instance, taken by subset 1;
    # cap allocation by the remaining pool and redistribute the
    # deficit by largest remainder among repos with pool left.
    remaining = {repo: len(v) - sum(1 for r in v
                                    if r["instance_id"] in sub1)
                 for repo, v in by_repo.items()}
    alloc = {repo: min(a, remaining[repo]) for repo, a in alloc.items()}
    while sum(alloc.values()) < n:
        repo = max((r for r in alloc if alloc[r] < remaining[r]),
                   key=lambda r: quota[r] - alloc[r])
        alloc[repo] += 1
    rng = random.Random(23)
    subset, gold, skipped = [], {}, []
    for repo in sorted(by_repo):
        pool = by_repo[repo][:]
        rng.shuffle(pool)
        picked = 0
        for r in pool:
            if picked >= alloc[repo]:
                break
            if r["instance_id"] in sub1:
                continue  # cycle-23 picks: subset 2 is the continuation
            gf = gold_files(r["patch"])
            if not gf or all(is_test(f) for f in gf):
                skipped.append((r["instance_id"], gf))
                continue
            subset.append({
                "instance_id": r["instance_id"], "repo": repo,
                "base_commit": r["base_commit"], "version": r["version"],
                "difficulty": r["difficulty"],
                "problem_statement": r["problem_statement"],
            })
            gold[r["instance_id"]] = gf
            picked += 1
        assert picked == alloc[repo], (repo, picked, alloc[repo])
    assert len(subset) == n
    assert not ({s["instance_id"] for s in subset} & sub1)
    with open(HERE / "subset2.jsonl", "w") as f:
        for s in subset:
            f.write(json.dumps(s) + "\n")
    with open(HERE / "gold2.json", "w") as f:
        json.dump(gold, f, indent=1, sort_keys=True)
    print("alloc:", dict(sorted(alloc.items())))
    print("skipped (gold all-test or empty):", skipped)
    print("gold file count dist:",
          collections.Counter(len(v) for v in gold.values()))
    lens = sorted(len(s["problem_statement"]) for s in subset)
    print(f"issue chars min/med/max: {lens[0]}/{lens[len(lens)//2]}/{lens[-1]}")
    print("difficulty:", collections.Counter(s["difficulty"] for s in subset))
    print("ids:", [s["instance_id"] for s in subset])


def fetch2():
    subset = [json.loads(l) for l in open(HERE / "subset2.jsonl")]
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
        missing = []
        for c in sorted(commits):
            r = subprocess.run(["git", "-C", str(d), "cat-file", "-e",
                                f"{c}^{{tree}}"], capture_output=True)
            if r.returncode != 0:
                missing.append(c)
        if missing:
            print(f"{repo}: fetching {len(missing)} commits", flush=True)
            subprocess.run(["git", "-C", str(d), "fetch", "-q",
                            "--filter=blob:none", "--depth", "1",
                            "origin"] + missing, check=True)
        else:
            print(f"{repo}: all {len(commits)} base_commits present")
    print("done")


def build_one(inst):
    from cycle25 import pin_statements
    iid = inst["instance_id"]
    out = HERE / "instances2" / iid
    if (out / "stats.json").exists():
        return f"skip {iid}"
    out.mkdir(parents=True, exist_ok=True)
    repo_dir = HERE / "repos" / inst["repo"].replace("/", "_")
    src = HERE / ".tmp_src2" / iid
    src.mkdir(parents=True, exist_ok=True)

    def run(cmd, **kw):
        return subprocess.run(cmd, check=True, capture_output=True,
                              text=True, **kw)
    t0 = time.time()
    files = run(["git", "-C", str(repo_dir), "ls-tree", "-r",
                 "--name-only", inst["base_commit"]]).stdout.splitlines()
    py = [f for f in files if f.endswith(".py") and not is_test(f)]
    arc = subprocess.Popen(
        ["git", "-C", str(repo_dir), "archive", inst["base_commit"],
         "--"] + py, stdout=subprocess.PIPE)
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
    shutil.rmtree(src, ignore_errors=True)
    issue = " ".join(inst["problem_statement"].split())
    (out / "query.tsv").write_text(f"{iid}\t{issue}\n")
    pins, pstats = pin_statements(inst, out)
    with open(out / "pin.tsv", "w") as f:
        for budget, stmts in pins.items():
            for s in stmts:
                f.write(f"{budget}\t{s}\n")
    stats = {"instance_id": iid, "repo": inst["repo"],
             "base_commit": inst["base_commit"], "py_files": len(py),
             "extract_s": round(extract_s, 2),
             "atomize_s": round(atomize_s, 2),
             "atomizer": atom_stats, "pin": pstats}
    (out / "stats.json").write_text(json.dumps(stats, indent=1))
    return (f"{iid}: files={len(py)} extract={extract_s:.1f}s "
            f"atomize={atomize_s:.1f}s facts={atom_stats.get('facts')} "
            f"pin={pstats}")


def build2():
    subset = [json.loads(l) for l in open(HERE / "subset2.jsonl")]
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        for line in ex.map(build_one, subset):
            print(line, flush=True)


def prep1():
    """Regenerate subset-1 mentions corpora into cycle27/sub1/
    (deleted after cycle 26); pin.tsv reused from cycle25/."""
    from cycle25 import mentions_lines
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    for inst in subset:
        iid = inst["instance_id"]
        d, o = HERE / "instances" / iid, OUT / "sub1" / iid
        o.mkdir(parents=True, exist_ok=True)
        if (o / "facts_mentions.tsv").exists():
            print("skip", iid)
            continue
        units = [json.loads(l) for l in open(d / "units.jsonl")]
        mlines = mentions_lines(units)
        base = (d / "facts.tsv").read_text()
        (o / "facts_mentions.tsv").write_text(
            base + "\n".join(mlines) + "\n")
        print(iid, "mentions", len(mlines), flush=True)


def export_one(job):
    sub, iid, mode = job
    if sub == "sub1":
        facts = OUT / "sub1" / iid / "facts_mentions.tsv"
        query = HERE / "instances" / iid / "query.tsv"
        pin = HERE / "cycle25" / iid / "pin.tsv"
        o = OUT / "sub1" / iid
    else:
        d = HERE / "instances2" / iid
        facts, query, pin = d / "facts.tsv", d / "query.tsv", d / "pin.tsv"
        o = OUT / "sub2" / iid
    o.mkdir(parents=True, exist_ok=True)
    outname = o / f"packs_{mode}.jsonl"
    if outname.exists():
        return f"{sub} {iid} {mode} skip"
    exe = str(ROOT / "target" / "release" / "examples" / "cycle27_export")
    env = dict(os.environ)
    if mode == "word":
        env.update(C27_MODE="word",
                   BABELEA_PROSE_ANCHOR_LEN="1",
                   BABELEA_PROSE_ANCHOR_WEIGHT="3.0",
                   BABELEA_PROSE_BRIDGE_GAMMA="1.0",
                   BABELEA_WORD_HYBRID_WEIGHT="0.75")
    r = subprocess.run([exe, str(facts), str(query), str(pin), sub,
                        str(outname)], capture_output=True, text=True,
                       env=env)
    log = (f"{sub} {iid} {mode} rc={r.returncode} "
           + r.stderr.strip().replace("\n", " | ")[:400])
    if r.returncode != 0:
        raise RuntimeError(log)
    return log


def run():
    jobs = []
    for sub, fname in (("sub1", "subset.jsonl"),
                       ("sub2", "subset2.jsonl")):
        for l in open(HERE / fname):
            iid = json.loads(l)["instance_id"]
            jobs.append((sub, iid, "main"))
            jobs.append((sub, iid, "word"))
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        for line in ex.map(export_one, jobs):
            print(line, flush=True)


CONDS = ["base", "typed", "seedlen025", "seedlen05", "seedmean05",
         "bridge2", "bridge2t64", "bridge2base", "bridge2baset64", "word"]
PARENT = {"typed": "base", "seedlen025": "typed", "seedlen05": "typed",
          "seedmean05": "typed", "bridge2": "typed",
          "bridge2t64": "typed", "bridge2base": "base",
          "bridge2baset64": "base", "word": "base"}


def load(sub):
    subset = [json.loads(l) for l in
              open(HERE / ("subset.jsonl" if sub == "sub1"
                           else "subset2.jsonl"))]
    gold = json.load(open(HERE / ("gold.json" if sub == "sub1"
                                  else "gold2.json")))
    results = collections.defaultdict(dict)
    diag = collections.defaultdict(list)
    for inst in subset:
        iid, gf = inst["instance_id"], gold[inst["instance_id"]]
        for mode in ("main", "word"):
            p = OUT / sub / iid / f"packs_{mode}.jsonl"
            if not p.exists():
                continue  # word is computed in the main process
            for l in open(p):
                row = json.loads(l)
                m = re.match(rf"{sub}(\d+)-code-pin-(\w+)$",
                             row["condition"])
                budget, cond = int(m.group(1)), m.group(2)
                results[(budget, cond)][iid] = (
                    any(f in row["pack_text"] for f in gf),
                    all(f in row["pack_text"] for f in gf),
                    row["pack_tokens"], row["pack_facts"])
                diag[(budget, cond)].append(row)
    return subset, results, diag


def report(sub, subset, results, diag):
    n = len(subset)
    print(f"== {sub} n={n} ==")
    for budget in (500, 1000):
        for cond in CONDS:
            rows = results[(budget, cond)]
            assert len(rows) == n, (sub, budget, cond, len(rows))
            print(f"{cond:12s} @{budget} any "
                  f"{sum(r[0] for r in rows.values()):3d}/{n} all "
                  f"{sum(r[1] for r in rows.values()):3d}/{n} "
                  f"avg_tok {statistics.mean(r[2] for r in rows.values()):.0f} "
                  f"avg_facts {statistics.mean(r[3] for r in rows.values()):.1f}")
        for cond in CONDS[1:]:
            base = results[(budget, PARENT[cond])]
            rows = results[(budget, cond)]
            win = [s["instance_id"] for s in subset
                   if rows[s["instance_id"]][0]
                   and not base[s["instance_id"]][0]]
            loss = [s["instance_id"] for s in subset
                    if base[s["instance_id"]][0]
                    and not rows[s["instance_id"]][0]]
            print(f"paired {cond} vs {PARENT[cond]} @{budget} any: "
                  f"win {len(win)} {win} loss {len(loss)} {loss}")
    # Budget-gated word: base@500 + word@1000 vs base both budgets.
    for label, pick in (("gated(base500+word1000)",
                         {(500, "base"), (1000, "word")}),
                        ("word-both", {(500, "word"), (1000, "word")}),
                        ("base-both", {(500, "base"), (1000, "base")})):
        cells = " ".join(
            f"@{b} any {sum(r[0] for r in results[(b, c)].values())}/{n} "
            f"all {sum(r[1] for r in results[(b, c)].values())}/{n}"
            for b, c in sorted(pick))
        print(f"{label}: {cells}")
    for repo in ("django/django", "sympy/sympy", "sphinx-doc/sphinx"):
        ids = [s["instance_id"] for s in subset if s["repo"] == repo]
        if not ids:
            continue
        cells = " ".join(
            f"{c}={sum(results[(1000, c)][i][0] for i in ids)}/{len(ids)}"
            for c in CONDS)
        print(f"{repo:22s} @1000 {cells}")
    misses = [s["instance_id"] for s in subset
              if not results[(1000, "base")][s["instance_id"]][0]]
    print("base misses @1000:", misses)
    for cond in ("seedlen025", "seedlen05", "seedmean05"):
        vals = [r["seeds_changed"] for r in diag[(1000, cond)]]
        print(f"{cond}: seeds_changed median {statistics.median(vals)} "
              f"mean {statistics.mean(vals):.1f} max {max(vals)}")
    for cond in ("base", "typed", "bridge2", "bridge2t64", "bridge2base", "bridge2baset64", "word"):
        rows = diag[(1000, cond)]
        print(f"{cond} @1000 diag: cand median "
              f"{statistics.median(r['cand'] for r in rows):.0f} "
              f"max {max(r['cand'] for r in rows)} bridge1 median "
              f"{statistics.median(r['bridge1'] for r in rows):.0f}"
              + (f" bridge2_new median "
                 f"{statistics.median(r['bridge2_new'] for r in rows):.0f} "
                 f"max {max(r['bridge2_new'] for r in rows)} "
                 f"round2_in_pack total "
                 f"{sum(r['round2_in_pack'] for r in rows)} "
                 f"packs_with_round2 "
                 f"{sum(1 for r in rows if r['round2_in_pack'] > 0)}/{n}"
                 if cond.startswith("bridge2") else ""))


def score():
    data = {}
    for sub in ("sub1", "sub2"):
        subset, results, diag = load(sub)
        data[sub] = (subset, results, diag)
        report(sub, subset, results, diag)
    # Combined n=80 (bridge2 / word / seed rules; subset 1 is the
    # tuning set for word, so combined is secondary evidence).
    print("== combined n=80 ==")
    for budget in (500, 1000):
        for cond in CONDS:
            any_ = sum(sum(r[0] for r in data[s][1][(budget, cond)].values())
                       for s in data)
            all_ = sum(sum(r[1] for r in data[s][1][(budget, cond)].values())
                       for s in data)
            print(f"{cond:12s} @{budget} any {any_}/80 all {all_}/80")
        for cond in CONDS[1:]:
            win = loss = 0
            for s in data:
                subset, results, _ = data[s]
                base, rows = results[(budget, PARENT[cond])], results[(budget, cond)]
                win += sum(1 for i in base if rows[i][0] and not base[i][0])
                loss += sum(1 for i in base if base[i][0] and not rows[i][0])
            print(f"paired {cond} vs {PARENT[cond]} @{budget}: win {win} loss {loss}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"prep2": prep2, "fetch2": fetch2, "build2": build2,
     "prep1": prep1, "run": run, "score": score}[cmd]()
