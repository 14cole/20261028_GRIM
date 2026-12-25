"""Cylindrical expansions of the far field, formed for many clusters at a time.

Between separated clusters the Green function is a sum over cylindrical modes (Rokhlin's
expansion): Bessel functions within a cluster and Hankel functions between two of them.
``Expansions`` holds what the polarizations of one frequency share, because orders, scales and
translations depend on the wavenumbers and the tree alone.
"""
from dataclasses import dataclass
import math

import numpy as np
from scipy import special

from ghost_backend.fmm.toeplitz import FFT_MINIMUM, SHARED_MINIMUM, Row, Toeplitz

TOLERANCE = 1e-12           # of the far field
BATCH = 256


@dataclass
class Expansion:
    """The modes -p..p of one cluster, divided by ``scale``."""
    center: np.ndarray
    p: int
    scale: np.ndarray
    rise: float = 0.            # log of how far a mode grows on the way to where the expansion must hold

    def __len__(self):
        return 2*self.p+1


def exponent(m, z):
    """The log of |H_m(z)|, and of 1/|J_m(z)|, over those of low orders."""
    return m*(math.acosh(m/z)-math.sqrt(1-(z/m)**2)) if z < m else 0.


def order_for(k, radius, distance, tolerance):
    """Highest significant cylindrical mode of a disc seen from ``distance``."""
    z, big = abs(k)*radius, abs(k)*distance
    base, m = math.log(max(radius/distance, 1e-300)), int(z)
    # Beyond m ~ k*radius the modes decay at least as fast as (radius/distance)^(m - k*radius).
    while m < z+400:
        if m > z:
            if (exponent(m, z)-exponent(m, big) if z > 1e-8 else -m*base) > -math.log(tolerance):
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


def scale_of(k, p, radius):
    """Divisors of the modes -p..p of a disc: about the size of J_m(k radius)."""
    m = abs(np.arange(-p, p+1))
    z = max(abs(k)*radius, 1e-300)
    log = np.where(m > z, m*np.log(z/2)-special.gammaln(m+1), 0.)
    return np.exp(np.minimum(log, 0.))


def hankel(k, distance, top):
    """H2_0..H2_top of k*distance, orders first, by upward recurrence (stable: H2 grows with the order)."""
    z = k*np.asarray(distance)
    value = np.empty((top+1, len(z)), complex)
    value[0], value[1] = special.hankel2(0, z), special.hankel2(1, z)
    with np.errstate(over='ignore', invalid='ignore'):      # orders that a pair in the batch does not use
        for n in range(1, top):
            value[n+1] = 2*n/z*value[n]-value[n-1]
    return value


def bessel(k, distance, top):
    z = k*np.asarray(distance) if k.imag else k.real*np.asarray(distance)
    return special.jv(np.arange(top+1)[:, None], z)


def shifts(function, k, vectors, tops, sign, scale=1.):
    """Per vector v: function_n(k|v|) exp(sign i n phi) for n = -top..top, the generator of a Toeplitz matrix."""
    vectors, tops = np.asarray(vectors, float).reshape(-1, 2), np.asarray(tops, int)
    distance, phi = np.hypot(*vectors.T), np.arctan2(vectors[:, 1], vectors[:, 0])
    result = [None]*len(tops)
    order = np.argsort(tops)
    for start in range(0, len(order), BATCH):
        ids = order[start:start+BATCH]
        top = int(tops[ids[-1]])
        value = function(k, distance[ids], max(top, 1))[:top+1]
        n = np.arange(-top, top+1)
        flip = np.where((n < 0) & (n % 2 != 0), -1., 1.)[:, None]
        with np.errstate(invalid='ignore', over='ignore'):
            full = (scale*value[abs(n)]*flip*np.exp(sign*1j*n[:, None]*phi[ids])).T
        for row, i in zip(full, ids):
            result[i] = row[top-tops[i]:top+tops[i]+1].copy()
    return result


