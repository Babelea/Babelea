"""Cycle 25 (SPEC §12.25): mentions facts and named-symbol pin,
measured inside the Babelea pack on the §12.23 subset (n=40).

- mentions: facts+mentions corpus per instance. The mentions
  lines are generated from the frozen units.jsonl with
  tools/py_atomize.py's own `mentions_top` (verified byte-identical
  to a full re-atomization's mentions lines on email/http), then
  appended to the frozen facts.tsv — a pure addition, existing
  fact order unchanged. No gold/test patch material is read;
  gold.json is scoring-side only, as in §12.23.
- pin: §12.24's named-symbol rule (unique bare name >= 5 chars
  appearing as an identifier in the issue; defined-in/signature/
  purpose facts, purpose first, cap budget/4 tokens) injected as
  dominating candidates in examples/cycle25_export.rs, so the
  pack fills the rest of the budget by score.

Conditions (code config): base{250,500,1000,2000},
mentions{250,500,1000,2000}, {base,mentions}{500,1000}-pin.
Base packs are re-exported and checked against the frozen
cycle-23 packs (same condition names there: babelea*-code).

Usage:
  bench/external/.venv/bin/python bench/swe_bench/cycle25.py prep
  bench/external/.venv/bin/python bench/swe_bench/cycle25.py run
  bench/external/.venv/bin/python bench/swe_bench/cycle25.py score
Outputs under bench/swe_bench/cycle25/<instance_id>/.
"""
import collections
import concurrent.futures
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

import tiktoken

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
OUT = HERE / "cycle25"
enc = tiktoken.get_encoding("o200k_base")
sys.path.insert(0, str(ROOT / "tools"))
from py_atomize import dotted, mentions_top, spaced_name  # noqa: E402


def ntok(s):
    return len(enc.encode(s, disallowed_special=())) + 1


def mentions_lines(units):
    tops = mentions_top([u["text"] for u in units])
    out = []
    for u, top in zip(units, tops):
        if not top:
            continue
        q, name, file = u["symbol"], u["symbol"].split("::")[-1], u["file"]
        aliases = [(file, file), (q, name)]
        sp = spaced_name(name)
        if sp != name.lower():
            aliases.append((q, sp))
        parts = q.split("::")
        if len(parts) >= 2:
            aliases.append((q, ".".join(parts[-2:])))
        aliases.append((q, dotted(q)))
        aliases = list(dict.fromkeys(aliases))
        out.append(
            f"mentions\t{file}\t{q} mentions {' '.join(top)}.\t"
            + ";".join(f"{s}={a}" for s, a in aliases))
    return out


def pin_statements(inst, d):
    """§12.24 rule; returns {budget: [statement, ...]} + stats."""
    issue = inst["problem_statement"]
    syms = [l.rstrip("\n").split("\t") for l in open(d / "symbols.tsv")]
    bybare = collections.defaultdict(list)
    for s in syms:
        if len(s) >= 5:
            bybare[s[4]].append(s)
    idents = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]{4,}", issue))
    named = [bybare[i][0] for i in idents if len(bybare.get(i, [])) == 1]
    named_syms = {s[0] for s in named}
    pin = []  # (kind_rank, title, statement) in file order
    for l in open(d / "facts.tsv"):
        f = l.rstrip("\n").split("\t")
        if len(f) >= 3 and f[0] in ("defined-in", "signature", "purpose"):
            m = re.match(r"([\w]+(?:::[\w]+)+) ", f[2])
            if m and m.group(1) in named_syms:
                rank = {"purpose": 0, "signature": 1, "defined-in": 2}[f[0]]
                pin.append((rank, f[1], f[2]))
    pin_sorted = sorted(pin, key=lambda x: x[0])  # stable, as §12.24
    out, used_by_budget = {}, {}
    for budget in (500, 1000):
        cap = budget // 4
        pick, used = [], 0
        for _rank, title, stmt in pin_sorted:
            t = ntok(f"{title}: {stmt}")
            if used + t <= cap:
                pick.append(stmt)
                used += t
        out[budget] = pick
        used_by_budget[budget] = used
    return out, {"named_unique": len(named), "pin_candidates": len(pin),
                 "pin_tokens": used_by_budget}


