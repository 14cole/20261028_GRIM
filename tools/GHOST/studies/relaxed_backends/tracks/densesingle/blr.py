"""Left-looking tile low-rank block LDU that only ever stores compressed tiles.

A is scaled and permuted; tiles are the leaves of a geometric bisection. The
retained tiles are the Schur-updated blocks S_ij themselves (i != j) and the
LU of S_jj: A = (L + D) D^-1 (D + U). Panel k (column k of L, row k of U) is
assembled on demand, updated with the finished panels in low-rank form,
compressed and dropped. Pivoting is local to the diagonal tiles.

Truncation is absolute (tau = eps * reference). Arithmetic and storage choose
complex64 wherever its rounding is estimated below a fraction of tau.
"""
import threading
import time
import numpy as np
import scipy.linalg as la

C64, C128 = np.complex64, np.complex128
U32 = 6e-8
SAFE = .3            # share of tau that complex64 rounding may use


class Stats(dict):
    def __init__(self):
        super().__init__(); self.lock = threading.Lock()

    def add(self, key, value):
        with self.lock:
            self[key] = self.get(key, 0) + value


_OMEGA, _OMEGA_LOCK = {}, threading.Lock()


def omega(n, s, dtype):
    key = (n, np.dtype(dtype).char)
    with _OMEGA_LOCK:
        m = _OMEGA.get(key)
        if m is None or m.shape[1] < s:
            rng = np.random.default_rng(20261222 + n)
            width = min(n, max(64, 2*s))
            m = np.asarray(((rng.standard_normal((n, width)) + 1j*rng.standard_normal((n, width)))/np.sqrt(2)),
                           dtype=dtype, order='F')
            _OMEGA[key] = m
    return m[:, :s]


def fro(a):
    v = a.ravel(order='K')
    return float(np.sqrt(np.vdot(v, v).real))


class Tile:
    """x @ y (y None: dense x); leading directions may be complex128, the rest complex64."""
    __slots__ = ('parts', 'shape', 'rank', 'norm')

    def __init__(self, parts, shape, norm):
        self.parts, self.shape, self.norm = parts, shape, norm
        self.rank = None if parts and parts[0][1] is None else sum(x.shape[1] for x, _ in parts)

    @property
    def dense(self): return self.rank is None

    @property
    def nbytes(self): return sum(x.nbytes + (0 if y is None else y.nbytes) for x, y in self.parts)

    def x(self, dtype):
        if len(self.parts) == 1:
            return self.parts[0][0].astype(dtype, copy=False)
        if not self.parts:
            return np.zeros((self.shape[0], 0), dtype)
        return np.concatenate([x for x, _ in self.parts], axis=1, dtype=dtype, casting='same_kind')

    def y(self, dtype):
        if len(self.parts) == 1:
            return self.parts[0][1].astype(dtype, copy=False)
        if not self.parts:
            return np.zeros((0, self.shape[1]), dtype)
        return np.concatenate([y for _, y in self.parts], axis=0, dtype=dtype, casting='same_kind')

    def apply(self, v, out):
        """out -= tile @ v in out's precision."""
        for x, y in self.parts:
            w = v if y is None else y.astype(out.dtype, copy=False) @ v
            out -= x.astype(out.dtype, copy=False) @ w


def compress(t, tau, guess, mixed=True, limit=.5):
    """Tile with ||t - x y||_F <= tau (dense when low rank would not save storage)."""
    m, n = t.shape
    norm = fro(t)
    if norm <= tau:
        return Tile([], (m, n), norm)
    if t.dtype == C128 and mixed and norm*U32*4 <= SAFE*tau:
        t = t.astype(C64)
    wide = t.dtype if not mixed else C128 if norm*U32 > SAFE*tau else C64
    cap = int(limit*m*n/(m+n))
    s = min(guess+8, cap+8, m, n)
    while True:
        q, _ = la.qr(t @ omega(n, s, t.dtype), mode='economic', check_finite=False, overwrite_a=True)
        b = q.conj().T @ t
        err = fro(t - q @ b)
        if err <= .5*tau or s >= min(m, n):
            break
        if s >= cap+8:
            return Tile([(np.asarray(t, dtype=wide, order='F'), None)], (m, n), norm)
        s = min(int(1.5*s)+8, cap+8, m, n)
    qb, r = la.qr(b.conj().T, mode='economic', check_finite=False)
    w, sv, zh = la.svd(r.conj().T, full_matrices=False, check_finite=False)
    tail = np.sqrt(np.cumsum((sv.astype(float)**2)[::-1])[::-1] + err**2)
    rank = int(np.count_nonzero(tail > tau))
    if rank > cap:
        return Tile([(np.asarray(t, dtype=wide, order='F'), None)], (m, n), norm)
    split = int(np.count_nonzero(sv[:rank]*U32*np.sqrt(max(rank, 1)) > SAFE*tau)) if mixed and t.dtype == C128 else (
        0 if mixed else rank)
    parts = []
    for a, b_, dtype in ((0, split, t.dtype if not mixed else C128), (split, rank, C64)):
        if b_ > a:
            parts.append((np.asarray(q @ w[:, a:b_], dtype=dtype, order='F'),
                          np.asarray((sv[a:b_, None]*zh[a:b_]) @ qb.conj().T, dtype=dtype, order='C')))
    return Tile(parts, (m, n), norm)


