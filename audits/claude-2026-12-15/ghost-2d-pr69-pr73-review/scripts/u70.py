"""Independent checks of node-ID validation (PR #68) in AssemblyGeometry.elements_touching. usage: u68.py GHOST_ROOT OUT.json
Runs on any revision. For every query the outcome is 'mask' (with the mask), or the exception type. A query that is invalid by the stated contract
(one-dimensional, integer-typed, in range, not boolean) and still returns a mask is counted as SILENT, with whether the mask equals what truncation would select."""
import hashlib, json, sys, time, warnings
from fractions import Fraction
from types import SimpleNamespace
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.twod.assembly.geometry_plan import AssemblyGeometry
rng = np.random.default_rng(68)
def mesh_of(conn, n):
    els = [SimpleNamespace(node_ids=tuple(int(x) for x in c), panel_index=j, p0=np.zeros(2), p1=np.ones(2), normal=np.array([0., 1.]), center=np.ones(2)/2, length=1.) for j, c in enumerate(conn)]
    return SimpleNamespace(elements=els, nodes=list(range(n)))
class Idx:
    def __init__(self, v): self.v = v
    def __index__(self): return self.v
class BadIdx:
    def __index__(self): raise RuntimeError('boom')
class FloatLike:
    def __float__(self): return 1.0
    def __int__(self): return 1
def outcome(plan, *groups):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        try: return 'mask', plan.elements_touching(*groups)
        except Exception as exc: return type(exc).__name__, None
def brute(conn, ids): return np.array([bool(set(c) & set(ids)) for c in conn], bool)
rep = dict(valid=dict(meshes=0, queries=0, wrong=0, fixed=0, variable=0, forms={}), invalid={}, silent=[], failures=[]); digest = hashlib.sha256()
def meshes():
    for trial in range(1500):
        w = 2+trial % 3; m = int(rng.integers(2, 60)); closed = trial % 2
        if trial % 7 == 6:   # junction: one node shared by many elements -> variable-width incidence
            d = int(rng.integers(3, 9)); conn = [[0, 1+j] + list(1+d+j*(w-2)+np.arange(w-2)) for j in range(d)]; n = 1+d+d*(w-2)
        elif trial % 7 == 5:  # more than 255 nodes, for narrow-integer overflow
            m = 300; conn = [[j, (j+1) % m] + list(m+j*(w-2)+np.arange(w-2)) for j in range(m)]; n = m+m*(w-2)
        else:
            conn = [[j, (j+1) % m if closed else j+1] + list(m+1+j*(w-2)+np.arange(w-2)) for j in range(m)]; n = m+1+m*(w-2)
        yield trial, conn, n