def prep():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    stats = {}
    for inst in subset:
        iid = inst["instance_id"]
        d, o = HERE / "instances" / iid, OUT / iid
        o.mkdir(parents=True, exist_ok=True)
        units = [json.loads(l) for l in open(d / "units.jsonl")]
        mlines = mentions_lines(units)
        base = (d / "facts.tsv").read_text()
        (o / "facts_mentions.tsv").write_text(
            base + "\n".join(mlines) + "\n")
        pins, pstats = pin_statements(inst, d)
        with open(o / "pin.tsv", "w") as f:
            for budget, stmts in pins.items():
                for s in stmts:
                    f.write(f"{budget}\t{s}\n")
        stats[iid] = {"mentions_facts": len(mlines),
                      "base_facts": base.count("\n"), **pstats}
        print(iid, stats[iid], flush=True)
    (OUT / "prep_stats.json").write_text(json.dumps(stats, indent=1))


def export_one(iid):
    d, o = HERE / "instances" / iid, OUT / iid
    exe = str(ROOT / "target" / "release" / "examples" / "cycle25_export")
    logs = []
    for facts, prefix, outname in [
            (d / "facts.tsv", "base", "packs_base.jsonl"),
            (o / "facts_mentions.tsv", "mentions", "packs_mentions.jsonl")]:
        if (o / outname).exists():
            logs.append(f"{iid} {prefix} skip")
            continue
        r = subprocess.run(
            [exe, str(facts), str(d / "query.tsv"), str(o / "pin.tsv"),
             prefix, str(o / outname)],
            capture_output=True, text=True)
        logs.append(f"{iid} {prefix} rc={r.returncode} "
                    + r.stderr.strip().replace("\n", " | "))
        if r.returncode != 0:
            raise RuntimeError(logs[-1])
    return logs


def run():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(export_one, s["instance_id"]): s["instance_id"]
                for s in subset}
        for fut in concurrent.futures.as_completed(futs):
            for line in fut.result():
                print(line, flush=True)


def score():
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    gold = json.load(open(HERE / "gold.json"))
    results = collections.defaultdict(dict)  # cond -> iid -> (any, all, tok)
    frozen_mismatch = 0
    mentions_in_pack = collections.Counter()
    for inst in subset:
        iid, gf = inst["instance_id"], gold[inst["instance_id"]]
        frozen = {}
        for l in open(HERE / "instances" / iid / "packs.jsonl"):
            p = json.loads(l)
            frozen[p["condition"]] = p["pack_text"]
        for fname in ("packs_base.jsonl", "packs_mentions.jsonl"):
            for l in open(OUT / iid / fname):
                p = json.loads(l)
                results[p["condition"]][iid] = (
                    any(f in p["pack_text"] for f in gf),
                    all(f in p["pack_text"] for f in gf),
                    p["pack_tokens"])
                if p["condition"].startswith("base") \
                        and "-pin" not in p["condition"]:
                    budget = re.search(r"\d+", p["condition"]).group()
                    if frozen[f"babelea{budget}-code"] != p["pack_text"]:
                        frozen_mismatch += 1
                if p["condition"].startswith("mentions") \
                        and "-pin" not in p["condition"]:
                    n = sum(1 for line in p["pack_text"].split("\n")
                            if " mentions " in line)
                    mentions_in_pack[p["condition"]] += n
    n = len(subset)
    order = ([f"base{b}-code" for b in (250, 500, 1000, 2000)]
             + [f"mentions{b}-code" for b in (250, 500, 1000, 2000)]
             + [f"{p}{b}-code-pin" for p in ("base", "mentions")
                for b in (500, 1000)])
    print(f"instances={n} frozen_base_mismatches={frozen_mismatch}")
    for cond in order:
        rows = results[cond]
        assert len(rows) == n, (cond, len(rows))
        print(f"{cond:24s} any {sum(r[0] for r in rows.values()):3d}/{n} "
              f"all {sum(r[1] for r in rows.values()):3d}/{n} "
              f"avg_tok {statistics.mean(r[2] for r in rows.values()):.0f}")
    for cond in order:
        if cond.startswith("base") and "-pin" not in cond:
            continue
        budget = re.search(r"\d+", cond).group()
        base = results[f"base{budget}-code"]
        win = [s["instance_id"] for s in subset
               if results[cond][s["instance_id"]][0]
               and not base[s["instance_id"]][0]]
        loss = [s["instance_id"] for s in subset
                if base[s["instance_id"]][0]
                and not results[cond][s["instance_id"]][0]]
        print(f"paired {cond} vs base{budget}-code any: "
              f"win {len(win)} {win} loss {len(loss)} {loss}")
    for repo in ("django/django", "sympy/sympy", "sphinx-doc/sphinx"):
        ids = [s["instance_id"] for s in subset if s["repo"] == repo]
        cells = " ".join(
            f"{c}={sum(results[c][i][0] for i in ids)}/{len(ids)}"
            for c in ("base1000-code", "mentions1000-code",
                      "base1000-code-pin", "mentions1000-code-pin"))
        print(f"{repo:22s} {cells}")
    print("mentions facts per pack (mean):",
          {c: round(mentions_in_pack[c] / n, 2)
           for c in sorted(mentions_in_pack)})
    prep_stats = json.load(open(OUT / "prep_stats.json"))
    print("mentions facts added: median",
          statistics.median(v["mentions_facts"] for v in prep_stats.values()),
          "base facts median",
          statistics.median(v["base_facts"] for v in prep_stats.values()))
    print("named_unique per instance: median",
          statistics.median(v["named_unique"] for v in prep_stats.values()),
          "max", max(v["named_unique"] for v in prep_stats.values()),
          "zero", sum(1 for v in prep_stats.values()
                      if v["named_unique"] == 0))
    print("pin tokens @1000: mean",
          round(statistics.mean(v["pin_tokens"]["1000"]
                                for v in prep_stats.values()), 1),
          "median", statistics.median(v["pin_tokens"]["1000"]
                                      for v in prep_stats.values()))


