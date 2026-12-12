"""Cycle 24 sphinx/sympy miss diagnosis (SPEC §12.24): per-instance
purpose coverage, issue naming, BM25 gold rank/depth, pack file
concentration, call-reach for the weak repos and @1000 misses.
Gold files scoring-side only.
"""
import json, re, collections, statistics, sys
sys.path.insert(0, '/home/hatch/workspace/Babelea/bench/swe_bench')
from pathlib import Path
import tiktoken
from score import bm25_rank, bm25_pick, toks
enc = tiktoken.get_encoding("o200k_base")
H = Path('/home/hatch/workspace/Babelea/bench/swe_bench')
subset = {json.loads(l)['instance_id']: json.loads(l) for l in open(H/'subset.jsonl')}
gold = json.load(open(H/'gold.json'))
def ntok(s): return len(enc.encode(s, disallowed_special=())) + 1

IDS = ['sphinx-doc__sphinx-7590','sphinx-doc__sphinx-7757','sphinx-doc__sphinx-9258',
       'sympy__sympy-12481','sympy__sympy-13852','sympy__sympy-13877',
       'sympy__sympy-14711','sympy__sympy-20801','sympy__sympy-21596',
       'django__django-13344','django__django-13449','pylint-dev__pylint-4551']
for iid in IDS:
    inst = subset[iid]; gf = gold[iid]; d = H/'instances'/iid
    stats = json.load(open(d/'stats.json'))
    packs = {}
    for l in open(d/'packs.jsonl'):
        p = json.loads(l); packs[p['condition']] = p
    hit = {b: any(f in packs[f'babelea{b}-code']['pack_text'] for f in gf) for b in (250,500,1000,2000)}
    # symbols / purpose coverage in gold files vs repo
    syms = []
    for l in open(d/'symbols.tsv'):
        f = l.rstrip('\n').split('\t')
        if len(f) >= 5: syms.append(f)  # symbol kind file line bare
    facts = []
    for l in open(d/'facts.tsv'):
        f = l.rstrip('\n').split('\t')
        if len(f) >= 3: facts.append(f)  # predicate title statement aliases
    purpose_syms = set()
    for pred, title, stmt, *rest in facts:
        if pred == 'purpose':
            m = re.search(r'([\w]+(?:::[\w]+)+) purpose:', stmt)
            if m: purpose_syms.add(m.group(1))
    gsyms = [s for s in syms if s[2] in gf]
    gpurpose = sum(1 for s in gsyms if s[0] in purpose_syms)
    # issue mentions: gold file basename, gold symbol bare names (len>=4, not generic)
    issue = inst['problem_statement']
    base_mentioned = [f for f in gf if Path(f).name in issue or f in issue]
    bare_mentioned = sorted({s[4] for s in gsyms if len(s[4]) >= 5 and re.search(r'\b'+re.escape(s[4])+r'\b', issue)})
    # BM25 rank of first gold-file fact / unit, and token depth to reach it
    fact_texts = [f"{f[1]}: {f[2]}" for f in facts]
    ranked_f = bm25_rank(fact_texts, issue)
    first_f = next((k for k, (i, _) in enumerate(ranked_f) if facts[i][1] in gf), None)
    depth_f = sum(n for _, n in ranked_f[:first_f+1]) if first_f is not None else None
    units = [json.loads(l) for l in open(d/'units.jsonl')]
    unit_texts = [f"{u['file']}: {u['text']}" for u in units]
    ranked_u = bm25_rank(unit_texts, issue)
    first_u = next((k for k, (i, _) in enumerate(ranked_u) if units[i]['file'] in gf), None)
    depth_u = sum(n for _, n in ranked_u[:first_u+1]) if first_u is not None else None
    # candidate flood: facts matching >=1 query term; pack file concentration @1000
    q = set(toks(issue))
    pack_files = collections.Counter(re.findall(r'^([\w./-]+\.py):', packs['babelea1000-code']['pack_text'], re.M))
    # call reach: gold-file symbols adjacent (1 hop) to symbols named in pack1000-code or issue-mentioned symbols
    pack_syms = set(re.findall(r'[A-Za-z_][\w]*(?:::[A-Za-z_][\w]*)+', packs['babelea1000-code']['pack_text']))
    gsym_set = {s[0] for s in gsyms}
    adj = 0; adj_pack = 0
    for l in open(d/'edges.tsv'):
        a, b = l.rstrip('\n').split('\t')[:2]
        if (a in gsym_set) != (b in gsym_set):
            adj += 1
            other = b if a in gsym_set else a
            if other in pack_syms: adj_pack += 1
    print(f"{iid} gold={gf} hit={hit}")
    print(f"  repo: files={stats['py_files']} symbols={stats['atomizer']['symbols']} facts={stats['atomizer']['facts']} "
          f"purposeCov={stats['atomizer']['purpose_coverage']} resolvedRate={stats['atomizer']['resolved_rate']}")
    print(f"  goldfile: symbols={len(gsyms)} purpose={gpurpose}/{len(gsyms)} factsTitled={sum(1 for f in facts if f[1] in gf)} "
          f"units={sum(1 for u in units if u['file'] in gf)}")
    print(f"  issue: chars={len(issue)} basenameMentioned={base_mentioned} goldBareNamesMentioned={bare_mentioned[:8]}")
    print(f"  bm25: firstGoldFact rank={first_f} tokDepth={depth_f} | firstGoldUnit rank={first_u} tokDepth={depth_u}")
    print(f"  pack1000: facts={packs['babelea1000-code']['pack_facts']} distinctFiles={len(pack_files)} topFiles={pack_files.most_common(3)}")
    print(f"  callreach: goldSym boundaryEdges={adj} withOtherEndInPack1000={adj_pack} packSyms={len(pack_syms)}")
