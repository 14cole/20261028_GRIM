"""Far lists built directly from nested proxy skeletons.

Every far coefficient has the form  sum_k  R_k[i] G_k C_k[j]: a row functional
(trace and/or normal derivative of a hat), the Green function of one region
wavenumber k, and a source functional (single and/or double layer of a hat).
A cluster inside a disc of radius R interacts with anything outside a disc of
radius rho > R through the regular waves J_m(kr)exp(im t) only. Skeleton rows
and columns therefore follow from *single* panel integrals of those waves,
bottom-up through the cluster tree. True coefficients are requested only at
skeleton rows x skeleton columns.
"""
import math
from ghost_backend.twod.assembly.native import construction
import numpy as np
import scipy.linalg as la
from scipy.special import hankel2, jv, j0, j1
from ghost_backend.twod.basis import values as basis_values

ORDER = 8
ALPHA = 1.6
EPS_ID = 1e-14


class Unsupported(Exception):
    pass


class Medium:
    """Row and column functionals of one region: arrays of (dof, element, local, u, n)."""
    def __init__(self, k):
        self.k = complex(k)
        self.rows, self.cols = [], []

    def freeze(self, n):
        self.row = _pack(self.rows, n)
        self.col = _pack(self.cols, n)
        return self


def _pack(items, n):
    if not items:
        z = np.empty(0, int)
        return dict(ptr=np.zeros(n+1, int), elem=z, local=z, u=z.astype(complex), n=z.astype(complex), has=np.zeros(n, bool))
    dof, elem, local, u, nn = (np.concatenate([np.asarray(x[i]).ravel() for x in items]) for i in range(5))
    keep = (dof >= 0) & ((u != 0) | (nn != 0))
    dof, elem, local, u, nn = (x[keep] for x in (dof, elem, local, u, nn))
    order = np.argsort(dof, kind='stable')
    ptr = np.r_[0, np.cumsum(np.bincount(dof, minlength=n))]
    return dict(ptr=ptr, elem=elem[order], local=local[order], u=u[order].astype(complex), n=nn[order].astype(complex),
                has=np.diff(ptr) > 0)


def _nodes(mesh):
    return np.asarray([e.node_ids for e in mesh.elements], int)


def functionals(oracle):
    """(media, special columns) of one polarization's oracle, or raise Unsupported."""
    if not hasattr(oracle, 'layout') and not all(hasattr(oracle, x) for x in ('mesh', 'kind', 'nn')):
        raise Unsupported('coefficient source without panels')
    ids = _nodes(oracle.mesh)
    ne, q = ids.shape
    E, A = np.repeat(np.arange(ne)[:, None], q, 1), np.repeat(np.arange(q)[None], ne, 0)
    one, zero = np.ones(ids.shape, complex), np.zeros(ids.shape, complex)
    special = np.empty(0, int)
    if hasattr(oracle, 'layout'):
        return _regional(oracle, ids, E, A), special
    kind, nn = oracle.kind, oracle.nn
    if kind == 'robin':
        m = Medium(oracle.k0)
        pec = oracle.pec_nodes[ids]
        m.rows.append((ids, E, A, np.where(pec, 1, oracle.alpha[:, None]*one), np.where(pec, 0, one)))
        m.cols.append((ids, E, A, one, zero))
        return [m.freeze(oracle.n)], special
    if kind == 'dielectric':
        a, b = Medium(oracle.k0), Medium(oracle.k1)
        a.rows += [(ids, E, A, one, zero), (ids+nn, E, A, zero, -one)]
        a.cols.append((ids, E, A, 1j*oracle.k0*one, one))
        b.rows += [(ids, E, A, one, zero), (ids+nn, E, A, zero, -oracle.factor*one)]
        b.cols.append((ids+nn, E, A, -one, zero))
        return [a.freeze(oracle.n), b.freeze(oracle.n)], special
    if kind == 'sheet' and q == 2:
        m = Medium(oracle.k0)
        free = ~np.isin(ids, oracle.endpoints)
        tm = oracle.pol == 'TM'
        m.rows.append((np.where(free, ids, -1), E, A, one if tm else zero, zero if tm else -one))
        s, d = (one, zero) if tm else (zero, one)
        if oracle.combination is not None:
            from ghost_backend.twod.formulations.sheet import coupling_weight
            sigma = oracle.combination['node_sigma'][ids]
            w = coupling_weight(oracle.pol, oracle.k0)
            s, d = (s, d + w*sigma) if tm else (s + w*sigma, d)
            # Sign conventions differ by loop; prove them numerically below.
        m.cols.append((ids, E, A, s, d))
        # The weak Maue form of an open end keeps an endpoint term that no
        # double layer reproduces: those columns stay exact.
        return [m.freeze(oracle.n)], np.asarray(oracle.endpoints, int)
    if kind == 'sheet_dielectric':
        L = oracle.mixed
        inverse = np.full(nn, -1, int); inverse[L.body] = np.arange(len(L.body)) + nn
        rs, cs = L.row_scale, L.col_scale
        a = Medium(oracle.k0)
        pinned = np.isin(ids, L.ends)
        solid = L.region[ids] >= 0
        flux0 = L.derivative[ids]
        a.rows.append((np.where(pinned, -1, ids), E, A, np.where(flux0, 0, one)*rs[ids], np.where(flux0, -one, 0)*rs[ids]))
        inside = inverse[ids]
        a.rows.append((inside, E, A, zero, -one*np.where(inside >= 0, rs[inside], 0)))
        a.cols.append((ids, E, A, L.s[ids]*cs[ids]*one, L.d[ids]*cs[ids]*one))
        media = [a]
        for index, (nodes, k, ratio) in enumerate(L.components):
            m = Medium(k)
            mine = L.region[ids] == index
            m.rows.append((np.where(mine & ~pinned, ids, -1), E, A, -one*rs[ids], zero))
            m.rows.append((np.where(mine, inside, -1), E, A, zero, ratio*one*np.where(inside >= 0, rs[inside], 0)))
            m.cols.append((np.where(mine, inside, -1), E, A, one*np.where(inside >= 0, cs[inside], 0), zero))
            media.append(m)
        return [m.freeze(oracle.n) for m in media], np.asarray(L.ends, int)
    raise Unsupported(kind)


