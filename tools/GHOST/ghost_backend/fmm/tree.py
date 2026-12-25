"""Cluster tree of the unknowns, and the threads that work on it."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import contextvars
import math
import threading

import numpy as np

from ghost_backend.compressed.hmatrix import ClusterTree
from ghost_backend.execution.options import single_thread_blas

SEPARATION = .8             # gap between two discs over the larger radius from which they interact by translation
LEAF = 90                   # points in a cluster of the lowest level, at most


def center_of(points):
    """Centre of the smallest circle around ``points``, to a thousandth of its radius.

    With r its radius, a part of the points has a circle of radius sqrt(r^2-s^2) at most, where s is
    the shift between the centres. It is then at least 1.49 times its own radius away from every
    place 1.8 r from the first centre, the nearest that a partner can be. The middle of the bounding
    box gives half a cylinder a larger circle than the whole one, almost up to the partner.
    """
    # The outermost points in 64 directions hold the circle.
    angle, origin = np.arange(64)*(2*np.pi/64), .5*(points.min(0)+points.max(0))
    x = points[np.unique(np.argmax(points @ np.array([np.cos(angle), np.sin(angle)]), axis=0))]-origin
    held, center, radius = [], np.zeros(2), 0.
    for _ in range(100):
        distance = np.hypot(*(x-center).T)
        far = int(np.argmax(distance))
        if held and distance[far] <= radius*(1+1e-9):
            break
        # The farthest point is on the next circle, together with one or two of those on the last one.
        found = [] if held else [(0., [far], x[far])]
        for i, one in enumerate(held):
            for two in (None, *held[:i]):
                middle = .5*(x[far]+x[one]) if two is None else _through(x[far], x[one], x[two])
                size = np.hypot(*(x[far]-middle))
                if np.hypot(*(x[held]-middle).T).max() <= size*(1+1e-9) < np.inf:
                    found.append((size, [far, one]+[two]*(two is not None), middle))
        if not found:
            break
        radius, held, center = min(found, key=lambda circle: circle[0])
    return origin+center


def _through(a, b, c):
    """Centre of the circle through three points, infinitely far where they are in line."""
    b, c = b-a, c-a
    d = 2*(b[0]*c[1]-b[1]*c[0])
    return a+np.array([c[1]*(b @ b)-b[1]*(c @ c), b[0]*(c @ c)-c[0]*(b @ b)])/d if d else np.full(2, np.inf)


class Tree(ClusterTree):
    """GHOST's bisection tree with every leaf on one level, enclosing circles and pairs of equal level.

    ``near`` lists the unseparated partners of each leaf, ``far`` the partners that each cluster
    reaches by translation, and ``adjacent`` the unseparated partners of clusters on any level.
    """
    def __init__(self, coordinates, radius, leaf):
        leaf = -(-len(coordinates)//2**max(0, math.ceil(math.log2(len(coordinates)/leaf))))
        super().__init__(coordinates, radius, leaf)
        xy, pad = coordinates[self.order], radius[self.order]
        count = len(self.start)
        self.center, self.disc = np.empty((count, 2)), np.empty(count)
        for k in range(count):
            part = slice(self.start[k], self.stop[k])
            self.center[k] = center_of(xy[part])
            self.disc[k] = np.max(np.linalg.norm(xy[part]-self.center[k], axis=1)+pad[part])
        self.parent = np.full(count, -1)
        for k in range(count):
            if self.left[k] >= 0:
                self.parent[self.left[k]] = self.parent[self.right[k]] = k
        self.far, self.near, self.adjacent = {}, {}, {}
        pending = [(0, 0)]
        while pending:
            a, b = pending.pop()
            gap = np.linalg.norm(self.center[a]-self.center[b])-self.disc[a]-self.disc[b]
            if gap >= SEPARATION*max(self.disc[a], self.disc[b]):
                self.far.setdefault(a, []).append(b)
                continue
            self.adjacent.setdefault(int(a), []).append(int(b))
            if self.left[a] < 0:
                self.near.setdefault(a, []).append(b)
            else:
                pending += [(i, j) for i in (self.left[a], self.right[a]) for j in (self.left[b], self.right[b])]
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


def tree_of(coordinates, radius, leaf=None):
    """(tree of a solve, densities per point). The leaf size counts points, which densities share."""
    density = len(coordinates)/len(np.unique(np.round(coordinates, 12), axis=0))
    return Tree(coordinates, radius, int(round((leaf or LEAF)*density))), density


class Pool:
    """Threads with one BLAS thread each."""
    def __init__(self, workers):
        self.workers = max(1, int(workers))
        self.executor = ThreadPoolExecutor(self.workers) if self.workers > 1 else None
        self.nested = threading.local()

    @contextmanager
    def team(self):
        """One BLAS thread per worker for the duration of a block."""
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
