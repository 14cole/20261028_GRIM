"""Independent unit-level checks of the PR #63 changes (geometry incidence, endpoint ownership, operator products).
usage: u63.py GHOST_ROOT OUT.json     Runs in any revision; digests allow bitwise comparison between revisions."""
import hashlib, json, sys
from types import SimpleNamespace
import numpy as np
root, out = sys.argv[1:3]; sys.path.insert(0, root)
from ghost_backend.twod.assembly.geometry_plan import AssemblyGeometry
from ghost_backend.compressed.hmatrix import HMatrixOperator
from ghost_backend.execution.options import execution_scope
rep = dict(geometry=dict(meshes=0, queries=0, wrong=0, fixed_width=0, variable=0, kinds={}), products=[], failures=[])
rng = np.random.default_rng(631)
def mesh_of(conn, n, rng):
    els = []
    for j, nodes in enumerate(conn):
        p0 = rng.normal(size=2)*10.**rng.integers(-3, 4); p1 = p0 + rng.normal(size=2)*10.**rng.integers(-12, 2)
        if j % 3 == 0: p1[0] = 1e-18      # endpoint that p0 + (p1 - p0) does not reproduce
        els.append(SimpleNamespace(node_ids=tuple(int(x) for x in nodes), panel_index=int(rng.integers(0, 2**40)), p0=p0, p1=p1,
                                   normal=rng.normal(size=2), center=(p0+p1)/2, length=float(np.linalg.norm(p1-p0))))
    return SimpleNamespace(elements=els, nodes=list(range(n)))
def connectivity(kind, rng):
    w = int(rng.integers(2, 5)); m = int(rng.integers(1, 40))
    if kind == 'chain':        # open or closed chain, higher order with interior nodes
        ends = np.arange(m+1); closed = rng.random() < .5
        conn = [[ends[j], ends[(j+1) % m] if closed else ends[j+1]] + list(m+1+j*(w-2)+np.arange(w-2)) for j in range(m)]
        n = m+1+m*(w-2)
        if closed: conn = [[c[0], c[1]] + c[2:] for c in conn]     # node m stays isolated in a closed chain
    elif kind == 'junction':   # d elements meeting at node 0
        d = int(rng.integers(1, 9)); conn = [[0, 1+j] + list(1+d+j*(w-2)+np.arange(w-2)) for j in range(d)]; n = 1+d+d*(w-2)
    elif kind == 'isolated':   # unused node numbers at the start, the middle and the end
        conn = [[2+2*j, 4+2*j] + list(100+j*(w-2)+np.arange(w-2)) for j in range(m)]; n = 100+m*(w-2)+int(rng.integers(0, 5))
    elif kind == 'random':     # arbitrary node numbers, repeated nodes inside an element allowed
        n = int(rng.integers(w, 60)); conn = rng.integers(0, n, size=(m, w)).tolist()
    elif kind == 'permuted':   # closed loops with scrambled node numbers and element order
        perm = rng.permutation(m*(w-1)); conn = [[perm[(j*(w-1)+i) % (m*(w-1))] for i in (0, w-1)] + [perm[j*(w-1)+i] for i in range(1, w-1)] for j in range(m)]
        conn = [conn[i] for i in rng.permutation(m)]; n = m*(w-1)
    return conn, n
g = rep['geometry']
for trial in range(3000):
    kind = ('chain', 'junction', 'isolated', 'random', 'permuted')[trial % 5]
    conn, n = connectivity(kind, rng); mesh = mesh_of(conn, n, rng); plan = AssemblyGeometry(mesh)
    g['meshes'] += 1; g['kinds'][kind] = g['kinds'].get(kind, 0)+1
    if hasattr(plan, 'p1'):
        ok = (all(np.array_equal(plan.p1[j], e.p1) for j, e in enumerate(mesh.elements)) and plan.panel_index.dtype == np.int64
              and list(plan.panel_index) == [e.panel_index for e in mesh.elements] and not plan.p1.flags.writeable and not plan.panel_index.flags.writeable
              and not any(np.shares_memory(plan.p1, e.p1) for e in mesh.elements)
              and np.array_equal(plan.normals, np.stack([e.normal for e in mesh.elements])) and np.array_equal(plan.p0, np.stack([e.p0 for e in mesh.elements])))
        if not ok: rep['failures'].append('ownership trial %d' % trial)
        g['p1_differs_from_p0_plus_segment'] = g.get('p1_differs_from_p0_plus_segment', 0) + int(np.any(plan.p0+plan.segments != plan.p1))
    sets = [set(c) for c in conn]
    for q in range(12):
        groups = []
        for _ in range(int(rng.integers(0, 4))):
            size = int(rng.integers(0, 2*n+1)) if n else 0
            ids = rng.integers(0, n, size=size) if n else np.zeros(0, int)
            form = int(rng.integers(0, 5))
            groups.append([ids, ids.astype(np.int32), list(map(int, ids)), np.sort(ids)[::-1], np.unique(ids)][form])
        if q == 0 and n: groups = [np.arange(n)]
        if q == 1 and n: groups = [np.arange(n)[::-3], [], np.arange(n)[::2]]
        want = np.zeros(len(conn), bool); allids = set(int(i) for grp in groups for i in grp)
        for j, s in enumerate(sets): want[j] = bool(s & allids)
        got = plan.elements_touching(*groups); g['queries'] += 1
        if got.dtype != bool or got.shape != want.shape or not np.array_equal(got, want):
            g['wrong'] += 1; rep['failures'].append('incidence %s trial %d query %d' % (kind, trial, q))
    inc = getattr(plan, '_incidence', None)
    if inc is not None: g['fixed_width' if inc[0] is None else 'variable'] += 1