def _regional(oracle, ids, E, A):
    from ghost_backend.twod.formulations.combined_regions import couplings, _source_columns
    from ghost_backend.twod.formulations.regions import _inverse_beta
    from ghost_backend.twod.constants import EPS
    mesh, layout, pol = oracle.mesh, oracle.layout, oracle.pol
    interfaces, dofs = layout['ifaces'], layout['dof_map']
    gammas = couplings(mesh, layout)
    identity = np.arange(oracle.n)
    nn = len(mesh.nodes)
    media = []
    for rid, members in layout['region_ifaces'].items():
        m = Medium(layout['region_props'][rid]['k'])
        for mi in members:
            f = interfaces[mi]
            rm, rp = f['r_m'], f['r_p']
            nodes = np.asarray(f['nodes'])
            mask = f['mask'][:, None]
            def place(offset):
                full = np.full(nn, -1, int); full[nodes] = offset + np.arange(len(nodes))
                return np.where(mask, full[ids], -1)
            ones = np.ones(ids.shape, complex)
            if rm < 0 or rp < 0:
                where = place(dofs[mi, 'plus' if rm < 0 else 'minus'][0])
                flag = np.zeros(nn, bool)
                if pol == 'TM':
                    flag[nodes] = np.abs(f['robin_alpha']) <= EPS
                pec = flag[ids]
                m.rows.append((where, E, A, np.where(pec, 1, f['robin_alpha_elements'][:, None]*ones), np.where(pec, 0, ones)))
            else:
                flux, trace = place(dofs[mi, 'minus'][0]), place(dofs[mi, 'plus'][0])
                sign = 1 if rid == rm else -1
                beta = 1 if rid == rm else -_inverse_beta(layout, f, pol)
                m.rows.append((trace, E, A, sign*ones, 0*ones))
                m.rows.append((flux, E, A, 0*ones, beta*ones))
            side = 'minus' if rm == rid else 'plus'
            m.cols.append((place(dofs[mi, side][0]), E, A, ones, 0*ones))
            if (mi, rid) in gammas:
                cc = _source_columns(layout, mi, rid, identity, nn)
                m.cols.append((np.where(mask, cc[ids], -1), E, A, 0*ones, gammas[mi, rid]*ones))
        media.append(m.freeze(oracle.n))
    return media


