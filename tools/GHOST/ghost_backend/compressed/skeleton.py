"""Recursive skeleton solver: a direct 2-D solve that never stores a far field.

Every coefficient between separated panels is ``R G C`` with the Green function
of one region between Gauss points (``skeleton_functionals``). The field that
the rest of the scene can produce inside a cluster is smooth, so its values and
normal slopes at a few *skeleton points* determine it everywhere in the
cluster; reciprocally, the cluster's sources are replaced by equivalent sources
at the same points. Points and interpolation depend on geometry and wavenumber
only. They are shared by both polarizations, by rows and columns, and couple
through one kernel evaluation per pair of points.

A cluster is reduced to the relation between the incident field ``f`` at its
ports and its equivalent sources ``q``. The scattering matrix ``q = S f`` would
be the obvious form, but S = V^T D^-1 U is huge whenever the cluster on its own
is nearly singular, which says nothing about the whole body, and products S K
then lose digits. The solver keeps the scaled implicit relation

    A q + B f = 0

instead. Two children merge through ``f_a = K_ab q_b + T_a f`` and
``q = T_a^T q_a + T_b^T q_b``; the surplus sources are eliminated by a
rectangular LU with row pivoting, which is stable whatever S is.
Unknowns whose panels touch or nearly touch another cluster are kept as
explicit extra ports: their coupling is corrected to the true Galerkin
coefficients, the only ones (with the leaf blocks) that are ever assembled.

The plane wave and the far-field functional are a field and a source of the
exterior medium, so they are known at the skeleton points too. Monostatic
amplitudes follow at the top of the tree without a downward pass, right-hand
sides or densities. Levels are processed bottom-up, geometry and elimination
together, so only the relations of one level are in memory.
"""
import math
import time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import scipy.linalg as la
from scipy.spatial import cKDTree
from ghost_backend.execution.options import single_thread_blas
from ghost_backend.compressed.skeleton_functionals import media_of, Panels, Unsupported


CORE_ORDER = 10


class Green:
    """Radial functions of G = (j/4) H0(k r), with a smooth core below a given distance.

    ``g`` is the kernel, ``a1 = G'/r`` and ``a2 = (G''-G'/r)/r**2`` its derivatives
    with respect to r**2/2. Below ``delta`` they come from the Taylor polynomial
    of G in r**2 about delta**2. Pairs that close use true coefficients anyway;
    the core only has to be the same smooth function everywhere, so that the
    interpolation of a cluster never has to resolve a neighbour's singularity.
    """
    def __init__(self, k, reach):
        self.k = complex(k)
        self.decay = 700./max(-self.k.imag, 1e-300)
        from ghost_backend.twod.assembly.kernels import KernelTable, Rejected
        self.upper = min(1.001*reach, 290./max(-self.k.imag, 1e-300))
        try:
            self.table = KernelTable(self.k, self.upper)
        except Rejected:
            self.table = None
        self.cores = {}

    def _far(self, r, both):
        x = np.where((r > self.decay) | (r <= 0), .5*self.upper, r)
        if self.table is not None and (x.size == 0 or x.max() <= self.upper):
            v = self.table.evaluate(x) if both else self.table.evaluate(x, 0)
            g, h = (v[..., 0], v[..., 1]) if both else (v, None)
        else:
            from scipy.special import hankel2
            g = .25j*hankel2(0, self.k*x)
            h = .25j*self.k*hankel2(1, self.k*x) if both else None
        gone = r > self.decay
        if gone.any():
            g[gone] = 0
            if both:
                h[gone] = 0
        return g, h

    def _core(self, delta):
        """Coefficients in (w-1), w = (r/delta)**2, of the core polynomial."""
        c = self.cores.get(delta)
        if c is None:
            from scipy.special import hankel2, factorial
            m, z = np.arange(CORE_ORDER+1), self.k*delta
            c = .25j*(-1.)**m*(z/2)**m*hankel2(m, z)/factorial(m)
            self.cores[delta] = c
        return c

    def __call__(self, r, delta=None, both=True):
        """(g, a1, a2) at distances ``r``; ``delta`` is the core size of every pair."""
        inner = None
        if delta is not None:
            inner = np.flatnonzero((r < delta).ravel())
        g, h = self._far(r, both)
        a1 = a2 = None
        if both:
            safe = np.where(r <= 0, 1., r)
            a1 = -h/safe
            a2 = (-2*a1-self.k**2*g)/safe**2
        if inner is not None and len(inner):
            size, rr = np.broadcast_to(delta, r.shape).ravel()[inner], r.ravel()[inner]
            for d in np.unique(size):
                pick = size == d
                at, w = inner[pick], (rr[pick]/d)**2-1
                c = self._core(float(d))
                p = np.polynomial.polynomial
                g.ravel()[at] = p.polyval(w, c)
                if both:
                    c1, c2 = p.polyder(c), p.polyder(c, 2)
                    a1.ravel()[at] = p.polyval(w, c1)*2/d**2
                    a2.ravel()[at] = p.polyval(w, c2)*4/d**4
        return g, a1, a2


