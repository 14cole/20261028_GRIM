"""One set of skeleton points per tile for all of its far interactions.

Far blocks are A[i, k] = Z_i A[K_i, K_k] T_k with the DOFs of a few points K of
each tile. K, Z (rows) and T (columns) come from sampled exact far rows and
columns in the goal-scaled system; only skeleton-by-skeleton coefficients of
far tile pairs are evaluated afterwards. Validation rows measure the error.
"""
import time
import numpy as np
import scipy.linalg as la


class Skeletons:
    def __init__(self, source, eta, factor, samples=(24, 5), check=1, dtype=np.complex64):
        self.dtype = dtype
        self.s, self.eta, self.factor, self.samples, self.check = source, eta, factor, samples, check
        B = source.bounds; self.t = len(B)-1
        xy = np.asarray(source.xy)[source.order]
        pad = np.asarray(source.radius)[source.order]
        self.xy = xy; self.exact = []; self.retries = 0
        self.lo = np.array([(xy[a:b] - pad[a:b, None]).min(0) for a, b in zip(B, B[1:])])
        self.hi = np.array([(xy[a:b] + pad[a:b, None]).max(0) for a, b in zip(B, B[1:])])
        span = float(np.ptp(xy)); key = np.round(xy/span, 11)
        # Points of every tile: lists of co-located positions.
        self.points = []
        for a, b in zip(B, B[1:]):
            _, inverse = np.unique(key[a:b], axis=0, return_inverse=True)
            inverse = np.asarray(inverse).ravel()
            order = np.argsort(inverse, kind='stable')
            cut = np.flatnonzero(np.diff(inverse[order]))+1
            self.points.append(np.split(order+a, cut))
        self.far = np.zeros((self.t, self.t), bool)
        self.gap = np.zeros((self.t, self.t))
        diameter = np.linalg.norm(self.hi-self.lo, axis=1)
        for i in range(self.t):
            for k in range(self.t):
                g = np.linalg.norm(np.maximum(0., np.maximum(self.lo[i]-self.hi[k], self.lo[k]-self.hi[i])))
                self.gap[i, k] = g
                self.far[i, k] = g > 0 and g >= eta*min(diameter[i], diameter[k])
        np.fill_diagonal(self.far, False)
        self.skel = [None]*self.t; self.z = [None]*self.t; self.w = [None]*self.t
        self.measured = np.zeros(self.t); self.algebra = self.sampling = 0.; self.solves = 0

    def build(self, k):
        """Skeleton of tile k; more samples after a failed held-out test, exact tiles as the last resort."""
        if not self.far[:, k].any():
            return
        for a, b in (self.samples, (2*self.samples[0], 4*self.samples[1]), (4*self.samples[0], 12*self.samples[1])):
            self.attempt(k, a, b)
            if self.measured[k] <= self.factor:
                return
            self.retries += 1
        self.exact.append(k)

    def finish(self):
        for k in self.exact:
            self.far[k, :] = self.far[:, k] = False
            self.skel[k] = np.empty(0, int); self.measured[k] = 0.

    def attempt(self, k, dense, sparse):
        s, B = self.s, self.s.bounds
        tile = np.arange(B[k], B[k+1])
        far = np.flatnonzero(self.far[:, k])
        rng = np.random.default_rng(1000+k)
        near = far[np.argsort(self.gap[far, k])]
        rows, held, weight, hweight = [], [], [], []
        for p, i in enumerate(near):
            pts = self.points[i]
            count, check = (dense, 4) if p < 4 else (sparse, self.check)
            count = min(len(pts), count)
            pick = rng.permutation(len(pts))
            if p < 4:
                # Half of the samples of the nearest tiles face this tile.
                x = np.array([self.xy[q[0]] for q in pts])
                d = np.linalg.norm(np.maximum(0., np.maximum(self.lo[k]-x, x-self.hi[k])), axis=1)
                first = np.argsort(d, kind='stable')[:2*check+count//2]
                first = np.r_[first[2::3], first[0::3], first[1::3]][:count//2]
                pick = np.r_[first, pick[~np.isin(pick, first)]]
            pick = pick[:count+check]
            for part, w, ids in ((rows, weight, pick[:count]), (held, hweight, pick[count:])):
                for q in ids:
                    part.append(pts[q]); w.append(np.full(len(pts[q]), np.sqrt(len(pts)/max(1, len(ids)))))
        train = len(np.concatenate(rows))
        ids = np.concatenate(rows+held); wt = np.concatenate(weight+hweight)
        sort = np.argsort(ids); back = np.empty_like(sort); back[sort] = np.arange(len(sort))
        c0 = time.thread_time()
        data = s.rect(ids[sort], tile)                       # [(A[S, k], A[k, S])] scaled
        self.sampling += time.thread_time()-c0
        stack = []
        for q, (a, b) in enumerate(data):
            stack.append((a[back]*wt[:, None])/s.taus[q])
            stack.append((b.T[back]*wt[:, None])/s.taus[q])
        c1 = time.thread_time()
        full = np.concatenate([m[:train] for m in stack])
        m = min(full.shape)
        r, piv = la.qr(full, mode='r', pivoting=True, check_finite=False)
        d = np.abs(np.diag(r))
        owner = np.empty(len(tile), int)
        for g, pts in enumerate(self.points[k]):
            owner[pts-B[k]] = g
        # Smallest leading pivot set whose tail is below the target; the held-out rows
        # measure the error, and a miss tightens the choice.
        tail = np.sqrt(np.cumsum((np.abs(r[:m])**2).sum(1)[::-1])[::-1])
        tol, previous = .7*self.factor, -1
        while True:
            rank = int(np.count_nonzero(tail > tol))
            chosen = np.unique(owner[piv[:rank]])
            tol /= 6
            if len(chosen) == previous and tol > 1e-5:
                continue
            previous = len(chosen)
            J = np.sort(np.concatenate([self.points[k][g] for g in chosen])) if len(chosen) else np.empty(0, int)
            local = J - B[k]
            maps, worst = [], 0.
            for v in stack:
                t = np.zeros((0, len(tile)), complex)
                if len(J):
                    t = la.lstsq(v[:train][:, local], v[:train], cond=1e-12, lapack_driver='gelsy', check_finite=False)[0]
                    t[:, local] = np.eye(len(J))
                maps.append(t)
                worst = max(worst, float(np.linalg.norm(v[train:] - v[train:][:, local] @ t)))
            self.solves += 1
            if worst <= self.factor or tol <= 1e-5 or 2*len(J) > len(tile):
                break
        self.algebra += time.thread_time()-c1
        self.skel[k] = J
        # stack order per source q: columns map (A[S,k]) then rows map (A[k,S]).
        self.w[k] = [maps[2*q].astype(self.dtype) for q in range(len(data))]     # columns
        self.z[k] = [maps[2*q+1].T.astype(self.dtype) for q in range(len(data))]  # rows
        self.measured[k] = worst                             # all validated far rows, in units of tau

    def release(self, k):
        self.z[k] = self.w[k] = None

    def bytes(self):
        return sum(m.nbytes for g in self.w+self.z if g is not None for m in g)

    def blocks(self, k, ids):
        """Scaled far blocks [(A[i, k], A[k, i]) by source] for each i in ids."""
        s = self.s
        rows = np.concatenate([self.skel[i] for i in ids]); cols = self.skel[k]
        if not len(rows) or not len(cols):
            core = None
        else:
            core = s.rect(rows, cols)
        off = np.r_[0, np.cumsum([len(self.skel[i]) for i in ids])]
        out = []
        for p, i in enumerate(ids):
            one = []
            for q in range(len(s.sources)):
                if core is None:
                    n, m = self.z[i][q].shape[0], self.z[k][q].shape[0]
                    one.append((np.zeros((n, m), complex), np.zeros((m, n), complex))); continue
                a, b = core[q]
                one.append((self.z[i][q] @ (a[off[p]:off[p+1]] @ self.w[k][q]),
                            self.z[k][q] @ (b[:, off[p]:off[p+1]] @ self.w[i][q])))
            out.append(one)
        return out