class Waves:
    """Panel moments of regular waves about any centre."""
    def __init__(self, mesh, order=ORDER):
        x, w = np.polynomial.legendre.leggauss(order)
        t = (x + 1)/2
        p0 = np.asarray([e.p0 for e in mesh.elements], float)
        p1 = np.asarray([e.p1 for e in mesh.elements], float)
        d = p1 - p0
        self.points = (p0[:, 0] + 1j*p0[:, 1])[:, None] + t[None]*(d[:, 0] + 1j*d[:, 1])[:, None]
        n = np.asarray([e.normal for e in mesh.elements], float)
        self.normal = n[:, 0] + 1j*n[:, 1]
        degree = len(mesh.elements[0].node_ids) - 1
        phi = np.asarray(basis_values(t, degree), float)
        if phi.shape[0] != order:
            phi = phi.T
        self.phi = phi * (w/2)[:, None]                       # gauss x local
        self.length = np.asarray([e.length for e in mesh.elements], float)

    def moments(self, f, dofs, k, centre, rho, h, m):
        """dofs x (2m+1) functional values, columns scaled by ``h``."""
        count = f['ptr'][dofs+1] - f['ptr'][dofs]
        total = int(count.sum())
        out = np.zeros((len(dofs), 2*m+1), complex)
        if not total:
            return out
        start = np.repeat(f['ptr'][dofs] - np.r_[0, np.cumsum(count)[:-1]], count) + np.arange(total)
        elem, inverse = np.unique(f['elem'][start], return_inverse=True)
        z = (self.points[elem] - centre)/rho
        shape = z.shape
        z = z.ravel()
        y = regular(k*rho*np.abs(z), m+1)
        lw = self.length[elem]
        weight = (self.phi.T[:, None, :]*lw[None, :, None])           # local x elem x gauss
        local = f['local'][start]
        u, nw = f['u'][start], f['n'][start]
        rows = np.repeat(np.arange(len(dofs)), count)
        w = weight[local, inverse]                                       # entry x gauss
        parts = np.zeros((total, 2*m+1), complex)
        need_u, need_n = np.any(u != 0), np.any(nw != 0)
        native = construction.moments(z, y, inverse, w, m+2 if need_n else m+1) if shape[1] == 8 else None
        if native is not None:
            gp, gm = native
        else:
            up = np.empty((m+2, len(z)), complex); up[0] = 1
            for i in range(1, m+2):
                np.multiply(up[i-1], z, out=up[i])
            plus, minus = up*y, up.conj()*y
            def gather(field):                                               # orders x points -> entries x orders
                v = field.reshape(len(field), *shape)[:, inverse]            # orders x entry x gauss
                return np.einsum('oeg,eg->eo', v, w)
            gp, gm = gather(plus if need_n else plus[:m+1]), gather(minus if need_n else minus[:m+1])
        if need_u:
            parts[:, m:] += u[:, None]*gp[:, :m+1]
            parts[:, :m] += u[:, None]*gm[:, m:0:-1]
        if need_n:
            nv = self.normal[f['elem'][start]]
            o = np.arange(m+1)
            hi = k*k*rho/(4*(o+1.))
            dp = -hi[None]*nv.conj()[:, None]*gp[:, 1:m+2]
            dm = -hi[None]*nv[:, None]*gm[:, 1:m+2]
            dp[:, 1:] += (o[1:]/rho)[None]*nv[:, None]*gp[:, :m]
            dm[:, 1:] += (o[1:]/rho)[None]*nv.conj()[:, None]*gm[:, :m]
            # Order zero: both neighbours are first-order waves.
            dp[:, 0] = -hi[0]*(nv.conj()*gp[:, 1] + nv*gm[:, 1])
            parts[:, m:] += nw[:, None]*dp
            parts[:, :m] += nw[:, None]*dm[:, m:0:-1]
        index = np.flatnonzero(count)
        out[index] = np.add.reduceat(parts, np.r_[0, np.cumsum(count[index])[:-1]], axis=0)
        out *= np.r_[h[m:0:-1], h[:m+1]][None]
        return out


