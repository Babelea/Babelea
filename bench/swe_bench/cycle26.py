"""Cycle 26 (SPEC §12.26): sphinx-type miss countermeasures,
measured pack-level on the §12.23 subset (n=40).

Baseline corpus is the adopted stack: cycle-25 facts+mentions
with the named-symbol pin. Candidate general rules, each as a
corpus variant appended to / rewriting that baseline:

- covers: one file-coverage fact per file — top-24 distinctive
  words aggregated from the file's purpose/mentions facts and
  symbol names, idf over files. A module-vocabulary surface
  where module-doc is one generic sentence.
- strings: one fact per symbol naming distinctive words from
  string literals in its unit (error messages, directive names),
  idf over symbols, top-12.
- reg: handler/registration edges extracted from the source at
  base_commit (dict-literal string->symbol tables, add_*/
  register* calls with a string + symbol argument, decorator
  calls with a string argument): "{symbol} handles {key}."
  titled by the handler's file.
- clean: boilerplate stripping in module-doc/purpose statements
  (RST title underlines, copyright tails) — the generic-flood
  surface, rewritten in place.

Candidate-rescoring variants (length norm, module-doc
multiplier both directions, title-path match) live in
examples/cycle26_export.rs and run on the baseline corpus.

- word: seed-stage word-channel fusion forced on for the code
  corpus (the cycle-17 prose-regime hybrid, env-gated in the
  library: BABELEA_PROSE_ANCHOR_LEN=1 with anchor weight and
  bridge gamma pinned to the typed-regime values, so only the
  word channel differs). Screened on the 7 baseline misses +
  7 hits, then run on all 40. Covers/reg facts barely entered
  packs under BPE-surprisal seeds (6 and 4 facts across 40
  packs @1000), which is what this variant tests: whether the
  bind is seed surfacing, not vocabulary absence.

No gold/test patch material is read; gold.json is scoring-side
only, as in §12.23. Registration extraction reads the same
base_commit *.py corpus (tests excluded) as the atomizer did.

Usage:
  bench/external/.venv/bin/python bench/swe_bench/cycle26.py prep
  bench/external/.venv/bin/python bench/swe_bench/cycle26.py run [corpus...]
  bench/external/.venv/bin/python bench/swe_bench/cycle26.py score
Outputs under bench/swe_bench/cycle26/<instance_id>/.
"""
import ast
import collections
import concurrent.futures
import json
import math
import re
import statistics
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
OUT = HERE / "cycle26"
sys.path.insert(0, str(ROOT / "tools"))
from py_atomize import dotted, spaced_name  # noqa: E402

STOP = set(
    "the a an and or of to in is are be for with on as by it this that "
    "from if not no when then than so such into about would should "
    "could can will has have had do does did but at self cls return "
    "none true false".split())
CORPORA = ["mentions", "covers", "strings", "reg", "clean", "word"]


def words_of(text):
    out = []
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
        for p in re.split(r"_|(?<=[a-z])(?=[A-Z])", w):
            p = p.lower()
            if len(p) >= 3 and p not in STOP and not p.isdigit():
                out.append(p)
    return out


def aliases_for(file, q=None, name=None):
    aliases = [(file, file)]
    if q and name:
        aliases.append((q, name))
        sp = spaced_name(name)
        if sp != name.lower():
            aliases.append((q, sp))
        parts = q.split("::")
        if len(parts) >= 2:
            aliases.append((q, ".".join(parts[-2:])))
        aliases.append((q, dotted(q)))
    return ";".join(f"{s}={a}" for s, a in dict.fromkeys(aliases))


def covers_lines(facts, symbols):
    """facts: (kind,title,statement); symbols: rows of symbols.tsv."""
    per_file = collections.defaultdict(collections.Counter)
    for kind, title, stmt in facts:
        if kind in ("purpose", "module-doc", "mentions"):
            # Drop the subject surface; keep the vocabulary tail.
            tail = stmt.split("purpose:", 1)[-1] if "purpose:" in stmt \
                else stmt.split(" mentions ", 1)[-1]
            per_file[title].update(set(words_of(tail)))
    for s in symbols:
        if len(s) >= 5:
            per_file[s[2]].update(set(words_of(s[4])))
    df = collections.Counter()
    for cnt in per_file.values():
        df.update(cnt.keys())
    n = max(len(per_file), 1)
    out = []
    for file in sorted(per_file):
        ranked = sorted(
            per_file[file].items(),
            key=lambda kv: (-math.log(1 + n / (1 + df[kv[0]]))
                            * math.log(1 + kv[1]), kv[0]))[:24]
        if len(ranked) >= 4:
            out.append(f"covers\t{file}\t{file} covers "
                       f"{' '.join(w for w, _ in ranked)}.\t"
                       + aliases_for(file))
    return out