class Points:
    """Functionals ``a*u + b*du/dnu`` at points; also the matching equivalent sources.

    ``size`` is the core distance owned by a point (near factor x panel length).
    """
    __slots__ = ('xy', 'nu', 'a', 'b', 'size')

    def __init__(self, xy, nu, a, b, size):
        self.xy, self.nu, self.a, self.b, self.size = xy, nu, a, b, size

    def __len__(self):
        return len(self.xy)

    def __getitem__(self, i):
        return Points(*(getattr(self, f)[i] for f in Points.__slots__))

    @staticmethod
    def join(items):
        items = list(items)
        if not items:
            return Points(np.empty((0, 2)), np.empty((0, 2)), np.empty(0), np.empty(0), np.empty(0))
        return Points(*(np.concatenate([getattr(p, f) for p in items]) for f in Points.__slots__))

    @staticmethod
    def values(xy, nu, size=0.):
        n = len(xy)
        return Points(xy, nu, np.ones(n), np.zeros(n), np.broadcast_to(size, n).astype(float))

    @staticmethod
    def slopes(xy, nu, scale, size=0.):
        n = len(xy)
        return Points(xy, nu, np.zeros(n), np.full(n, float(scale)), np.broadcast_to(size, n).astype(float))


def coupling(green, p, q):
    """Matrix of functionals ``p`` applied to unit equivalent sources ``q``."""
    dx = p.xy[:, 0, None]-q.xy[None, :, 0]
    dy = p.xy[:, 1, None]-q.xy[None, :, 1]
    r = np.hypot(dx, dy)
    widest = max(p.size.max(initial=0), q.size.max(initial=0))
    delta = np.maximum(p.size[:, None], q.size[None]) if r.size and r.min() < widest else None
    bp, bq = np.flatnonzero(p.b), np.flatnonzero(q.b)
    if not len(bp) and not len(bq):
        g, _, _ = green(r, delta, False)
        return g if np.all(p.a == 1) and np.all(q.a == 1) else g*p.a[:, None]*q.a[None]
    g, a1, a2 = green(r, delta)
    out = g*p.a[:, None]*q.a[None]
    if len(bp):
        cp = dx[bp]*p.nu[bp, 0, None]+dy[bp]*p.nu[bp, 1, None]
        out[bp] += a1[bp]*cp*p.b[bp, None]*q.a[None]
    if len(bq):
        cq = dx[:, bq]*q.nu[bq, 0]+dy[:, bq]*q.nu[bq, 1]
        out[:, bq] -= a1[:, bq]*cq*p.a[:, None]*q.b[bq]
    if len(bp) and len(bq):
        i = np.ix_(bp, bq)
        out[i] -= (a2[i]*cp[:, bq]*cq[bp]+a1[i]*(p.nu[bp] @ q.nu[bq].T))*p.b[bp, None]*q.b[bq]
    return out


def eliminate(g, h):
    """Equations ``g x + h y = 0`` without ``x``: the scaled remaining rows of ``h``."""
    n = g.shape[1]
    lu, swaps = la.lu_factor(g, overwrite_a=True, check_finite=False)
    for i, j in enumerate(swaps):
        if i != j:
            h[[i, j]] = h[[j, i]]
    top = la.solve_triangular(lu[:n], h[:n], lower=True, unit_diagonal=True, overwrite_b=True, check_finite=False)
    rest = h[n:]-lu[n:] @ top
    size = np.abs(rest).max(1, initial=0)
    return rest/np.where(size > 0, size, 1)[:, None]


def block(green, p, z, slopes, dipoles):
    """Kernels between plain points: value/slope receivers x monopole/dipole sources.

    (value of monopole, value of dipole, slope of monopole, slope of dipole);
    what is not requested is None. Slopes and dipoles follow the point normals.
    """
    dx = p.xy[:, 0, None]-z.xy[None, :, 0]
    dy = p.xy[:, 1, None]-z.xy[None, :, 1]
    r = np.hypot(dx, dy)
    widest = max(p.size.max(initial=0), z.size.max(initial=0))
    delta = np.maximum(p.size[:, None], z.size[None]) if r.size and r.min() < widest else None
    if not slopes and not dipoles:
        return green(r, delta, False)[0], None, None, None
    g, a1, a2 = green(r, delta)
    cp = dx*p.nu[:, 0, None]+dy*p.nu[:, 1, None] if slopes else None
    cz = dx*z.nu[None, :, 0]+dy*z.nu[None, :, 1] if dipoles else None
    both = -(a2*(cp*cz)+a1*(p.nu @ z.nu.T)) if slopes and dipoles else None
    return g, -a1*cz if dipoles else None, a1*cp if slopes else None, both


