"""Judge stepped crops by a plain rule and list what differs. Usage: crops_judge.py BASE NEW [BASE NEW]..., files written by crops.py"""
import json, collections, sys, numpy as np
def rule(v, lo, hi, st):
    """Looks a stepped crop should keep: those that a crop without a step keeps, thinned by direction from the start of the range."""
    v = np.asarray(v, float); t = 1e-4; long = np.ptp(v) > 360+1e-4
    if abs(hi-lo) >= 360-1e-4 and not (lo <= hi and long): return None, 'whole circle'
    if lo <= hi and long: inside = np.flatnonzero((v >= lo-t) & (v <= hi+t)); offset = v-lo
    else: offset = (v-lo+t) % 360-t; inside = np.flatnonzero(offset <= (hi-lo) % 360+t)
    return inside, offset
same = collections.Counter(); different = collections.defaultdict(list); wrong = collections.defaultdict(list); judged = collections.Counter()
for pair in zip(sys.argv[1::2], sys.argv[2::2]):
    a, b = (json.load(open(path)) for path in pair)
    for x, y in zip(a, b):
        assert {k: x[k] for k in x if k != 'got'} == {k: y[k] for k in y if k != 'got'}
        group = ('no step' if x['step'] == 1 else 'step', 'longer than a turn' if x['span'] > 360+1e-4 else 'one turn' if x['span'] > 360-1e-4 else 'shorter')
        same[group, x['got'] == y['got']] += 1
        if x['got'] != y['got']: different[group].append((x['how'], x['unit'], x['lo'], x['hi'], x['step'], x['span'], len(x['got']), len(y['got'])))
        if y['v'] is None or isinstance(y['got'], str) or x['step'] == 1: continue
        v = np.asarray(y['v']); inside, offset = rule(v, y['lo'], y['hi'], 2)
        got = np.asarray(y['got'], int)
        if inside is None: continue
        judged[group, y['how']] += 1
        bad = []
        if np.setdiff1d(got, inside).size: bad.append('looks outside the bounds')
        if group[1] == 'longer than a turn' and y['lo'] > y['hi']:
            # one set of directions for every pass
            d = np.round(offset, 3); kept = set(d[got]); every = set(d[inside]); order = sorted(every)
            if sorted(kept) != order[::y['step']]: bad.append('not every n-th direction')
            if any(d[i] in kept for i in np.setdiff1d(inside, got)): bad.append('one pass lacks a kept direction')
        if bad: wrong[group, y['how'], tuple(bad)].append((y['lo'], y['hi'], y['step'], round(float(v.min()), 2), round(float(v.max()), 2), y['unit'], np.round(v[got], 2).tolist()[:14]))
for k, n in sorted(same.items(), key=str): print(k, n)
print('--- different from the base'); [print(k, len(v), v[:3]) for k, v in different.items()]
print('--- judged', sum(judged.values())); [print(k, len(v), v[:2]) for k, v in wrong.items()] or print('all right')