def strings_lines(units):
    per_unit = []
    for u in units:
        ws = set()
        for lit in re.findall(r"'([^'\n]{2,120})'|\"([^\"\n]{2,120})\"",
                              u["text"]):
            text = lit[0] or lit[1]
            ws.update(words_of(text))
        per_unit.append(ws)
    df = collections.Counter()
    for ws in per_unit:
        df.update(ws)
    n = max(len(units), 1)
    out = []
    for u, ws in zip(units, per_unit):
        top = sorted(ws, key=lambda p: (-math.log(1 + n / (1 + df[p])), p))[:12]
        if len(top) >= 3:
            q, name = u["symbol"], u["symbol"].split("::")[-1]
            out.append(f"strings\t{u['file']}\t{q} strings "
                       f"{' '.join(top)}.\t"
                       + aliases_for(u["file"], q, name))
    return out


def clean_statement(kind, stmt):
    if kind not in ("module-doc", "purpose"):
        return stmt
    s = stmt
    # RST title: "sphinx.util.inspect ~~~~~ Helpers ..." -> tail.
    s = re.sub(r"([\w.]+)\s+~{3,}\s+", "", s)
    s = re.sub(r"~{3,}", " ", s)
    # Copyright boilerplate tail.
    s = re.sub(r":copyright:.*$", "", s)
    s = re.sub(r"\bCopyright\b.*$", "", s)
    s = " ".join(s.split()).rstrip(" .")
    return s + "." if s else stmt


# ---------- registration extraction ----------

def is_test(f):
    parts = f.split("/")
    return ("tests" in parts or "test" in parts
            or parts[-1].startswith("test_")
            or parts[-1].endswith("_test.py")
            or parts[-1] == "conftest.py")


