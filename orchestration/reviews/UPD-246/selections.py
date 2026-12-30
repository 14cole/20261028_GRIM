"""selections.py CHECKOUT SEED COUNT [single]: azimuths or frequencies picked from files whose true positions are known: exact sweeps, exact ones with holes, sweeps stored with few decimals, and files joined from two of them.
Moved: an exact position was changed. Kept rounded: a rounded selection stays as stored. Farther: the result is farther from the true positions than the stored one. Uses selection_without_rounding if the checkout has it, else without_rounding of the picked positions, as main does. With "single" the positions are stored in single precision."""
import collections, sys, warnings
warnings.simplefilter('ignore'); sys.dont_write_bytecode = True; tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); single = sys.argv[4:] == ['single']; sys.path[:0] = [tree]
import numpy as np
from GRIM_Backend.isar import support
rng = np.random.default_rng(seed); whole = getattr(support, 'selection_without_rounding', None)
def judge(axis, chosen):
    if whole: return whole(axis, chosen)
    order = np.argsort(axis[chosen]); values, unit = support.without_rounding(axis[chosen][order]); back = np.empty(len(values)); back[order] = values; return back, unit
def exact(start=None, holes='none'):
    unit = float(rng.choice([.01, .05, .1, .5, 1., .25])); n = int(rng.integers(60, 700)); k = np.arange(n)+(int(rng.integers(0, 5000)) if start is None else int(np.ceil(start/unit)))
    if holes == 'multiples': m = int(rng.integers(3, 40)); k = k[k % m != 0]
    if holes == 'any': m = int(rng.integers(3, 40)); k = k[(k-int(rng.integers(0, m))) % m != 0]
    if holes == 'random': k = k[rng.random(n) >= rng.uniform(.002, .05)]
    return np.round(k*unit, 6), np.round(k*unit, 6), unit
def rounded(start=None):
    unit = float(rng.choice([.001, .01, .1, 1.])); step = unit*rng.uniform(1.01, 1.9); n = int(rng.integers(60, 900)); first = np.round(float(rng.integers(0, 300)) if start is None else start, 3); first = np.round(first/unit)*unit; last = np.round((first+step*(n-1))/unit)*unit
    true = np.linspace(first, last, n); return true, np.round(np.round(true/unit)*unit, 6), unit
seen = collections.Counter(); shown = []
for number in range(count):
    kind = str(rng.choice(['exact', 'exact, multiples missing', 'exact, every m-th missing', 'exact, random missing', 'rounded', 'exact then rounded', 'rounded then exact', 'two rounded', 'exact fine and coarse']))
    made = dict(zip(['exact', 'exact, multiples missing', 'exact, every m-th missing', 'exact, random missing'], ['none', 'multiples', 'any', 'random']))
    if kind in made: true, stored, unit = exact(holes=made[kind]); parts = [(0, len(true), unit, 'exact')]
    elif kind == 'rounded': true, stored, unit = rounded(); parts = [(0, len(true), unit, 'rounded')]
    else:
        first = dict(zip(['exact then rounded', 'rounded then exact', 'two rounded', 'exact fine and coarse'], [(exact, rounded), (rounded, exact), (rounded, rounded), (exact, exact)]))[kind]
        a = first[0](); b = first[1](start=a[0][-1]+max(a[2], .01)*float(rng.choice([1., 1., 5., 30.]))); true, stored = np.r_[a[0], b[0]], np.r_[a[1], b[1]]; names = ['exact' if f is exact else 'rounded' for f in first]; parts = [(0, len(a[0]), a[2], names[0]), (len(a[0]), len(true), b[2], names[1])]
        if not (np.diff(stored) > 0).all(): continue
    if single:
        stored = np.float32(stored).astype(float)
        if not (np.diff(stored) > 0).all(): continue
    low, high, unit, what = parts[int(rng.integers(len(parts)))]; long = high-low; way = str(rng.choice(['all of its part', 'a sector', 'every second', 'some left out']))
    if way == 'all of its part': chosen = np.arange(low, high)
    else:
        n = int(rng.integers(12, max(13, long))); start = low+int(rng.integers(0, max(1, long-n))); chosen = np.arange(start, min(start+n, high))
        if way == 'every second': chosen = chosen[::2]
        if way == 'some left out': chosen = chosen[rng.random(len(chosen)) > .1]
    if len(chosen) < 6: continue
    order = rng.permutation(len(stored)) if rng.random() < .2 else np.arange(len(stored)); axis = stored[order]; place = np.empty(len(order), int); place[order] = np.arange(len(order)); picked = place[chosen]
    values, found = judge(axis, picked); off = lambda x: np.ptp(np.asarray(x)-true[chosen])/2/unit
    if what == 'exact': result = 'right' if off(values) < off(stored[chosen])+.05 else 'MOVED'
    else: result = 'right, nearer' if off(values) < .25 else 'kept rounded' if off(values) <= off(stored[chosen])+.02 else 'FARTHER'
    group = (kind+(f': the {what} part' if len(parts) > 1 else ''), way); seen[(*group, result)] += 1
    if result in ('MOVED', 'FARTHER') and len(shown) < 8 and kind != 'exact, every m-th missing': shown.append(f'   {number}: {group}, {len(chosen)} of {len(stored)} positions from {stored[chosen][0]:g} to {stored[chosen][-1]:g}, unit {unit:g}, found {found:g}: {result}, off {off(stored[chosen]):.2f} -> {off(values):.2f} units')
print(tree.rsplit('/', 1)[-1], 'seed', seed); rows = {}
for (kind, way, result), n in seen.items(): rows.setdefault(kind, {}).setdefault(result, collections.Counter())[way] += n
for kind in sorted(rows): print(f'  {kind:42s}', '; '.join(f'{result} {sum(c.values())}'+(f' ({", ".join(f"{k} {v}" for k, v in c.items())})' if result in ('MOVED', 'FARTHER', 'kept rounded') else '') for result, c in sorted(rows[kind].items())))
print('\n'.join(shown))
