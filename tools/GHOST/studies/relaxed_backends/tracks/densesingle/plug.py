"""Harness plugin: direct factors assembled tile by tile from the coefficient oracle.

Use with METHOD=compressed: replaces the hierarchical operator + inverse by one factor.
Params (NAME=VALUE):
  mode=blr|c64     tile low-rank LU, or one dense complex64 matrix factored in place
  eps=1e-7 leaf=256 prec=mixed|c64|c128
  keep=0           tolerance of a retained compressed original operator (0: none)
  steps=0          refinement steps with that operator
  pair=1           factor TE and TM in lockstep from one kernel traversal
  chunk=131072     entries per coefficient query and side
"""
import os
import sys
import time
import json
import numpy as np
import scipy.linalg as la
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blr

DTYPES = dict(c64=np.complex64, c128=np.complex128)
P = dict(mode='blr', eps='1e-7', leaf='256', prec='mixed', keep='0', steps='0', pair='1',
         chunk='131072', scale='goal', goal_angles='8', goal_floor='1e-7', goal_span='1', spool='0', log='', safe='.3', rtol='1e-9', skel='0', skel_tol='.3', samples='24,2')
LOG = []


def rss():
    with open('/proc/self/statm') as f:
        return int(f.read().split()[1])*4096/2**20


class Pool:
    def __init__(self, threads):
        self.threads = threads
        self.pool = ThreadPoolExecutor(threads) if threads > 1 else None

    def __call__(self, tasks):
        import contextvars
        from ghost_backend.execution.options import cpu_allocation_scope
        def one(f):
            with cpu_allocation_scope(1):
                return f()
        if self.pool is None:
            return [f() for f in tasks]
        futures = [self.pool.submit(contextvars.copy_context().run, one, f) for f in tasks]
        out, error = [], None
        for f in futures:
            try:
                out.append(f.result())
            except BaseException as exc:
                error = error or exc
        if error is not None:
            raise error
        return out


