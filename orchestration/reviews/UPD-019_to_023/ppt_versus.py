"""Which answers differ between two versions, by kind of file. Usage: ppt_versus.py BASE NEW, files written by ppt_cases.py"""
import collections, json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
def flat(v):
    if isinstance(v, dict): return [x for k in sorted(v) for x in flat(v[k])]
    if isinstance(v, list): return [x for i in v for x in flat(i)]
    return [v]
def same(x, y):
    x, y = flat(x), flat(y)
    return len(x) == len(y) and all(p == q or (isinstance(p, float) and isinstance(q, float) and abs(p - q) < 1e-9) for p, q in zip(x, y))
table = collections.defaultdict(collections.Counter); shown = 0
for x, y in zip(a, b):
    assert x['sets'] == y['sets'] and x['band'] == y['band']
    common = set(x['sets'][0][0])
    for az, _ in x['sets'][1:]: common &= set(az)
    span = max(common) - min(common)
    kind = 'exactly one turn' if span == 360 else 'longer than one turn' if span > 360 else 'less than one turn'
    for name in x['answers']:
        equal = same(x['answers'][name], y['answers'][name])
        table[name][f"{kind}, {x['unit']}: {'same' if equal else 'CHANGED'}"] += 1
        if not equal and kind == 'less than one turn' and shown < 6:
            shown += 1; print(name, x['unit'], x['dtype'], 'width', x['width'], 'band', x['band'], str(x['answers'][name])[:260], '\n   NEW', str(y['answers'][name])[:260])
for name, counts in table.items():
    print(name); [print('   ', k, v) for k, v in sorted(counts.items())]