# ---- products -------------------------------------------------------------------------------------------
def digest(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]
def operator(n, leaf, seed):
    r = np.random.default_rng(seed); t = np.sort(r.random(n))*2*np.pi; t = t[r.permutation(n)]
    xy = np.column_stack([np.cos(t)*(1+.3*np.cos(3*t)), .6*np.sin(t)])
    d = np.linalg.norm(xy[:, None]-xy[None, :], axis=2)
    m = np.exp(-(.2+7j)*d)/np.sqrt(d+.05)*(1+.5*np.sin(t)[:, None]) + np.diag(4+np.cos(t))    # non-symmetric complex kernel
    def fetch(rows, columns):
        raw = m[np.ix_(rows, columns)]; return raw, np.zeros(raw.shape)
    return m, HMatrixOperator(SimpleNamespace(n=n, get_with_error=fetch), xy, leaf=leaf)
for n, leaf, seed in ((377, 32, 1), (1500, 48, 2), (2603, 64, 3)):
    m, op = operator(n, leaf, seed)
    r = np.random.default_rng(seed+10); base = r.normal(size=(n, 37)) + 1j*r.normal(size=(n, 37))
    wide = r.normal(size=(n, 300)) + 1j*r.normal(size=(n, 300))
    big = np.zeros((2*n, 80), complex); big[::2, ::2] = base[:, :40] if False else (r.normal(size=(n, 40)) + 1j*r.normal(size=(n, 40)))
    inputs = dict(c_contiguous=base.copy(), single_column=base[:, :1].copy(), vector=base[:, 0].copy(), strided_columns=base[:, ::2], reversed_rows_view=base[::-1][::-1][:, ::-1],
                  strided_both=big[::2, ::2], fortran=np.asfortranarray(base), real=base.real.copy(), complex64=base.astype(np.complex64), float32=base.real.astype(np.float32),
                  integer=(base.real*7).astype(np.int64), wide=wide, readonly=base.copy(), list_input=base[:, :2].tolist(), order_identity=np.eye(n, 3, dtype=complex))
    inputs['readonly'].flags.writeable = False
    entry = dict(n=n, leaf=leaf, far_blocks=bool(op.far), order_is_identity=bool(np.array_equal(op.order, np.arange(n))), cases={})
    for name, x in inputs.items():
        arr = np.asarray(x); before = arr.copy(); case = {}
        for trans in (0, 1, 2):
            dense = (m, m.T, m.conj().T)[trans] @ arr.astype(complex)
            res = {}
            for threads in (1, 4):
                with execution_scope(dict(assembly_threads=threads, blas_threads=1), limit_blas=True):
                    y = op.matmul(x, trans)
                    xp = np.ascontiguousarray((arr[:, None] if arr.ndim == 1 else arr)[op.order], dtype=complex)
                    ref = np.empty(xp.shape, complex); ref[op.order] = op.matmul_positions(xp, trans)   # the path main uses
                    if arr.ndim == 1: ref = ref[:, 0]
                res[threads] = y
                if not np.array_equal(y, ref): rep['failures'].append('product %d %s trans %d threads %d differs from position product' % (n, name, trans, threads))
                if np.shares_memory(y, arr) or y.dtype != np.complex128 or y.shape != arr.shape: rep['failures'].append('product %d %s trans %d result aliasing/shape' % (n, name, trans))
            if not np.array_equal(res[1], res[4]): rep['failures'].append('product %d %s trans %d depends on workers' % (n, name, trans))
            if not np.array_equal(arr, before): rep['failures'].append('product %d %s input modified' % (n, name))
            case['trans%d' % trans] = dict(sha=digest(res[1]), dense_relative_error=float(np.linalg.norm(res[1]-dense)/np.linalg.norm(dense)))
        entry['cases'][name] = case
    # permutation round trip and adjoint identities
    u = r.normal(size=n)+1j*r.normal(size=n); v = r.normal(size=n)+1j*r.normal(size=n)
    entry['transpose_identity'] = float(abs(v @ op.matmul(u, 0) - u @ op.matmul(v, 1))/abs(v @ op.matmul(u, 0)))
    entry['adjoint_identity'] = float(abs(np.vdot(v, op.matmul(u, 0)) - np.vdot(op.matmul(v, 2), u))/abs(np.vdot(v, op.matmul(u, 0))))
    cols = r.choice(n, 5, replace=False); unit = np.zeros((n, 5), complex); unit[cols, np.arange(5)] = 1
    entry['unit_columns_relative_error'] = float(np.max(abs(op.matmul(unit)-m[:, cols]))/np.max(abs(m)))
    for bad, label in ((base[:-1], 'short'), (base[:, :0], 'empty'), (base*np.nan, 'nan'), (base[None], '3d')):
        try: op.matmul(bad); rep['failures'].append('invalid input %s accepted' % label)
        except ValueError: pass
    try: op.matmul(base, 3); rep['failures'].append('trans 3 accepted')
    except ValueError: pass
    rep['products'].append(entry)
json.dump(rep, open(out, 'w'), indent=1)
print(json.dumps(dict(geometry=g, failures=rep['failures'][:10], n_fail=len(rep['failures']),
      products=[dict(n=e['n'], far=e['far_blocks'], ident=e['order_is_identity'], tid=e['transpose_identity'], aid=e['adjoint_identity'], unit=e['unit_columns_relative_error'],
                     worst_dense=max(c['dense_relative_error'] for k in e['cases'].values() for c in k.values())) for e in rep['products']]), indent=1))