for trial, conn, n in meshes():
    plan = AssemblyGeometry(mesh_of(conn, n)); rep['valid']['meshes'] += 1; plan.elements_touching([0])
    layout = 'fixed' if plan._incidence[0] is None else 'variable'; rep['valid'][layout] += 1
    ids = rng.integers(0, n, size=int(rng.integers(1, 12))); li = [int(i) for i in ids]
    forms = {'int64': ids, 'int32': ids.astype(np.int32), 'int16': ids.astype(np.int16), 'uint16': ids.astype(np.uint16), 'uint32': ids.astype(np.uint32), 'uint64': ids.astype(np.uint64), 'list': li, 'tuple': tuple(li),
             'range': range(0, n, 3), 'object_array': np.array(li, object), 'numpy_scalar_list': [np.int32(i) if j % 2 else np.uint16(i) for j, i in enumerate(li)], 'index_objects': [Idx(i) for i in li],
             'noncontiguous': np.repeat(ids, 3)[::3], 'reversed': ids[::-1], 'fortran_slice': np.asfortranarray(np.tile(ids, (2, 1)))[0], 'readonly': np.frombuffer(ids.tobytes(), ids.dtype),
             'big_endian': ids.astype('>i4'), 'top_node': [n-1], 'int8_if_small': (ids % 128).astype(np.int8), 'uint8_wide': np.array([min(n-1, 255)], np.uint8), 'empty_list': [], 'empty_float_array': np.empty(0),
             'python_big_int_in_range': [int(n-1)], 'memoryview_free_list_of_np_int64': list(ids)}
    for name, q in forms.items():
        want_ids = list(range(0, n, 3)) if name == 'range' else [n-1] if name in ('top_node', 'python_big_int_in_range') else [int(i) % 128 for i in ids] if name == 'int8_if_small' else [min(n-1, 255)] if name == 'uint8_wide' else [] if name.startswith('empty') else li
        kind, got = outcome(plan, q); rep['valid']['queries'] += 1; slot = rep['valid']['forms'].setdefault(name, {}); 
        ok = kind == 'mask' and np.array_equal(got, brute(conn, want_ids)); slot['ok' if ok else kind if kind != 'mask' else 'WRONG'] = slot.get('ok' if ok else kind if kind != 'mask' else 'WRONG', 0)+1
        if ok: digest.update(got.tobytes())
        else: rep['valid']['wrong'] += 1
    good = li[:2]
    bad = {'minus_half': [-.5], 'half': [.5], 'one_point_nine': [1.9], 'float_integral_list': [1.], 'float_integral_array': np.array([1., 2.]), 'float32_array': np.array([1.], np.float32), 'mixed_int_float': [0, 1.25],
           'bool_list': [True], 'bool_false': [False], 'mixed_int_bool': [1, True], 'numpy_bool': [np.bool_(True)], 'bool_array': np.array([True, False]), 'object_bool': np.array([1, True], object), 'object_float': np.array([1, .5], object),
           'string': ['1'], 'bytes': [b'1'], 'string_array': np.array(['1', '2']), 'complex': [1+0j], 'complex_array': np.array([1+0j]), 'none': [None], 'nan': np.array([np.nan]), 'inf': np.array([np.inf]), 'nan_list': [float('nan')],
           'two_pow_63': [2**63], 'two_pow_64': [2**64], 'two_pow_72': [2**72], 'uint64_max': np.array([2**64-1], np.uint64), 'uint64_2p63': np.array([2**63], np.uint64), 'int64_min': np.array([np.iinfo(np.int64).min]),
           'negative': [-1], 'negative_int8': np.array([-1], np.int8), 'equal_n': [n], 'above_n': [n+5], 'uint8_wrap_candidate': np.array([255], np.uint8) if n <= 255 else [n], 'two_dim': np.array([[0, 1]]), 'two_dim_list': [[0, 1]],
           'ragged': [[0], [0, 1]], 'zero_dim': np.int64(0), 'python_int_scalar': 0, 'dict': {0: 1}, 'set': {0, 1}, 'generator': (i for i in [0, 1]), 'fraction': [Fraction(1, 2)], 'fraction_integral': [Fraction(2, 1)],
           'float_like_object': [FloatLike()], 'index_raises': [BadIdx()], 'index_negative': [Idx(-1)], 'index_too_large': [Idx(n)], 'datetime': np.array(['2020-01-01'], 'datetime64[D]'), 'timedelta': np.array([1], 'timedelta64[s]'),
           'structured': np.zeros(1, dtype=[('a', 'i4')]), 'valid_then_fraction': (good, [.5]), 'empty_then_bool': ([], [True]), 'masked': np.ma.array([0, 1], mask=[False, True]), 'empty_2d': np.empty((0, 2), int),
           'masked_none_hidden': np.ma.array([0, 1], mask=False), 'masked_object': np.ma.array([0, 1], dtype=object, mask=[False, True]), 'masked_constant': np.ma.masked, 'masked_all': np.ma.masked_all(2, int),
           'masked_float': np.ma.array([0., 1.], mask=[False, True]), 'masked_in_list': [np.ma.array([0, 1], mask=[False, True])], 'masked_scalar_in_list': [0, np.ma.masked], 'masked_empty': np.ma.array([], int),
           'masked_subclass_view': np.ma.array([0, 1], mask=[False, True]).view(np.ma.MaskedArray)[::-1], 'empty_1x0': np.empty((1, 0)), 'empty_0x0_int': np.empty((0, 0), int), 'empty_3d': np.empty((0, 1, 2), int),
           'empty_nested_list': [[]], 'empty_bool_array': np.empty(0, bool), 'empty_string_array': np.empty(0, 'U1'), 'empty_object_array': np.empty(0, object), 'empty_complex_array': np.empty(0, complex),
           'empty_tuple': (), 'matrix_row': np.array([[0]]), 'valid_then_masked': (good, np.ma.array([0], mask=[True])), 'valid_then_empty_2d': (good, np.empty((0, 2), int)), 'recarray': np.rec.array([(0,)], dtype=[('a', 'i8')])}
    for name, q in bad.items():
        groups = q if isinstance(q, tuple) else (q,)
        kind, got = outcome(plan, *groups); slot = rep['invalid'].setdefault(name, {}).setdefault(layout, {}); slot[kind] = slot.get(kind, 0)+1
        if kind == 'mask' and trial < 21: rep['silent'].append(dict(query=name, layout=layout, n=n, selected=int(got.sum())))
rep['valid_digest'] = digest.hexdigest()
big = AssemblyGeometry(mesh_of([(j, (j+1) % 20000) for j in range(20000)], 20000)); big.elements_touching([0])
small_q = [rng.integers(0, 20000, size=40) for _ in range(2000)]; large_q = [rng.integers(0, 20000, size=20000) for _ in range(20)]; list_q = [[int(i) for i in q] for q in small_q[:500]]; i32 = [q.astype(np.int32) for q in small_q]
def per(qs):
    best = 1e9
    for _ in range(9):
        t = time.perf_counter()
        for q in qs: big.elements_touching(q)
        best = min(best, (time.perf_counter()-t)/len(qs))
    return best*1e6
rep['timing_microseconds'] = dict(int64_40=per(small_q), int64_20000=per(large_q), int32_40=per(i32), python_list_40=per(list_q))
json.dump(rep, open(out, 'w'), indent=1)
print(json.dumps(dict(valid={k: v for k, v in rep['valid'].items() if k != 'forms'}, not_ok_forms={k: v for k, v in rep['valid']['forms'].items() if set(v) != {'ok'}}, digest=rep['valid_digest'][:12], timing=rep['timing_microseconds'])))
print('invalid queries that returned a mask:', {k: v for k, v in rep['invalid'].items() if any('mask' in x for x in v.values())})
print('invalid outcome types:', sorted({t for v in rep['invalid'].values() for x in v.values() for t in x}))