def hybrid():
    """Hybrid pack (§12.24 design) rebuilt on mentions packs:
    facts part mentions250-code, anchor beam mentions2000-code.
    Compared against the frozen hybrid_packs.jsonl evidence."""
    sys.path.insert(0, str(HERE))
    from hybrid import hybrid_evidence, load, ntok
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    gold = json.load(open(HERE / "gold.json"))
    frozen = {json.loads(l)["id"]: json.loads(l)
              for l in open(HERE / "hybrid_packs.jsonl")}
    rows = {"hybrid1000-frozen": [], "hybrid1000-mentions": []}
    out_rows = []
    for inst in subset:
        iid, gf = inst["instance_id"], gold[inst["instance_id"]]
        _packs, units, edges, _facts = load(iid)
        orig = {u["symbol"]: u["text"] for u in units}
        packs = {}
        for l in open(OUT / iid / "packs_mentions.jsonl"):
            p = json.loads(l)
            packs[p["condition"].replace("mentions", "babelea")] = p
        evidence, picked, used = hybrid_evidence(inst, packs, units, edges)
        out_rows.append({"id": iid, "condition": "hybrid1000-mentions",
                         "evidence": evidence, "tokens": used})
        for name, text, src_units, tok in [
                ("hybrid1000-frozen", frozen[iid]["evidence"], None,
                 frozen[iid]["tokens"]),
                ("hybrid1000-mentions", evidence, picked, used)]:
            if src_units is None:
                # Frozen source units are not stored; src metrics
                # for the frozen row come from hybrid.txt (§12.24).
                rows[name].append({
                    "any": any(f in text for f in gf),
                    "all": all(f in text for f in gf), "tok": tok})
            else:
                gu = [u for u in src_units if u["file"] in gf]
                rows[name].append({
                    "any": any(f in text for f in gf),
                    "all": all(f in text for f in gf),
                    "src_any": bool(gu),
                    "src_all": all(any(u["file"] == f for u in src_units)
                                   for f in gf),
                    "complete": any(u["text"] == orig.get(u["symbol"])
                                    for u in gu),
                    "gold_src_tok": sum(u["_tok"] for u in gu),
                    "tok": tok})
        print(iid, "done", flush=True)
    with open(OUT / "hybrid_mentions_packs.jsonl", "w") as f:
        for r in out_rows:
            f.write(json.dumps(r) + "\n")
    n = len(subset)
    for name, rs in rows.items():
        extra = ""
        if "src_any" in rs[0]:
            extra = (f" srcAny {sum(r['src_any'] for r in rs)}/{n} "
                     f"srcAll {sum(r['src_all'] for r in rs)}/{n} "
                     f"complete {sum(r['complete'] for r in rs)}/{n} "
                     f"goldSrcMed {statistics.median(r['gold_src_tok'] for r in rs):.0f} "
                     f"goldSrcMean {statistics.mean(r['gold_src_tok'] for r in rs):.0f}")
        print(f"{name:22s} any {sum(r['any'] for r in rs)}/{n} "
              f"all {sum(r['all'] for r in rs)}/{n} "
              f"avgTok {statistics.mean(r['tok'] for r in rs):.0f}{extra}")
    a, b = rows["hybrid1000-mentions"], rows["hybrid1000-frozen"]
    print("paired mentions vs frozen any: win",
          sum(1 for x, y in zip(a, b) if x["any"] and not y["any"]),
          "loss", sum(1 for x, y in zip(a, b) if y["any"] and not x["any"]))