class TileLU:
    def __init__(self, bounds, eps, mode='mixed', keep=0., guess=16):
        """mode: 'mixed' (adaptive), 'c128' or 'c64' (everything in that precision)."""
        self.bounds = np.asarray(bounds)
        self.t = len(bounds)-1; self.n = int(bounds[-1])
        self.eps, self.mode, self.keep, self.guess = eps, mode, keep, guess
        self.work = C64 if mode == 'c64' else C128
        self.mixed = mode == 'mixed'
        self.low = [[None]*self.t for _ in range(self.t)]     # S_ij, i > j
        self.up = [[None]*self.t for _ in range(self.t)]      # S_ij, i < j
        self.lu = [None]*self.t
        self.op = {}; self.growth = 1.; self.rounding = 0.
        self.ref = 0.; self.spread = (np.inf, 0.)
        self.stats = Stats()

    def reference(self, d):
        row = np.linalg.norm(d, axis=1)
        self.spread = (min(self.spread[0], float(row.min())), max(self.spread[1], float(row.max())))
        self.ref = max(self.ref, float(np.sqrt(np.abs(d).sum(0).max()*np.abs(d).sum(1).max())))

    @property
    def tau(self): return self.fixed_tau if self.fixed_tau is not None else self.eps*self.ref

    def dsolve(self, k, b, trans=0):
        lu, piv, r, c = self.lu[k]
        if trans:
            r, c = c, r
        x = la.lu_solve((lu, piv), b*r[:, None], trans=trans, overwrite_b=True, check_finite=False)
        x *= c[:, None]
        return x.astype(self.work, copy=False)

    def begin(self, k):
        """W_j = S_jj^-1 X(S_jk) and V_j = Y(S_kj) S_jj^-1 for the finished panels."""
        c0 = time.thread_time()
        self.w, self.v = [None]*k, [None]*k
        for j in range(k):
            a, b = self.up[j][k], self.low[k][j]
            if a.rank != 0:
                self.w[j] = self.dsolve(j, a.x(self.work))
            if b.rank != 0:
                y = b.x(self.work) if b.dense else b.y(self.work)
                self.v[j] = self.dsolve(j, y.T, 1).T
        self.stats.add('panel_cpu', time.thread_time()-c0)

    def updated(self, i, k, a):
        """a - sum_{j<min(i,k)} S_ij S_jj^-1 S_jk (this panel is min(i,k))."""
        m = min(i, k); lower = i >= k
        left, right, size = [], [], 0.
        t = np.array(a, dtype=self.work, order='F')
        for j in range(m):
            p, q = self.low[i][j], self.up[j][k]
            if p.rank == 0 or q.rank == 0:
                continue
            if lower:
                mid = (p.x(self.work) if p.dense else p.y(self.work)) @ self.w[j]
            else:
                mid = self.v[j] @ q.x(self.work)
            r = mid if q.dense else mid @ q.y(self.work)
            if p.dense:
                t -= r
            else:
                left.append(p); right.append(r)
                size += fro(r)**2
        if left:
            dtype = C64 if self.mixed and np.sqrt(size)*U32*4 <= SAFE*self.tau else self.work
            t -= (np.concatenate([p.x(dtype) for p in left], axis=1)
                  @ np.concatenate(right, axis=0, dtype=dtype, casting='same_kind'))
            self.stats.add('gemm_%s' % ('c64' if dtype == C64 else 'c128'), 1)
        return t

    def tile(self, i, k, a):
        c0 = time.thread_time()
        t = self.updated(i, k, a)
        c1 = time.thread_time()
        j = min(i, k)-1
        prev = None if j < 0 else (self.low[i][j] if i > k else self.up[j][k])
        guess = self.guess if prev is None or prev.dense else max(8, prev.rank)
        out = compress(t, self.tau, guess, self.mixed)
        self.stats.add('update_cpu', c1-c0); self.stats.add('compress_cpu', time.thread_time()-c1)
        if i > k:
            self.low[i][k] = out
        else:
            self.up[i][k] = out

    def diagonal(self, k, a):
        c0 = time.thread_time()
        d = self.updated(k, k, a)
        self.growth = max(self.growth, fro(d)/fro(a))
        m = np.abs(d)
        r = 1./np.maximum(m.max(axis=1), 1e-300); c = 1./np.maximum((m*r[:, None]).max(axis=0), 1e-300)
        d = np.asarray(d*r[:, None]*c[None], order='F')
        self.lu[k] = la.lu_factor(d, overwrite_a=True, check_finite=False) + (r, c)
        self.stats.add('diag_cpu', time.thread_time()-c0)

    def bytes(self):
        tiles = [t for rows in (self.low, self.up) for row in rows for t in row if t is not None]
        low = sum(t.nbytes for t in tiles if not t.dense)
        dense = sum(t.nbytes for t in tiles if t.dense)
        diag = sum(d[0].nbytes for d in self.lu if d is not None)
        ranks = [t.rank for t in tiles if not t.dense]
        double = sum(x.nbytes + (0 if y is None else y.nbytes) for t in tiles for x, y in t.parts if x.dtype == C128)
        return dict(growth=self.growth, diagonal_rounding=self.rounding, diag_row_norms=self.spread, total=low+dense+diag, lowrank=low, dense_tiles=dense, diagonal=diag,
                    double_bytes=double, operator_bytes=sum(t.nbytes for t in self.op.values()),
                    tiles=self.t, n=self.n, dense_count=sum(t.dense for t in tiles),
                    mean_rank=float(np.mean(ranks)) if ranks else 0., max_rank=int(max(ranks, default=0)),
                    fraction_c128=(low+dense+diag)/(16.*self.n**2))

    def solve(self, b):
        x = np.array(b, dtype=self.work, order='C')
        s = [slice(self.bounds[k], self.bounds[k+1]) for k in range(self.t)]
        for k in range(self.t):
            v = x[s[k]].copy()
            for j in range(k):
                self.low[k][j].apply(x[s[j]], v)
            x[s[k]] = self.dsolve(k, v)
        for k in range(self.t-2, -1, -1):
            v = np.zeros_like(x[s[k]])
            for j in range(k+1, self.t):
                self.up[k][j].apply(x[s[j]], v)
            x[s[k]] += self.dsolve(k, v)
        return x


