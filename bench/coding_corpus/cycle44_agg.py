"""Cycle 44 aggregation: parse cycle44_*.log diag lines and
print per-variant reach/precision/foreign aggregates plus
per-language deltas against base. Usage:
cycle44_agg.py cycle44_base.log cycle44_ts.log ..."""
import re
import sys
from collections import defaultdict

LINE = re.compile(
    r"^(\S+) (oldfresh|newfresh|inset)/(alone|fullmix) \[base\]: "
    r"reach (\d+)/(\d+).*prec ([\d.]+) meantok (\d+) foreign (\d+)/(\d+)")
PROD = re.compile(r"^PROD/(prod-only|fullmix) \[base\]: reach (\d+)/16 "
                  r"prec ([\d.]+) foreign (\d+)/(\d+)")


def parse(path):
    rows = {}
    for line in open(path):
        m = LINE.match(line)
        if m:
            name, fresh, ctx, reach, n, prec, tok, foreign, packed = m.groups()
            rows[(name, fresh, ctx)] = dict(
                reach=int(reach), n=int(n), prec=float(prec),
                tok=int(tok), foreign=int(foreign), packed=int(packed))
            continue
        m = PROD.match(line)
        if m:
            ctx, reach, prec, foreign, packed = m.groups()
            rows[("PROD", "-", ctx)] = dict(
                reach=int(reach), n=16, prec=float(prec), tok=0,
                foreign=int(foreign), packed=int(packed))
    return rows


def agg(rows, fresh, ctx):
    sel = [v for (name, f, c), v in rows.items()
           if name != "PROD" and f == fresh and c == ctx]
    if not sel:
        return None
    return (sum(v["reach"] for v in sel), sum(v["n"] for v in sel),
            sum(v["prec"] * v["n"] for v in sel) / sum(v["n"] for v in sel),
            sum(v["foreign"] for v in sel), sum(v["packed"] for v in sel),
            sum(v["tok"] * v["n"] for v in sel) / sum(v["n"] for v in sel))


base = parse(sys.argv[1])
for path in sys.argv[1:]:
    rows = parse(path)
    print(f"== {path}")
    for fresh in ("oldfresh", "newfresh", "inset"):
        for ctx in ("alone", "fullmix"):
            a = agg(rows, fresh, ctx)
            if a:
                print(f"  {fresh}/{ctx}: reach {a[0]}/{a[1]} prec {a[2]:.3f} "
                      f"foreign {a[3]}/{a[4]} meantok {a[5]:.0f}")
    for ctx in ("prod-only", "fullmix"):
        p = rows.get(("PROD", "-", ctx))
        if p:
            print(f"  PROD/{ctx}: reach {p['reach']}/16 prec {p['prec']:.3f} "
                  f"foreign {p['foreign']}/{p['packed']}")
    if rows is not base and path != sys.argv[1]:
        print("  deltas vs base (reach, prec):")
        names = sorted({k[0] for k in rows if k[0] != "PROD"})
        for name in names:
            parts = []
            for fresh in ("oldfresh", "newfresh", "inset"):
                for ctx in ("alone", "fullmix"):
                    b, v = base.get((name, fresh, ctx)), rows.get((name, fresh, ctx))
                    if b and v and (b["reach"] != v["reach"]
                                    or abs(b["prec"] - v["prec"]) > 0.0005
                                    or b["foreign"] != v["foreign"]):
                        parts.append(
                            f"{fresh}/{ctx} {b['reach']}->{v['reach']} "
                            f"prec {b['prec']:.3f}->{v['prec']:.3f} "
                            f"foreign {b['foreign']}->{v['foreign']}")
            if parts:
                print(f"    {name}: " + "; ".join(parts))