def reg_lines(inst, symbols):
    """Handler/registration facts from source at base_commit."""
    by_bare = collections.defaultdict(list)
    by_suffix = collections.defaultdict(list)
    file_of = {}
    for s in symbols:
        if len(s) >= 5:
            by_bare[s[4]].append(s[0])
            parts = dotted(s[0]).split(".")
            for i in range(len(parts)):
                by_suffix[".".join(parts[i:])].append(s[0])
            file_of[s[0]] = s[2]

    def resolve(expr, file):
        """Name/Attribute expression -> qualified symbol or None.
        Same-file bare name, corpus-unique bare name, or dotted
        suffix match against qualified names."""
        if isinstance(expr, ast.Name):
            cands = by_bare.get(expr.id, [])
            same = [q for q in cands if file_of[q] == file]
            if len(same) == 1:
                return same[0]
            return cands[0] if len(cands) == 1 else None
        if isinstance(expr, ast.Attribute):
            chain = []
            cur = expr
            while isinstance(cur, ast.Attribute):
                chain.append(cur.attr)
                cur = cur.value
            if not isinstance(cur, ast.Name):
                return None
            chain.append(cur.id)
            chain.reverse()
            for take in range(len(chain), 0, -1):
                cand = ".".join(chain[-take:])
                hits = by_suffix.get(cand, [])
                if len(hits) == 1:
                    return hits[0]
                if hits:
                    same = [q for q in hits if file_of[q] == file]
                    if len(same) == 1:
                        return same[0]
            return None
        return None

    repo_dir = HERE / "repos" / inst["repo"].replace("/", "_")
    files = subprocess.run(
        ["git", "-C", str(repo_dir), "ls-tree", "-r", "--name-only",
         inst["base_commit"]], capture_output=True, text=True,
        check=True).stdout.splitlines()
    py = [f for f in files if f.endswith(".py") and not is_test(f)]
    arc = subprocess.Popen(
        ["git", "-C", str(repo_dir), "archive", inst["base_commit"], "--"] + py,
        stdout=subprocess.PIPE)
    found = set()  # (symbol, key)
    with tarfile.open(fileobj=arc.stdout, mode="r|") as tf:
        for member in tf:
            if not member.isfile() or not member.name.endswith(".py"):
                continue
            src = tf.extractfile(member).read().decode("utf-8", "replace")
            try:
                tree = ast.parse(src)
            except SyntaxError:
                continue
            file = member.name
            for node in ast.walk(tree):
                # Dict literal: 'key': Symbol / module.Symbol
                if isinstance(node, ast.Dict):
                    for k, v in zip(node.keys, node.values):
                        if (isinstance(k, ast.Constant)
                                and isinstance(k.value, str)
                                and 2 <= len(k.value) <= 60):
                            q = resolve(v, file)
                            if q:
                                found.add((q, k.value))
                # add_*/register* call with string + symbol args
                elif isinstance(node, ast.Call):
                    fname = (node.func.attr if isinstance(node.func, ast.Attribute)
                             else node.func.id if isinstance(node.func, ast.Name)
                             else "")
                    if re.match(r"(add_|register|connect_|route$)", fname):
                        strs = [a.value for a in node.args
                                if isinstance(a, ast.Constant)
                                and isinstance(a.value, str)
                                and 2 <= len(a.value) <= 60]
                        syms = [resolve(a, file) for a in node.args
                                if isinstance(a, (ast.Name, ast.Attribute))]
                        for q in syms:
                            if q:
                                for key in strs or [fname]:
                                    found.add((q, key))
                # Decorator call with a string argument
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                                       ast.ClassDef)):
                    for dec in node.decorator_list:
                        if isinstance(dec, ast.Call):
                            strs = [a.value for a in dec.args
                                    if isinstance(a, ast.Constant)
                                    and isinstance(a.value, str)
                                    and 2 <= len(a.value) <= 60]
                            if strs:
                                q = resolve(ast.Name(id=node.name), file)
                                if q:
                                    for key in strs:
                                        found.add((q, key))
    arc.wait()
    out = []
    for q, key in sorted(found):
        key_clean = " ".join(key.split())
        if not key_clean or "\t" in key_clean:
            continue
        name = q.split("::")[-1]
        out.append(f"handles\t{file_of[q]}\t{q} handles {key_clean}.\t"
                   + aliases_for(file_of[q], q, name))
    return out


def prep_one(inst):
    if True:
        iid = inst["instance_id"]
        d, o = HERE / "instances" / iid, OUT / iid
        o.mkdir(parents=True, exist_ok=True)
        base = (HERE / "cycle25" / iid / "facts_mentions.tsv").read_text()
        facts = []
        for l in base.splitlines():
            f = l.split("\t")
            if len(f) >= 3:
                facts.append((f[0], f[1], f[2]))
        symbols = [l.rstrip("\n").split("\t")
                   for l in open(d / "symbols.tsv")]
        units = [json.loads(l) for l in open(d / "units.jsonl")]
        variants = {
            "covers": covers_lines(facts, symbols),
            "strings": strings_lines(units),
            "reg": reg_lines(inst, symbols),
        }
        for name, lines in variants.items():
            (o / f"facts_{name}.tsv").write_text(
                base + "\n".join(lines) + ("\n" if lines else ""))
        cleaned, changed = [], 0
        for l in base.splitlines():
            f = l.split("\t")
            if len(f) >= 3:
                new = clean_statement(f[0], f[2])
                changed += new != f[2]
                f[2] = new
                l = "\t".join(f)
            cleaned.append(l)
        (o / "facts_clean.tsv").write_text("\n".join(cleaned) + "\n")
        st = {k: len(v) for k, v in variants.items()}
        st["clean_changed"] = changed
        return iid, st


def prep():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    stats = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        for iid, st in ex.map(prep_one, subset):
            stats[iid] = st
            print(iid, st, flush=True)
    (OUT / "prep_stats.json").write_text(json.dumps(stats, indent=1))


