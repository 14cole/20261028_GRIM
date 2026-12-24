"""A fast multipole operator for GHOST's 2-D Galerkin systems.

The near field is evaluated by GHOST's own coefficient oracle. The far field
is a nested (O(N) storage) expansion of each medium's S and D potentials:

    y = near x  +  sum over media  Test^T  L2L* M2L M2M*  Source x

Three translation engines share the tree, interaction lists and products:

``multipole``  Rokhlin's cylindrical expansions with Bessel/Hankel translations.
``spectral``   The same expansions with every translation kept as its Toeplitz
               generator and applied by FFT where that is accurate.
``skeleton``   A kernel-independent FMM. An interpolative decomposition against a
               proxy circle picks a few boundary points per cluster; clusters
               then interact through ordinary Green functions of those points.

Products accept any number of right-hand sides. Every translation is a small
matrix, so ``m`` simultaneous angles turn the traversal into matrix-matrix work.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import contextvars
from dataclasses import dataclass
import math
import threading
import time

import numpy as np
import scipy.linalg as la
from scipy import sparse, special

from ghost_backend.compressed.hmatrix import ClusterTree
from ghost_backend.execution.options import single_thread_blas
from ghost_backend.twod.assembly.kernels import KernelTable, Rejected
from ghost_backend.twod.basis import values as basis_values

import native
from toeplitz import FFT_MINIMUM, Row, Toeplitz

SEPARATION = 0.8


@dataclass
class Atoms:
    """Point functionals (a + b dn) on the boundary."""
    xy: np.ndarray
    normal: np.ndarray
    a: np.ndarray
    b: np.ndarray

    def take(self, ids):
        return Atoms(self.xy[ids], self.normal[ids], self.a[ids], self.b[ids])

    @staticmethod
    def join(parts):
        return Atoms(*(np.concatenate([getattr(p, f) for p in parts])
                       for f in ('xy', 'normal', 'a', 'b')))

    def __len__(self):
        return len(self.a)


class Kernel:
    """G = i/4 H0(kr) and h = i/4 k H1(kr) = -dG/dr, from GHOST's validated tables."""
    def __init__(self, k, upper):
        self.k = complex(k)
        reach = upper if self.k.imag == 0 else min(upper, 128./(-self.k.imag))
        try:
            self.table = KernelTable(self.k, reach)
        except Rejected:
            self.table = None

    def __call__(self, r):
        out = None if self.table is None else self.table.evaluate(r)
        if out is None:
            return .25j*special.hankel2(0, self.k*r), .25j*self.k*special.hankel2(1, self.k*r)
        g, h = out[..., 0], out[..., 1]
        bad = ~np.isfinite(g) | ~np.isfinite(h)
        if np.any(bad):
            g, h = g.copy(), h.copy()
            g[bad] = .25j*special.hankel2(0, self.k*r[bad])
            h[bad] = .25j*self.k*special.hankel2(1, self.k*r[bad])
        return g, h

    def block(self, targets, sources, entries=65536):
        """(a_x + b_x dn_x)(a_y + b_y dn_y) G at every pair of atoms, in cache-sized pieces."""
        step = max(1, entries//max(1, len(targets)))
        if len(sources) <= step:
            return self._block(targets, sources)
        result = np.empty((len(targets), len(sources)), complex, order='F')
        for start in range(0, len(sources), step):
            part = slice(start, start+step)
            result[:, part] = self._block(targets, sources.take(part))
        return result

    def _block(self, targets, sources):
        d = targets.xy[:, None, :]-sources.xy[None, :, :]
        r = np.sqrt(np.einsum('ijk,ijk->ij', d, d))
        g, h = self(r)
        ry = np.einsum('ijk,jk->ij', d, sources.normal)/r
        rx = np.einsum('ijk,ik->ij', d, targets.normal)/r
        # dn_y G = h ry, dn_x G = -h rx, and the mixed derivative below.
        flux = rx*ry
        mixed = (self.k*self.k)*g*flux+(h/r)*(targets.normal @ sources.normal.T-2*flux)
        return (targets.a[:, None]*(g*sources.a+h*ry*sources.b)
                + targets.b[:, None]*(-h*rx*sources.a+mixed*sources.b))


class Boundary:
    """Quadrature points and densities of one side (sources or tests) of a medium."""
    def __init__(self, mesh, value, slope, order, quadrature):
        elements = mesh.elements
        self.width = len(elements[0].node_ids)
        x, w = np.polynomial.legendre.leggauss(quadrature)
        t = (x+1)/2
        self.q = quadrature
        self.phi = basis_values(t, self.width-1)*(w/2)[:, None]
        self.p0 = np.array([e.p0 for e in elements]); self.p1 = np.array([e.p1 for e in elements])
        self.t, self.normals = t, np.array([e.normal for e in elements])
        self.lengths = np.array([e.length for e in elements])
        self.value, self.slope = value[:, order].tocsc(), slope[:, order].tocsc()

    def atoms(self, start, stop):
        """(atoms, matrix from the tree-ordered unknowns start:stop to atom strengths)."""
        c, d = self.value[:, start:stop], self.slope[:, start:stop]
        rows = np.unique(np.concatenate((c.indices, d.indices)))
        if not len(rows):
            return None
        elements = np.unique(rows//self.width)
        local = (elements[:, None]*self.width+np.arange(self.width)).ravel()
        m, count = len(elements), stop-start
        c = c[local].toarray().reshape(m, self.width, count)
        d = d[local].toarray().reshape(m, self.width, count)
        cmax, dmax = abs(c).max((1, 2)), abs(d).max((1, 2))
        # One combined functional where the double layer is a multiple of the
        # single layer; separate ones at junctions and transmission rows.
        pivot = abs(c).reshape(m, -1).argmax(1)
        cf, df = c.reshape(m, -1), d.reshape(m, -1)
        ratio = np.zeros(m, complex)
        has = cmax > 0
        ratio[has] = df[has, pivot[has]]/cf[has, pivot[has]]
        joined = has & (abs(d-ratio[:, None, None]*c).max((1, 2)) <= 1e-13*np.maximum(dmax, 1e-300))
        parts, maps = [], []
        for keep, density, a, b in ((joined, c, 1., ratio), (has & ~joined, c, 1., None),
                                    (~joined & (dmax > 0), d, 0., 1.)):
            if not np.any(keep):
                continue
            e = elements[keep]
            points = self.p0[e][:, None, :]+self.t[None, :, None]*(self.p1[e]-self.p0[e])[:, None, :]
            total = len(e)*self.q
            slope = np.zeros(total, complex) if b is None else np.repeat(
                b[keep] if isinstance(b, np.ndarray) else np.full(len(e), b, complex), self.q)
            parts.append(Atoms(points.reshape(-1, 2), np.repeat(self.normals[e], self.q, axis=0),
                               np.full(total, a, complex), slope))
            strength = np.einsum('gb,ebn->egn', self.phi, density[keep])*self.lengths[e][:, None, None]
            maps.append(strength.reshape(total, count))
        return Atoms.join(parts), np.concatenate(maps)


def _circle_points(count):
    angle = 2*np.pi*np.arange(count)/count
    return np.column_stack((np.cos(angle), np.sin(angle)))


def order_for(k, radius, distance, tolerance):
    """Highest significant cylindrical mode of a disc seen from ``distance``."""
    z, big = abs(k)*radius, abs(k)*distance
    base, m = math.log(max(radius/distance, 1e-300)), int(z)
    # Beyond m ~ k*radius the modes decay at least as fast as (radius/distance)^(m - k*radius).
    while m < z+400:
        if m > z:
            decay = (m*(math.acosh(m/z)-math.sqrt(1-(z/m)**2)) if z > 0 else np.inf)
            grow = (m*(math.acosh(m/big)-math.sqrt(1-(big/m)**2)) if big < m else 0.)
            if min(decay-grow, 1e9) > -math.log(tolerance) if z > 1e-8 else m*(-base) > -math.log(tolerance):
                return m
        m += 1
    return m


def points_for(tolerance, degree, half, k, gap):
    """Gauss points per element that integrate basis x smooth kernel to ``tolerance``."""
    ratio = half/max(gap, 1e-300)
    for q in range(degree+2, 24):
        m = 2*q-degree
        if max(math.exp(m*math.log(max(k*half, 1e-300))-math.lgamma(m+1)), ratio**m) < .1*tolerance:
            return q
    return 24


class Skeleton:
    name = 'skeleton'

    def __init__(self, kernel, tolerance):
        self.kernel, self.tolerance = kernel, tolerance

    def basis(self, atoms, center, radius, distance, _):
        """Return (kept atoms, r x atoms interpolation) for fields beyond ``distance``."""
        modes = order_for(self.kernel.k, radius, distance, 1e-2*self.tolerance)
        points = center+distance*_circle_points(2*modes+3)
        proxy = Atoms(points, np.zeros_like(points), np.ones(len(points), complex), np.zeros(len(points), complex))
        matrix = self.kernel.block(proxy, atoms)
        # Value and normal-derivative functionals carry different units.
        scale = np.empty(len(atoms))
        norms = np.linalg.norm(matrix, axis=0)
        for kind in (abs(atoms.a) > 0, abs(atoms.a) == 0):
            if np.any(kind):
                scale[kind] = max(norms[kind].max(), 1e-300)
        matrix /= scale
        r, pivots = la.qr(matrix, mode='r', pivoting=True, overwrite_a=True, check_finite=False)
        diagonal = abs(np.diag(r))
        rank = max(1, int(np.count_nonzero(diagonal > self.tolerance*diagonal[0])))
        x = np.empty((rank, len(atoms)), complex)
        x[:, pivots[:rank]] = np.eye(rank)
        x[:, pivots[rank:]] = la.solve_triangular(r[:rank, :rank], r[:rank, rank:], check_finite=False)
        kept = pivots[:rank]
        return atoms.take(kept), x*(scale[None, :]/scale[kept][:, None])

    def translate(self, target, source):
        return self.kernel.block(target, source)


@dataclass
class Expansion:
    center: np.ndarray
    p: int
    scale: np.ndarray

    def __len__(self):
        return 2*self.p+1


class Multipole:
    name = 'multipole'

    def __init__(self, kernel, tolerance):
        self.kernel, self.k, self.tolerance = kernel, kernel.k, tolerance

    def _scale(self, p, radius):
        return FMM.expansion_scale(self.k, p, radius)

    def _modes(self, atoms, center, p, sign):
        """(a + b dn) J_m(k rho) exp(sign i m theta), m = -p..p, one row per mode."""
        d = atoms.xy-center
        rho, theta = np.hypot(d[:, 0], d[:, 1]), np.arctan2(d[:, 1], d[:, 0])
        m = np.arange(-p-1, p+2)
        j = special.jv(abs(m)[:, None], self.k*rho[None, :]) if self.k.imag else special.jv(
            abs(m)[:, None], self.k.real*rho[None, :])
        j = j*np.where((m < 0) & (m % 2 != 0), -1., 1.)[:, None]*np.exp(sign*1j*m[:, None]*theta)
        # Raising/lowering formulas for the gradient.
        down, up = (j[:-2], j[2:])
        dx = .5*self.k*(down-up)
        dy = sign*.5j*self.k*(down+up)
        return atoms.a*j[1:-1]+atoms.b*(dx*atoms.normal[:, 0]+dy*atoms.normal[:, 1])

    def _shift(self, function, rows, cols, vector, sign, generator=False):
        """function_{cols-rows}(k|v|) exp(sign i (cols-rows) phi) as a Toeplitz matrix."""
        distance, phi = math.hypot(*vector), math.atan2(vector[1], vector[0])
        top = rows+cols
        n = np.arange(0, top+1)
        z = self.k*distance if self.k.imag else self.k.real*distance
        value = function(n, z)
        n = np.arange(-top, top+1)
        full = value[abs(n)]*np.where((n < 0) & (n % 2 != 0), -1., 1.)*np.exp(sign*1j*n*phi)
        if generator:
            return full
        index = np.arange(-cols, cols+1)[None, :]-np.arange(-rows, rows+1)[:, None]
        return full[index+top]

    def leaf(self, atoms, center, radius, distance, test):
        p = order_for(self.k, radius, distance, self.tolerance)
        e = Expansion(center, p, self._scale(p, radius))
        return e, self._modes(atoms, center, p, 1 if test else -1)/e.scale[:, None]

    def merge(self, children, center, radius, distance, test):
        p = max(max(c.p for c in children), order_for(self.k, radius, distance, self.tolerance))
        e = Expansion(center, p, self._scale(p, radius))
        blocks = []
        for c in children:
            # J_m about the parent is a sum of J_n about the child for sources
            # and, transposed with the conjugate phase, for tests.
            shift = self._shift(special.jv, c.p, p, c.center-center, 1 if test else -1)
            blocks.append(shift.T*c.scale[None, :]/e.scale[:, None])
        return e, np.concatenate(blocks, axis=1)

    def translate(self, target, source):
        shift = self._shift(special.hankel2, target.p, source.p, target.center-source.center, 1)
        return .25j*shift*target.scale[:, None]*source.scale[None, :]


class Spectral(Multipole):
    """Cylindrical expansions whose translations keep only Toeplitz generators."""
    name = 'spectral'

    def merge(self, children, center, radius, distance, test):
        p = max(max(c.p for c in children), order_for(self.k, radius, distance, self.tolerance))
        e = Expansion(center, p, self._scale(p, radius))
        parts = []
        for c in children:
            g = self._shift(special.jv, c.p, p, c.center-center, 1 if test else -1, generator=True)
            parts.append(Toeplitz(g, 2*c.p+1, 2*p+1, c.scale, 1/e.scale, 2*c.p+1 >= FFT_MINIMUM).T)
        return e, Row(parts)

    def translate(self, target, source):
        g = .25j*self._shift(special.hankel2, target.p, source.p, target.center-source.center, 1, generator=True)
        # The FFT spreads rounding of the largest coefficient over every mode;
        # evanescent orders of nearby clusters make that unacceptable.
        middle = abs(g[target.p+source.p])
        safe = max(abs(g[0]), abs(g[-1])) <= middle*max(10., .05*self.tolerance/2e-16)
        rows, cols = len(target), len(source)
        return Toeplitz(g, rows, cols, target.scale, source.scale, bool(safe and min(rows, cols) >= FFT_MINIMUM))


class Tree(ClusterTree):
    """GHOST's bisection tree with enclosing circles and a two-sided separation test.

    ``even`` puts every leaf on one level and pairs clusters of equal level only, as
    ``skeleton.py`` needs. ``adjacent`` then lists each cluster's unseparated partners.
    """
    def __init__(self, coordinates, radius, leaf, separation, even=False):
        if even:
            leaf = -(-len(coordinates)//2**max(0, math.ceil(math.log2(len(coordinates)/leaf))))
        super().__init__(coordinates, radius, leaf)
        self.adjacent = {} if even else None
        xy, pad = coordinates[self.order], radius[self.order]
        count = len(self.start)
        self.center, self.disc = np.empty((count, 2)), np.empty(count)
        for k in range(count):
            part = slice(self.start[k], self.stop[k])
            lo, hi = xy[part].min(0), xy[part].max(0)
            self.center[k] = .5*(lo+hi)
            self.disc[k] = np.max(np.linalg.norm(xy[part]-self.center[k], axis=1)+pad[part])
        self.parent = np.full(count, -1)
        for k in range(count):
            if self.left[k] >= 0:
                self.parent[self.left[k]] = self.parent[self.right[k]] = k
        self.far, self.near = {}, {}
        pending = [(0, 0)]
        while pending:
            a, b = pending.pop()
            gap = np.linalg.norm(self.center[a]-self.center[b])-self.disc[a]-self.disc[b]
            if gap >= separation*max(self.disc[a], self.disc[b]):
                self.far.setdefault(a, []).append(b)
                continue
            la_, lb = self.left[a] < 0, self.left[b] < 0
            if even:
                self.adjacent.setdefault(int(a), []).append(int(b))
            if la_ and lb:
                self.near.setdefault(a, []).append(b)
            elif even:
                pending += [(i, j) for i in (self.left[a], self.right[a]) for j in (self.left[b], self.right[b])]
            elif lb or (not la_ and self.disc[a] >= self.disc[b]):
                pending += [(self.left[a], b), (self.right[a], b)]
            else:
                pending += [(a, self.left[b]), (a, self.right[b])]
        # Distance from each cluster centre to the nearest disc that a basis of
        # the cluster must represent: its own partners and every ancestor's.
        sources = {}
        for a, partners in self.far.items():
            for b in partners:
                sources.setdefault(b, []).append(a)
        self.reach = np.full((2, count), np.inf)
        inherited = [{}, {}]
        for k in range(count):          # parents precede children
            for side, lists in enumerate((self.far, sources)):
                above = inherited[side].get(self.parent[k], np.empty(0, int))
                partners = inherited[side][k] = np.concatenate((above, np.asarray(lists.get(k, []), int)))
                if len(partners):
                    d = np.linalg.norm(self.center[partners]-self.center[k], axis=1)-self.disc[partners]
                    self.reach[side, k] = d.min()


class Pool:
    """Threads with one BLAS thread each; small jobs are grouped to limit overhead."""
    def __init__(self, workers):
        self.workers = max(1, int(workers))
        self.executor = ThreadPoolExecutor(self.workers) if self.workers > 1 else None
        self.nested = threading.local()

    @contextmanager
    def team(self):
        """One BLAS thread per worker for the duration of a product."""
        if self.executor is None or getattr(self.nested, 'active', False):
            yield
            return
        self.nested.active = True
        try:
            with single_thread_blas():
                yield
        finally:
            self.nested.active = False

    def map(self, function, items):
        items = list(items)
        if self.executor is None or len(items) < 2:
            return [function(i) for i in items]
        # Worker threads must see the caller's options and kernel tables.
        with self.team():
            futures = [self.executor.submit(contextvars.copy_context().run, function, i) for i in items]
            return [f.result() for f in futures]

    def run(self, function, items, costs):
        """Statically balanced chunks for the products (order does not matter)."""
        if self.executor is None or len(items) < 2:
            for i in items:
                function(i)
            return
        chunks = [[] for _ in range(min(len(items), 4*self.workers))]
        loads = [0.]*len(chunks)
        for i, cost in sorted(zip(items, costs), key=lambda p: -p[1]):
            j = loads.index(min(loads))
            chunks[j].append(i); loads[j] += cost

        def work(chunk):
            for i in chunk:
                function(i)
        list(self.executor.map(work, sorted(chunks, key=len)))


def near_rows(oracle, tree, pool, limit=(16*1024**2)//24, stamp=lambda block: block):
    """Exact near coefficients of every leaf from GHOST's oracle."""
    def fetch(a):
        rows = tree.order[tree.start[a]:tree.stop[a]]
        ranges = [(int(tree.start[b]), int(tree.stop[b])) for b in sorted(tree.near[a], key=lambda b: tree.start[b])]
        merged = []
        for s, e in ranges:
            if merged and merged[-1][1] == s:
                merged[-1][1] = e
            else:
                merged.append([s, e])
        cols = np.concatenate([tree.order[s:e] for s, e in merged])
        step = max(1, limit//len(rows))
        parts = [oracle.get_with_error(rows, cols[i:i+step]) for i in range(0, len(cols), step)]
        if isinstance(parts[0], list):       # a TE/TM pair shares its kernel pass
            return a, merged, [stamp(np.concatenate([p[j][0] for p in parts], axis=1)) for j in range(2)]
        return a, merged, [stamp(np.concatenate([p[0] for p in parts], axis=1))]
    return pool.map(fetch, tree.near)


def _by_cluster(tasks):
    groups = {}
    for t in tasks:
        groups.setdefault(t[4], []).append(t)
    return list(groups.values())


class FMM:
    """Matrix-free-like operator: exact near blocks plus nested far translations."""
    compressed_operator = True
    # A second, flattened copy of the operator speeds up lone vectors only.
    flat_products = True
    compiled = False            # run the traversals in native.c
    stamps = seal = None        # see integrity.py

    def __init__(self, system, engine='skeleton', tolerance=1e-12, leaf=150, separation=SEPARATION,
                 quadrature=None, threads=4, near=None, tree=None, expansions=None):
        """``expansions``: (farfield.Expansions, its leaf matrices, this polarization's number) in place of SciPy's."""
        started = time.perf_counter()
        self.system, self.n = system, system.n
        self.pool = Pool(threads)
        self.programs = {}
        points = np.unique(np.round(system.coordinates, 12), axis=0)
        # Coincident densities share points, so keep the leaf in points.
        self.leaf = int(round(leaf*max(1., self.n/len(points))))
        self.tree = tree if tree is not None else Tree(system.coordinates, system.radius, self.leaf, separation)
        self.order = self.tree.order
        self.near = near if near is not None else [
            (a, m, v[0]) for a, m, v in near_rows(system.oracle, self.tree, self.pool, stamp=self._stamp)]
        self.near_seconds = time.perf_counter()-started
        started = time.perf_counter()
        mesh = system.oracle.mesh
        self.tolerance, self.engine = tolerance, engine
        self.flat_products = self.flat_products and engine != 'spectral'
        self.up, self.down, self.m2l, self.offsets = [], [], [], []
        self.sizes = [0, 0]
        self.media_slices = []
        upper = float(np.linalg.norm(np.ptp(system.coordinates, axis=0)))*1.6+1e-9
        self.levels = [np.flatnonzero(self.tree.level == d) for d in range(self.tree.level.max()+1)]
        used = np.isfinite(self.tree.reach)
        gap = float((self.tree.reach-self.tree.disc)[used].min()) if used.any() else np.inf
        longest = max(e.length for e in mesh.elements)
        self.quadrature, self.expansions = [], expansions
        for medium in system.media:
            q = quadrature or points_for(tolerance, len(mesh.elements[0].node_ids)-1, longest/2,
                                         abs(medium.k), gap)
            self.quadrature.append(q)
            before = len(self.up), len(self.down), len(self.m2l)
            self._medium(mesh, medium, engine, tolerance, q, upper)
            self.media_slices.append(tuple(map(slice, before, (len(self.up), len(self.down), len(self.m2l)))))
        self.expansions = None
        self._schedule()
        self.far_seconds = time.perf_counter()-started

    def _stamp(self, block):
        return block if self.stamps is None else self.stamps.add(block)

    def _clusters(self, mesh, medium, engine, tolerance, q, upper):
        """(states, matrices, translate) of one medium, cluster by cluster."""
        tree = self.tree
        kernel = Kernel(medium.k, upper)
        method = dict(skeleton=Skeleton, multipole=Multipole, spectral=Spectral)[engine](kernel, tolerance)
        sides = (Boundary(mesh, medium.trace, medium.flux, self.order, q),
                 Boundary(mesh, medium.charge, medium.dipole, self.order, q))
        kept = [{}, {}]; matrices = [{}, {}]
        for level in reversed(self.levels):
            jobs = [(s, k) for s in (0, 1) for k in level if np.isfinite(tree.reach[s, k])]

            def build(job):
                side, k = job
                center, radius, reach = tree.center[k], tree.disc[k], tree.reach[side, k]
                if tree.left[k] < 0:
                    found = sides[side].atoms(tree.start[k], tree.stop[k])
                    if found is None:
                        return job, None, None
                    atoms, strength = found
                    if engine != 'skeleton':
                        state, matrix = method.leaf(atoms, center, radius, reach, side == 0)
                    else:
                        state, matrix = method.basis(atoms, center, radius, reach, side == 0)
                    return job, state, self._stamp(matrix @ strength)
                children = [kept[side].get(c) for c in (tree.left[k], tree.right[k])]
                present = [c for c in children if c is not None]
                if not present:
                    return job, None, None
                if engine != 'skeleton':
                    state, matrix = method.merge(present, center, radius, reach, side == 0)
                else:
                    state, matrix = method.basis(Atoms.join(present), center, radius, reach, side == 0)
                return job, state, self._stamp(matrix)
            for (side, k), state, matrix in self.pool.map(build, jobs):
                if state is not None:
                    kept[side][k], matrices[side][k] = state, matrix

        def translate(pairs):
            def row(pair):
                parts = [method.translate(kept[0][pair[0]], kept[1][b]) for b in pair[1]]
                return Row(parts) if engine == 'spectral' else np.concatenate(parts, axis=1)
            return self.pool.map(row, pairs)
        return kept, matrices, translate

    def _batches(self, index):
        """The same from ``farfield.Expansions``, for all clusters together."""
        shared, leaves, q = self.expansions
        kept, matrices = ({}, {}), tuple(dict(leaves.get((index, q, side), {})) for side in (0, 1))
        for side in (0, 1):
            kept[side].update({k: shared.states[index][side][k] for k in matrices[side]})
            shared.merges(index, side, kept[side], matrices[side], self._stamp)
        return kept, matrices, lambda pairs: shared.translations(index, kept, pairs)

    def _medium(self, mesh, medium, engine, tolerance, q, upper):
        tree = self.tree
        kept, matrices, translate = (self._batches(len(self.media_slices)) if self.expansions else
                                     self._clusters(mesh, medium, engine, tolerance, q, upper))
        offsets = [{}, {}]
        for side in (0, 1):
            # Siblings are adjacent, so a parent reads both without copying.
            for level in self.levels:
                for k in level:
                    if k in kept[side]:
                        offsets[side][k] = (self.sizes[side], len(kept[side][k]))
                        self.sizes[side] += len(kept[side][k])
        for k, matrix in matrices[1].items():
            self.up.append(self._transfer(offsets[1], k, matrix))
        for k, matrix in matrices[0].items():
            self.down.append(self._transfer(offsets[0], k, matrix))

        decay = -complex(medium.k).imag

        pairs = []
        for a, partners in tree.far.items():
            sources = [b for b in partners if b in kept[1] and decay*(np.linalg.norm(
                tree.center[a]-tree.center[b])-tree.disc[a]-tree.disc[b]) < 40.] if a in kept[0] else []
            if sources:
                pairs.append((a, sources))

        def keep(item):
            (a, sources), block = item
            columns = np.concatenate([np.arange(offsets[1][b][0], sum(offsets[1][b])) for b in sources])
            self._stamp(columns)
            return a, offsets[0][a], columns, self._stamp(block), sources
        self.m2l += self.pool.map(keep, zip(pairs, translate(pairs)))

    @staticmethod
    def expansion_scale(k, p, radius):
        """Divisors of the modes -p..p of a disc: about the size of J_m(k radius)."""
        m = abs(np.arange(-p, p+1))
        z = max(abs(k)*radius, 1e-300)
        log = np.where(m > z, m*np.log(z/2)-special.gammaln(m+1), 0.)
        return np.exp(np.minimum(log, 0.))

    def _transfer(self, offsets, k, matrix):
        tree = self.tree
        if tree.left[k] < 0:
            span = (int(tree.start[k]), int(tree.stop[k]), True)
        else:
            children = [offsets[c] for c in (tree.left[k], tree.right[k]) if c in offsets]
            span = (children[0][0], sum(children[-1]), False)
        return int(tree.level[k]), offsets[k], span, matrix, k

    def _schedule(self):
        depth = len(self.levels)
        self.up_levels = [[t for t in self.up if t[0] == d] for d in range(depth)]
        self.down_levels = [[t for t in self.down if t[0] == d] for d in range(depth)]
        self.down_groups = [_by_cluster(level) for level in self.down_levels]
        self.up_groups = [_by_cluster(level) for level in self.up_levels]
        self.csr = None

    # -- storage ---------------------------------------------------------------
    @property
    def bytes(self):
        return sum(self.storage().values())

    def storage(self):
        return dict(near=sum(v.nbytes for _, _, v in self.near),
                    transfer=sum(t[3].nbytes for t in self.up+self.down),
                    translation=sum(t[3].nbytes+t[2].nbytes for t in self.m2l))

    def ranks(self):
        r = [t[1][1] for t in self.up+self.down]
        return dict(median=float(np.median(r)), max=int(max(r))) if r else dict(median=0., max=0)

    # -- products --------------------------------------------------------------
    def __len__(self):
        return self.n

    @property
    def shape(self):
        return self.n, self.n

    def __matmul__(self, x):
        x = np.asarray(x)
        if x.ndim == 1:
            return self.apply(x[:, None])[:, 0]
        return self.apply(x)

    def apply(self, x):
        """A @ x in the solver's ordering."""
        result = np.empty((self.n, x.shape[1]), np.result_type(x.dtype, np.complex64))
        result[self.order] = self.apply_ordered(x[self.order])
        return result

    def apply_ordered(self, x):
        if self.compiled:
            return native.product(self, x)
        if x.shape[1] <= 2 and x.dtype == np.complex128 and self.flat_products:
            return self._apply_sparse(x)
        with self.pool.team():
            return self._apply_blocks(x)

    def _apply_blocks(self, x):
        m = x.shape[1]
        x = np.ascontiguousarray(x)
        outgoing = np.zeros((self.sizes[1], m), x.dtype)
        incoming = np.zeros((self.sizes[0], m), x.dtype)
        y = np.zeros((self.n, m), x.dtype)

        def rise(t):
            _, (o, r), (s, e, leaf), matrix, _ = t
            outgoing[o:o+r] = matrix @ (x if leaf else outgoing)[s:e]
        for level in reversed(self.up_levels):
            self.pool.run(rise, level, [t[3].size for t in level])

        def cross(t):
            a, (o, r), columns, block, sources = t
            incoming[o:o+r] += block @ outgoing[columns]
        self.pool.run(cross, self.m2l, [t[3].size for t in self.m2l])

        def fall(t):
            _, (o, r), (s, e, leaf), matrix, _ = t
            (y if leaf else incoming)[s:e] += matrix.T @ incoming[o:o+r]
        # Media share leaf unknowns, so tasks that write one leaf stay together.
        for groups in self.down_groups:
            self.pool.run(lambda group: [fall(t) for t in group], groups,
                          [sum(t[3].size for t in g) for g in groups])

        def close(t):
            a, ranges, block = t
            gathered = x[ranges[0][0]:ranges[0][1]] if len(ranges) == 1 else np.concatenate(
                [x[s:e] for s, e in ranges])
            y[self.tree.start[a]:self.tree.stop[a]] += block @ gathered
        self.pool.run(close, self.near, [t[2].size for t in self.near])
        return y

    def adjoint(self, x):
        """A^H @ x in the solver's ordering (condition estimates only)."""
        if self.compiled:
            x = np.conj(np.asarray(x))
            y = native.product(self, x[self.order].reshape(self.n, -1), transposed=True)
            result = np.empty_like(y)
            result[self.order] = y.conj()
            return result.reshape(x.shape)
        x = np.conj(np.asarray(x))
        vector = x.ndim == 1
        x = np.ascontiguousarray((x[:, None] if vector else x)[self.order])
        m, lock = x.shape[1], threading.Lock()
        rising = np.zeros((self.sizes[0], m), complex)
        falling = np.zeros((self.sizes[1], m), complex)
        y = np.zeros((self.n, m), complex)
        for level in reversed(self.down_levels):
            for _, (o, r), (s, e, leaf), matrix, _ in level:
                rising[o:o+r] = matrix @ (x if leaf else rising)[s:e]

        def cross(t):
            _, (o, r), columns, block, _ = t
            value = block.T @ rising[o:o+r]
            with lock:
                falling[columns] += value

        def close(t):
            a, ranges, block = t
            value, at = block.T @ x[self.tree.start[a]:self.tree.stop[a]], 0
            with lock:
                for s, e in ranges:
                    y[s:e] += value[at:at+e-s]; at += e-s
        with self.pool.team():
            self.pool.run(cross, self.m2l, [t[3].size for t in self.m2l])
            self.pool.run(close, self.near, [t[2].size for t in self.near])
        for level in self.up_levels:
            for _, (o, r), (s, e, leaf), matrix, _ in level:
                (y if leaf else falling)[s:e] += matrix.T @ falling[o:o+r]
        result = np.empty_like(y)
        result[self.order] = y.conj()
        return result[:, 0] if vector else result

    def _apply_sparse(self, x):
        """One or two vectors: compressed sparse rows avoid per-block interpreter cost."""
        if self.csr is None:
            self.csr = self._flatten()
        near, up, cross, down = self.csr
        outgoing = np.zeros((self.sizes[1], x.shape[1]), complex)
        for matrix, rows, leaf in up:
            outgoing[rows] = matrix @ (x if leaf else outgoing)
        incoming = cross @ outgoing
        y = near @ x
        for matrix, leaf in down:
            if leaf:
                y += matrix @ incoming
            else:
                incoming += matrix @ incoming
        return y

    def _flatten(self):
        def coo(blocks, shape):
            rows = np.concatenate([np.repeat(r, len(c)) for r, c, _ in blocks])
            cols = np.concatenate([np.tile(c, len(r)) for r, c, _ in blocks])
            return sparse.csr_matrix((np.concatenate([v.ravel() for _, _, v in blocks]), (rows, cols)), shape=shape)
        near = coo([(np.arange(self.tree.start[a], self.tree.stop[a]),
                     np.concatenate([np.arange(s, e) for s, e in m]), v) for a, m, v in self.near], self.shape)
        up, down = [], []
        for level in reversed(self.up_levels):
            for leaf in (True, False):
                part = [t for t in level if t[2][2] is leaf]
                if part:
                    rows = np.concatenate([np.arange(t[1][0], sum(t[1])) for t in part])
                    place = {t[1][0]: i for t, i in zip(part, np.r_[0, np.cumsum([t[1][1] for t in part])])}
                    up.append((coo([(place[t[1][0]]+np.arange(t[1][1]), np.arange(t[2][0], t[2][1]), t[3])
                                    for t in part], (len(rows), self.n if leaf else self.sizes[1])), rows, leaf))
        for level in self.down_levels:
            for leaf in (False, True):
                part = [t for t in level if t[2][2] is leaf]
                if part:
                    down.append((coo([(np.arange(t[2][0], t[2][1]), np.arange(t[1][0], sum(t[1])), t[3].T)
                                      for t in part], (self.n if leaf else self.sizes[0], self.sizes[0])), leaf))
        cross = coo([(np.arange(t[1][0], sum(t[1])), t[2], t[3]) for t in self.m2l],
                    (self.sizes[0], self.sizes[1])) if self.m2l else sparse.csr_matrix(
                        (self.sizes[0], self.sizes[1]), dtype=complex)
        return near, up, cross, down
