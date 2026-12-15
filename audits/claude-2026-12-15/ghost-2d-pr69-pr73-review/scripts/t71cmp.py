"""Compare two t71.py batteries record by record. usage: t71cmp.py A.npz B.npz"""
import sys, json, collections, numpy as np
a, b = np.load(sys.argv[1]), np.load(sys.argv[2]); ia, ib = (json.load(open(p.replace('.npz', '.json'))) for p in sys.argv[1:3])
print('records', len(a.files), len(b.files), 'same keys', set(a.files) == set(b.files), 'same kinds/errors', ia['info'] == ib['info'])
print('errors', collections.Counter(v for v in ia['info'].values() if ':' in v))
stat = collections.defaultdict(lambda: [0, 0, 0.])
for key in a.files:
    x, y = a[key], b[key]; parts = key.split('__'); kind = 'box' if parts[0] == 'box' else ia['info'][key.replace('__', '|')]
    g = (kind, parts[0] if kind != 'box' else parts[1]); s = stat[g]; s[0] += 1
    if not np.array_equal(x, y):
        s[1] += 1; s[2] = max(s[2], float(np.max(abs(x-y))/np.max(abs(y))))
for g, s in sorted(stat.items()): print('%-28s records %4d  differ %4d  max relative difference %.2e' % (g, *s))