def export_one(args):
    iid, corpus = args
    d, o = HERE / "instances" / iid, OUT / iid
    exe = str(ROOT / "target" / "release" / "examples" / "cycle26_export")
    facts = (HERE / "cycle25" / iid / "facts_mentions.tsv"
             if corpus in ("mentions", "word")
             else o / f"facts_{corpus}.tsv")
    outname = o / f"packs_{corpus}.jsonl"
    if outname.exists():
        return f"{iid} {corpus} skip"
    import os
    env = dict(os.environ, C26_SLIM="1",
               C26_RESCORE="1" if corpus == "mentions" else "0")
    if corpus == "word":
        env.update(BABELEA_PROSE_ANCHOR_LEN="1",
                   BABELEA_PROSE_ANCHOR_WEIGHT="3.0",
                   BABELEA_PROSE_BRIDGE_GAMMA="1.0",
                   BABELEA_WORD_HYBRID_WEIGHT="0.75")
    r = subprocess.run(
        [exe, str(facts), str(d / "query.tsv"),
         str(HERE / "cycle25" / iid / "pin.tsv"), corpus, str(outname)],
        capture_output=True, text=True, env=env)
    log = f"{iid} {corpus} rc={r.returncode} " + \
        r.stderr.strip().replace("\n", " | ")[:300]
    if r.returncode != 0:
        raise RuntimeError(log)
    return log


def run(corpora):
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    jobs = [(s["instance_id"], c) for c in corpora for s in subset]
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        for line in ex.map(export_one, jobs):
            print(line, flush=True)


def score():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    gold = json.load(open(HERE / "gold.json"))
    results = collections.defaultdict(dict)
    for inst in subset:
        iid, gf = inst["instance_id"], gold[inst["instance_id"]]
        for corpus in CORPORA:
            p = OUT / iid / f"packs_{corpus}.jsonl"
            if not p.exists():
                continue
            for l in open(p):
                row = json.loads(l)
                results[row["condition"]][iid] = (
                    any(f in row["pack_text"] for f in gf),
                    all(f in row["pack_text"] for f in gf),
                    row["pack_tokens"])
    n = len(subset)
    conds = sorted(results, key=lambda c: (int(re.search(r"\d+", c).group()), c))
    for cond in conds:
        rows = results[cond]
        if len(rows) != n:
            print(f"{cond:36s} INCOMPLETE {len(rows)}/{n}")
            continue
        print(f"{cond:36s} any {sum(r[0] for r in rows.values()):3d}/{n} "
              f"all {sum(r[1] for r in rows.values()):3d}/{n} "
              f"avg_tok {statistics.mean(r[2] for r in rows.values()):.0f}")
    for budget in (500, 1000):
        base = results[f"mentions{budget}-code-pin"]
        for cond in conds:
            if cond == f"mentions{budget}-code-pin" \
                    or not cond.startswith(tuple(CORPORA)) \
                    or f"{budget}-code-pin" not in cond:
                continue
            win = [s["instance_id"] for s in subset
                   if results[cond][s["instance_id"]][0]
                   and not base[s["instance_id"]][0]]
            loss = [s["instance_id"] for s in subset
                    if base[s["instance_id"]][0]
                    and not results[cond][s["instance_id"]][0]]
            print(f"paired {cond} vs mentions{budget}-code-pin any: "
                  f"win {len(win)} {win} loss {len(loss)} {loss}")
    for repo in ("django/django", "sympy/sympy", "sphinx-doc/sphinx"):
        ids = [s["instance_id"] for s in subset if s["repo"] == repo]
        cells = " ".join(
            f"{c}={sum(results[c][i][0] for i in ids)}/{len(ids)}"
            for c in conds if c.endswith("1000-code-pin"))
        print(f"{repo:22s} {cells}")
    misses = [s["instance_id"] for s in subset
              if not results["mentions1000-code-pin"][s["instance_id"]][0]]
    print("baseline misses @1000:", misses)
    prep_stats = json.load(open(OUT / "prep_stats.json"))
    for k in ("covers", "strings", "reg", "clean_changed"):
        vals = [v[k] for v in prep_stats.values()]
        print(f"prep {k}: median {statistics.median(vals)} "
              f"min {min(vals)} max {max(vals)} total {sum(vals)}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "prep":
        prep()
    elif cmd == "run":
        run(sys.argv[2:] or CORPORA)
    elif cmd == "score":
        score()