def regular(x, m):
    """y_n = n! (2/x)^n J_n(x) for n = 0..m by normalized downward recurrence."""
    x = np.asarray(x)
    big = float(np.max(np.abs(x))) if x.size else 0.
    top = int(max(m, big)) + 24 + int(4*big**(1/3.))
    q = -(x/2)**2
    out = construction.recurrence(q, m, top)
    if out is None:
        after, now = np.zeros(x.shape, complex), np.ones(x.shape, complex)
        out = np.empty((m+1,)+x.shape, complex)
        if top <= m:
            out[top] = now
        for n in range(top, 0, -1):
            after, now = now, now + q/(n*(n+1.))*after
            if n % 64 == 0:
                scale = 1/np.maximum(np.abs(now), 1e-300)
                after, now = after*scale, now*scale
                if n <= m:
                    out[n:] *= scale
            if n-1 <= m:
                out[n-1] = now
    real = np.isrealobj(x) or not np.any(np.imag(x))
    if real:
        r = np.real(x); a, b = j0(r), np.where(r > 1e-8, 2*j1(r)/np.where(r > 1e-8, r, 1), 1.)
    else:
        a = jv(0, x); s = np.abs(x) > 1e-8; b = np.where(s, 2*jv(1, x)/np.where(s, x, 1), 1.)
    factor = (np.conj(out[0])*a + np.conj(out[1])*b)/(np.abs(out[0])**2 + np.abs(out[1])**2)
    return out*factor


def outgoing(z, m):
    """|H_n(z)| |z/2|^n / n!, n = 0..m (upward recurrence, no overflow)."""
    h = np.empty(m+2, complex)
    h[0], h[1] = hankel2(0, z), hankel2(1, z)*z/2
    q = (z/2)**2
    for n in range(1, m+1):
        h[n+1] = n/(n+1.)*h[n] - q/(n*(n+1.))*h[n-1]
    return np.abs(h[:m+1])


def truncation(k, radius, rho, eps):
    x = abs(k)*rho
    top = int(x + 40/math.log(max(rho/radius, 1.05)) + 20)
    h = outgoing(k*rho, top)
    y = np.abs(regular(np.asarray([k*radius]), top)[:, 0])
    term = h*y*np.exp(np.arange(top+1)*math.log(radius/rho))
    if not np.all(np.isfinite(term)):
        raise Unsupported('wave range')
    large = np.flatnonzero(term > eps*term.max())
    return h, min(int(large[-1])+1, top-1)


def partition(tree, alpha, contact, limit=None):
    """Ball-separated pairs, subdividing the larger cluster: far and near partners."""
    far, near = {}, {}
    centre, radius = (tree.lo + tree.hi)/2, tree.diameter/2
    def away(a, b):
        gap = np.maximum(0., np.maximum(tree.lo[b]-centre[a], centre[a]-tree.hi[b]))
        return math.hypot(*gap)
    pending = [(0, 0)]
    while pending:
        a, b = pending.pop()
        gap = tree.distance(a, b)
        if (gap >= contact*max(tree.max_radius[a], tree.max_radius[b]) and gap > 0
                and away(a, b) >= alpha*radius[a] and away(b, a) >= alpha*radius[b]):
            far.setdefault(a, []).append(b)
        elif tree.leaf(a) and tree.leaf(b):
            near.setdefault(a, []).append(b)
        elif a == b:
            for x in (tree.right[a], tree.left[a]):
                for y in (tree.right[a], tree.left[a]):
                    pending.append((x, y))
        elif tree.leaf(b) or (not tree.leaf(a) and radius[a] >= radius[b]):
            pending += [(tree.right[a], b), (tree.left[a], b)]
        else:
            pending += [(a, tree.right[b]), (a, tree.left[b])]
    for lists in (far, near):
        for k in lists:
            lists[k].sort(key=lambda c: tree.start[c])
    return far, near


def interpolation(b, eps, limit=0.):
    """b ~ L b[J]: skeleton rows J and L (full), from pivoted QR of the transpose.

    ``limit`` is the admissible Frobenius norm of b - L b[J] (up to |L|);
    ``eps`` is a relative floor on the pivots.
    """
    m = len(b)
    r, piv = la.qr(b.T, mode='r', pivoting=True, check_finite=False)
    d = np.abs(np.diag(r))
    if not len(d) or not d[0] > 0:
        return np.empty(0, int), np.zeros((m, 0), complex)
    tail = np.sqrt(np.cumsum(np.sum(np.abs(r)**2, axis=1)[::-1])[::-1])
    rank = min(int(np.count_nonzero(d > eps*d[0])), int(np.count_nonzero(tail > limit)))
    if not rank:
        return np.empty(0, int), np.zeros((m, 0), complex)
    t = la.solve_triangular(r[:rank, :rank], r[:rank, rank:], check_finite=False)
    full = np.zeros((m, rank), complex)
    full[piv[:rank], np.arange(rank)] = 1
    full[piv[rank:]] = t.T
    return piv[:rank], full


