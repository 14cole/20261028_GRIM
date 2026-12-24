"""The cylindrical expansions of ``fmm.Spectral``, formed for many clusters at a time.

``Expansions`` holds what the polarizations of one frequency share: orders, scales
and translations depend on the wavenumbers and the tree alone. The leaves' matrices
come from the compiled quadrature, and the translations from one Bessel or Hankel
recurrence per batch, where ``fmm.Spectral`` calls SciPy for every cluster.
"""
import numpy as np
from scipy import special

from fmm import Expansion, Multipole, order_for, points_for
from toeplitz import FFT_MINIMUM, SHARED_MINIMUM, Row, Toeplitz

BATCH = 256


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
    def __init__(self, quadrature, tolerance, points=None):
        self.quadrature, self.tree, self.tolerance = quadrature, quadrature.tree, tolerance
        tree = self.tree
        self.media = quadrature.media[0]
        used = np.isfinite(tree.reach)
        gap = float((tree.reach-tree.disc)[used].min()) if used.any() else np.inf
        self.points = [points or points_for(tolerance, quadrature.width-1, quadrature.longest/2, abs(m.k), gap)
                       for m in self.media]
        self.methods = [Multipole(type('Wave', (), {'k': complex(m.k)})(), tolerance) for m in self.media]
        self.clusters = np.flatnonzero(used.any(0))[::-1]        # children precede parents
        self.states = [self._states(m) for m in self.methods]
        self.generators = {}

    def _states(self, method):
        """(test, source) -> cluster -> Expansion; a parent has every order of its children."""
        tree, result = self.tree, ({}, {})
        for k in self.clusters:
            for side in (0, 1):
                if np.isfinite(tree.reach[side, k]):
                    p = order_for(method.k, tree.disc[k], tree.reach[side, k], self.tolerance)
                    p = max([p]+[result[side][c].p for c in (tree.left[k], tree.right[k]) if c in result[side]])
                    result[side][k] = Expansion(tree.center[k], p, method._scale(p, tree.disc[k]))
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
            known.update(zip(missing, shifts(function, complex(self.media[i].k), [jobs[n][0] for n in missing],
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
        found = self._batch(i, side, jobs, bessel, -1 if side else 1)
        for k, children in parents:
            p, parts = kept[k].p, []
            for c in children:
                e = kept[c]
                parts.append(Toeplitz(found[c], 2*e.p+1, 2*p+1, e.scale, 1/kept[k].scale, 2*e.p+1 >= FFT_MINIMUM).T)
            matrices[k] = stamp(Row(parts))

    def translations(self, i, kept, pairs):
        """Rows of Toeplitz blocks for [(target, its sources)]."""
        tree, tests, sources = self.tree, *kept
        found = self._batch(i, 'far', {(a, b): (tree.center[a]-tree.center[b], tests[a].p+sources[b].p)
                                       for a, partners in pairs for b in partners}, hankel, 1, .25j)
        limit = max(10., .05*self.tolerance/2e-16)
        result = []
        for a, partners in pairs:
            parts = []
            for b in partners:
                g, rows, cols = found[a, b], len(tests[a]), len(sources[b])
                # See fmm.Spectral.translate: an FFT spreads the largest coefficient's rounding over every mode.
                size = min(rows, cols) if max(abs(g[0]), abs(g[-1])) <= abs(g[len(g)//2])*limit else 0
                parts.append(Toeplitz(g, rows, cols, tests[a].scale, sources[b].scale, size >= FFT_MINIMUM, size >= SHARED_MINIMUM))
            result.append(Row(parts))
        return result
