"""Cycle 24 general-rule simulations (SPEC §12.24), pack-level,
all 40 instances: (a) named-symbol pin prepended to native
fact packs; (b) body-identifier mentions facts added to the
fact corpus under BM25. Neither adopted this cycle.
"""
import json,re,collections,statistics,sys,math
sys.path.insert(0,'/home/hatch/workspace/Babelea/bench/swe_bench')
from pathlib import Path
import tiktoken
from score import bm25_rank,bm25_pick,toks
enc=tiktoken.get_encoding("o200k_base")
H=Path('/home/hatch/workspace/Babelea/bench/swe_bench')
subset=[json.loads(l) for l in open(H/'subset.jsonl')]; gold=json.load(open(H/'gold.json'))
def ntok(s): return len(enc.encode(s,disallowed_special=()))+1
STOP=set('self cls return if else elif for while import from class def None True False and or not in is as with try except raise pass lambda yield print len range type str int list dict set'.split())
res=collections.defaultdict(list)
for inst in subset:
    iid=inst['instance_id']; gf=gold[iid]; d=H/'instances'/iid; issue=inst['problem_statement']
    packs={}
    for l in open(d/'packs.jsonl'):
        p=json.loads(l); packs[p['condition']]=p
    syms=[]
    for l in open(d/'symbols.tsv'):
        f=l.rstrip('\n').split('\t')
        if len(f)>=5: syms.append(f)
    bybare=collections.defaultdict(list)
    for s in syms: bybare[s[4]].append(s)
    facts_raw=[]
    for l in open(d/'facts.tsv'):
        f=l.rstrip('\n').split('\t')
        if len(f)>=3: facts_raw.append(f)
    # (a) named-pin: unique bare name len>=5 appearing as identifier in issue
    idents=set(re.findall(r'[A-Za-z_][A-Za-z0-9_]{4,}',issue))
    named=[bybare[i][0] for i in idents if len(bybare.get(i,[]))==1]
    named_syms={s[0] for s in named}
    pin=[]
    for pred,title,stmt,*_ in facts_raw:
        if pred in ('defined-in','signature','purpose'):
            m=re.match(r'([\w]+(?:::[\w]+)+) ',stmt)
            if m and m.group(1) in named_syms:
                pin.append(f"{title}: {stmt}")
    # cap pin at 250 tok, order purpose>signature>defined-in? keep file order, greedy
    pin_sorted=sorted(pin,key=lambda x:(0 if ' purpose:' in x else 1 if ' signature:' in x else 2))
    pin_pick=[];used=0
    for x in pin_sorted:
        t=ntok(x)
        if used+t<=250: pin_pick.append(x);used+=t
    for base_budget in (500,750,1000):
        if base_budget==750: continue
        base=packs[f'babelea{base_budget}-code']
        # pin + base truncated by lines to total 1000
        lines=[];u=used
        for line in base['pack_text'].split('\n'):
            t=ntok(line)
            if u+t<=1000: lines.append(line);u+=t
        text='\n'.join(pin_pick+lines)
        res[f'pin250+facts{base_budget}->1000'].append((any(f in text for f in gf),all(f in text for f in gf),u))
    res['facts500'].append((any(f in packs['babelea500-code']['pack_text'] for f in gf),all(f in packs['babelea500-code']['pack_text'] for f in gf),packs['babelea500-code']['pack_tokens']))
    res['facts1000'].append((any(f in packs['babelea1000-code']['pack_text'] for f in gf),all(f in packs['babelea1000-code']['pack_text'] for f in gf),packs['babelea1000-code']['pack_tokens']))
    # (b) body-id facts + BM25
    units=[json.loads(l) for l in open(d/'units.jsonl')]
    unit_idents=[]
    df=collections.Counter()
    for u in units:
        ids=set()
        for w in re.findall(r'[A-Za-z_][A-Za-z0-9_]*',u['text']):
            for part in re.split(r'_|(?<=[a-z])(?=[A-Z])',w):
                p=part.lower()
                if len(p)>=3 and p not in STOP: ids.add(p)
        unit_idents.append(ids); df.update(ids)
    N=len(units); body_facts=[]
    for u,ids in zip(units,unit_idents):
        top=sorted(ids,key=lambda p:-math.log(1+N/(1+df[p])))[:16]
        if top: body_facts.append(f"{u['file']}: {u['symbol']} mentions {' '.join(top)}.")
    fact_texts=[f"{f[1]}: {f[2]}" for f in facts_raw]
    for name,corpus in [('bm25-facts',fact_texts),('bm25-facts+bodyid',fact_texts+body_facts)]:
        ranked=bm25_rank(corpus,issue)
        for budget in (500,1000):
            picked,u=bm25_pick(ranked,budget)
            text='\n'.join(corpus[i] for i in picked)
            res[f'{name}{budget}'].append((any(f in text for f in gf),all(f in text for f in gf),u))
    print(iid,'namedUnique',len(named),'pinTok',used,flush=True)
for name,rows in res.items():
    print(f"{name:28s} any {sum(r[0] for r in rows)}/40 all {sum(r[1] for r in rows)}/40 avgTok {statistics.mean(r[2] for r in rows):.0f}")
# per-repo for key conditions: need iid order = subset order
for name in res:
    cells=[]
    for repo in ['sphinx-doc/sphinx','sympy/sympy','django/django']:
        idx=[i for i,s in enumerate(subset) if s['repo']==repo]
        cells.append(f"{repo.split('/')[0]} {sum(res[name][i][0] for i in idx)}/{len(idx)}")
    print(name,' '.join(cells))
