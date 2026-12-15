"""Independent checks of the node-id validation of PR #65 (AssemblyGeometry.elements_touching).
usage: u65.py GHOST_ROOT OUT.json     Runs in any revision; results allow comparison between revisions."""
import hashlib, json, sys, time
from types import SimpleNamespace
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.twod.assembly.geometry_plan import AssemblyGeometry
rng = np.random.default_rng(651)
def mesh_of(conn, n):
    els = [SimpleNamespace(node_ids=tuple(int(x) for x in c), panel_index=j, p0=np.zeros(2), p1=np.ones(2), normal=np.array([0., 1.]), center=np.ones(2)/2, length=1.) for j, c in enumerate(conn)]
    return SimpleNamespace(elements=els, nodes=list(range(n)))
def connectivity(kind, rng):
    w = int(rng.integers(2, 5)); m = int(rng.integers(1, 40))
    if kind == 'chain':
        closed = rng.random() < .5; conn = [[j, (j+1) % m if closed else j+1] + list(m+1+j*(w-2)+np.arange(w-2)) for j in range(m)]; n = m+1+m*(w-2)
    elif kind == 'junction':
        d = int(rng.integers(1, 9)); conn = [[0, 1+j] + list(1+d+j*(w-2)+np.arange(w-2)) for j in range(d)]; n = 1+d+d*(w-2)
    elif kind == 'isolated':
        conn = [[2+2*j, 4+2*j] + list(100+j*(w-2)+np.arange(w-2)) for j in range(m)]; n = 100+m*(w-2)+int(rng.integers(0, 5))
    elif kind == 'random':
        n = int(rng.integers(w, 60)); conn = rng.integers(0, n, size=(m, w)).tolist()
    else:
        perm = rng.permutation(m*(w-1)); conn = [[perm[(j*(w-1)+i) % (m*(w-1))] for i in (0, w-1)] + [perm[j*(w-1)+i] for i in range(1, w-1)] for j in range(m)]; n = m*(w-1)
    return conn, n
rep = dict(valid=dict(meshes=0, queries=0, wrong=0, fixed=0, variable=0), invalid={}, dtype={}, failures=[])
digest = hashlib.sha256()
def outcome(plan, *groups):
    try: return 'mask', plan.elements_touching(*groups)
    except Exception as exc: return type(exc).__name__, None
def brute(conn, groups):
    ids = set(int(i) for g in groups for i in np.asarray(g).reshape(-1)); return np.array([bool(set(c) & ids) for c in conn], bool)
plans = []
for trial in range(2000):
    kind = ('chain', 'junction', 'isolated', 'random', 'permuted')[trial % 5]; conn, n = connectivity(kind, rng); plan = AssemblyGeometry(mesh_of(conn, n)); rep['valid']['meshes'] += 1
    for q in range(8):
        groups = []
        for _ in range(int(rng.integers(1, 4))):
            ids = rng.integers(0, n, size=int(rng.integers(0, 2*n+1)))
            form = int(rng.integers(0, 8))
            groups.append([ids, ids.astype(np.int32), ids.astype(np.uint8) if n < 256 else ids, ids.astype(np.uint64), list(map(int, ids)), np.sort(ids)[::-1], np.repeat(ids, 2), tuple(map(int, ids))][form])
        if q == 0: groups = [np.arange(n)[::-1]]
        if q == 1: groups = [[], np.arange(n)[::2], []]
        kind_, got = outcome(plan, *groups); want = brute(conn, groups); rep['valid']['queries'] += 1
        if kind_ != 'mask' or got.dtype != bool or not np.array_equal(got, want):
            rep['valid']['wrong'] += 1; rep['failures'].append('valid query trial %d q %d -> %s' % (trial, q, kind_))
        else: digest.update(got.tobytes())
    inc = plan._incidence; fixed = inc[0] is None; rep['valid']['fixed' if fixed else 'variable'] += 1
    layout = 'fixed' if fixed else 'variable'
    # invalid queries: every way a negative or out-of-range id can enter
    good = rng.integers(0, n, size=int(rng.integers(0, 6)))
    bad_sets = {'single_minus_one': [-1], 'minus_n': [-n], 'below_minus_n': [-n-1], 'mixed_valid_and_negative': list(good) + [-1], 'negative_first': [-2] + list(good),
                'reversed_view_with_negative': np.array([0, -1, min(1, n-1)])[::-1], 'repeated_negative': [-1, -1, -1], 'int32_negative': np.array([-1], np.int32), 'int8_negative': np.array([-3], np.int8),
                'int64_min': np.array([np.iinfo(np.int64).min]), 'uint64_wraps_negative': np.array([2**64-1], np.uint64), 'nan_float': np.array([np.nan]), 'negative_float': np.array([-1.5]),
                'equal_n': [n], 'above_n': [n+7], 'huge': [2**40], 'mixed_valid_and_too_large': list(good) + [n], 'negative_in_second_group': ([0], [-1]), 'negative_after_empty_group': ([], [0], [-1])}
    for name, ids in bad_sets.items():
        groups = ids if isinstance(ids, tuple) else (ids,)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore'); kind_, got = outcome(plan, *groups)
        slot = rep['invalid'].setdefault(name, {}).setdefault(layout, {}); slot[kind_] = slot.get(kind_, 0) + 1
    if trial < 40: plans.append((plan, n))
# dtype conversions that stay valid (documented behaviour, compared between revisions)
plan = AssemblyGeometry(mesh_of([(0, 1), (1, 2), (2, 0)], 3)); plan4 = AssemblyGeometry(mesh_of([(0, 1), (1, 2), (2, 0)], 5))
for name, ids in {'bool': np.array([True, False]), 'float_integral': np.array([2.0]), 'float_fraction_truncates': np.array([1.9]), 'minus_half_truncates_to_zero': np.array([-0.5]), 'zero_dim': np.int64(1),
                  'two_dim': np.array([[0, 1], [2, 2]]), 'uint8': np.array([1], np.uint8), 'empty_float': np.array([], float), 'object_ints': np.array([1, 2], object), 'string': np.array(['1'])}.items():
    for lab, p in (('fixed', plan), ('variable', plan4)):
        k, got = outcome(p, ids); rep['dtype'].setdefault(name, {})[lab] = k if got is None else got.astype(int).tolist()
rep['valid_digest'] = digest.hexdigest()
# cost of the query (and of the added minimum): many small queries and a few large ones
big = AssemblyGeometry(mesh_of([(j, (j+1) % 20000) for j in range(20000)], 20000)); big.elements_touching([0])
small_q = [rng.integers(0, 20000, size=40) for _ in range(2000)]; large_q = [rng.integers(0, 20000, size=20000) for _ in range(20)]
best = lambda f: min(f() for _ in range(7))
def t_small():
    t = time.perf_counter()
    for q in small_q: big.elements_touching(q)
    return (time.perf_counter()-t)/len(small_q)
def t_large():
    t = time.perf_counter()
    for q in large_q: big.elements_touching(q)
    return (time.perf_counter()-t)/len(large_q)
rep['timing'] = dict(small_query_microseconds=1e6*best(t_small), large_query_microseconds=1e6*best(t_large), min_of_40_ids_microseconds=1e6*best(lambda: (lambda t: (sum(int(q.min()) for q in small_q), time.perf_counter()-t)[1])(time.perf_counter()))/len(small_q))
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps(rep, indent=1))
