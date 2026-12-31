"""Test geometric isometries before remeshing a fundamental sector."""
from dataclasses import dataclass
from itertools import product

import numpy as np

from .native import project
from .topology import Mesh, check, norm, index, _split_polygon
from .remesh import remesh


@dataclass
class Symmetry:
    center: np.ndarray
    axes: tuple = ()
    swap: tuple = ()
    error: float = 0.

    @property
    def order(self):
        return (1<<len(self.axes))*(2 if self.swap else 1)

    def transforms(self):
        for parity in product((1, -1), repeat=len(self.axes)):
            r = np.eye(3)
            for i, sign in zip(self.axes, parity):
                r[i, i] = sign
            yield r
            if self.swap:
                a, b = self.swap
                other = r.copy()
                other[[a, b]] = r[[b, a]]
                yield other

    def planes(self):
        basis = np.eye(3)
        for i in self.axes:
            if not self.swap or i!=self.swap[0]:
                yield basis[i]
        if self.swap:
            a, b = self.swap
            yield (basis[a]-basis[b])/np.sqrt(2.)


def detect(mesh, *, cancel=None):
    """Check each block separately, including the diagonals of CAD quads."""
    center = (mesh.points.min(0)+mesh.points.max(0))/2
    t = mesh.triangles-center
    tol = mesh.size*1.e-8
    def error(op):
        worst = 0.
        for b in np.unique(mesh.block):
            check(cancel)
            original = t[mesh.block==b]
            moved = original @ op.T
            if np.max(abs(original.min((0, 1))-moved.min((0, 1))))>tol:
                return np.inf
            points = np.vstack([moved[:, 0], moved[:, 1], moved[:, 2], moved.mean(1),
                                ((moved+np.roll(moved, 1, 1))/2).reshape(-1, 3)])
            for start in range(0, len(points), 32768):
                check(cancel)
                x = points[start:start+32768]
                d = norm(project(original, x)[0]-x).max()
                if d>tol:
                    return np.inf
                worst = max(worst, float(d))
        return worst
    axes = []
    worst = 0.
    for i in range(3):
        reflection = np.eye(3)
        reflection[i, i] = -1.
        d = error(reflection)
        if d<=tol:
            axes.append(i)
            worst = max(worst, d)
    swap = ()
    for i in axes:
        for j in axes:
            if j<=i:
                continue
            exchange = np.eye(3)
            exchange[[i, j]] = exchange[[j, i]]
            d = error(exchange)
            if d<=tol:
                return Symmetry(center, tuple(axes), (i, j), max(worst, d))
    return Symmetry(center, tuple(axes), swap, worst)


def sector(mesh, symmetry):
    t = mesh.triangles-symmetry.center
    labels = mesh.block
    tol = mesh.size*2.e-10
    for direction in symmetry.planes():
        d = t@direction
        snap = abs(d)<=tol
        t[snap] -= d[snap, None]*direction
        d[snap] = 0.
        if np.any((d==0.).all(1)):
            raise ValueError("A symmetry plane contains a face")
        keep = (d>=0.).all(1)
        cut = (d.min(1)<0.) & (d.max(1)>0.)
        extra, tag = [], []
        for tri, b in zip(t[cut], labels[cut]):
            poly = _split_polygon(tri, np.zeros(3), direction, tol)[1]
            for j in range(1, len(poly)-1):
                extra.append(poly[[0, j, j+1]])
                tag.append(b)
        t = np.concatenate([t[keep], np.asarray(extra).reshape(-1, 3, 3)])
        labels = np.r_[labels[keep], np.array(tag, dtype=int)]
    return index(t, labels, weld=tol)


def replicate(piece, symmetry, tol):
    copies = []
    for op in symmetry.transforms():
        t = piece.triangles @ op.T
        if np.linalg.det(op)<0:
            t = t[:, ::-1]
        copies.append(t)
    return index(np.concatenate(copies)+symmetry.center, np.tile(piece.block, len(copies)), weld=tol)


def symmetric_mesh(original, symmetry, h, **kwargs):
    if symmetry.order==1:
        return remesh(original, h, **kwargs)
    part = sector(original, symmetry)
    refined = remesh(part, h, **kwargs)
    m = replicate(refined, symmetry, original.size*5.e-10)
    m.notes = original.notes+[
        f"Meshed one of {symmetry.order} sectors. Maximum sampled symmetry mismatch {symmetry.error:.3g} m"]
    return m