class Term:
    """One target's functionals of one region wavenumber, with its row or column scale."""
    def __init__(self, medium, side, scale, present, limits):
        self.k, self.f, self.scale, self.present, self.limits = medium.k, getattr(medium, side), scale, present, limits

    def key(self):
        return (self.k, self.scale.tobytes()) + tuple(self.f[x].tobytes() for x in ('ptr', 'elem', 'local', 'u', 'n'))


class Basis:
    """Nested skeletons and interpolation of one side, valid for every target at once.

    Polarizations stack their scaled wave moments, each in units of its own
    admissible residual, so one skeleton and one paired coefficient query
    serve both. Identical terms are entered once.
    """
    def __init__(self, tree, order, terms, waves, rho, eps):
        self.tree, self.order, self.waves, self.rho, self.eps = tree, order, waves, rho, eps
        distinct = {}
        for term in terms:
            held = distinct.setdefault(term.key(), term)
            if held is not term:
                held.limits = np.minimum(held.limits, term.limits)
                held.present = held.present | term.present
        self.terms = list(distinct.values())
        # span[c] core[c] = interpolation from the skeleton, span orthonormal.
        self.skeleton, self.span, self.core = {}, {}, {}

    def accept(self, c, result):
        self.skeleton[c], self.span[c], self.core[c] = result

    def make(self, c):
        tree = self.tree
        leaf = tree.leaf(c)
        if leaf:
            ids = np.arange(tree.start[c], tree.stop[c])
        else:
            left, right = tree.left[c], tree.right[c]
            ids = np.r_[self.skeleton[left], self.skeleton[right]]
        centre = (tree.lo[c] + tree.hi[c])/2
        z0 = centre[0] + 1j*centre[1]
        radius, rho = tree.diameter[c]/2, self.rho[c]
        dofs = self.order[ids]
        proxies, waves = [], {}
        for term in self.terms:
            if not term.present[c] or not np.any(term.f['has'][dofs]):
                continue
            if term.k not in waves:
                waves[term.k] = truncation(term.k, radius, rho, .1*self.eps)
            h, top = waves[term.k]
            p = self.waves.moments(term.f, dofs, term.k, z0, rho, h, top)
            p *= term.scale[ids, None]/term.limits[c]
            proxies.append(p)
        if not proxies:
            j, full = np.empty(0, int), np.zeros((len(ids), 0), complex)
        else:
            j, full = interpolation(np.hstack(proxies), self.eps, 1.)
            by = np.argsort(j); j, full = j[by], full[:, by]
        if leaf:
            q, r = la.qr(full, mode='economic', check_finite=False) if len(j) else (full, np.zeros((0, 0), complex))
            return ids[j], q, r
        a, b = len(self.skeleton[left]), len(self.skeleton[right])
        sl, sr = self.core[left], self.core[right]
        stacked = np.vstack([sl @ full[:a], sr @ full[a:]])
        if len(j):
            q, r = la.qr(stacked, mode='economic', check_finite=False)
        else:
            q, r = stacked, np.zeros((0, 0), complex)
        return ids[j], (q[:len(sl)], q[len(sl):]), r

    def width(self, c):
        span = self.span[c]
        return (span[0] if isinstance(span, tuple) else span).shape[1]

    def expand(self, c, x):
        """span[c] @ x through the children's transfers; only leaves hold full rows."""
        out = np.empty((self.tree.size(c), x.shape[1]), complex)
        first, pending = self.tree.start[c], [(c, x)]
        while pending:
            c, x = pending.pop()
            span = self.span[c]
            if isinstance(span, tuple):
                pending += [(self.tree.left[c], span[0] @ x), (self.tree.right[c], span[1] @ x)]
            else:
                np.matmul(span, x, out=out[self.tree.start[c]-first:self.tree.stop[c]-first])
        return out