class Source:
    """Permuted, scaled rectangles of every polarization of an oracle."""
    def __init__(self, oracle, xy, leaf):
        from ghost_backend.compressed import hmatrix
        from ghost_backend.compressed.scaling import compression_scales
        self.oracle = oracle
        self.sources = list(getattr(oracle, 'oracles', None) or [oracle])
        self.n = self.sources[0].n
        mesh = self.sources[0].mesh
        self.tree = hmatrix.ClusterTree(np.asarray(xy, float), hmatrix.support_radius(mesh, xy), leaf)
        self.order = self.tree.order
        leaves = [k for k in range(len(self.tree.left)) if self.tree.left[k] < 0]
        self.bounds = np.r_[sorted(int(self.tree.start[k]) for k in leaves), self.n]
        self.rows, self.cols = [], []
        mass = self._mass(mesh, xy)
        for s in self.sources:
            r, c, self.scaling = compression_scales(s)
            if P['scale'] == 'mass' and self.scaling.startswith('galerkin'):
                # Galerkin entries carry the square root of both basis integrals.
                r, c = r/mass, c/mass
            self.rows.append(r[self.order]); self.cols.append(c[self.order])
        self.regional = not hasattr(self.sources[0], 'kind')
        self.queries = 0; self.entries = 0; self.skeletons = None
        self.xy = np.asarray(xy, float); self.radius = hmatrix.support_radius(mesh, xy)

    def _mass(self, mesh, xy):
        from scipy.spatial import cKDTree
        from ghost_backend.twod.basis import integral_bounds
        nodes = np.asarray([node.xy for node in mesh.nodes], float)
        total = np.zeros(len(nodes))
        for e in mesh.elements:
            np.add.at(total, np.asarray(e.node_ids), np.abs(integral_bounds(e)))
        d, near = cKDTree(nodes).query(np.asarray(xy, float))
        m = total[near]
        m = m/np.median(m[m > 0]) if np.any(m > 0) else np.ones(len(m))
        return np.sqrt(np.where(m > 0, m, 1.))*np.sqrt(np.median(total[total > 0]))

    def raw(self, rows, cols, reverse=True):
        """[(A[rows, cols], A[cols, rows])] by source; order positions, unscaled."""
        r, c = self.order[rows], self.order[cols]
        self.queries += 1
        if self.regional:
            from ghost_backend.compressed.regional_coefficients import reciprocal_values
            all_ = list(range(len(self.sources)))
            requests = [(r, c, all_)] + ([(c, r, all_)] if reverse else [])
            values = reciprocal_values(self.oracle, requests)
            return [(values[0][q][0], values[1][q][0] if reverse else None) for q in all_]
        import copy
        if len(self.sources) > 1:
            from ghost_backend.compressed.coefficients import PairedNativeOracle
            oracle = PairedNativeOracle(*(copy.copy(s) for s in self.sources))
            a = [v for v, _ in oracle.get_with_error(r, c)]
            b = [v for v, _ in oracle.get_with_error(c, r)] if reverse else [None]*len(a)
        else:
            oracle = copy.copy(self.sources[0])
            a = [oracle.get_with_error(r, c)[0]]
            b = [oracle.get_with_error(c, r)[0]] if reverse else [None]
        return list(zip(a, b))

    def goal(self, q, group, run):
        """Weights from isolated tile solves: rows by the adjoint, columns by the solution.

        A truncation error E of tile (i, k) changes the field by w_i^T E y_k, with
        y = A^-1 b and w = A^-T g. Both are estimated with the diagonal tiles only,
        smoothed over each tile and density type, and floored.
        """
        import goal
        B = self.bounds; T = len(B)-1
        angles = np.linspace(0., 360., int(P['goal_angles']), endpoint=False)+7.
        b, g, types = goal.forms(self.sources[q], angles)
        b, g, types = b[self.order]*self.rows[q][:, None], g[self.order]*self.cols[q][:, None], types[self.order]
        wr, wc = np.ones(self.n), np.ones(self.n)
        field = np.zeros(len(angles), complex)
        span = int(P['goal_span'])
        def one(k):
            # An isolated cluster of ``span`` consecutive tiles: it must be larger than the
            # coating thickness, or tiles without exterior unknowns see no excitation at all.
            e = min(k+span, T); s = slice(B[k], B[e])
            if span == 1:
                m = group[k]
            else:
                ids = np.arange(B[k], B[e])
                per = max(1, 400000//len(ids))
                m = np.concatenate([self.raw(ids[x:x+per], ids, False)[q][0] for x in range(0, len(ids), per)]).astype(complex)
                m *= self.rows[q][s, None]; m *= self.cols[q][None, s]
            lu = la.lu_factor(m, check_finite=False); m = None
            y = la.lu_solve(lu, b[s], check_finite=False); w = la.lu_solve(lu, g[s], trans=1, check_finite=False)
            for j in range(k, e):
                t_ = slice(B[j], B[j+1]); o = B[j]-B[k]; n = B[j+1]-B[j]
                for t in np.unique(types[t_]):
                    at = np.flatnonzero(types[t_] == t)
                    wc[at+B[j]] = np.sqrt(np.mean(np.abs(y[at+o])**2, axis=0).max())
                    wr[at+B[j]] = np.sqrt(np.mean(np.abs(w[at+o])**2, axis=0).max())
            return np.sum(g[s]*y, axis=0)
        parts = run([lambda k=k: one(k) for k in range(0, T, span)])
        peak = float(np.abs(sum(parts)).max())
        floor = float(P['goal_floor'])
        spread = [float(v) for v in (wr.min()/wr.max(), wc.min()/wc.max())]
        wr, wc = np.maximum(wr, floor*wr.max()), np.maximum(wc, floor*wc.max())
        self.weights = wr, wc
        for k, d in enumerate(group):
            s = slice(B[k], B[k+1])
            d *= wr[s, None]; d *= wc[None, s]
        self.rows[q] = self.rows[q]*wr; self.cols[q] = self.cols[q]*wc
        self.taus[q] = float(P['eps'])*peak/T
        LOG.append(('goal', dict(peak=peak, tau=self.taus[q], spread_rows=spread[0], spread_cols=spread[1])))

    def diagonals(self, run):
        """Scaled diagonal tiles; replaces the analytic scales by their row/column maxima."""
        B = self.bounds; T = len(B)-1
        def one(k):
            ids = np.arange(B[k], B[k+1])
            return [np.array(a, dtype=np.complex128) for a, _ in self.raw(ids, ids, False)]
        tiles = list(zip(*run([lambda k=k: one(k) for k in range(T)])))
        self.taus = [None]*len(tiles)
        for q, group in enumerate(tiles):
            r, c = self.rows[q], self.cols[q]
            for k, d in enumerate(group):
                s = slice(B[k], B[k+1])
                if P['scale'] in ('equil', 'goal'):
                    m = np.abs(d)
                    r[s] = 1./np.maximum(m.max(axis=1), 1e-300)
                    c[s] = 1./np.maximum((m*r[s, None]).max(axis=0), 1e-300)
                d *= r[s, None]; d *= c[None, s]
            if P['scale'] == 'goal':
                self.goal(q, group, run)
        return [list(g) for g in tiles]

    def rect(self, rows, cols):
        """[(A[rows, cols], A[cols, rows])] by source, scaled; sorted positions."""
        out = []
        cap = max(1, 600000//max(1, len(cols)))
        parts = [self.raw(rows[a:a+cap], cols) for a in range(0, len(rows), cap)]
        for q in range(len(self.sources)):
            a = np.concatenate([p[q][0] for p in parts], axis=0) if len(parts) > 1 else np.asarray(parts[0][q][0])
            b = np.concatenate([p[q][1] for p in parts], axis=1) if len(parts) > 1 else np.asarray(parts[0][q][1])
            r, c = self.rows[q], self.cols[q]
            out.append((a*r[rows, None]*c[None, cols], b*r[cols, None]*c[None, rows]))
            self.entries += a.size + b.size
        return out

    def panel(self, k, ids):
        """Iterator of (i, [(A[i, k], A[k, i]) by source]); far tiles through skeletons."""
        B = self.bounds
        skel = self.skeletons
        far = [i for i in ids if skel is not None and skel.far[i, k]]
        near = [i for i in ids if skel is None or not skel.far[i, k]]
        if near:
            rows = np.concatenate([np.arange(B[i], B[i+1]) for i in near])
            data = self.rect(rows, np.arange(B[k], B[k+1]))
            off = np.r_[0, np.cumsum([B[i+1]-B[i] for i in near])]
            for p, i in enumerate(near):
                yield i, [(a[off[p]:off[p+1]], b[:, off[p]:off[p+1]]) for a, b in data]
            data = None
        if far:
            for i, block in zip(far, skel.blocks(k, far)):
                yield i, block

    def prepare(self, run):
        self.skeletons = None
        if float(P['skel']) > 0 and len(self.bounds) > 3:
            import skel
            t0 = time.perf_counter()
            sk = skel.Skeletons(self, float(P['skel']), float(P['skel_tol'])*(min(1., float(P['keep'])/float(P['eps'])) if float(P['keep']) else 1.), tuple(int(v) for v in P['samples'].split(',')))
            run([lambda k=k: sk.build(k) for k in range(sk.t)])
            sk.finish(); self.skeletons = sk
            ranks = [len(v) for v in sk.skel if v is not None]
            LOG.append(('skeletons', dict(seconds=time.perf_counter()-t0, sampling_cpu=sk.sampling, algebra_cpu=sk.algebra, solves=sk.solves, retries=sk.retries, exact=len(sk.exact), far_fraction=float(sk.far.mean()),
                mean=float(np.mean(ranks)) if ranks else 0, max=int(max(ranks, default=0)), mib=sk.bytes()/2**20,
                worst_measured_over_tau=float(sk.measured.max()), median=float(np.median(sk.measured)),
                sampling_entries=self.entries)))


class Factored:
    """The operator object handed to the solver: already factored, no matrix kept."""
    compressed_operator = True

    def __init__(self, source, index, inverse, evidence, checkpoint):
        self.source, self.index, self.inverse = source, index, inverse
        self.n = source.n; self.shape = (self.n, self.n)
        self.coordinates = source.tree and np.zeros((self.n, 2))
        self.checkpoint = checkpoint
        self.evidence = evidence
        self.bytes = int(evidence['retained_bytes'])
        self.reserved_partner_bytes = 0

    def __len__(self): return self.n
    def load(self): pass
    def close(self): pass
    @property
    def nbytes(self): return self.bytes

    @property
    def factor_class(self): return Solver


class Solver:
    def __init__(self, operator, diagnostics=None, label='', evidence=None, checkpoint=None, **_):
        self.a, self.diagnostics, self.label = operator, diagnostics, label
        self.checkpoint = checkpoint or operator.checkpoint
        self.relative_residual = np.empty(0)
        self.event = dict(unknowns=operator.n, factorizations=1, rhs_batches=0, max_rhs_columns=0,
                          max_backward_error=0., max_relative_residual=0., compressed=operator.evidence,
                          preconditioners=[dict(bytes=operator.bytes, max_rank=operator.evidence.get('max_rank', 0))])
        if evidence is not None:
            evidence.append(self.event)

    def solve(self, rhs):
        import ghost_backend.twod.solver as rcs
        t0 = time.perf_counter(); p0 = time.process_time()
        from ghost_backend.execution.options import single_thread_blas
        import contextlib
        with single_thread_blas():
            x, res = self.a.inverse(np.asarray(rhs, complex))
        self.relative_residual = res
        self.a.evidence['solve_process_cpu'] = self.a.evidence.get('solve_process_cpu', 0.)+time.process_time()-p0
        self.event['rhs_batches'] += 1
        self.event['solve_seconds'] = self.event.get('solve_seconds', 0.)+time.perf_counter()-t0
        self.event['max_relative_residual'] = max(self.event['max_relative_residual'], float(np.max(res)))
        rcs._record_dense_backend_event(requested='cpu', used='cpu_'+P['mode'], n=self.a.n, label=self.label,
            factorizations=1, rhs_columns=rhs.shape[1], compressed=self.event)
        return x


def gmres(apply, product, rhs, rtol, limit, checkpoint=lambda: None):
    """Right-preconditioned GMRES, every column with its own Krylov space and stopping test.

    Returns the solution, the recomputed relative residuals and the iteration count.
    One iteration costs one factor solve and one operator product, as one refinement step does.
    """
    norm = np.maximum(np.linalg.norm(rhs, axis=0), 1e-300)
    beta = norm.copy()
    m = rhs.shape[1]
    v = [rhs/beta]; z = []
    h = np.zeros((limit+1, limit, m), complex)
    e = np.zeros((limit+1, m), complex); e[0] = beta
    history = []
    for j in range(limit):
        checkpoint()
        z.append(np.asarray(apply(v[j]), dtype=complex))
        w = product(z[j])
        for _ in range(2):
            for i in range(j+1):
                c = np.sum(v[i].conj()*w, axis=0)
                w -= v[i]*c; h[i, j] += c
        nw = np.linalg.norm(w, axis=0); h[j+1, j] = nw
        est = np.empty(m); y = np.empty((j+1, m), complex)
        for q in range(m):
            sol = np.linalg.lstsq(h[:j+2, :j+1, q], e[:j+2, q], rcond=None)[0]
            y[:, q] = sol; est[q] = np.linalg.norm(e[:j+2, q]-h[:j+2, :j+1, q]@sol)
        history.append(float((est/norm).max()))
        if history[-1] <= rtol or j == limit-1:
            break
        v.append(w/np.maximum(nw, 1e-300))
    x = np.zeros_like(rhs)
    for i, zi in enumerate(z):
        x += zi*y[i]
    res = np.linalg.norm(rhs-product(x), axis=0)/norm
    return x, res, history


def scaled_inverse(source, q, apply, product, steps, evidence=None):
    r, c, order = source.rows[q], source.cols[q], source.order
    rtol = float(P['rtol'])
    def inverse(b):
        rhs = b[order]*r[:, None]
        res = np.zeros(b.shape[1])
        if product is None:
            z = apply(rhs)
        else:
            z, res, history = gmres(apply, product, rhs, rtol, steps+1)
            LOG.append(('residual history', history+[float(res.max())]))
        x = np.empty(b.shape, complex)
        x[order] = z*c[:, None]
        if P['scale'] == 'goal':
            B = source.bounds
            rms = [float(np.sqrt(np.mean(np.abs(z[a:e])**2, axis=0).max())) for a, e in zip(B, B[1:])]
            LOG.append(('scaled solution rms by tile: max, median', [max(rms), float(np.median(rms))]))
        return x, res
    return inverse


def build_blr(oracle, xy, threads, checkpoint):
    t0 = time.perf_counter()
    src = Source(oracle, xy, int(P['leaf']))
    B = src.bounds; T = len(B)-1; size = np.diff(B)
    keep = float(P['keep']); steps = int(P['steps'])
    systems = [blr.TileLU(B, float(P['eps']), P['prec'], keep) for _ in src.sources]
    entries = int(P['chunk'])
    def chunks(k, t):
        ids = list(range(k+1, t))
        if not ids:
            return []
        per = max(1, int(entries//(size[k]*size.max())))
        per = max(1, min(per, -(-len(ids)//(2*threads))))
        return [ids[a:a+per] for a in range(0, len(ids), per)]
    r0 = rss(); MARK[0] = 'factor'; p0 = time.process_time()
    from ghost_backend.execution.options import single_thread_blas
    with single_thread_blas():
        blr.factor(systems, src, src.panel, Pool(threads), chunks, checkpoint)
    seconds = time.perf_counter()-t0; MARK[0] = 'solve'
    r1 = rss(); LOG.append(('factor process cpu', time.process_time()-p0, 'process cpu before', p0))
    from ghost_backend.execution.memory import release_free_heap
    release_free_heap()
    LOG.append(('rss after factor', r1, 'after trim', rss()))
    ops = []
    for q, s in enumerate(systems):
        m = s.bytes()
        ev = dict(operator='tile_lu', retained_bytes=m['total']+m['operator_bytes'], seconds=seconds, rss_before=r0, rss_after=rss(),
                  queries=src.queries, entries=src.entries, coefficient_fraction=src.entries/(src.n**2*len(systems)), reference=s.ref, scaling=src.scaling, **m,
                  **{key: float(v) for key, v in s.stats.items()})
        LOG.append(('factor', ev))
        product = (lambda z, s=s: blr.operator_product(s.op, B, z)) if keep else None
        ops.append(Factored(src, q, None, ev, checkpoint))
        ops[-1].inverse = scaled_inverse(src, q, lambda b, s=s: s.solve(b), product, steps)
    return ops


def build_dense(oracle, xy, threads, checkpoint):
    """One c64 matrix per polarization, assembled from tile queries and overwritten by its LU."""
    t0 = time.perf_counter()
    src = Source(oracle, xy, int(P['leaf']))
    B = src.bounds; T = len(B)-1; n = src.n
    MARK[0] = 'assembly'
    single = [np.zeros((n, n), np.complex64, order='F') for _ in src.sources]
    spools = [TileSpool(B) for _ in src.sources] if P['spool'] == '2' else []
    tasks = []
    per = max(1, int(P['chunk'])//int(np.diff(B).max())**2)
    def block(k, ids):
        for i, block in src.panel(k, ids):
            rows = slice(B[i], B[i+1]); cols = slice(B[k], B[k+1])
            for q, (m, (a, b)) in enumerate(zip(single, block)):
                m[rows, cols] = a
                m[cols, rows] = b
                if spools:
                    spools[q].write(i, k, a)
                    if i != k:
                        spools[q].write(k, i, b)
    for k in range(T):
        tasks.append(lambda k=k: block(k, [k]))
        ids = list(range(k+1, T))
        tasks += [lambda k=k, c=ids[a:a+per]: block(k, c) for a in range(0, len(ids), per)]
    from ghost_backend.execution.options import single_thread_blas
    with single_thread_blas():
        run = Pool(threads)
        if P['scale'] in ('equil', 'goal'):
            src.diagonals(run)
        src.prepare(run)
        run(tasks)
    t1 = time.perf_counter()
    ops = []
    steps = int(P['steps'])
    for q, m in enumerate(single):
        product = None
        if steps:
            product = spools[q].product if spools else spooled_product(m, n) if P['spool'] == '1' else (lambda z, keep=m.copy(order='F'): c128_product(keep, z))
        t2 = time.perf_counter(); MARK[0] = 'lu'
        lu, piv = la.lu_factor(m, overwrite_a=True, check_finite=False)
        assert np.shares_memory(lu, m)
        MARK[0] = 'solve'
        t3 = time.perf_counter()
        ev = dict(operator='dense_c64', retained_bytes=lu.nbytes, assembly_seconds=t1-t0, lu_seconds=t3-t2,
                  queries=src.queries, rss_after=rss())
        LOG.append(('factor', ev))
        ops.append(Factored(src, q, None, ev, checkpoint))
        ops[-1].inverse = scaled_inverse(src, q,
            lambda b, f=(lu, piv): la.lu_solve(f, b.astype(np.complex64), check_finite=False), product, steps)
    return ops


def c128_product(a, z, width=256):
    y = np.zeros((a.shape[0], z.shape[1]), complex)
    for s in range(0, a.shape[1], width):
        y += a[:, s:s+width].astype(complex) @ z[s:s+width]
    return y


def spooled_product(m, n, width=256):
    import tempfile
    f = tempfile.TemporaryFile(dir=os.path.dirname(os.path.abspath(__file__)))
    for s in range(0, n, width):
        f.write(memoryview(np.asarray(m[:, s:s+width]).ravel(order='F')).cast('B'))
    f.flush()
    def product(z):
        y = np.zeros((n, z.shape[1]), complex)
        f.seek(0)
        buffer = np.empty(n*width, np.complex64)
        for s in range(0, n, width):
            w = min(width, n-s)
            f.readinto(memoryview(buffer[:n*w]).cast('B'))
            y += buffer[:n*w].reshape(n, w, order='F').astype(complex) @ z[s:s+w]
        return y
    return product


class TileSpool:
    """The scaled c128 tiles in one unlinked file; the product streams them through one buffer."""
    def __init__(self, bounds):
        import tempfile, threading
        self.f = tempfile.TemporaryFile(dir=os.path.dirname(os.path.abspath(__file__)))
        self.b, self.at, self.end, self.lock = bounds, {}, 0, threading.Lock()

    def write(self, i, k, a):
        a = np.ascontiguousarray(a, dtype=complex)
        with self.lock:
            offset = self.end; self.end += a.nbytes; self.at[i, k] = offset
        os.pwrite(self.f.fileno(), memoryview(a).cast('B'), offset)

    def product(self, z):
        b = self.b
        y = np.zeros((int(b[-1]), z.shape[1]), complex)
        buffer = np.empty(int(np.diff(b).max())**2, complex)
        for (i, k), offset in sorted(self.at.items(), key=lambda v: v[1]):
            shape = (b[i+1]-b[i], b[k+1]-b[k])
            t = buffer[:shape[0]*shape[1]]
            os.preadv(self.f.fileno(), [memoryview(t).cast('B')], offset)
            y[b[i]:b[i+1]] += t.reshape(shape) @ z[b[k]:b[k+1]]
        return y


MARK = ['start']


def sampler():
    import threading
    peaks = {}
    def loop():
        while True:
            m = MARK[0]
            peaks[m] = max(peaks.get(m, 0.), rss())
            time.sleep(.02)
    threading.Thread(target=loop, daemon=True).start()
    LOG.append(('rss_peaks', peaks))


def install(a):
    P.update({k: v for k, v in a.param.items()})
    sampler()
    blr.SAFE = float(P['safe'])
    import ghost_backend.compressed.runtime as rt
    import ghost_backend.linalg.sweep as sweep
    from ghost_backend.compressed.operator import _thread_budget
    def hierarchical(oracle, xy):
        sources = getattr(oracle, 'oracles', None)
        if sources and P['pair'] != '1':
            return None, 'separate polarizations'
        ops = (build_blr if P['mode'] == 'blr' else build_dense)(oracle, xy, _thread_budget(), rt.checkpoint)
        return (ops if sources else ops[0]), None
    rt.hierarchical = hierarchical
    rt.hierarchical_selected = lambda n: True
    sweep.solve = lambda factor, rhs, *x, **k: factor.solve(rhs)
    if P['log']:
        import atexit
        atexit.register(lambda: open(P['log'], 'w').write(json.dumps(LOG, indent=1, default=float)))