def hybrid_pin():
    """Hybrid with the facts part replaced by pin facts (cap 250,
    §12.24 rule) and the anchor beam unchanged (base2000-code);
    source fill to the same 1000 total. §12.24's pin-on-hybrid
    simulation prepended pin to the finished hybrid and truncated
    source; this variant trades facts250 for pin instead."""
    sys.path.insert(0, str(HERE))
    from hybrid import hybrid_evidence, load, ntok
    subset = [json.loads(l) for l in open(HERE / "subset.jsonl")]
    gold = json.load(open(HERE / "gold.json"))
    rows = []
    for inst in subset:
        iid, gf = inst["instance_id"], gold[inst["instance_id"]]
        packs, units, edges, _facts = load(iid)
        orig = {u["symbol"]: u["text"] for u in units}
        title = {}
        for l in open(HERE / "instances" / iid / "facts.tsv"):
            f = l.rstrip("\n").split("\t")
            if len(f) >= 3:
                title.setdefault(f[2], f[1])
        pin_lines = []
        for l in open(OUT / iid / "pin.tsv"):
            budget, stmt = l.rstrip("\n").split("\t", 1)
            if budget == "1000":
                pin_lines.append(f"{title[stmt]}: {stmt}")
        pin_text = "\n".join(pin_lines)
        packs = dict(packs)
        packs["babelea250-code"] = {
            "pack_text": pin_text,
            "pack_tokens": sum(ntok(x) for x in pin_lines)}
        evidence, picked, used = hybrid_evidence(inst, packs, units, edges)
        gu = [u for u in picked if u["file"] in gf]
        rows.append({
            "any": any(f in evidence for f in gf),
            "all": all(f in evidence for f in gf),
            "src_any": bool(gu),
            "src_all": all(any(u["file"] == f for u in picked) for f in gf),
            "complete": any(u["text"] == orig.get(u["symbol"]) for u in gu),
            "gold_src_tok": sum(u["_tok"] for u in gu), "tok": used})
        print(iid, "done", flush=True)
    n = len(subset)
    print(f"hybrid1000-pin any {sum(r['any'] for r in rows)}/{n} "
          f"all {sum(r['all'] for r in rows)}/{n} "
          f"srcAny {sum(r['src_any'] for r in rows)}/{n} "
          f"srcAll {sum(r['src_all'] for r in rows)}/{n} "
          f"complete {sum(r['complete'] for r in rows)}/{n} "
          f"avgTok {statistics.mean(r['tok'] for r in rows):.0f} "
          f"goldSrcMed {statistics.median(r['gold_src_tok'] for r in rows):.0f} "
          f"goldSrcMean {statistics.mean(r['gold_src_tok'] for r in rows):.0f}")


if __name__ == "__main__":
    {"prep": prep, "run": run, "score": score,
     "hybrid": hybrid, "hybrid-pin": hybrid_pin}[sys.argv[1]]()