# ---- assembly of far lists -------------------------------------------------
def distances(tree, far, alpha):
    centre, radius = (tree.lo + tree.hi)/2, tree.diameter/2
    rho = np.full(len(tree.start), np.inf)
    for a, partners in far.items():
        b = np.asarray(partners)
        for c, lo, hi in ((np.full(len(b), a), tree.lo[b], tree.hi[b]), (b, tree.lo[a][None], tree.hi[a][None])):
            gap = np.maximum(0., np.maximum(lo - centre[c], centre[c] - hi))
            np.minimum.at(rho, c, np.hypot(gap[:, 0], gap[:, 1]))
    for c in range(len(rho)):                                # preorder: parents precede children
        for child in (tree.left[c], tree.right[c]):
            if child >= 0 and np.isfinite(rho[c]):
                # Everything beyond the parent's disc is beyond the child's own share of it.
                inner = rho[c] - np.hypot(*(centre[child] - centre[c]))
                rho[child] = min(rho[child], max(inner, alpha*radius[child]))
    return rho


SLACK = 0.03


def _limits(tree, order, media, other, scale, waves, rho, target):
    """Admissible proxy residual of every cluster.

    A coefficient is a quarter of the product of a cluster's wave moments and
    the strength of the opposite functionals, so a list error of
    ``target*sqrt(m/w)`` in the Frobenius norm allows this much in the moments.
    """
    n = len(order)
    strength = np.zeros((2, n))
    mass = np.abs(waves.phi.sum(axis=0))
    for m in media:
        f = getattr(m, other)
        dof = np.repeat(np.arange(n), np.diff(f['ptr']))
        size = mass[f['local']]*waves.length[f['elem']]
        np.add.at(strength[0], dof, size*(np.abs(f['u']) + abs(m.k)*np.abs(f['n'])))
        np.add.at(strength[1], dof, size*np.abs(f['n']))
    strength = strength[:, order]*scale
    one, two = np.linalg.norm(strength, axis=1)
    m = tree.stop - tree.start
    with np.errstate(divide='ignore', invalid='ignore'):
        outer = .25*(one + np.where(np.isfinite(rho), two/rho, 0))
    return target*np.sqrt(m/n)/np.maximum(outer, 1e-300)


TRUNC = 0.1


class Plan:
    """Geometry decisions shared by the targets; raises Unsupported to keep the stock lists."""
    def __init__(self, oracle, targets):
        self.sources = list(getattr(oracle, 'oracles', [oracle]))
        if len(self.sources) != len(targets):
            raise Unsupported('targets')
        self.media = [functionals(s) for s in self.sources]
        tree = targets[0].tree
        self.far, self.near = partition(tree, ALPHA, 3.)
        self.waves = Waves(self.sources[0].mesh)
        self.rho = distances(tree, self.far, ALPHA)