def factor(systems, source, assemble, pool_run, chunk_tiles, checkpoint=lambda: None):
    """Lockstep factorization of ``systems`` (same tiles).

    ``assemble(k, ids)`` returns per system (A[ids, k], A[k, ids]) stacked, permuted and scaled.
    """
    first = systems[0]; t, B = first.t, first.bounds
    # All diagonal tiles first: they give the equilibration and the truncation
    # reference, and occupy the storage their LU factors need anyway.
    c0 = time.perf_counter()
    groups = source.diagonals(pool_run)
    for s, tiles, tau in zip(systems, groups, source.taus):
        s.diag_tiles = tiles; s.fixed_tau = tau
        # Entrywise c64 rounding of all diagonal tiles, as a fraction of the peak field.
        s.diag_dtype = C64
        if tau is not None:
            s.rounding = U32*np.sqrt(sum(fro(d)**2 for d in tiles))/(tau/s.eps*t)
            s.diag_dtype = C64 if s.rounding <= 1e-8 else C128
        for d in tiles:
            s.reference(d)
    source.prepare(pool_run)
    first.stats.add('diagonal_wall', time.perf_counter()-c0)
    for k in range(t):
        checkpoint()
        for s in systems:
            s.begin(k)
        def diag(s):
            col = s.diag_tiles[k]; s.diag_tiles[k] = None
            if s.keep:
                s.op[k, k] = Tile([(col.astype(s.diag_dtype), None)], col.shape, fro(col))
            s.diagonal(k, col)
        def work(ids):
            c0 = time.thread_time()
            for i, block in assemble(k, ids):
                first.stats.add('assembly_cpu', time.thread_time()-c0)
                for s, (a, b) in zip(systems, block):
                    if s.keep:
                        c1 = time.thread_time()
                        s.op[i, k] = compress(a, s.keep*s.tau/s.eps, s.guess, s.mixed)
                        s.op[k, i] = compress(b, s.keep*s.tau/s.eps, s.guess, s.mixed)
                        s.stats.add('operator_cpu', time.thread_time()-c1)
                    s.tile(i, k, a); s.tile(k, i, b)
                c0 = time.thread_time()
        pool_run([lambda s=s: diag(s) for s in systems] + [lambda c=c: work(c) for c in chunk_tiles(k, t)])
        for s in systems:
            s.w = s.v = None
        if source.skeletons is not None:
            source.skeletons.release(k)


def operator_product(op, bounds, x):
    """c128 product with the retained compressed original tiles."""
    y = np.zeros((int(bounds[-1]), x.shape[1]), complex)
    for (i, k), tile in op.items():
        tile.apply(x[bounds[k]:bounds[k+1]], y[bounds[i]:bounds[i+1]])
    return -y