class Tree:
    """Median bisection of the distinct unknown locations along the longer side."""
    def __init__(self, xy, leaf):
        n = len(xy)
        _, first, inverse = np.unique(np.round(xy/max(np.ptp(xy, axis=0).max(), 1e-300)*1e12), axis=0,
                                      return_index=True, return_inverse=True)
        inverse = inverse.ravel()
        points = xy[first]
        self.order = np.empty(n, int)
        members = np.argsort(inverse, kind='stable')
        ptr = np.r_[0, np.cumsum(np.bincount(inverse))]
        self.start, self.stop, self.left, self.right, self.level, self.parent = [], [], [], [], [], []
        pending = [(np.arange(len(points)), 0, 0, -1, 0)]
        while pending:
            ids, start, level, parent, side = pending.pop()
            index = len(self.start)
            size = int((ptr[ids+1]-ptr[ids]).sum())
            self.start.append(start); self.stop.append(start+size)
            self.left.append(-1); self.right.append(-1); self.level.append(level); self.parent.append(parent)
            if parent >= 0:
                (self.right if side else self.left)[parent] = index
            if len(ids) > leaf:
                p = points[ids]
                axis = int(np.argmax(np.ptp(p, axis=0)))
                by = ids[np.argsort(p[:, axis], kind='stable')]
                half = len(by)//2
                a, b = by[:half], by[half:]
                sa = int((ptr[a+1]-ptr[a]).sum())
                pending.append((b, start+sa, level+1, index, 1))
                pending.append((a, start, level+1, index, 0))
            else:
                self.order[start:start+size] = np.concatenate([members[ptr[i]:ptr[i+1]] for i in ids])
        for name in ('start', 'stop', 'left', 'right', 'level', 'parent'):
            setattr(self, name, np.asarray(getattr(self, name)))

    def __len__(self):
        return len(self.start)

    def members(self, c):
        return self.order[self.start[c]:self.stop[c]]


def circle_count(k, radius, rho, tol):
    """Sources on a circle ``rho`` that span fields inside ``radius`` to ``tol``."""
    x = abs(k)*radius
    modes = x+3*(x+1)**(1/3.)*max(1., math.log10(1/tol)/3)**(2/3.)+math.log(1/tol)/math.log(rho/radius)
    return int(2*modes)+8


class Leaves:
    """Work shared by the leaves: element incidence of every medium."""
    def __init__(self, solver):
        s, self.uses, self.used, self.kd = solver, [], [], []
        for index in range(len(s.media[0])):
            dof, elem = [], []
            for media in s.media:
                for f in (media[index].row, media[index].col):
                    dof.append(np.repeat(np.arange(s.n), np.diff(f['ptr']))); elem.append(f['elem'])
            dof, elem = np.concatenate(dof), np.concatenate(elem)
            pair = np.unique(dof*len(s.panels.length)+elem)
            dof, elem = np.divmod(pair, len(s.panels.length))
            first = np.r_[0, np.cumsum(np.bincount(dof, minlength=s.n))]
            by = np.argsort(elem, kind='stable')
            back = np.r_[0, np.cumsum(np.bincount(elem, minlength=len(s.panels.length)))]
            used = np.unique(elem)
            self.uses.append((first, elem, back, dof[by]))
            self.used.append(used)
            self.kd.append(cKDTree(s.panels.xy[used].mean(1)))


def _gather(ptr, items, which):
    count = ptr[which+1]-ptr[which]
    at = np.repeat(ptr[which]-np.r_[0, np.cumsum(count)[:-1]], count)+np.arange(count.sum())
    return items[at], np.repeat(np.arange(len(which)), count)