def fill(plan, oracle, targets, scales, fit_scales, svd_fraction, count, partner_spool):
    """Append every far list of ``plan`` to ``targets``."""
    from ghost_backend.compressed.hmatrix import _Fetcher, _run, _ranges, _range_ids, BlockRow, HMatrixRejected
    from ghost_backend.execution.metrics import timed_stage
    first = targets[0]
    tree, order, checkpoint = first.tree, first.order, first.checkpoint
    far, rho = plan.far, plan.rho
    used = np.flatnonzero(np.isfinite(rho))
    eps = EPS_ID
    sides = {}
    for side, other, which in (('row', 'col', 0), ('col', 'row', 1)):
        terms = []
        for t, (media, _) in enumerate(plan.media):
            limits = _limits(tree, order, media, other, fit_scales[t][1-which], plan.waves, rho,
                             targets[t].tolerance*scales[t]*svd_fraction*SLACK*TRUNC)
            for m in media:
                seen = np.r_[0, np.cumsum(getattr(m, other)['has'][order])]
                present = seen[-1] - (seen[tree.stop] - seen[tree.start]) > 0
                terms.append(Term(m, side, fit_scales[t][which], present, limits))
        sides[side] = Basis(tree, order, terms, plan.waves, rho, eps)
    R, C = sides['row'], sides['col']
    unique = [R, C]
    @timed_stage('nested_bases')
    def build():
        for level in sorted(set(tree.level[used]), reverse=True):
            clusters = used[tree.level[used] == level]
            def one(c, check):
                check()
                return [b.make(c) for b in unique]
            def keep(index, result):
                for b, r in zip(unique, result):
                    b.accept(clusters[index], r)
            _run([lambda check, c=c: one(c, check) for c in clusters], keep, checkpoint)
    build()
    lists = sorted(far, key=lambda c: (-tree.level[c], tree.start[c]))
    where = [np.isin(order, special) if len(special) else None for _, special in plan.media]
    ranks = [[len(b.skeleton[c]) for c in used] for b in unique]
    # A transfer requires all descendant spans, but only directly
    # coupled clusters need their skeleton and interpolation core.
    for basis, wanted in ((R, set(far)), (C, {b for ids in far.values() for b in ids})):
        basis.waves = None
        basis.terms.clear()
        for c in set(basis.core).difference(wanted):
            del basis.core[c], basis.skeleton[c]
    plan.waves = plan.media = None
    from collections import deque
    def couple(a, check):
        a0, a1 = int(tree.start[a]), int(tree.stop[a])
        ranges = _ranges(tree, far[a])
        columns = _range_ids(ranges)
        m, w = a1 - a0, len(columns)
        result = []
        fetch = _Fetcher(oracle, order, check)
        I = R.skeleton[a]
        J = np.concatenate([C.skeleton[b] for b in far[a]])
        pending = deque(fetch(I, J))
        for t in range(len(targets)):
            d = pending.popleft()
            rs, cs = fit_scales[t]
            d *= rs[I, None]
            d *= cs[None, J]
            core = R.core[a] @ d
            del d
            parts, at = [], 0
            for b in far[a]:
                n = len(C.skeleton[b])
                parts.append(core[:, at:at+n] @ C.core[b].T)
                at += n
            core = np.hstack(parts)
            del parts
            u, sigma, vh = la.svd(core, full_matrices=False, check_finite=False)
            del core
            tail = np.hypot.accumulate(sigma[::-1])[::-1]
            limit = targets[t].tolerance*scales[t]*math.sqrt(m/w)*svd_fraction*TRUNC
            rank = int(np.count_nonzero(tail > limit))
            left = R.expand(a, u[:, :rank]*sigma[:rank])
            right, at, to = np.empty((rank, w), complex), 0, 0
            for b in far[a]:
                n, size = C.width(b), tree.size(b)
                right[:, to:to+size] = C.expand(b, vh[:rank, at:at+n].T).T
                at += n; to += size
            del u, vh
            if where[t] is not None and where[t][columns].any():
                extra = np.flatnonzero(where[t][columns])
                exact = fetch(np.arange(a0, a1), columns[extra])[t]*rs[a0:a1, None]*cs[None, columns[extra]]
                right[:, extra] = 0
                unit = np.zeros((len(extra), w), complex); unit[np.arange(len(extra)), extra] = 1
                left, right = np.hstack([left, exact]), np.vstack([right, unit])
                rank += len(extra)
            left = np.ascontiguousarray(left/rs[a0:a1, None]); right = right/cs[None, columns]
            if rank*(m + w) >= m*w:
                left, right = np.ascontiguousarray(left @ right), None
            result.append(BlockRow(a, a0, a1, ranges, left, right, 1 if right is not None else 2))
        return result, (fetch.calls, fetch.entries)
    def store(index, result):
        rows, queries = result
        sizes = [row.nbytes for row in rows]
        first.ledger.reserve(sum(sizes))
        for target, row, size in zip(targets, rows, sizes):
            target.bytes += size
            if row.v is None:
                target.dense_far_rows += 1
            (target.far if row.v is not None else target.dense_far).append(row)
        if partner_spool is not None:
            partner_spool.store_far(rows[1])
        count((queries[0], queries[1]))
    timed_stage('nested_couplings')(_run)([lambda check, a=a: couple(a, check) for a in lists], store, checkpoint)
    for b in unique:
        b.skeleton, b.span, b.core = {}, {}, {}
    plan.waves = plan.media = None
    for target in targets:
        target.nested = dict(alpha=ALPHA, eps=EPS_ID, bases=len(unique), clusters=len(used), lists=len(lists),
                             max_skeleton=max(map(max, ranks), default=0), mean_skeleton=round(float(np.mean(ranks)), 1) if len(used) else 0.)
