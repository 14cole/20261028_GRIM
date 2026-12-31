"""Exterior impedance scattering by sources inside a surface of revolution."""

import ctypes as ct
from pathlib import Path

import numpy as np
import scipy.linalg as la

from traces import Z0, az, eta, k, pi

z = Z0 / eta


def rule(n):
    xi, wi = np.polynomial.legendre.leggauss(n)
    return 0.5 * (xi + 1), 0.5 * wi


def operator(test, src, modes, nq=16, z=z):
    assert 0 < modes <= 24
    lib = ct.CDLL(str(Path(__file__).with_name("rings.so").resolve()))
    lib.rings.restype = None
    p = lambda a: ct.c_void_p(a.ctypes.data)
    if src.shape[1] == 2:
        src = np.c_[src, np.zeros(len(src))]
    src = np.ascontiguousarray(src, dtype=float)
    test = np.ascontiguousarray(test, dtype=float)
    assert (
        test.shape[1] == 4
        and src.shape[1] == 3
        and min(test[:, 0]) > 0
        and min(src[:, 0]) > 0
    )
    xi, wi = rule(nq)
    a = np.zeros((modes, len(test) * 2, len(src) * 2), complex)
    lib.rings(
        len(test),
        len(src),
        modes,
        p(test),
        p(src),
        ct.c_double(z.real),
        ct.c_double(z.imag),
        nq,
        p(xi),
        p(wi),
        p(a),
    )
    assert np.isfinite(a).all()
    return a


def illumination(test, src, angles, modes, z=z):
    # Body axis is +x. Local meridian at azimuth around +x of zero is the xy plane.
    # HH lies in it, VV along its normal. Local radial, azimuthal, axial directions are right handed.
    a = np.radians(angles)[None, None, :]
    u = np.sin(a)
    v = np.cos(a)
    p = (2 * pi * np.arange(48) / 48)[None, :, None]
    c = np.cos(p)
    s = np.sin(p)
    r, h, nr, nh = (q[:, None, None] for q in test.T)
    phase = np.exp(-1j * k * (r * c * u + h * v))
    # HH incidence E=(v,0,-u), h=(0,-1,0). VV E=(0,1,0), h=(v,0,-u).
    tt = nh * v * c + nr * u
    pp = nh * s
    ht = -v * s
    hp = c
    a1 = -(tt - z * hp) * phase
    b1 = -(ht + z * pp) * phase
    a2 = -(pp + z * ht) * phase
    b2 = -(hp - z * tt) * phase

    def harmonics(r):
        return np.fft.fft(r, axis=1)[:, :modes].transpose(1, 0, 2) / 48

    rhs = np.stack(
        [
            np.concatenate([harmonics(a1), harmonics(b1)], axis=1),
            np.concatenate([harmonics(a2), harmonics(b2)], axis=1),
        ],
        axis=-1,
    )
    r, h = (q[:, None, None] for q in src.T[:2])
    phase = np.exp(-1j * k * (r * c * u + h * v)) / (4 * pi)
    et = -harmonics(-v * s * phase)
    ep = harmonics(c * phase)
    if src.shape[1] == 3:
        idx = src[:, 2] > 0
        et[:, idx] = harmonics(-u * phase[idx])
        ep[:, idx] = 0
    far = np.stack(
        [np.concatenate([et, ep], axis=1), np.concatenate([ep, -et], axis=1)], axis=-1
    )
    return [x.reshape(modes, x.shape[1], -1) for x in (rhs, far)]


def solution(test, weight, src, angles=az, modes=12, tol=1e-11, nq=16, diagnose=False):
    A = operator(test, src, modes, nq)
    B, F = illumination(test, src, angles, modes)
    w = np.tile(np.sqrt(weight), 2)[:, None]
    field = []
    errors = []
    coefficients = []
    for m in range(modes):
        D = A[m] * w
        y = B[m] * w
        scale = la.norm(D, axis=0)
        U, s, Vh = la.svd(D / scale, full_matrices=False, check_finite=False)
        mask = s > s[0] * tol
        x = (Vh[mask].conj().T @ (U[:, mask].conj().T @ y / s[mask, None])) / scale[
            :, None
        ]
        field.append((1 if m == 0 else 2) * np.sum(F[m] * x, axis=0))
        if diagnose:
            coefficients.append(x)
            errors.append(
                (1 if m == 0 else 2) * np.sum(abs((A[m] @ x - B[m]) * w) ** 2, axis=0)
            )
    if diagnose:
        return (
            np.array(field),
            np.array(coefficients),
            np.sqrt(np.array(errors).sum(axis=0) / sum(weight)),
        )
    return np.array(field)


def sigma(f):
    return 4 * pi * abs(np.sum(f, axis=0)) ** 2


def ball(radius, n=24, offset=0.35):
    u, w = rule(2 * n)
    t = pi * u
    test = np.c_[radius * np.sin(t), radius * np.cos(t), np.sin(t), np.cos(t)]
    p = pi * (np.arange(n) + 0.5) / n
    return test, w * np.sin(t), radius * (1 - offset) * np.c_[np.sin(p), np.cos(p)]


def disk(n=24, L=5, ncorner=6, offset=0.055, split=0.83, ng=12, axial=True, power=1):
    R = 0.58
    H = 0.09

    # Face and barrel tests graded toward each rim.
    def grid(length, num):
        xi, wi = rule(ng)
        ends = np.unique(
            np.r_[
                0,
                np.geomspace(0.06 * 10 ** (-L), 0.06, L + 1),
                np.linspace(0.06, length, num + 1),
            ]
        )
        d = np.diff(ends)
        return (ends[:-1, None] + d[:, None] * xi).ravel(), (d[:, None] * wi).ravel()

    x, w = grid(R, max(6, n // 3))
    y, v = grid(H, 2)
    tests = []
    weights = []
    sources = []
    for side in [-1, 1]:
        r = R - x
        tests.append(np.c_[r, x * 0 + H * side, 0 * x, 0 * x + side])
        tests.append(np.c_[R + y * 0, side * (H - y), y * 0 + 1, y * 0])
        weights.extend([r * w, R * v])
        a = (np.arange(n) + 0.5) / n * (R - offset)
        sources.append(np.c_[a, a * 0 + side * (H - offset)])
        b = (
            np.geomspace(offset, offset * 10 ** (-L), ncorner * L + 1)
            if L
            else np.array([offset])
        )
        sources.append(np.c_[R - b, side * (H - split * b)])
        if split != 1:
            sources.append(np.c_[R - split * b, side * (H - b)])
    m = int(np.ceil(2 * (H - offset) * n / (R - offset)))
    sources.append(
        np.c_[np.full(m, R - offset), np.linspace(-H + offset, H - offset, m + 2)[1:-1]]
    )
    t, w, s = np.vstack(tests), np.hstack(weights), np.vstack(sources)
    if axial:
        a = np.vstack([sources[0], sources[0] * [1, -1]])
        s = np.vstack([np.c_[s, np.zeros(len(s))], np.c_[a, np.ones(len(a))]])
    w *= np.minimum(1, np.hypot(t[:, 0] - R, abs(t[:, 1]) - H) / 0.06) ** power
    return t, w, s