class SkeletonSolver:
    """Monostatic fields of all polarizations of one oracle (see the module text).

    ``tol``   residual allowed in an interpolated field, relative to a unit source
    ``leaf``  distinct unknown locations per leaf; ``order`` Gauss points per panel
    ``near``  panels closer than this many lengths use true Galerkin coefficients
    ``top``   clusters joined by the final dense system
    """
    ALPHA = 1.7

    def __init__(self, oracle, xy, angles, tol=1e-7, leaf=128, order=5, near=1.5, top=2,
                 dtype=complex, workers=1, checkpoint=None):
        self.checkpoint = checkpoint or (lambda: None)
        self.oracle, self.sources = oracle, list(getattr(oracle, 'oracles', [oracle]))
        self.n, self.tol, self.top, self.workers = oracle.n, tol, top, workers
        self.dtype = np.dtype(dtype)
        self.angles = np.asarray(angles, float)
        described = [media_of(o) for o in self.sources]
        self.media = [d[0] for d in described]
        waves = [m.k for m in self.media[0]]
        if any([m.k for m in media] != waves for media in self.media):
            raise Unsupported('polarizations use different media')
        self.panels = Panels(self.sources[0].mesh, order)
        self.xy = np.asarray(xy, float)
        self.tree = Tree(self.xy, leaf)
        span = float(np.hypot(*np.ptp(self.panels.xy.reshape(-1, 2), axis=0)))+2*self.panels.length.max()
        # Test circles of large clusters reach outside the scene.
        greens = {k: Green(k, 3.5*span) for k in dict.fromkeys(waves)}
        self.green = [greens[k] for k in waves]
        # Core distances on a geometric grid, never above the exact-coefficient distance.
        h = self.panels.length
        self.core = near*h.max()*2.**(np.floor(4*np.log2(h/h.max())+1e-9)/4)
        self.slopes = [any(np.any(f['b'] != 0) for media in self.media for f in (media[m].row, media[m].col))
                       for m in range(len(waves))]
        self._near_pairs(near)
        self.leaves = Leaves(self)
        tree, count = self.tree, len(self.tree)
        self.centre, self.radius = np.zeros((count, 2)), np.zeros(count)
        for c in range(count):
            q = self.xy[tree.members(c)]
            lo, hi = q.min(0), q.max(0)
            self.centre[c] = (lo+hi)/2
            self.radius[c] = np.hypot(*(q-self.centre[c]).T).max()+h.max()
        self.points = [[None]*count for _ in waves]
        self.ports, self.near, self.relation = [None]*count, {}, {}
        # Units of the near ports: residuals of a row, amplitudes of an unknown.
        self.unit = [np.ones((2, self.n)) for _ in self.sources]
        self.stats = dict(near_coefficients=0, ports={}, final=0, seconds={})

    # ---- near coupling ----------------------------------------------------
    def _near_pairs(self, near):
        """Unknown pairs in different leaves whose panels are closer than ``near`` lengths."""
        p, tree = self.panels, self.tree
        ne = len(p.length)
        centre = (p.p0+p.p1)/2
        kd = cKDTree(centre)
        reach = (.5+near)*p.length+.5*p.length.max()
        lists = kd.query_ball_point(centre, reach)
        a = np.repeat(np.arange(ne), [len(x) for x in lists])
        b = np.concatenate([np.asarray(x, int) for x in lists])
        keep = _segment_distance(p.p0[a], p.p1[a], p.p0[b], p.p1[b]) < near*np.maximum(p.length[a], p.length[b])
        a, b = a[keep], b[keep]
        a, b = np.r_[a, b], np.r_[b, a]
        # Panels -> unknowns, over every medium (a coating couples its faces).
        from scipy.sparse import coo_matrix
        touch = []
        for media in self.media:
            for m in media:
                for f in (m.row, m.col):
                    dof = np.repeat(np.arange(self.n), np.diff(f['ptr']))
                    touch.append((dof, f['elem']))
        dof, elem = (np.concatenate(x) for x in zip(*touch))
        t = coo_matrix((np.ones(len(dof)), (dof, elem)), shape=(self.n, ne)).tocsr()
        t.data[:] = 1
        e = coo_matrix((np.ones(len(a)), (a, b)), shape=(ne, ne)).tocsr()
        pairs = (t @ e @ t.T).tocoo()
        leaf_of = np.empty(self.n, int)
        for c in np.flatnonzero(tree.left < 0):
            leaf_of[tree.members(c)] = c
        keep = leaf_of[pairs.row] != leaf_of[pairs.col]
        i, j = pairs.row[keep], pairs.col[keep]
        by = np.argsort(i, kind='stable')
        self.near_i, self.near_j = i[by], j[by]
        self.near_ptr = np.r_[0, np.cumsum(np.bincount(self.near_i, minlength=self.n))]
        self.position = np.empty(self.n, int); self.position[tree.order] = np.arange(self.n)
        self.leaf_of = leaf_of

    def partners(self, dofs):
        """Near partners of ``dofs`` (concatenated) and the owner index of each."""
        count = self.near_ptr[dofs+1]-self.near_ptr[dofs]
        total = int(count.sum())
        at = np.repeat(self.near_ptr[dofs]-np.r_[0, np.cumsum(count)[:-1]], count)+np.arange(total)
        return self.near_j[at], np.repeat(np.arange(len(dofs)), count)

    def _ports(self, c, candidates):
        start, stop = self.tree.start[c], self.tree.stop[c]
        partner, owner = self.partners(candidates)
        where = self.position[partner]
        return candidates[np.unique(owner[(where < start) | (where >= stop)])]

    # ---- interpolation ------------------------------------------------------
    def _beyond(self, m, c, rho):
        """Sources beyond ``rho``: a circle of them, or just the requested plane waves."""
        k, r, used = self.media[0][m].k, self.radius[c], self.leaves.used[m]
        if -k.imag*(rho-r) > math.log(1/self.tol)+3:
            return None, None
        scene = np.hypot(*(self.panels.xy[used].reshape(-1, 2)-self.centre[c]).T).max() > rho
        incident = any(media[m].incident or media[m].radiates for media in self.media)
        if not scene and not incident:
            return None, None
        count = circle_count(k, r, rho, self.tol)
        if not scene and len(self.angles) < count:
            return None, self.angles
        t = 2*np.pi*np.arange(count)/count
        d = np.stack([np.cos(t), np.sin(t)], 1)
        return Points.values(self.centre[c]+rho*d, d), None

    def waves(self, m, p, angles):
        """Plane waves exp(jk d.x) under the functionals ``p``."""
        t = np.deg2rad(angles)
        d = np.stack([np.cos(t), np.sin(t)])
        k = self.media[0][m].k
        return np.exp(1j*k*(p.xy @ d))*(p.a[:, None]+1j*k*p.b[:, None]*(p.nu @ d))

    def _skeleton(self, b):
        """Pivoted QR of the test responses ``b`` (rows: candidate functionals).

        Returns the chosen rows and L with ``x ~ (x @ L) @ b[rows]`` for the
        responses ``x`` of any other functional of the same field.
        """
        q, r, piv = la.qr(b.T, mode='economic', pivoting=True, overwrite_a=True, check_finite=False)
        rank = int(np.count_nonzero(np.abs(np.diag(r)) > .25*self.tol))
        lift = la.solve_triangular(r[:rank, :rank], q[:, :rank].conj().T, check_finite=False).T
        return piv[:rank], lift

    def _leaf_points(self, m, c, dofs):
        """Skeleton points of a leaf and the interpolated panel moments."""
        panels, (first, elems, back, dof) = self.panels, self.leaves.uses[m]
        own = np.unique(_gather(first, elems, dofs)[0])
        if not len(own):
            return None
        inside = np.zeros(self.n, bool); inside[dofs] = True
        rho = self.ALPHA*self.radius[c]
        near = self.leaves.used[m][self.leaves.kd[m].query_ball_point(self.centre[c], rho+panels.length.max())]
        # Panels that some unknown outside radiates from or observes with.
        users, owner = _gather(back, dof, near)
        near = near[np.unique(owner[~inside[users]])]
        scale, q = 1/abs(self.media[0][m].k), panels.order
        rows = self._gauss(own)
        close = np.ones(len(own), bool)
        tests = []
        if len(near):
            centres = panels.xy.mean(1)
            gap = cKDTree(centres[own]).query(centres[near])[0]-.5*panels.length[near]
            fine = gap < 3.5*panels.length[near]
            tests.append(self._gauss(near[fine]))
            if not fine.all():
                tests.append(self._gauss(near[~fine], (1, q-2)))
            back_gap = cKDTree(centres[near]).query(centres[own])[0]-.5*panels.length[own]
            close = back_gap < 3.5*panels.length[own]
        circle, waves = self._beyond(m, c, rho)
        slopes = self.slopes[m]
        u, un = [], []
        if tests:
            z = Points.join(tests)
            v = block(self.green[m], rows, z, slopes, slopes)
            u += [v[0]]+([v[1]*scale] if slopes else [])
            if slopes:
                un += [v[2]*scale, v[3]*scale**2]
        if circle is not None:
            v = block(self.green[m], rows, circle, slopes, False)
            u.append(v[0])
            if slopes:
                un.append(v[2]*scale)
        if waves is not None:
            u.append(.25*self.waves(m, rows, waves))
            if slopes:
                un.append(.25*scale*self.waves(m, Points(rows.xy, rows.nu, rows.b, rows.a, rows.size), waves))
        if not u:
            return None
        u = np.hstack(u)
        un = np.hstack(un) if slopes else None
        # Candidates: every Gauss point beside other panels, two values and a slope elsewhere.
        keep_u, keep_n = np.tile(close[:, None], (1, q)), np.tile(close[:, None], (1, q))
        keep_u[:, [1, q-2]] = True; keep_n[:, q//2] = True
        keep_u, keep_n = np.flatnonzero(keep_u), np.flatnonzero(keep_n) if slopes else np.empty(0, int)
        rank_rows, lift = self._skeleton(np.vstack([u[keep_u], un[keep_n]]) if slopes else u[keep_u])
        order = np.argsort(rank_rows)
        rank_rows, lift = rank_rows[order], lift[:, order]
        value = rank_rows < len(keep_u)
        both = Points.join([rows[keep_u[rank_rows[value]]],
                            Points.slopes(rows.xy, rows.nu, scale, rows.size)[keep_n[rank_rows[~value]-len(keep_u)]]])

        def moments(x):
            # element x basis x test, then onto the skeleton
            nl = panels.weight.shape[1]
            t = np.matmul(panels.weight.T, x.reshape(len(own), q, -1))*panels.length[own][:, None, None]
            return (t.reshape(len(own)*nl, -1) @ lift).reshape(len(own), nl, -1)
        return both, own, moments(u), moments(un)/scale if slopes else None

    def _gauss(self, elements, pick=None):
        p = self.panels
        pick = np.arange(p.order) if pick is None else np.asarray(pick)
        return Points.values(p.xy[elements][:, pick].reshape(-1, 2), np.repeat(p.normal[elements], len(pick), 0),
                             np.repeat(self.core[elements], len(pick)))

    # ---- leaves ---------------------------------------------------------------
    def _coefficients(self, rows, cols):
        if len(self.sources) > 1:
            return [x[0] for x in self.oracle.get_with_error(rows, cols)]
        return [self.oracle.get(rows, cols)]

    def _leaf(self, c):
        dofs = np.sort(self.tree.members(c))
        self.ports[c] = ports = self._ports(c, dofs)
        partner, owner = self.partners(dofs)
        away = self.leaf_of[partner] != c
        partner, owner = partner[away], owner[away]
        outside = np.unique(partner)
        cols = np.r_[dofs, outside]
        by = np.argsort(cols)
        true = []
        for x in self._coefficients(dofs, cols[by]):
            b = np.empty(x.shape, complex); b[:, by] = x
            true.append(b)
        self.stats['near_coefficients'] += len(dofs)*len(cols)
        at = np.searchsorted(dofs, ports)
        if len(outside):
            # True minus Gauss-point coupling of the near pairs across the boundary.
            keep = np.zeros((len(dofs), len(outside)), bool)
            keep[owner, np.searchsorted(outside, partner)] = True
            corrections = []
            for index, b in enumerate(true):
                e = b[at, len(dofs):]-self._separated(index, ports, outside)
                corrections.append(np.where(keep[at], e, 0))
            self.near[c] = (ports, outside, corrections)
        skeleton = [self._leaf_points(m, c, dofs) for m in range(len(self.points))]
        for m, x in enumerate(skeleton):
            self.points[m][c] = Points.join([]) if x is None else x[0]
        off = np.r_[0, np.cumsum(self.sizes(c))]
        result = []
        for index, b in enumerate(true):
            u, v = np.zeros((len(dofs), off[-1]), complex), np.zeros((len(dofs), off[-1]), complex)
            for m, x in enumerate(skeleton):
                if x is None or not len(x[0]):
                    continue
                _, own, mu, mn = x
                for f, target in ((self.media[index][m].row, u), (self.media[index][m].col, v)):
                    entry, row = _gather(f['ptr'], np.arange(len(f['elem'])), dofs)
                    if len(entry):
                        e, l = np.searchsorted(own, f['elem'][entry]), f['local'][entry]
                        part = f['a'][entry][:, None]*mu[e, l]
                        if mn is not None:
                            part = part+f['b'][entry][:, None]*mn[e, l]
                        np.add.at(target[:, off[m]:off[m+1]], row, part)
            # D x + U f = 0 and V^T x = q, in units that make every entry of order one.
            n, r, i = len(dofs), off[-1], np.arange(len(ports))
            d = b[:, :n]
            row = np.abs(d).max(1)
            d = d/row[:, None]
            col = np.abs(d).max(0)
            self.unit[index][:, dofs] = row, col
            u /= row[:, None]; v /= col[:, None]
            u[at, off[-2]+i] = 1
            v[at, off[-2]+i] = 1
            g, h = np.zeros((n+r, n), complex, order='F'), np.zeros((n+r, 2*r), complex, order='F')
            g[:n], g[n:] = d/col, v.T
            h[:n, r:] = u
            h[n+np.arange(r), np.arange(r)] = -1
            result.append(eliminate(g, h).astype(self.dtype))
        self.relation[c] = result

    def _separated(self, index, rows, cols):
        """Gauss-point coupling of single coefficients, all media."""
        out = np.zeros((len(rows), len(cols)), complex)
        for m, medium in enumerate(self.media[index]):
            er, ra, rb = self.panels.moments(medium.row, rows)
            ec, ca, cb = self.panels.moments(medium.col, cols)
            if len(er) and len(ec):
                g = block(self.green[m], self._gauss(er), self._gauss(ec), True, True)
                for left, kernels in ((ra, g[:2]), (rb, g[2:])):
                    for right, kernel in zip((ca, cb), kernels):
                        if left is not None and right is not None:
                            out += left @ kernel @ right.T
        return out

    # ---- parents ----------------------------------------------------------------
    def sizes(self, c):
        return [len(p[c]) for p in self.points]+[len(self.ports[c])]

    def _parent_points(self, m, c, scene, owner):
        tree = self.tree
        both = Points.join([self.points[m][tree.left[c]], self.points[m][tree.right[c]]])
        if not len(both):
            return both, np.zeros((0, 0)), np.empty(0, int)
        rho = self.ALPHA*self.radius[c]
        close = ((owner < tree.start[c]) | (owner >= tree.stop[c])) & (np.hypot(*(scene.xy-self.centre[c]).T) < rho)
        circle, waves = self._beyond(m, c, rho)
        parts = []
        tests = Points.join(([scene[close]] if close.any() else [])+([circle] if circle is not None else []))
        if len(tests):
            parts.append(coupling(self.green[m], both, tests))
        if waves is not None:
            parts.append(.25*self.waves(m, both, waves))
        if not parts:
            return both[:0], np.zeros((len(both), 0)), np.empty(0, int)
        b = np.hstack(parts)
        rows, lift = self._skeleton(b.copy())
        order = np.argsort(rows)
        rows, p = rows[order], b @ lift[:, order]
        p[rows] = np.eye(len(rows))
        return both[rows], p, rows

    def _parent(self, c, scenes, owners):
        tree = self.tree
        a, b = tree.left[c], tree.right[c]
        built = [self._parent_points(m, c, scenes[m], owners[m]) for m in range(len(self.points))]
        ports = self._ports(c, np.r_[self.ports[a], self.ports[b]])
        sa, sb = self.sizes(a), self.sizes(b)
        sc = [len(x[0]) for x in built]+[len(ports)]
        oa, ob, oc = np.r_[0, np.cumsum(sa)], np.r_[0, np.cumsum(sb)], np.r_[0, np.cumsum(sc)]
        na, n, r = oa[-1], oa[-1]+ob[-1], oc[-1]
        # Transfer T: children ports (a, then b) x ports of c. It holds the
        # identity on the ports ``kept``; the others are ``surplus``.
        t, kept = np.zeros((n, r), complex), np.empty(r, int)
        for m, (_, p, rows) in enumerate(built):
            place = np.r_[np.arange(oa[m], oa[m+1]), na+np.arange(ob[m], ob[m+1])]
            t[place, oc[m]:oc[m+1]] = p
            kept[oc[m]:oc[m+1]] = place[rows]
        where = np.full(self.n, -1)
        where[self.ports[a]] = np.arange(oa[-2], oa[-1]); where[self.ports[b]] = na+np.arange(ob[-2], ob[-1])
        kept[oc[-2]:] = where[ports]
        t[kept[oc[-2]:], np.arange(oc[-2], r)] = 1
        surplus = np.ones(n, bool); surplus[kept] = False
        surplus = np.flatnonzero(surplus)
        t = t.astype(self.dtype)
        plain = self._between(a, b)
        result = []
        for index in range(len(self.sources)):
            x, y = self.relation[a][index], self.relation[b][index]
            kab, kba = self._near_blocks(index, a, b, plain)
            nb = n-na
            w = np.empty((n, n), self.dtype, order='F')
            w[:na, :na], w[:na, na:] = x[:, :na], x[:, na:] @ kab
            w[na:, :na], w[na:, na:] = y[:, nb:] @ kba, y[:, :nb]
            h = np.empty((n, 2*r), self.dtype, order='F')
            h[:, :r] = w[:, kept]
            h[:na, r:], h[na:, r:] = x[:, na:] @ t[:na], y[:, nb:] @ t[na:]
            # q_kept = q_c - P^T q_surplus
            g = np.asfortranarray(w[:, surplus]-h[:, :r] @ t[surplus].T)
            del w
            result.append(eliminate(g, h))
        return c, [x[0] for x in built], ports, result

    def _between(self, a, b):
        """Skeleton points of cluster a observing those of cluster b."""
        sa, sb = self.sizes(a), self.sizes(b)
        oa, ob = np.r_[0, np.cumsum(sa)], np.r_[0, np.cumsum(sb)]
        k = np.zeros((oa[-1], ob[-1]), complex)
        for m in range(len(self.points)):
            if sa[m] and sb[m]:
                k[oa[m]:oa[m+1], ob[m]:ob[m+1]] = coupling(self.green[m], self.points[m][a], self.points[m][b])
        return k

    def _near_blocks(self, index, a, b, plain):
        """(K_ab, K_ba): the point coupling is symmetric, near corrections are not."""
        ab, ba = plain.astype(self.dtype), plain.T.astype(self.dtype)
        for out, r, c in ((ab, a, b), (ba, b, a)):
            rows, cols = self.ports[r], self.ports[c]
            if len(rows) and len(cols):
                corner = np.zeros((len(rows), len(cols)), complex)
                where = np.full(self.n, -1); where[cols] = np.arange(len(cols))
                leaves = self.leaf_of[rows]
                for leaf in np.unique(leaves):
                    if leaf in self.near:
                        ports, outside, e = self.near[leaf]
                        j, i = where[outside], np.flatnonzero(leaves == leaf)
                        if (j >= 0).any():
                            by = np.argsort(ports)
                            at = by[np.searchsorted(ports[by], rows[i])]
                            corner[np.ix_(i, j[j >= 0])] = e[index][np.ix_(at, j >= 0)]
                corner /= self.unit[index][0, rows][:, None]*self.unit[index][1, cols]
                out[len(out)-len(rows):, out.shape[1]-len(cols):] = corner
        return ab, ba

    # ---- driver -----------------------------------------------------------------
    def _cut(self):
        """Clusters joined by the final dense system: the first level with ``top`` of them."""
        tree, cut = self.tree, [0]
        while len(cut) < self.top and any(tree.left[c] >= 0 for c in cut):
            cut = [x for c in cut for x in ((tree.left[c], tree.right[c]) if tree.left[c] >= 0 else (c,))]
        return cut

    def _each(self, task, items):
        """Run tasks; small clusters on a thread pool with one BLAS thread each."""
        self.checkpoint()
        if self.workers < 2 or len(items) < 2*self.workers:
            for x in items:
                yield task(x)
                self.checkpoint()
            return
        with single_thread_blas(), ThreadPoolExecutor(self.workers, thread_name_prefix='ghost-skeleton') as pool:
            for x in pool.map(task, items):
                yield x
                self.checkpoint()

    def reduce(self):
        """Eliminate everything below the cut; ``relation`` keeps the clusters of the cut."""
        tree, clock = self.tree, time.perf_counter()
        cut = self._cut()
        active, stack = [], list(cut)
        while stack:
            c = stack.pop(); active.append(c)
            if tree.left[c] >= 0:
                stack += [tree.left[c], tree.right[c]]
        active = np.sort(active)
        leaf = tree.left[active] < 0
        for _ in self._each(self._leaf, list(active[leaf])):
            pass
        self.stats['ports']['leaf'] = float(np.mean([sum(self.sizes(c)) for c in active[leaf]]))
        self.stats['seconds']['leaf'] = time.perf_counter()-clock
        for level in range(int(tree.level[active].max())-1, -1, -1):
            parents = list(active[(tree.level[active] == level) & ~leaf])
            if not parents:
                continue
            clock = time.perf_counter()
            # The scene as this level sees it: every cluster one level down.
            frontier = active[(tree.level[active] == level+1) | (leaf & (tree.level[active] <= level))]
            owners = [np.concatenate([np.full(len(p[d]), tree.start[d]) for d in frontier]) for p in self.points]
            scenes = [Points.join([p[d] for d in frontier]) for p in self.points]
            for c, points, ports, result in self._each(lambda c: self._parent(c, scenes, owners), parents):
                for m, p in enumerate(points):
                    self.points[m][c] = p
                self.ports[c], self.relation[c] = ports, result
                del self.relation[tree.left[c]], self.relation[tree.right[c]]
            self.stats['ports'][level] = float(np.mean([sum(self.sizes(c)) for c in parents]))
            self.stats['seconds'][level] = time.perf_counter()-clock
        return cut

    def solve(self, receive=None):
        """Amplitudes [polarization, angle], or [polarization, angle, receiver]."""
        cut = self.reduce()
        clock = time.perf_counter()
        off = np.r_[0, np.cumsum([sum(self.sizes(c)) for c in cut])]
        n, count = int(off[-1]), len(self.angles)
        self.stats['final'] = n
        observe = self.angles if receive is None else np.asarray(receive, float)
        plain = {(i, j): self._between(cut[i], cut[j]) for i in range(len(cut)) for j in range(i+1, len(cut))}
        out = []
        for index, media in enumerate(self.media):
            phi, psi = np.zeros((n, count), complex), np.zeros((n, len(observe)), complex)
            w, rhs = np.zeros((n, n), self.dtype, order='F'), np.empty((n, count), self.dtype, order='F')
            for i, a in enumerate(cut):
                at = off[i]
                for m, medium in enumerate(media):
                    p = self.points[m][a]
                    if len(p) and medium.incident:
                        phi[at:at+len(p)] = self.waves(m, p, self.angles)
                    if len(p) and medium.radiates:
                        psi[at:at+len(p)] = self.waves(m, p, observe)
                    at += len(p)
            for (i, j), k in plain.items():
                kij, kji = self._near_blocks(index, cut[i], cut[j], k)
                ni, nj = off[i+1]-off[i], off[j+1]-off[j]
                w[off[i]:off[i+1], off[j]:off[j+1]] = self.relation[cut[i]][index][:, ni:] @ kij
                w[off[j]:off[j+1], off[i]:off[i+1]] = self.relation[cut[j]][index][:, nj:] @ kji
            for i, a in enumerate(cut):
                part, x = slice(off[i], off[i+1]), self.relation[a][index]
                w[part, part] = x[:, :len(x)]
                rhs[part] = -(x[:, len(x):] @ phi[part].astype(self.dtype))
                self.relation[a][index] = x = None
            self.checkpoint()
            q = la.solve(w, rhs, overwrite_a=True, overwrite_b=True, check_finite=False)
            out.append(np.einsum('pa,pa->a', psi, q) if receive is None else q.T @ psi)
        self.stats['seconds']['final'] = time.perf_counter()-clock
        return np.asarray(out)


def _segment_distance(a0, a1, b0, b1):
    """Smallest distance between straight panels (zero if they cross)."""
    def point(p, s0, s1):
        d = s1-s0
        t = np.clip(np.einsum('ij,ij->i', p-s0, d)/np.maximum(np.einsum('ij,ij->i', d, d), 1e-300), 0, 1)
        return np.hypot(*(p-s0-t[:, None]*d).T)
    d = np.min([point(a0, b0, b1), point(a1, b0, b1), point(b0, a0, a1), point(b1, a0, a1)], axis=0)

    def side(p, q, r):
        return (q[:, 0]-p[:, 0])*(r[:, 1]-p[:, 1])-(q[:, 1]-p[:, 1])*(r[:, 0]-p[:, 0])
    cross = (side(a0, a1, b0)*side(a0, a1, b1) < 0) & (side(b0, b1, a0)*side(b0, b1, a1) < 0)
    return np.where(cross, 0., d)