class Expansions:
    """Orders, scales, leaf matrices and translations. ``media``: wavenumbers, by medium."""
    def __init__(self, tree, media, tolerance=TOLERANCE, quadrature=None):
        self.quadrature, self.tree, self.tolerance = quadrature, tree, tolerance
        self.growth = max(10., .05*tolerance/2e-16)         # of the modes, up to which an FFT is accurate
        self.media = [complex(k) for k in media]
        used = np.isfinite(tree.reach)
        if quadrature is not None:
            gap = float((tree.reach-tree.disc)[used].min()) if used.any() else np.inf
            self.points = [points_for(tolerance, quadrature.width-1, quadrature.longest/2, abs(k), gap) for k in self.media]
        self.clusters = np.flatnonzero(used.any(0))[::-1]        # children precede parents
        self.states = [self._states(k) for k in self.media]
        self.generators = {}

    def _states(self, wave):
        """(test, source) -> cluster -> Expansion.

        A parent's modes are sums over those of its children, for every direction at once. A child
        must therefore stand for the parent all around it, not only towards the partners: a term that
        it leaves out is needed to cancel others, which the Hankel functions amplify. From the nearest
        place where the parent must hold, the child is at least the shift between the centres closer.
        It never needs more orders than the parent, whose disc is not smaller (``tree.center_of``).
        """
        tree, result, reach = self.tree, ({}, {}), self.tree.reach.copy()
        for k in self.clusters[::-1]:           # parents precede children
            for side in (0, 1):
                if not np.isfinite(reach[side, k]):
                    continue
                p, above = order_for(wave, tree.disc[k], reach[side, k], self.tolerance), result[side].get(tree.parent[k])
                if above is not None:
                    rest = reach[side, tree.parent[k]]-np.linalg.norm(tree.center[k]-above.center)
                    needed = order_for(wave, tree.disc[k], rest, self.tolerance) if rest > tree.disc[k] else above.p
                    p, reach[side, k] = max(p, min(needed, above.p)), min(reach[side, k], rest)
                rise = exponent(p, max(reach[side, k], tree.disc[k])*abs(wave))
                result[side][k] = Expansion(tree.center[k], p, scale_of(wave, p, tree.disc[k]), rise)
        return result

    def leaves(self, pool, stamp=lambda block: block):
        """(medium, polarization, side) -> leaf -> matrix, for every medium at once."""
        tree, requests = self.tree, []
        for i, states in enumerate(self.states):
            for k in self.clusters:
                if tree.left[k] < 0:
                    pair = [states[side].get(k) for side in (0, 1)]
                    requests.append((k, i, self.points[i], tree.center[k], [-1 if e is None else e.p for e in pair],
                                     [None if e is None else e.scale for e in pair]))
        found = {}
        if requests:
            for (k, i, *_), matrices in zip(requests, self.quadrature.expansions(pool, requests)):
                for q, pair in enumerate(matrices):
                    for side, matrix in enumerate(pair):
                        if matrix is not None:
                            found.setdefault((i, q, side), {})[k] = matrix
        for blocks in found.values():
            pool.map(stamp, blocks.values())
        return found

    def _batch(self, i, kind, jobs, function, sign, scale=1.):
        """Generators for {name: (vector, top)}, kept for the other polarization."""
        known = self.generators.setdefault((i, kind), {})
        missing = [name for name in jobs if name not in known]
        if missing:
            known.update(zip(missing, shifts(function, self.media[i], [jobs[n][0] for n in missing],
                                             [jobs[n][1] for n in missing], sign, scale)))
        return known

    def merges(self, i, side, kept, matrices, stamp):
        """Add every parent's transfer matrix and state, from its children in ``kept``."""
        tree, states = self.tree, self.states[i][side]
        jobs, parents = {}, []
        for k in self.clusters:
            if tree.left[k] < 0:
                continue
            children = [c for c in (tree.left[k], tree.right[k]) if c in kept]
            if children and k in states:
                kept[k] = states[k]
                parents.append((k, children))
                jobs.update({c: (tree.center[c]-tree.center[k], kept[c].p+kept[k].p) for c in children})
        # J_m about the parent is a sum of J_n about the child for sources and, transposed
        # with the conjugate phase, for tests.
        found = self._batch(i, side, jobs, bessel, -1 if side else 1)
        for k, children in parents:
            p, parts = kept[k].p, []
            for c in children:
                e = kept[c]
                # The rounding of an FFT is as large as that of the lowest modes, but the highest ones grow later.
                spectral = 2*e.p+1 >= FFT_MINIMUM and kept[k].rise <= math.log(self.growth)
                parts.append(Toeplitz(found[c], 2*e.p+1, 2*p+1, e.scale, 1/kept[k].scale, spectral).T)
            matrices[k] = stamp(Row(parts))

    def translations(self, i, kept, pairs):
        """Rows of Toeplitz blocks for [(target, its sources)]."""
        tree, tests, sources = self.tree, *kept
        found = self._batch(i, 'far', {(a, b): (tree.center[a]-tree.center[b], tests[a].p+sources[b].p)
                                       for a, partners in pairs for b in partners}, hankel, 1, .25j)
        result = []
        for a, partners in pairs:
            parts = []
            for b in partners:
                g, rows, cols = found[a, b], len(tests[a]), len(sources[b])
                # The FFT spreads rounding of the largest coefficient over every mode; evanescent
                # orders of nearby clusters make that unacceptable.
                size = min(rows, cols) if max(abs(g[0]), abs(g[-1])) <= abs(g[len(g)//2])*self.growth else 0
                parts.append(Toeplitz(g, rows, cols, tests[a].scale, sources[b].scale, size >= FFT_MINIMUM, size >= SHARED_MINIMUM))
            result.append(Row(parts))
        return result
