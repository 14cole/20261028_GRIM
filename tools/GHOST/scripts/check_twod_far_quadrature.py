"""Compare separated 2D panel integrals against independent 48-point quadrature."""
from functools import lru_cache
import itertools
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import hankel2, roots_legendre

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ghost_backend.twod import operators as op
from ghost_backend.twod.assembly.kernels import KernelTable, Rejected
from ghost_backend.twod.assembly.native.far import far_block, library
from ghost_backend.twod.basis import values, derivative_matrix


@lru_cache(None)
def table(k):
    try:
        result = KernelTable(k, 32.)
    except Rejected:
        result = KernelTable(k, 32., degree=16)
    if not result.native_checked:
        raise RuntimeError('A qualified native table is required.')
    return result


def compare(k, separation, degree, angle, source_angle, length, *, with_w=True):
    """Unit observer panel, rotated source, centre gap in longest panel lengths."""
    def direction(theta):
        tangent = np.array([np.cos(theta), np.sin(theta)])
        return tangent, np.array([-tangent[1], tangent[0]])

    u, on = direction(angle)
    v, sn = direction(source_angle)

    def points(t):
        return (t[:, None]-.5)*u, (t[:, None]-.5)*length*v + [separation, 0.]

    # No interpolated kernel, integration table or production order selection
    # in the reference. Integrate the derivative terms of W directly.
    x, w = roots_legendre(48)
    t, w = (x+1.)/2., w/2.
    obs, src = points(t)
    d = obs[:, None] - src[None, :]
    r = np.linalg.norm(d, axis=2)
    g = .25j*hankel2(0, k*r)
    radial = .25j*k*hankel2(1, k*r)
    h = (radial/r)
    basis = w[:, None]*values(t, degree)
    dbasis = w[:, None]*values(t, degree, True)
    reference = dict(S=basis.T @ g @ basis,
                     K=basis.T @ (-h*(d @ on)) @ basis,
                     D=basis.T @ (h*(d @ sn)) @ basis)
    scale = dict(S=np.max(abs(reference['S'])), K=w @ abs(radial) @ w, D=w @ abs(radial) @ w)
    wave = k*k * (on @ sn) * length
    if degree == 1 and with_w:
        reference['W'] = dbasis.T @ g @ dbasis - wave*reference['S']
        scale['W'] = np.max(abs(reference['W']))

    order = max(2 if degree == 1 else degree+3, op._graded_far_order(
        abs(k), separation, 8, degree, -k.imag > k.real))
    if degree == 1 and with_w:
        floor = op._graded_w_far_floor(k, np.array([1., length]), 3., degree)
        order = max(order, op._graded_w_far_order(floor, abs(k), separation, degree))
    t, w = op._get_quadrature(order)
    obs, src = points(t)
    result = far_block(table(k), k, obs[None], src[None], w, values(t, degree),
                       on[None], sn[None], np.ones((1, 1), bool), True, True, True, True)
    if result is None:
        raise RuntimeError('Native integration fell back.')
    s, normal, transposed = (a.reshape((degree+1, degree+1)) for a in result)
    computed = dict(S=s, K=normal, D=transposed.T)
    if degree == 1 and with_w:
        derivative = derivative_matrix(degree)
        computed['W'] = derivative.T @ s @ derivative - wave*s
    return order, {key: float(np.max(abs(computed[key]-ref))/max(scale[key], 1e-300))
                   for key, ref in reference.items()}


def main():
    if library() is None:
        raise RuntimeError('Build native kernels before running this check.')
    peak, counts, worst = {}, {}, {}
    for kl, phase, sep, (degree, with_w), pair in itertools.product(
            (.15, .5, 1., 1.5), (0., -.65, -1.27, -1.54), (3., 4.999, 5., 9.999, 10., 23.),
            ((1, False), (1, True), (2, False), (3, False)),
            ((0., 0., 1.), (0., 1.57, .1), (1.57, 1.57, 1.),
             (.32, 2.4, .7), (2.0, .4, 1.))):
        order, errors = compare(kl*np.exp(1j*phase), sep, degree, *pair, with_w=with_w)
        counts[order] = counts.get(order, 0)+1
        for key, error in errors.items():
            if error > peak.get(key, -1.):
                peak[key] = error
                worst[key] = [kl, phase, sep, degree, *pair, order, with_w]
    print(json.dumps(dict(cases=sum(counts.values()), orders=counts, peak=peak,
                          worst=worst), indent=2, allow_nan=False))
    if any(e > 1e-12 for e in peak.values()):
        raise SystemExit('Separated panel error exceeded 1e-12.')


if __name__ == '__main__':
    main()
