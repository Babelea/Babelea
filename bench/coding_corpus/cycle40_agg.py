"""Aggregate cycle40_diag logs: reach/precision/foreign by set x context x variant."""
import re, collections, sys
for fn in sys.argv[1:]:
    agg = collections.defaultdict(lambda: [0, 0, 0.0, 0, 0, 0])
    print("==", fn)
    for line in open(fn):
        m = re.match(r'(\S+) (oldfresh|newfresh|inset)/(alone|fullmix) \[([^\]]+)\]: reach (\d+)/(\d+) .* prec ([\d.]+) .* foreign (\d+)/(\d+) leaked (\d+)/', line)
        if m:
            patch, fs, ctx, var, r, n, prec, fo, tot, leak = m.groups()
            for key in [(fs, ctx, var), ('allfresh', ctx, var) if fs != 'inset' else None]:
                if key:
                    a = agg[key]
                    a[0] += int(r); a[1] += int(n); a[2] += float(prec) * int(n)
                    a[3] += int(fo); a[4] += int(tot); a[5] += int(leak)
        m = re.match(r'PROD/(prod-only|fullmix) \[([^\]]+)\]: reach (\d+)/16 prec ([\d.]+) foreign (\d+)/(\d+)', line)
        if m:
            print(line.strip())
    for (fs, ctx, var), a in sorted(agg.items()):
        print(fs, ctx, var, f"{a[0]}/{a[1]} prec~{a[2]/a[1]:.3f} foreign {a[3]}/{a[4]} leaked {a[5]}")
