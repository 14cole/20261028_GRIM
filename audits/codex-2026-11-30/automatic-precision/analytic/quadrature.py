"""Experimental direct-trace Nyström solver for a closed PEC core in one material.

The CCW contour normals point out of the regions geometrically enclosed by
each respective loop. exp(+i omega t), outgoing H2, lengths in metres.
"""
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from numpy.polynomial.legendre import leggauss, legvander
from scipy.linalg import lu_factor, lu_solve
from scipy.linalg.lapack import zgecon
from scipy.special import hankel2

C0 = 299792458.0


@dataclass
class Mesh:
    starts: np.ndarray
    ends: np.ndarray
    lengths: np.ndarray
    panel_normal: np.ndarray
    z: np.ndarray
    weights: np.ndarray
    normal: np.ndarray
    t: np.ndarray
    owner: np.ndarray
    order: int
    inv_vander: np.ndarray


def _pair(parameter):
    if np.ndim(parameter) == 0:
        return (int(parameter), int(parameter))
    a, b = parameter
    return int(a), int(b)


def _gauss(order):
    x, w = leggauss(order)
    return (x + 1) / 2, w / 2


def make_mesh(vertices, order, depth):
    vertices = np.asarray(vertices, float)
    if vertices.ndim != 2 or vertices.shape[1] != 2 or len(vertices) < 3:
        raise ValueError("Expected at least three distinct loop vertices in metres.")
    if not np.isfinite(vertices).all() or order < 2 or depth < 0:
        raise ValueError("Invalid coordinates, polynomial order or refinement level.")
    end_vertices = np.roll(vertices, -1, axis=0)
    cross = vertices[:, 0] * end_vertices[:, 1] - vertices[:, 1] * end_vertices[:, 0]
    if np.sum(cross) <= 0:
        raise ValueError("Loops must be CCW and omit their repeated closing vertex.")
    splits = 2.0**(-np.arange(1, depth + 1))
    breaks = np.unique(np.r_[0, splits, 1 - splits, 1])
    coords = vertices[:, None, :] + (end_vertices - vertices)[:, None, :] * breaks[None, :, None]
    starts, ends = coords[:, :-1].reshape(-1, 2), coords[:, 1:].reshape(-1, 2)
    delta = ends - starts
    lengths = np.linalg.norm(delta, axis=1)
    if np.any(lengths == 0):
        raise ValueError("A zero-length panel is invalid.")
    panel_normal = np.column_stack((delta[:, 1], -delta[:, 0])) / lengths[:, None]
    t, w = _gauss(order)
    z = (starts[:, None, :] + t[:, None] * delta[:, None, :]).reshape(-1, 2)
    owner = np.repeat(np.arange(len(starts)), order)
    return Mesh(starts, ends, lengths, panel_normal, z, (lengths[:, None]*w).ravel(),
                panel_normal[owner], t, owner, order, np.linalg.inv(legvander(2*t-1, order-1)))


def layers(source, targets, k, near_order, same_owner=None, same_t=None):
    """Quadrature matrices S,D. D is principal value on its own contour."""
    u, wu = _gauss(near_order)
    p = source.order
    S = np.empty((len(targets), len(source.z)), complex)
    D = np.empty_like(S)
    delta = source.ends - source.starts
    for i, (a, length, normal) in enumerate(zip(source.starts, source.lengths, source.panel_normal)):
        cols = slice(p*i, p*(i+1))
        pos = targets - a
        t = (pos @ delta[i])/length**2
        signed = pos @ normal
        if same_owner is not None:
            own = same_owner == i
            signed[own] = 0.0
            t[own] = same_t[own]
        closest = t.clip(0, 1)
        distance = np.hypot(length*(t - closest), signed)
        far = distance > 0.9*length
        if far.any():
            r = np.hypot(length*(t[far, None] - source.t), signed[far, None])
            S[far, cols] = (-0.25j*hankel2(0, k*r)) * source.weights[cols]
            D[far, cols] = (-0.25j*k*hankel2(1, k*r)*signed[far, None]/r) * source.weights[cols]
        close = ~far
        if not close.any():
            continue
        # Split around the closest point, including endpoints of nearby panels.
        # The u^4 map integrates the same-panel weak logarithm without an
        # evaluation at the target. The straight-panel D principal value is zero.
        centre = closest[close, None]
        offsets = np.concatenate((-centre*u**4, (1-centre)*u**4), axis=1)
        weights = length*np.concatenate((centre*(4*u**3*wu), (1-centre)*(4*u**3*wu)), axis=1)
        r = np.hypot(length*((t[close,None]-centre) - offsets), signed[close,None])
        r[weights == 0] = 1.0
        eval_t = (centre + offsets).ravel()
        basis = (legvander(2*eval_t - 1, p-1) @ source.inv_vander).reshape((*r.shape, p))
        sw = -0.25j * hankel2(0, k*r) * weights
        dw = -0.25j*k * hankel2(1, k*r) * (signed[close,None]/r) * weights
        S[close, cols] = np.einsum('ij,ijp->ip', sw, basis)
        D[close, cols] = np.einsum('ij,ijp->ip', dw, basis)
    return S, D

