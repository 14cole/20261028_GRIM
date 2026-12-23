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
coefficients. Only these, the leaf blocks and the couplings of a few sampled
unknowns (``Estimate``) are ever assembled.

The plane wave and the far-field functional are a field and a source of the
exterior medium, so they are known at the skeleton points too. Monostatic
amplitudes follow at the top of the tree without a downward pass, right-hand
sides or densities. A cluster needs nothing from other clusters but the mesh:
the tests that choose its points are sources on a circle around it and on the
panels inside that circle, thinned with their distance. The tree is therefore
eliminated depth first: one path of relations per thread is in memory, and a
few finished subtrees that wait for the merges above them.
"""
import contextlib
import contextvars
import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import scipy.linalg as la
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
from ghost_backend.execution.options import cpu_allocation_scope, single_thread_blas
from ghost_backend.compressed.skeleton_functionals import media_of, Panels, Unsupported


CORE_ORDER = 10
GAIN = (2+math.sqrt(5))**2      # of one more Gauss point, for panels one length apart
TINY = .02          # |k| x radius below which a body must fit into one leaf


class Green:
    """Radial functions of G = (j/4) H0(k r), with a smooth core below a given distance.

    ``g`` is the kernel, ``a1 = G'/r`` and ``a2 = (G''-G'/r)/r**2`` its derivatives
    with respect to r**2/2. Below ``delta`` they come from the Taylor polynomial
    of G in r**2 about delta**2. Pairs that close use true coefficients anyway;
    the core only has to be the same smooth function everywhere, so that the
    interpolation of a cluster never has to resolve a neighbour's singularity.
    """
    def __init__(self, k, reach):
        from ghost_backend.twod.assembly.kernels import KernelTable, Rejected, table_reach
        self.k = complex(k)
        self.decay = 700./max(-self.k.imag, 1e-300)
        self.upper = min(1.001*reach, 290./max(-self.k.imag, 1e-300), table_reach(k))
        self.table = None
        for degree in (12, 16):
            try:
                self.table = KernelTable(self.k, self.upper, degree=degree)
                break
            except Rejected:
                pass
        self.cores = {}

    def _far(self, r, both):
        gone = (r > self.decay) | (r <= 0)
        x = np.where(gone, .5*self.upper, r)
        if self.table is None:
            g, h = self._hankel(x, both)
        else:
            beyond = np.flatnonzero((x > self.upper).ravel())
            v = self.table.evaluate(np.where(x > self.upper, .5*self.upper, x) if len(beyond) else x, -1 if both else 0)
            # Contiguous copies: ravel() must be a view for the partial updates below and in __call__.
            g, h = (v[..., 0].copy(), v[..., 1].copy()) if both else (v, None)
            if len(beyond):
                far = self._hankel(x.ravel()[beyond], both)
                g.ravel()[beyond] = far[0]
                if both:
                    h.ravel()[beyond] = far[1]
        gone = r > self.decay
        if gone.any():
            g[gone] = 0
            if both:
                h[gone] = 0
        return g, h

    def _hankel(self, r, both):
        """(G, -dG/dr): SciPy near the source, the Hankel expansion from |k| r = 100."""
        from scipy.special import hankel2
        z = self.k*r
        if z.size and abs(self.k)*r.min() > 100:
            w = 1j/(8*z)
            wave = np.sqrt(2/np.pi/z)*np.exp(-1j*(z-np.pi/4))
            out = []
            for nu in (0, 1) if both else (0,):
                # sum of a_m(nu) w**m, a_m = a_(m-1) (4 nu**2-(2m-1)**2)/m, for H2: (-i)**m -> w has the sign
                c = [1.]
                for m in range(1, 9):
                    c.append(-c[-1]*(4*nu**2-(2*m-1)**2)/m)
                s = np.full(z.shape, c[-1], complex)
                for value in c[-2::-1]:
                    s = s*w+value
                out.append(wave*(1j)**nu*s)
            h0, h1 = out if both else (out[0], None)
        else:
            h0, h1 = hankel2(0, z), hankel2(1, z) if both else None
        return .25j*h0, .25j*self.k*h1 if both else None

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


CHUNK = 192
PIECE = 32
CLOSE = 3.5         # core lengths to other panels within which every Gauss point may become a skeleton point
FEW = lambda q: ([1, q-2], [q//2])      # points of the other panels: values, slopes
NEIGHBOUR = 120     # bytes that the search for close panels takes for each pair of the unknowns on them
SIGHT = 8.          # panel lengths within which the cost of a cut is counted
PROBES = 4          # random loads and sums of all unknowns
SEEN = 3.           # largest ratio of a norm over all unknowns to its sampled value taken for chance
ROUNDING = 1e-14    # of an interpolated value, relative to the sum of its terms
NOISE = 5*np.finfo(float).eps       # least rounding of a field, relative to |x| |z| (see Estimate)
WIDTH, FILL = .9, .7


def coupling(green, p, q):
    """Matrix of functionals ``p`` applied to unit equivalent sources ``q``."""
    if len(q) <= 1.5*CHUNK:
        return _coupling(green, p, q)
    out = np.empty((len(p), len(q)), complex, order='F')
    for start in range(0, len(q), CHUNK):
        part = slice(start, start+CHUNK)
        out[:, part] = _coupling(green, p, q[part])
    return out


def _coupling(green, p, q):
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


class Blocks:
    """A sparse matrix as sum of (rows, columns, block); no block stands for the identity.

    The media do not couple through the Green functions, so transfers and
    exchanges have one block per medium and one for the explicit unknowns.
    """
    def __init__(self, shape, items):
        self.shape, self.items = shape, [x for x in items if x[2] is None or x[2].size]

    def after(self, x):
        """x @ self"""
        out = np.zeros((len(x), self.shape[1]), complex, order='F')
        for rows, columns, b in self.items:
            out[:, columns] += x[:, rows] if b is None else x[:, rows] @ b
        return out

    @property
    def T(self):
        return Blocks(self.shape[::-1], [(c, r, None if b is None else b.T) for r, c, b in self.items])


def eliminate(g, h):
    """The relation among ``y`` that the equations ``g x + h y = 0`` leave.

    Its ``error`` is the backward error of the equations for one random solution.
    ``g`` and ``h`` are overwritten.

    The rows are scaled to one size first: between thin walls they differ by
    factors of thousands, and long rows would drown short ones in rounding.
    """
    n = g.shape[1]
    if not n:
        return Relation(h)
    size = np.zeros(len(g))
    for x in (g, h):
        for start in range(0, x.shape[1], CHUNK):
            np.maximum(size, np.abs(x[:, start:start+CHUNK]).max(1), out=size)
    size = np.exp2(-np.ceil(np.log2(np.where(size > 0, size, 1))))[:, None]
    g *= size
    h *= size
    random = np.random.default_rng(n)
    mix = random.standard_normal((2, len(g)))
    mixed = mix @ g, mix @ h
    lu, swaps = la.lu_factor(g, overwrite_a=True, check_finite=False)
    for i, j in enumerate(swaps):
        if i != j:
            h[[i, j]] = h[[j, i]]
    square, rest = np.asfortranarray(lu[:n]), np.asfortranarray(lu[n:])
    lu = g = None
    for start in range(0, h.shape[1], CHUNK):
        part = slice(start, start+CHUNK)
        h[:n, part] = la.solve_triangular(square, h[:n, part], lower=True, unit_diagonal=True, check_finite=False)
        h[n:, part] -= rest @ h[:n, part]
    rest = None
    relation = Relation(h[n:])
    y = relation.solution(random)
    x = la.solve_triangular(square, -(h[:n] @ y), check_finite=False)
    relation.error = backward_error((mixed[0], x), (mixed[1], y))
    return relation


def backward_error(*products):
    """Largest |sum a x| over the sum of |a| |x| of (a, x), by row of a and column of x."""
    total = sum(a @ x for a, x in products)
    size = sum(np.linalg.norm(a, axis=1)[:, None]*np.linalg.norm(x, axis=0) for a, x in products)
    return float((np.abs(total)/np.where(size > 0, size, 1)).max(initial=0))


class Relation:
    """``r y = 0`` with r x 2r coefficients, held in half their space.

    Partial pivoting on the transpose picks r of the variables y (a mixture of
    amplitudes q and fields f) to express by the others: [I X], X of moderate
    size. For y = (q, f) the choice "all q" would be the scattering matrix,
    which is huge near a resonance of the cluster.
    """
    error = 0.

    def __init__(self, r):
        n, r = len(r), np.asfortranarray(r.T)
        self.shape = n, len(r)
        lu, swaps = la.lu_factor(r, overwrite_a=True, check_finite=False)
        order = np.arange(len(lu))
        for i, j in enumerate(swaps):
            order[[i, j]] = order[[j, i]]
        self.solved, self.free = order[:n], order[n:]
        self.x = la.solve_triangular(lu[:n], lu[n:].T, trans='T', lower=True, unit_diagonal=True,
                                     overwrite_b=True, check_finite=False)

    def full(self):
        return np.hstack(self.halves())

    def halves(self):
        """Coefficients of the amplitudes q and of the fields f."""
        n, out = len(self.x), []
        for low in (0, n):
            part = np.zeros((n, n), self.x.dtype, order='F')
            row, held = np.flatnonzero((self.solved >= low) & (self.solved < low+n)), (self.free >= low) & (self.free < low+n)
            part[row, self.solved[row]-low] = 1
            part[:, self.free[held]-low] = self.x[:, held]
            out.append(part)
        return out

    def solution(self, random):
        """One random y (a column) that satisfies the relation."""
        y = np.empty((self.shape[1], 1), complex)
        y[self.free, 0] = random.standard_normal(len(self.free))+1j*random.standard_normal(len(self.free))
        y[self.solved] = -(self.x @ y[self.free])
        return y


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


NOWHERE = Points.values(np.zeros((PROBES, 2)), np.zeros((PROBES, 2)))       # they are carried like points of a medium


class Sketch:
    """Columns of a test matrix, or sparse random sign mixtures of them (norms kept on average)."""
    def __init__(self, total, width):
        self.exact = total <= 1.5*width
        self.matrix, self.filled, self.width = None, 0, total if self.exact else width
        # Tasks run on threads: every sketch owns a generator, seeded by its size.
        self.random = np.random.default_rng(total)

    def add(self, x):
        n = x.shape[1]
        if self.matrix is None:
            self.matrix = np.zeros((len(x), self.width), complex)
        if self.exact:
            self.matrix[:, self.filled:self.filled+n] = x
            self.filled += n
            return
        # Eight entries per source; repeated columns simply add up.
        mix = csr_matrix((self.random.choice([-1., 1.], 8*n)/math.sqrt(8),
                          self.random.integers(self.width, size=8*n), np.arange(0, 8*n+1, 8)), shape=(n, self.width))
        self.matrix += (mix.T @ x.T).T


def facing(centre, length, used):
    """Panel pairs within SIGHT lengths of the longer one that share a medium, and what it costs to separate them.

    The field that a contour receives from another at distance d(s) has a rank
    proportional to the integral of ds/d(s) (7 times that at 1e-10), and so to
    the sum of h_a h_b/d**2 over the pairs of panels. The same sum describes the
    two sides of a cut through one contour. The nearest pairs are enough to
    compare cuts.
    ``used`` holds a mask of the panels of every medium.
    """
    kd, found = cKDTree(centre), []
    for start in range(0, len(length), CHUNK):
        part = np.arange(start, min(start+CHUNK, len(length)))
        a, b = _within(kd, centre[part], SIGHT*length[part])
        a = part[a]
        keep = (length[b] < length[a]) | (length[b] == length[a]) & (b > a)
        a, b = a[keep], b[keep]
        common = np.zeros(len(a))
        for mask in used:
            common += mask[a] & mask[b]
        keep = common > 0
        a, b, common = a[keep], b[keep], common[keep]
        gap = np.maximum(np.hypot(*(centre[a]-centre[b]).T), .5*length[a])
        found.append((a, b, common*length[a]*length[b]/gap**2))
    return tuple(np.concatenate(x) for x in zip(*found))


def _within(kd, points, reach):
    """Index pairs (point, tree point) closer than ``reach`` of the point."""
    lists = kd.query_ball_point(points, reach)
    return np.repeat(np.arange(len(points)), [len(x) for x in lists]), np.concatenate([np.asarray(x, int) for x in lists])


class Tree:
    """Bisection of the distinct unknown locations by the cheapest straight cuts.

    ``places`` replaces the locations of bodies that must not be cut by one point
    each; a leaf still holds at most ``leaf`` true locations, or one such body.
    ``pairs`` are close unknowns and ``cost`` what separating each pair costs.
    A cut is the cheapest within ``SLACK`` of the median in any of ``WAYS``
    directions and along the principal axes of the cluster, longer extents first
    when the costs are similar. So clusters end neither inside a graded corner
    nor, where avoidable, across the faces of a coating or along two surfaces
    that face each other.
    """
    SLACK, PREFER, WAYS = .15, .25, 4

    def __init__(self, xy, leaf, pairs, cost, places=None):
        n = len(xy)

        def distinct(x):
            _, first, inverse = np.unique(np.round(x/max(np.ptp(x, axis=0).max(), 1e-300)*1e12), axis=0,
                                          return_index=True, return_inverse=True)
            return first, inverse.ravel().astype(np.int32)
        true = distinct(xy)[0]
        xy = xy if places is None else places
        first, inverse = distinct(xy)
        points, weight = xy[first], np.maximum(np.bincount(inverse[true], minlength=len(first)), 1)
        # Pairs at one place cost nothing: they cannot be separated.
        close = csr_matrix((np.asarray(cost, np.float32), (inverse[pairs[0]], inverse[pairs[1]])), shape=(len(points),)*2)
        rank = np.full(len(points), -1)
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
            if len(ids) > 1 and weight[ids].sum() > leaf:
                p = points[ids]
                spread = np.cov(p.T)
                main = .5*np.arctan2(2*spread[0, 1], spread[0, 0]-spread[1, 1])
                turn = np.r_[np.arange(self.WAYS)*np.pi/self.WAYS, main, main+np.pi/2]
                x, y = np.round(np.cos(turn), 12), np.round(np.sin(turn), 12)
                along, beside = np.outer(p[:, 0], x)+np.outer(p[:, 1], y), np.outer(p[:, 1], x)-np.outer(p[:, 0], y)
                extent, choices = np.ptp(along, axis=0), []
                for way in np.flatnonzero(extent > 0):
                    by = ids[np.lexsort((beside[:, way], along[:, way]))]
                    rank[by] = np.arange(len(by))
                    rows, partners = _gather(close.indptr, np.arange(close.nnz), by)[::-1]
                    other = rank[close.indices[partners]]
                    crossing = other > rows          # each pair once, both ends in this cluster
                    step = np.bincount(rows[crossing]+1, close.data[partners][crossing], len(by)+1)
                    step -= np.bincount(other[crossing]+1, close.data[partners][crossing], len(by)+1)
                    rank[by] = -1
                    before = np.cumsum(weight[by])
                    off = np.abs(before-before[-1]//2)[:-1]     # of a cut after each point but the last
                    slack = max(1, int(self.SLACK*before[-1]), off.min())
                    window = 1+np.flatnonzero(off <= slack)
                    price = np.cumsum(step)[window]
                    lowest = price.min()
                    price = price-lowest+1e-3*(1+lowest)*off[window-1]/slack
                    half = int(window[np.argmin(price)])
                    choices.append(((lowest+1)*(extent.max()/extent[way])**self.PREFER, by[:half], by[half:]))
                _, a, b = min(choices, key=lambda x: x[0])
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


def gauss_order(tol, degree):
    """Gauss points per panel that keep the coefficients beyond the near zone to about ``tol``.

    The worst pairs are parallel panels one length apart, as in a skin or a
    slot about one panel wide: the error of their hypersingular coefficients is
    about 2, 4 and 20 GAIN**-order for P1, P2 and P3, relative to those of
    neighbouring panels. It is confined to the few such pairs that a cut
    separates, where the error estimate is likely to miss it.
    """
    return max(5+degree, math.ceil(math.log(1/tol)/math.log(GAIN)+.3*(degree-1)))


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
        self.centres = s.panels.xy.mean(1)


def _gather(ptr, items, which):
    count = ptr[which+1]-ptr[which]
    at = np.repeat(ptr[which]-np.r_[0, np.cumsum(count)[:-1]], count)+np.arange(count.sum())
    return items[at], np.repeat(np.arange(len(which)), count)


class Estimate:
    """Sampled first-order error of the fields and residual of the true equations.

    Values at the tracers: ``density`` x and represented load b (tracer, angle),
    ``adjoint`` z and represented load c (tracer, receiver). Errors dA
    (``error``), db (``gap``) and dc (``output``) change the field by
    z^T (dA x + db) + dc^T x. ``size`` is the magnitude of that sum for every
    field as the sample suggests it, ``factor`` the correction explained below
    and ``bound`` the largest sum of the absolute terms.

    A sampled term counts ``w`` times, one over its chance of being sampled.
    For terms of random sign the weighted sum is too large by sqrt(w):
    E |sum t|^2 = E(|sum w t|^2 - sum w^2 |t|^2 + sum w |t|^2). Residuals are
    corrected so over the rows, fields over all directions, one of which alone
    is too noisy. The corrected field error can be too small when errors add up
    unseen, the plain one rarely is. Errors confined to a few pairs can escape
    both. The known sources of those are bounded by construction instead: the
    quadrature just outside the near zone (``gauss_order``) and the moments of
    single panels (``_leaf_points``). Near a sharp resonance a few unknowns
    can still dominate; ``skeleton_fields.SAFETY`` and ``whole`` are for that.

    ``whole`` expects no help from signs. Errors dA without order change a field
    by about S = (sum |z_i dA_ij x_j|^2)^1/2, and by up to root n times that if
    x and z happen to follow them. The products matter: the equations with
    large errors can be those with a small z, and |dA| |x| |z| would be a
    thousand times too large. A resonator may hold no tracer. Random sums over
    all unknowns tell the norms of x and z, and what exceeds ``SEEN`` times the
    sampled norm meets the errors at their mean: dA without order has a norm of
    about ``spread``, its Frobenius norm over the root of the ``n`` unknowns.
    ``spread`` times the Frobenius norm of the ``inverse`` is about its relative
    change (``shift``): first-order estimates hold while that is small.
    ``rounding`` is the part of |x| |z| that rounding may add to a field.
    ``active`` leaves out the columns of pinned unknowns.
    """
    def __init__(self, error, weight, scale, shape, n, active, inverse, rounding):
        self.error, self.w, self.n, self.inverse, self.rounding = error, weight, n, inverse, rounding
        self.spread = math.sqrt(np.sum((weight*weight.T*_square(error))[:, active])/n)+rounding
        self.shift, self.whole = self.spread*inverse, np.empty(shape, np.float32)
        norm = math.sqrt(np.sum(weight[:, 0]*scale**2))
        self.norm = norm if norm > 0 else 1
        self.size, self.residual = np.empty(shape, np.float32), np.empty(shape[0])
        self.sums, self.bound = np.zeros(3), 0.

    def equations(self, at, density, gap):
        """Residual of the angles ``at``."""
        w, square = self.w, _square
        raw = np.sum(w*square(self.error @ (w*density)+gap), 0)
        noise = np.sum(w*(square(self.error) @ square(w*density)), 0)
        floor = np.sum(w*(square(self.error) @ (w*square(density))), 0)
        self.residual[at] = np.sqrt(np.maximum(raw-noise, 0)+floor)/self.norm

    def fields(self, at, density, gap, adjoint, output, size, adjoint_size):
        """The fields ``at``: one receiver per angle, or all pairs. The sizes are norms over all unknowns."""
        w, square = self.w, _square
        pair, rule = (np.multiply, 'ia,ia->a') if self.size.ndim == 1 else (np.outer, 'ia,ir->ar')

        def field(error, gap, output, density, adjoint):
            return np.einsum(rule, error @ density+gap, adjoint)+np.einsum(rule, density, output)
        found = np.abs(field(self.error, gap, output, w*density, w*adjoint))
        total = field(np.abs(self.error), np.abs(gap), np.abs(output), w*np.abs(density), w*np.abs(adjoint))
        squares = square(self.error), square(gap), square(output)
        x, z = w*square(density), w*square(adjoint)
        alone = field(*squares, x, z)
        self.sums += np.sum(found**2), np.sum(field(*squares, square(w*density), square(w*adjoint))), np.sum(alone)
        self.size[at], self.bound = found, np.maximum(self.bound, total.max())      # a NaN stays
        error = np.einsum(rule, squares[0] @ x, z)
        rms, unseen = lambda y: np.sqrt(np.sum(w*y, 0)/self.n), lambda norm, sampled: np.sqrt(
            np.maximum(norm**2-SEEN**2*np.sum(sampled, 0), 0))
        self.whole[at] = (np.sqrt(self.n*error)+np.sqrt(np.maximum(alone-error, 0))+self.rounding*pair(size, adjoint_size)
                          + pair(unseen(size, x), self.spread*adjoint_size+rms(squares[2]))
                          + pair(self.spread*size+rms(squares[1]), unseen(adjoint_size, z)))

    @property
    def factor(self):
        raw, noise, floor = self.sums
        return math.sqrt(min((max(raw-noise, 0)+floor)/max(raw, 1e-300), 1))


def _square(x):
    return np.abs(x)**2


class SkeletonSolver:
    """Monostatic fields of all polarizations of one oracle (see the module text).

    ``tol``   residual allowed in an interpolated field, relative to a unit source
    ``leaf``  distinct unknown locations per leaf
    ``order`` Gauss points per panel (``gauss_order``), plus ``finer`` when a solve is repeated
    ``near``  panels closer than this many lengths use true Galerkin coefficients
    ``top``   clusters joined by the final dense system
    ``blunt`` smallest core, relative to the ordinary panel length, of a tiny panel
    ``tracers`` unknowns sampled for the error estimate (``Estimate``)
    ``batch`` directions solved at a time
    ``space`` bytes that the lists of close panels may take

    ``watch(level, size)`` is called before two clusters are joined, with their size
    and the level of the cluster that they make (0: the last system), and with level
    None and a number of bytes before a leaf. It may raise ``Unsupported``, or lower
    ``workers``: threads take turns then until fewer clusters are under way.
    """
    ALPHA = 1.7

    def __init__(self, oracle, xy, angles, receive=None, tol=1e-10, leaf=128, order=None, near=1., top=2,
                 blunt=.25, tracers=64, finer=0, workers=1, batch=128, checkpoint=None, space=math.inf):
        self.checkpoint = checkpoint or (lambda: None)
        self.watch, self.turn, self.under_way = (lambda level, size: None), threading.Condition(), 0
        self.oracle, self.sources = oracle, list(getattr(oracle, 'oracles', [oracle]))
        self.n, self.tol, self.top, self.workers, self.batch = oracle.n, tol, top, workers, batch
        self.identity = np.arange(self.n)
        self.angles, self.monostatic = np.asarray(angles, float), receive is None
        self.receive = self.angles if receive is None else np.asarray(receive, float)
        # Every direction the skeletons have to reproduce.
        self.directions = np.unique(np.r_[self.angles, self.receive])
        described = [media_of(o) for o in self.sources]
        self.media = [d[0] for d in described]
        waves = [m.k for m in self.media[0]]
        if any([m.k for m in media] != waves for media in self.media):
            raise Unsupported('polarizations use different media')
        mesh = self.sources[0].mesh
        self.panels = Panels(mesh, (order or gauss_order(tol, len(mesh.elements[0].node_ids)-1))+finer)
        self.xy = np.asarray(xy, float)
        span = float(np.hypot(*np.ptp(self.panels.xy.reshape(-1, 2), axis=0)))+2*self.panels.length.max()
        # Test circles of large clusters reach outside the scene.
        greens = {k: Green(k, 3.5*span) for k in dict.fromkeys(waves)}
        self.green = [greens[k] for k in waves]
        # Core distances on a geometric grid, never above the exact-coefficient distance.
        # The tiny panels of a graded corner share a core of about the ordinary panel
        # length, so its field stays smooth and a leaf boundary through it costs few points.
        h = self.panels.length
        by = np.sort(h)[::-1]
        self.extent = np.maximum(h, blunt*by[np.searchsorted(np.cumsum(by), .5*by.sum())])
        self.core = near*h.max()*2.**(np.floor(4*np.log2(self.extent/h.max())+1e-9)/4)
        self.slopes = [any(np.any(f['b'] != 0) for media in self.media for f in (media[m].row, media[m].col))
                       for m in range(len(waves))]
        self.slowest = min(abs(k) for k in waves)
        self._near_pairs(near, leaf, space)
        self.leaves = Leaves(self)
        tree, count = self.tree, len(self.tree)
        self.centre, self.radius = np.zeros((count, 2)), np.zeros(count)
        for c in range(count):
            q = self.xy[tree.members(c)]
            lo, hi = q.min(0), q.max(0)
            self.centre[c] = (lo+hi)/2
            self.radius[c] = np.hypot(*(q-self.centre[c]).T).max()+h.max()
        self._sizes_supported(self.slowest)
        self.points = [[None]*count for _ in range(len(waves)+1)]       # the last one: probes
        self.ports, self.near, self.relation = [None]*count, {}, {}
        # Tracers: a systematic sample of the unknowns along the tree, kept as ports up
        # to the top. A part follows panel length, as the many unknowns of a graded
        # corner carry little of the field; another looks at the corners, ends and
        # junctions, where the solution and the conditioning are at their worst.
        # The order is shuffled locally: traces and fluxes alternate along the tree,
        # and a regular step could pick one kind only.
        # Up to ``tracers`` unknowns at junctions of three or more panels and pinned ends of
        # sheets are in the sample with certainty: the largest columns of the inverse,
        # which the condition number needs, are there.
        special, junction = self._singular_places()
        always = np.flatnonzero(junction | ~self.active.all(0))[:tracers]
        count = min(tracers+len(always), self.n)
        share = count*(.4/self.n+.4*self.length/self.length.sum()+.2*special/max(special.sum(), 1))
        share[always] = 1
        for _ in range(20):                         # chances of at most one, summing to count
            free = share < 1
            share[~free] = 1
            if free.any():
                share[free] *= max(count-np.sum(~free), 0)/share[free].sum()
        shuffled = tree.order[np.argsort(np.arange(self.n)+np.random.default_rng(self.n).random(self.n)*2*self.n/max(count, 1))]
        reached = np.cumsum(np.minimum(share, 1)[shuffled])
        picks = np.unique(np.searchsorted(reached, np.arange(count)+.5).clip(max=self.n-1))
        self.tracers = np.sort(shuffled[picks])
        count = len(self.tracers)
        self.weight = 1/share[self.tracers][:, None]
        self.tracer = np.zeros(self.n, bool); self.tracer[self.tracers] = True
        self.traced = {}
        self.mismatch = [np.zeros((count, count), complex) for _ in self.sources]
        # Sums of the scaled magnitudes |A| in the columns of the tracers, by block of rows.
        self.blocks = [_balance_blocks(source) for source in self.sources]
        self.column = [np.zeros((len(blocks), count)) for blocks in self.blocks]
        # And of all columns, block by block: many of the small ones hold no tracer.
        self.sums = [np.zeros((len(blocks), len(blocks))) for blocks in self.blocks]
        # Units of the near ports: residuals of a row, amplitudes of an unknown.
        self.unit = [np.ones((2, self.n)) for _ in self.sources]
        self.stats = dict(near_coefficients=0, ports={}, final=0, seconds={})
        self.rounding = []          # backward errors of the eliminations

    def _singular_places(self):
        """Masks of the active unknowns beside corners, open ends and junctions of the panels, and of those on junctions."""
        p = self.panels
        ends = np.vstack([p.p0, p.p1])
        away = (p.p1-p.p0)/p.length[:, None]
        span = max(np.ptp(ends, axis=0).max(), 1e-300)
        nodes, node = np.unique(np.round(ends/span*1e10), axis=0, return_inverse=True)
        node, nodes = node.ravel(), nodes*span/1e10
        # The directions of the panels at a node cancel and share one line where the
        # contour is smooth. At a corner or an end their sum is large; where panels
        # meet symmetrically it vanishes, but they span the plane.
        away = np.vstack([away, -away])
        total = lambda x: np.bincount(node, x, len(nodes))
        pull = np.hypot(total(away[:, 0]), total(away[:, 1]))
        spread = np.hypot(total(away[:, 0]**2-away[:, 1]**2), 2*total(away[:, 0]*away[:, 1]))
        short = np.full(len(nodes), np.inf)
        np.minimum.at(short, node, np.tile(p.length, 2))
        meeting = np.bincount(node)
        special = (pull > .5) | (meeting-spread > .25)
        out, on = np.zeros((2, self.n), bool)
        if special.any():
            gap, which = cKDTree(nodes[special]).query(self.xy)
            out = gap <= 1.01*short[special][which]
        if (meeting > 2).any():
            gap, which = cKDTree(nodes[meeting > 2]).query(self.xy)
            on = gap <= 1.01*short[meeting > 2][which]
        # Pinned unknowns act on nothing and are zero.
        self.active = np.array([sum(np.diff(m.row['ptr'])+np.diff(m.col['ptr']) for m in media) > 0 for media in self.media])
        return out & self.active.all(0), on & self.active.all(0)

    # ---- near coupling ----------------------------------------------------
    def _near_pairs(self, near, leaf, space):
        """The tree, and unknown pairs in different leaves with panels closer than ``near`` extents."""
        p = self.panels
        ne = len(p.length)
        centre = (p.p0+p.p1)/2
        kd = cKDTree(centre)
        reach = .5*p.length+near*self.extent+.5*p.length.max()
        # Panels and unknowns, medium by medium: a coating couples its two faces only.
        every = [tuple(np.concatenate(x) for x in zip(*(
                    (np.repeat(np.arange(self.n), np.diff(f['ptr'])), f['elem'])
                    for media in self.media for f in (media[m].row, media[m].col)))) for m in range(len(self.media[0]))]
        dof, elem = np.divmod(np.unique(np.concatenate([d*ne+e for d, e in every])), ne)
        own = np.maximum(np.bincount(elem, 1/np.bincount(dof, minlength=self.n)[dof], ne), 1)   # unknowns of a panel
        found, count = [], 0
        for start in range(0, ne, CHUNK):       # far more candidates than pairs beside a fine stretch
            part = np.arange(start, min(start+CHUNK, ne))
            a, b = _within(kd, centre[part], reach[part])
            a = part[a]
            keep = _segment_distance(p.p0[a], p.p1[a], p.p0[b], p.p1[b]) < near*np.maximum(self.extent[a], self.extent[b])
            found.append((a[keep].astype(np.int32), b[keep].astype(np.int32)))
            count += own[found[-1][0]] @ own[found[-1][1]]
            if NEIGHBOUR*count > space:
                raise Unsupported('there is no room for the list of panels beside each other')
        a, b = (np.concatenate(x) for x in zip(*found))
        from scipy.sparse import coo_matrix
        e = coo_matrix((np.ones(len(a), np.float32), (a, b)), shape=(ne, ne)).tocsr()
        a = b = found = None
        e = e+e.T
        pairs = csr_matrix((self.n, self.n), dtype=np.float32)
        for of in every:
            t = coo_matrix((np.ones(len(of[0]), np.float32), of), shape=(self.n, ne)).tocsr()
            pairs = pairs+t @ e @ t.T
        used = [np.bincount(of[1], minlength=ne) > 0 for of in every]
        dof, elem = (np.concatenate(x) for x in zip(*every))
        e, t = None, coo_matrix((np.ones(len(dof), np.float32), (dof, elem)), shape=(self.n, ne)).tocsr()
        pairs = (pairs+t @ t.T).tocoo()         # those on one panel share its local terms
        pairs.data = None
        shortest = np.full(self.n, np.inf)
        np.minimum.at(shortest, dof, p.length[elem])
        shortest[np.isinf(shortest)] = p.length.max()
        self.length = np.bincount(dof, p.length[elem], self.n)
        self.length[self.length == 0] = p.length.min()
        first = np.zeros(ne, np.int32); first[elem] = dof        # one unknown of every panel
        a, b, rank = facing(centre, p.length, used)
        # Every close pair that is separated becomes a port, and the fields of all others need points.
        weight = np.sqrt(p.length.max()/shortest).astype(np.float32)
        cost = np.maximum(weight[pairs.row], weight[pairs.col])
        self.tree = tree = Tree(self.xy, leaf, (np.r_[pairs.row, first[a], first[b]], np.r_[pairs.col, first[b], first[a]]),
                                np.r_[cost, np.float32(np.r_[rank, rank])], self._places(dof, elem, leaf))
        leaf_of = np.empty(self.n, int)
        for c in np.flatnonzero(tree.left < 0):
            leaf_of[tree.members(c)] = c
        keep = leaf_of[pairs.row] != leaf_of[pairs.col]
        i, j = pairs.row[keep], pairs.col[keep]
        by = np.argsort(i, kind='stable')
        self.near_j = j[by]
        self.near_ptr = np.r_[0, np.cumsum(np.bincount(i, minlength=self.n))]
        self.position = np.empty(self.n, int); self.position[tree.order] = np.arange(self.n)
        self.leaf_of = leaf_of

    def near_load(self):
        """What the near pairs cost: ports of the largest pair of clusters joined at every level, and bytes kept."""
        tree, i, j = self.tree, np.repeat(np.arange(self.n), np.diff(self.near_ptr)), self.near_j
        if not len(i):
            return [], 0
        held = lambda x: np.bincount(np.unique(x[0]*self.n+x[1])//self.n, minlength=len(tree))
        rows, columns = held((self.leaf_of[i], i)), held((self.leaf_of[i], j))
        above, joined = self.leaf_of.copy(), []
        for level in range(int(tree.level.max()), 0, -1):
            deep = tree.level[above] > level
            above[deep] = tree.parent[above[deep]]
            cut = above[i] != above[j]
            ports = held((above[i[cut]], i[cut]))
            pair = np.bincount(tree.parent[1:]*(tree.level[1:] == level), ports[1:]*(tree.level[1:] == level))
            joined.append(int(pair.max()))
        return joined[::-1], int(16*len(self.sources)*(rows*columns).sum())

    def _places(self, dof, elem, leaf):
        """Locations of the unknowns for the tree, one for every tiny body that a leaf can take.

        Bodies are contours, together with those that share an unknown (``dof``
        acts on panel ``elem``), such as the faces of a coating.
        """
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        p, n = self.panels, self.n
        if not np.any(self.slowest*p.contour_radius < TINY):
            return None
        size = n+len(p.contour_radius)
        body = connected_components(coo_matrix((np.ones(len(dof)), (dof, n+p.contour[elem])), shape=(size, size)), False)[1][:n]
        count = body.max()+1
        low, high = np.full((count, 2), np.inf), np.full((count, 2), -np.inf)
        np.minimum.at(low, body, self.xy); np.maximum.at(high, body, self.xy)
        fits = (self.slowest*.5*np.hypot(*(high-low).T) < TINY) & (np.bincount(body) <= 4*leaf)
        return np.where(fits[body, None], ((low+high)/2)[body], self.xy)

    def _sizes_supported(self, k):
        """A finely meshed body far smaller than a wavelength loses digits when it is split.

        Neither the error estimate nor any residual sees that: the couplings of
        its parts nearly cancel, as in every static problem of a closed body.
        ``_places`` keeps those in one piece that a leaf can take.
        """
        p = self.panels
        tiny = np.flatnonzero(k*p.contour_radius < TINY)
        if len(tiny) and len(np.unique(self.leaf_of)) > 1:
            of = [np.unique(np.stack([p.contour[elem], self.leaf_of[dof]]), axis=1)[0]
                  for dof, elem in ((np.repeat(np.arange(self.n), np.diff(f['ptr'])), f['elem'])
                                    for media in self.media for m in media for f in (m.row, m.col))]
            if max(np.bincount(x, minlength=len(p.contour_radius))[tiny].max() for x in of if len(x)) > 1:
                raise Unsupported('a body of radius below {:g}/k has too many unknowns for one cluster'.format(TINY))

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
        held = self.tracer[candidates]
        held[owner[(where < start) | (where >= stop)]] = True
        return candidates[held]

    # ---- error estimate -----------------------------------------------------
    def _compare(self, index, a, b, kab, kba):
        """Represented minus true coefficients between the tracers of two clusters, scaled."""
        (i, ua, va), (j, ub, vb) = ((t[0], *t[1][index]) for t in (self.traced[a], self.traced[b]))
        if not len(i) or not len(j):
            return
        row, col = self.unit[index]
        for r, c, u, k, v in ((i, j, ua, kab, vb), (j, i, ub, kba, va)):
            true = self._coefficients(r, c, index)/row[r][:, None]/col[c]
            at, to = np.searchsorted(self.tracers, r), np.searchsorted(self.tracers, c)
            self.mismatch[index][np.ix_(at, to)] = k.after(u) @ v.T-true
            part = self._by_block(index, r, self.weight[at]*np.abs(true))
            self.column[index][:, to] += part
            with self.turn:
                self.sums[index] += self._by_block(index, c, self.weight[to]*part.T).T

    def _by_block(self, index, rows, values):
        """Sums over ``rows`` (unknowns) of ``values``, by block of the balanced condition number."""
        out = np.zeros((len(self.blocks[index]), values.shape[1]))
        np.add.at(out, np.searchsorted(self.blocks[index], rows, 'right')-1, values)
        return out

    def _condition(self, index, inverse):
        """Sampled condition number of the equilibrated matrix in the 1-norm.

        The largest sums over the columns of the tracers: exact rows of the leaf
        and weighted tracers elsewhere for |A|, weighted tracers for |A^-1|
        (``inverse``, tracer by tracer). Balanced by blocks as the other
        backends do (combined_regions.balanced_condition_scaling).
        """
        weight = np.where(np.eye(len(self.tracers), dtype=bool), 1, self.weight)
        a, z = self.column[index], self._by_block(index, self.tracers, weight*np.abs(inverse))
        starts, count = self.blocks[index], len(self.blocks[index])
        rows, cols = np.ones(count), np.ones(count)
        of = np.searchsorted(starts, self.tracers, 'right')-1
        if count > 1:
            sizes = np.diff(np.append(starts, self.n))
            sums = self.sums[index]
            for _ in range(50):
                for scale, total in ((rows, lambda: (sums*cols).sum(1)*rows), (cols, lambda: (rows[:, None]*sums).sum(0)*cols)):
                    change = np.sqrt(total()/sizes)
                    scale /= np.where(change > 0, change, 1)
            # The threads add to the sums in any order: the last digits must not matter.
            rows, cols = (np.exp2(np.round(8*np.log2(x))/8) for x in (rows, cols))
        return float((cols[of]*(rows @ a)).max()*((1/cols @ z)/rows[of]).max())

    def _loads(self, index):
        """Moments of the tracers for plane waves: (incident, receiving), each for ``_plane``.

        And the size of the incident ones whatever the direction: a flat sheet
        seen edge on has no load at all, but its equations have a scale.
        """
        out, size = [], np.zeros(len(self.tracers))
        for side, flag in enumerate(('incident', 'radiates')):
            parts = []
            for m, medium in enumerate(self.media[index]):
                if not getattr(medium, flag):
                    continue
                elements, a, b = self.panels.moments((medium.row, medium.col)[side], self.tracers)
                if not len(elements):
                    continue
                z = self._gauss(elements)
                for x, points, unit in ((a, z, 1), (b, Points.slopes(z.xy, z.nu, 1., z.size), abs(medium.k))):
                    if x is not None:
                        parts.append((m, points, x/self.unit[index][side, self.tracers][:, None]))
                        if not side:
                            size += unit*np.abs(parts[-1][2]).sum(1)
            out.append(parts)
        return *out, size

    def _plane(self, parts, angles):
        """True plane-wave moments of the tracers, scaled, by angle."""
        out = np.zeros((len(self.tracers), len(angles)), complex)
        for m, points, x in parts:
            out += x @ self.waves(m, points, angles)
        return out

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
        if not scene and len(self.directions) < count:
            return None, self.directions
        t = 2*np.pi*np.arange(count)/count
        d = np.stack([np.cos(t), np.sin(t)], 1)
        return Points.values(self.centre[c]+rho*d, d), None

    def _neighbours(self, m, c, own):
        """Sources on the panels inside the test circle that unknowns outside the cluster use.

        The field at distance ``gap`` from a body of radius ``a`` holds its
        multipoles up to order log(1/tol)/log(1+gap/a). As many monopoles and
        dipoles spread over its contour span them (twice as many monopoles alone).
        For a long curve this is one of each per 2 pi gap/log(1/tol), and never
        fewer than six per wavelength. Inside the core of a panel the kernel is a
        polynomial, no wave, and only sources much closer together than that core
        span its field: the core of a tiny panel is many panels wide.
        Returns the points and the distance of each own panel to the nearest one,
        in cores.
        """
        panels, (_, _, back, dof) = self.panels, self.leaves.uses[m]
        rho = self.ALPHA*self.radius[c]
        near = self.leaves.used[m][np.sort(self.leaves.kd[m].query_ball_point(self.centre[c], rho+panels.length.max()))]
        users, owner = _gather(back, dof, near)
        where = self.position[users]
        outside = (where < self.tree.start[c]) | (where >= self.tree.stop[c])
        near = near[np.unique(owner[outside])]
        if not len(near):
            return [], np.full(len(own), np.inf)
        centres, length, q = self.leaves.centres, panels.length[near], panels.order
        gap = np.maximum(cKDTree(centres[own]).query(centres[near])[0]-.5*length, 0)
        body = panels.contour[near]
        size = panels.contour_radius[body]
        spacing = 2*np.pi*np.minimum(size*np.log1p(gap/size)/math.log(10/self.tol), 1/(6*abs(self.media[0][m].k)))
        spacing = spacing if self.slopes[m] else spacing/2
        core = self.extent[near]
        spacing = np.where(gap < core, np.minimum(spacing/2, core/32), spacing)
        sources = []
        for low, high, pick in ((0., .4, None), (.4, 1., (1, q-2)), (1., np.inf, (q//2,))):
            held = np.flatnonzero((spacing >= low*length) & (spacing < high*length))
            if low >= 1 and len(held):
                # The first and the last panel of every body in square cells of the
                # size of ``spacing``, on a dyadic scale: ends and corners stay.
                level = np.floor(np.log2(spacing[held]/length.min()))
                cell = np.floor(centres[near[held]]/(length.min()*2.**level)[:, None])
                key = np.unique(np.column_stack([body[held], level, cell]), axis=0, return_inverse=True)[1].ravel()
                first = np.unique(key, return_index=True)[1]
                last = len(key)-1-np.unique(key[::-1], return_index=True)[1]
                held = held[np.unique(np.r_[first, last])]
            if len(held):
                sources.append(self._gauss(near[held], pick))
        return sources, np.maximum(cKDTree(centres[near]).query(centres[own])[0]/self.extent[own]-.5, 0)

    def _scale(self, m, c):
        """Unit of slopes and dipoles: a wavelength over 2 pi, or the size of a smaller cluster.

        With 1/|k| on a cluster of size r << 1/|k| dipole slopes would exceed
        monopole values (k r)**-2 times, and rounding would pass for rank.
        """
        return min(1/abs(self.media[0][m].k), self.radius[c])

    def waves(self, m, p, angles):
        """Plane waves exp(jk d.x) under the functionals ``p``."""
        t = np.deg2rad(angles)
        d = np.stack([np.cos(t), np.sin(t)])
        k = self.media[0][m].k
        return np.exp(1j*k*(p.xy @ d))*(p.a[:, None]+1j*k*p.b[:, None]*(p.nu @ d))

    def _skeleton(self, b, other=None):
        """Pivoted QR of the test responses ``b`` (rows: candidate functionals).

        Returns the chosen rows (sorted), the interpolation of every candidate
        from them and, for the functionals with responses ``other``, that and
        its error for all tests together. The coefficients come from one
        triangular solve in the orthogonal basis: an explicit pseudo-inverse of
        norm 1/tol would add errors of eps/tol. ``b`` and ``other`` are overwritten.
        """
        a = b.T
        geqp3, unmqr = la.get_lapack_funcs(('geqp3', 'unmqr'), (a,))
        work = int(geqp3(a, lwork=-1)[3][0].real)
        a, piv, tau, _, info = geqp3(a, lwork=work, overwrite_a=True)
        piv -= 1
        rank = int(np.count_nonzero(np.abs(np.diag(a)) > .25*self.tol))
        rows, order = np.sort(piv[:rank]), np.argsort(piv[:rank])
        p = np.zeros((len(b), rank), complex)
        p[rows, np.arange(rank)] = 1
        if not rank:
            return rows, p, None if other is None else (np.zeros((len(other), 0), complex), np.linalg.norm(other, axis=1))
        p[piv[rank:]] = la.solve_triangular(a[:rank, :rank], a[:rank, rank:], check_finite=False)[order].T
        if other is None:
            return rows, p, None
        c = other.T
        work = int(unmqr('L', 'C', a[:, :rank], tau[:rank], c, -1)[1][0].real)
        c = unmqr('L', 'C', a[:, :rank], tau[:rank], c, work, overwrite_c=True)[0]
        other = la.solve_triangular(a[:rank, :rank], c[:rank], check_finite=False)[order].T
        return rows, p, (other, np.linalg.norm(c[rank:], axis=0)+ROUNDING*np.abs(other).sum(1))

    def _leaf_points(self, m, c, dofs):
        """Skeleton points of a leaf and the interpolated panel moments.

        The points are chosen among all Gauss points of the panels beside others
        and three functionals of every other panel. If these do not determine the
        moments of a panel, all its points become candidates: its moments are sums
        of them. Such an error would sit in the few couplings beside a cut, where
        the sampled estimate can miss it.
        """
        panels, (first, elems, _, _) = self.panels, self.leaves.uses[m]
        own = np.unique(_gather(first, elems, dofs)[0])
        if not len(own):
            return None
        scale, q = self._scale(m, c), panels.order
        rows = self._gauss(own)
        tests, gap = self._neighbours(m, c, own)
        circle, waves = self._beyond(m, c, self.ALPHA*self.radius[c])
        slopes = self.slopes[m]
        nl, length = panels.weight.shape[1], panels.length[own][:, None, None]

        def moments(x):
            return (np.matmul(panels.weight.T, x.reshape(len(own), q, -1))*length).reshape(len(own)*nl, -1)

        def responses():
            """Per chunk of test sources: field values and scaled slopes at the Gauss points."""
            for sources, dipoles in [(z, slopes) for z in tests]+([(circle, False)] if circle is not None else []):
                for start in range(0, len(sources), CHUNK):
                    z = sources[slice(start, start+CHUNK)]
                    v = block(self.green[m], rows, z, slopes, dipoles)
                    yield v[0], v[2]
                    if dipoles:
                        yield v[1]*scale, v[3]*scale
            if waves is not None:
                turned = Points(rows.xy, rows.nu, rows.b, rows.a, rows.size)
                yield .25*self.waves(m, rows, waves), .25*self.waves(m, turned, waves) if slopes else None

        total = sum(len(z) for z in tests)*(2 if slopes else 1)+(0 if circle is None else len(circle))
        total += 0 if waves is None else len(waves)
        if not total:
            return None
        full, width = gap < CLOSE, 160
        while True:
            keep_u, keep_n = np.tile(full[:, None], (1, q)), np.tile(full[:, None], (1, q))
            keep_u[:, FEW(q)[0]] = True; keep_n[:, FEW(q)[1]] = True
            keep_u, keep_n = np.flatnonzero(keep_u), np.flatnonzero(keep_n) if slopes else np.empty(0, int)
            held, moment = len(keep_u)+len(keep_n), len(own)*nl*(2 if slopes else 1)
            width = max(width, held//2)
            sketch = Sketch(total, width)
            self._announce(None, 34*(held+moment)*sketch.width+16*1024**2)
            for u, un in responses():
                part = [u[keep_u], moments(u)]
                if slopes:
                    part[1:1] = [un[keep_n]*scale]
                    part.append(moments(un))
                sketch.add(np.vstack(part))
            b, sketch.matrix = sketch.matrix, None
            chosen, _, (moment, lost) = self._skeleton(b[:held], b[held:])
            b = None
            if not sketch.exact and len(chosen) >= .7*width:
                width *= 2
                continue
            lost = lost.reshape(-1, len(own), nl).max(2)/length[:, 0, 0]
            lost[1:] *= scale
            short = (lost.max(0) > self.tol) & ~full
            if not short.any():
                break
            full |= short
        value = chosen < len(keep_u)
        both = Points.join([rows[keep_u[chosen[value]]],
                            Points.slopes(rows.xy, rows.nu, scale, rows.size)[keep_n[chosen[~value]-len(keep_u)]]])
        shape = (len(own), nl, len(chosen))
        mu, mn = moment[:len(own)*nl], moment[len(own)*nl:]
        return both, own, mu.reshape(shape), mn.reshape(shape) if slopes else None

    def _gauss(self, elements, pick=None):
        """Point values at the (picked) Gauss points of ``elements``."""
        p = self.panels
        pick = np.arange(p.order) if pick is None else np.asarray(pick)
        return Points.values(p.xy[elements][:, pick].reshape(-1, 2), np.repeat(p.normal[elements], len(pick), 0),
                             np.repeat(self.core[elements], len(pick)))

    # ---- leaves ---------------------------------------------------------------
    def _coefficients(self, rows, cols, index=None):
        """True coefficients of every polarization, or of one.

        The fetcher splits large queries and gives every thread its own sources.
        """
        from ghost_backend.compressed.hmatrix import _Fetcher
        fetch = _Fetcher(self.oracle if index is None else self.sources[index], self.identity, self.checkpoint)
        values = fetch(rows, cols)
        return values if index is None else values[0]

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
                e = np.zeros((len(ports), len(outside)), complex)
                along = np.argsort(self.position[ports])        # neighbours have the same partners
                for start in range(0, len(ports), PIECE):
                    i = along[start:start+PIECE]
                    j = np.flatnonzero(keep[at[i]].any(0))
                    j = j[np.argsort(self.position[outside[j]])]
                    if len(j):
                        gap = b[np.ix_(at[i], len(dofs)+j)]-self._separated(index, ports[i], outside[j])
                        e[np.ix_(i, j)] = np.where(keep[np.ix_(at[i], j)], gap, 0)
                corrections.append(e)
            self.near[c] = (ports, outside, corrections)
        skeleton = [self._leaf_points(m, c, dofs) for m in range(len(self.green))]
        for m, x in enumerate(skeleton):
            self.points[m][c] = Points.join([]) if x is None else x[0]
        self.points[-1][c] = NOWHERE
        off = np.r_[0, np.cumsum(self.sizes(c))]
        random = np.random.default_rng([self.n, c])
        result, traced = [], []
        self.traced[c] = dofs[self.tracer[dofs]], traced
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
            for x in (u, v):
                x[:, off[-3]:off[-2]] = random.choice([-1., 1.], (n, PROBES))
            held = self.tracer[dofs]
            traced.append((u[held].copy(), v[held].copy()))
            g, h = np.zeros((n+r, n), complex, order='F'), np.zeros((n+r, 2*r), complex, order='F')
            g[:n], g[n:] = d/col, v.T
            part = self._by_block(index, dofs, np.abs(g[:n]))
            self.column[index][:, np.searchsorted(self.tracers, dofs[held])] += part[:, held]
            with self.turn:
                self.sums[index] += self._by_block(index, dofs, part.T).T
            h[:n, r:] = u
            h[n+np.arange(r), np.arange(r)] = -1
            result.append(eliminate(g, h))
        self.relation[c] = result
        self.rounding.extend(x.error for x in result)

    def _separated(self, index, rows, cols):
        """Gauss-point coupling of single coefficients, all media."""
        if len(cols) > 2*PIECE:
            return np.hstack([self._separated(index, rows, cols[start:start+2*PIECE])
                              for start in range(0, len(cols), 2*PIECE)])
        out = np.zeros((len(rows), len(cols)), complex)
        for m, medium in enumerate(self.media[index]):
            er, ra, rb = self.panels.moments(medium.row, rows)
            ec, ca, cb = self.panels.moments(medium.col, cols)
            if len(er) and len(ec):
                g = block(self.green[m], self._gauss(er), self._gauss(ec), rb is not None, cb is not None)
                for left, kernels in ((ra, g[:2]), (rb, g[2:])):
                    for right, kernel in zip((ca, cb), kernels):
                        if left is not None and right is not None:
                            out += left @ kernel @ right.T
        return out

    # ---- parents ----------------------------------------------------------------
    def sizes(self, c):
        return [len(p[c]) for p in self.points]+[len(self.ports[c])]

    def _parent_points(self, m, c, own):
        tree = self.tree
        if m == len(self.green):                    # the probes of both children add up
            return NOWHERE, np.vstack([np.eye(PROBES)]*2), np.arange(PROBES)
        both = Points.join([self.points[m][tree.left[c]], self.points[m][tree.right[c]]])
        if not len(both):
            return both, np.zeros((0, 0)), np.empty(0, int)
        circle, waves = self._beyond(m, c, self.ALPHA*self.radius[c])
        tests, scale = [], self._scale(m, c)
        for z in self._neighbours(m, c, own)[0]:
            tests.append(z)
            if self.slopes[m]:
                tests.append(Points.slopes(z.xy, z.nu, scale, z.size))
        tests = Points.join(tests+([circle] if circle is not None else []))
        total = len(tests)+(0 if waves is None else len(waves))
        if not total:
            return both[:0], np.zeros((len(both), 0)), np.empty(0, int)
        width = int(WIDTH*len(both))+16
        while True:
            sketch = Sketch(total, width)
            for start in range(0, len(tests), CHUNK):
                sketch.add(coupling(self.green[m], both, tests[slice(start, start+CHUNK)]))
            if waves is not None:
                sketch.add(.25*self.waves(m, both, waves))
            rows, p, _ = self._skeleton(sketch.matrix)
            if sketch.exact or len(rows) < FILL*width:
                break
            width *= 2
        return both[rows], p, rows

    def _own(self, m, c):
        first, elems, _, _ = self.leaves.uses[m]
        return np.unique(_gather(first, elems, self.tree.members(c))[0])

    def _parent(self, c):
        tree = self.tree
        a, b = tree.left[c], tree.right[c]
        self._announce(int(tree.level[c]), sum(self.sizes(a))+sum(self.sizes(b)))
        built = [self._parent_points(m, c, self._own(m, c) if m < len(self.green) else None) for m in range(len(self.points))]
        ports = self._ports(c, np.r_[self.ports[a], self.ports[b]])
        sa, sb = self.sizes(a), self.sizes(b)
        sc = [len(x[0]) for x in built]+[len(ports)]
        oa, ob, oc = np.r_[0, np.cumsum(sa)], np.r_[0, np.cumsum(sb)], np.r_[0, np.cumsum(sc)]
        na, n, r = oa[-1], oa[-1]+ob[-1], oc[-1]
        # Transfers of the children: their ports x ports of c. Those of c are the
        # ``kept`` ones of both (a, then b), the others are ``surplus``.
        kept = np.empty(r, int)
        where = np.full(self.n, -1)
        where[self.ports[a]] = np.arange(oa[-2], oa[-1]); where[self.ports[b]] = na+np.arange(ob[-2], ob[-1])
        kept[oc[-2]:] = where[ports]
        parts, own, first = ([], []), [slice(oc[m], oc[m+1]) for m in range(len(built))], where[ports] < na
        for side, off, at in ((parts[0], oa, first), (parts[1], ob, ~first)):
            side.append((where[ports][at]-(0 if off is oa else na), oc[-2]+np.flatnonzero(at), None))
        for m, (_, p, rows) in enumerate(built):
            place = np.r_[np.arange(oa[m], oa[m+1]), na+np.arange(ob[m], ob[m+1])]
            kept[own[m]] = place[rows]
            parts[0].append((slice(oa[m], oa[m+1]), own[m], p[:sa[m]]))
            parts[1].append((slice(ob[m], ob[m+1]), own[m], p[sa[m]:]))
        ta, tb = Blocks((na, r), parts[0]), Blocks((n-na, r), parts[1])
        surplus = np.ones(n, bool); surplus[kept] = False
        surplus = np.flatnonzero(surplus)
        # Transposed transfer of the surplus: ports that c gives up act on nothing outside.
        back = []
        for m, (_, p, rows) in enumerate(built):
            rest = np.ones(len(p), bool); rest[rows] = False
            rest = np.flatnonzero(rest)
            to = np.searchsorted(surplus, np.where(rest < sa[m], oa[m]+rest, na+ob[m]+rest-sa[m]))
            back += [(own[m], to[start:start+CHUNK], p[rest[start:start+CHUNK]].T) for start in range(0, len(rest), CHUNK)]
        plain = self._between(a, b)
        result = []
        for index in range(len(self.sources)):
            # A q + B f = 0 of the children, with f = K q of the other + T f of c.
            xq, xf = self.relation[a][index].halves()
            yq, yf = self.relation[b][index].halves()
            self.relation[a][index] = self.relation[b][index] = None
            kab, kba = self._near_blocks(index, a, b, plain)
            self._compare(index, a, b, kab, kba)
            h = np.empty((n, 2*r), complex, order='F')
            h[:na, r:] = ta.after(xf)
            xk, xf = kab.after(xf), None
            h[na:, r:] = tb.after(yf)
            yk, yf = kba.after(yf), None
            g = np.empty((n, n-r), complex, order='F')
            # Coefficients of the amplitudes of b, then a, the exchange included; released one by one.
            halves = [(0, xq, yk), (na, xk, yq)]
            xq = xk = yq = yk = None
            while halves:
                low, upper, lower = halves.pop()
                for out, columns in ((h, kept), (g, surplus)):
                    at = np.flatnonzero((columns >= low) & (columns < low+upper.shape[1]))
                    for to in np.array_split(at, 1+len(at)//CHUNK):
                        out[:na, to], out[na:, to] = upper[:, columns[to]-low], lower[:, columns[to]-low]
                upper = lower = out = None
            # q_kept = q_c - P^T q_surplus
            for rows, columns, p in back:
                if p.size:
                    g[:, columns] -= h[:, rows] @ p
            equations = [h, g]
            g = h = None
            result.append(eliminate(equations.pop(), equations.pop()))
        for m, x in enumerate(built):
            self.points[m][c] = x[0]
            self.points[m][a] = self.points[m][b] = None
        self.ports[c], self.relation[c] = ports, result
        self.rounding.extend(x.error for x in result)
        (i, ra), (j, rb) = self.traced.pop(a), self.traced.pop(b)
        self.traced[c] = np.r_[i, j], [tuple(np.vstack([ta.after(x), tb.after(y)]) for x, y in zip(*pair))
                                       for pair in zip(ra, rb)]
        del self.relation[a], self.relation[b]

    def _between(self, a, b):
        """Skeleton points of cluster a observing those of cluster b."""
        sa, sb = self.sizes(a), self.sizes(b)
        oa, ob = np.r_[0, np.cumsum(sa)], np.r_[0, np.cumsum(sb)]
        return Blocks((oa[-1], ob[-1]), [(slice(oa[m], oa[m+1]), slice(ob[m], ob[m+1]), coupling(
            self.green[m], self.points[m][a], self.points[m][b])) for m in range(len(self.green)) if sa[m] and sb[m]])

    def _near_blocks(self, index, a, b, plain):
        """(K_ab, K_ba): the point coupling is symmetric, near corrections are not."""
        result = []
        for k, r, c in ((plain, a, b), (plain.T, b, a)):
            rows, cols = self.ports[r], self.ports[c]
            corner = np.zeros((0, 0))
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
            (n, l), items = k.shape, list(k.items)
            result.append(Blocks(k.shape, items+[(slice(n-len(rows), n), slice(l-len(cols), l), corner)]))
        return result

    # ---- driver -----------------------------------------------------------------
    def _cut(self):
        """Clusters joined by the final dense system: the first level with ``top`` of them."""
        tree, cut = self.tree, [0]
        while len(cut) < self.top and any(tree.left[c] >= 0 for c in cut):
            cut = [x for c in cut for x in ((tree.left[c], tree.right[c]) if tree.left[c] >= 0 else (c,))]
        return cut

    def _each(self, task, items):
        """Run tasks on a thread pool with one BLAS thread each: the matrices are small."""
        self.checkpoint()
        if self.workers < 2 or len(items) < 2:
            # One worker may be all that the memory allows: the coefficients need some in every thread.
            with single_thread_blas(), cpu_allocation_scope(1) if self.workers < 2 else contextlib.nullcontext():
                for x in items:
                    task(x)
                    self.checkpoint()
            return

        def run(x):
            with cpu_allocation_scope(1):
                task(x)
        with single_thread_blas(), ThreadPoolExecutor(min(self.workers, len(items)), thread_name_prefix='ghost-skeleton') as pool:
            jobs = [pool.submit(contextvars.copy_context().run, run, x) for x in items]
            try:
                for job in jobs:
                    job.result()
                    self.checkpoint()
            finally:
                for job in jobs:
                    job.cancel()

    def _announce(self, level, size):
        """Tell ``watch`` about a cluster before it takes memory; wait if too many are under way."""
        self.watch(level, size)
        with self.turn:
            if self.under_way <= self.workers:
                return
            self.under_way -= 1
            self.turn.notify_all()
            self.turn.wait_for(lambda: self.under_way < self.workers)
            self.under_way += 1
        self.watch(level, size)         # another thread may have been refused

    def _make(self, c):
        """One leaf or merge, in its turn."""
        with self.turn:
            self.turn.wait_for(lambda: self.under_way < self.workers)
            self.under_way += 1
        clock, leaf = time.perf_counter(), self.tree.left[c] < 0
        try:
            (self._leaf if leaf else self._parent)(c)
        finally:
            with self.turn:
                self.under_way -= 1
                self.turn.notify_all()
        self.log.append(('leaf' if leaf else str(self.tree.level[c]), sum(self.sizes(c)), time.perf_counter()-clock))

    def _subtree(self, c):
        """Eliminate a cluster depth first."""
        if self.tree.left[c] >= 0:
            self._subtree(self.tree.left[c])
            self._subtree(self.tree.right[c])
        self._make(c)

    def reduce(self):
        """Eliminate everything below the cut; ``relation`` keeps the clusters of the cut."""
        tree, self.log = self.tree, []
        cut = self._cut()
        # Whole subtrees run on the threads; the few clusters above them follow by level.
        front, above = list(cut), []
        while self.workers > 1 and len(front) < 3*self.workers and any(tree.left[c] >= 0 for c in front):
            above.append([c for c in front if tree.left[c] >= 0])
            front = [x for c in front for x in ((tree.left[c], tree.right[c]) if tree.left[c] >= 0 else (c,))]
        self._each(self._subtree, front)
        for level in reversed(above):
            self._each(self._make, level)
        for kind in dict.fromkeys(x[0] for x in self.log):
            mine = [x for x in self.log if x[0] == kind]
            self.stats['ports'][kind] = float(np.mean([x[1] for x in mine]))
            self.stats['seconds'][kind] = float(sum(x[2] for x in mine))
        return cut

    def solve(self):
        """Amplitudes [polarization, angle], or [polarization, angle, receiver].

        Directions are taken ``batch`` at a time, so memory does not grow with
        their number beyond the fields themselves.
        """
        cut = self.reduce()
        clock = time.perf_counter()
        off = np.r_[0, np.cumsum([sum(self.sizes(c)) for c in cut])]
        parts = [slice(off[i], off[i+1]) for i in range(len(cut))]
        n = int(off[-1])
        self.stats['final'] = n
        self.watch(0, n)
        self.error, self.residual, self.condition = [], [], []
        # Tracers of the cut (in its order) and their ports in the final system.
        tracers = np.concatenate([self.traced[c][0] for c in cut])
        place = np.concatenate([off[i+1]-len(self.ports[c])+np.flatnonzero(self.tracer[self.ports[c]])
                                for i, c in enumerate(cut)]).astype(int)
        ports = np.concatenate([self.ports[c] for c in cut])
        by, rank = np.argsort(ports[self.tracer[ports]]), np.argsort(tracers)
        plain = {(i, j): self._between(cut[i], cut[j]) for i in range(len(cut)) for j in range(i+1, len(cut))}
        angles, receive = ([slice(i, i+self.batch) for i in range(0, len(x), self.batch)]
                           for x in (self.angles, self.receive))
        shape = (len(self.angles),) if self.monostatic else (len(self.angles), len(self.receive))
        out = np.empty((len(self.media), *shape), complex)
        for index, media in enumerate(self.media):
            w = lu = f = fields = solution = far = seen = unit = None       # of the polarization before
            w, fields, exchange = np.zeros((n, n), complex, order='F'), [], {}
            for (i, j), k in plain.items():
                kij, kji = self._near_blocks(index, cut[i], cut[j], k)
                self._compare(index, cut[i], cut[j], kij, kji)
                exchange[i, j], exchange[j, i] = kij, kji
            for i, a in enumerate(cut):
                w[parts[i], parts[i]], f = self.relation[a][index].halves()
                self.relation[a][index] = None
                for j in range(len(cut)):
                    if j != i:
                        w[parts[i], parts[j]] = exchange.pop((i, j)).after(f)
                fields.append(f)
            self.checkpoint()
            mix = np.random.default_rng(n).standard_normal((2, n))
            mixed = mix @ w
            size = np.linalg.norm(mixed, axis=1)[:, None]
            lu = la.lu_factor(w, overwrite_a=True, check_finite=False)
            if not np.all(np.diag(lu[0])):
                raise np.linalg.LinAlgError('the last system is singular')

            def solution(rhs):
                load = mix @ rhs
                q = la.lu_solve(lu, rhs, overwrite_b=True, check_finite=False)
                scale = size*np.linalg.norm(q, axis=0)+np.abs(load)
                self.rounding.append(float((np.abs(mixed @ q-load)/np.where(scale > 0, scale, 1)).max(initial=0)))
                return q

            def far(flag, directions):
                """Plane waves at the ports of the cut."""
                x = np.zeros((n, len(directions)), complex, order='F')
                for i, a in enumerate(cut):
                    at = off[i]
                    for m, medium in enumerate(media):
                        p = self.points[m][a]
                        if len(p) and getattr(medium, flag):
                            x[at:at+len(p)] = self.waves(m, p, directions)
                        at += len(p)
                return x

            def seen(side, x):
                """Represented moments of the tracers under the fields ``x`` of the ports."""
                return np.vstack([self.traced[a][1][index][side] @ x[part] for a, part in zip(cut, parts)])[rank]
            unit = np.zeros((n, len(place)), complex, order='F')
            for part, f in zip(parts, fields):
                mine = np.flatnonzero((place >= part.start) & (place < part.stop))
                unit[part.start:part.stop, mine] = -f[:, place[mine]-part.start]
            unit = solution(unit)
            # The solutions for random loads of all unknowns, and random sums over them (``probed``).
            probes = np.concatenate([off[i+1]-len(self.ports[c])-PROBES+np.arange(PROBES) for i, c in enumerate(cut)])
            asked = np.empty((n, PROBES), complex, order='F')
            for part, f, at in zip(parts, fields, probes[::PROBES]):
                asked[part] = -f[:, at-part.start:at-part.start+PROBES]
            asked = solution(asked)

            def probed(x):
                return x[probes].reshape(len(cut), PROBES, -1).sum(0)

            def norm(x):
                return np.sqrt(np.mean(_square(x), axis=0))
            loads, receiving, scale = self._loads(index)
            sums = probed(asked)
            estimate = Estimate(self.mismatch[index], self.weight, scale, shape, self.n, self.active[index, self.tracers],
                                math.sqrt(np.mean(_square(sums))), max(NOISE, *self.rounding))
            alike = self.monostatic and all(m.incident == m.radiates for m in media)
            for here in angles:
                self.checkpoint()
                phi = far('incident', self.angles[here])
                rhs = np.empty(phi.shape, complex, order='F')
                for part, f in zip(parts, fields):
                    rhs[part] = -(f @ phi[part])
                q = solution(rhs)
                density, gap = q[place[by]], seen(0, phi)-self._plane(loads, self.angles[here])
                estimate.equations(here, density, gap)
                for there in ([here] if self.monostatic else receive):
                    psi = phi if alike else far('radiates', self.receive[there])
                    at = here if self.monostatic else (here, there)
                    out[index][at] = np.einsum('pa,pa->a', psi, q) if self.monostatic else q.T @ psi
                    estimate.fields(at, density, gap, (unit.T @ psi)[by],
                                    seen(1, psi)-self._plane(receiving, self.receive[there]), norm(probed(q)), norm(asked.T @ psi))
            self.error.append(estimate)
            # The equations solved differ from the true ones and are solved with rounding.
            self.residual.append(estimate.residual+max(self.rounding))
            # Beside a sharp resonance one direction makes up the inverse, whether or not a tracer is on it.
            self.condition.append(self._condition(index, unit[place[by]][:, by]))
            sizes = la.svdvals(sums, check_finite=False)
            if sizes[1] < .1*sizes[0]:
                self.condition[-1] = max(self.condition[-1], self.column[index].sum(0).max()*sizes[0]/PROBES)
        self.stats['seconds']['final'] = time.perf_counter()-clock
        self.stats['elimination_error'] = max(self.rounding)
        return out


def _balance_blocks(source):
    """First unknown of every block that the other condition estimates balance, or just 0."""
    from ghost_backend.twod.formulations.combined_regions import condition_balance_blocks
    layout = getattr(source, 'layout', None)
    blocks = condition_balance_blocks(layout) if layout is not None else None
    return np.zeros(1, int) if blocks is None else blocks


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
