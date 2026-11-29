"""My own layer on top of Codex's prototype: off-boundary Green-identity equations with probes I choose.

Nothing here comes from Codex's guard script; the potentials are evaluated with my own quadrature.

Identities (Codex's sign and scaling conventions, q~ = q / k0):
  air representation at a point that is NOT in the air (inside the outer loop):   -D0[u] + k0 S0[q~]            = u_inc
  coating representation at a point that is NOT in the coating (core, or air):     D1o[u] - beta k0 S1o[q~] + core term = 0
     core term:  TM  + k0 S1c[q~_core]        TE  - D1c[u_core]
"""
import time
import numpy as np
from numpy.polynomial.legendre import leggauss, legvander
from scipy import linalg
from scipy.special import hankel2
import codex_coated as cc
import fixtures, methods


def inside(points, poly):
    x, y = points[:, 0], points[:, 1]; flag = np.zeros(len(points), bool)
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        if a[1] != b[1]:
            flag ^= ((a[1] > y) != (b[1] > y)) & (x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    return flag


def distance(points, poly):
    best = np.full(len(points), np.inf)
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        e = b - a; t = np.clip(((points - a) @ e) / (e @ e), 0, 1)
        best = np.minimum(best, np.linalg.norm(points - (a + t[:, None] * e), axis=1))
    return best


def potentials(mesh, k, x, nq=48):
    """S and D of every panel interpolant at off-boundary points x (rows) -> (len(x), nodes)."""
    t, w = leggauss(nq); t = (t + 1) / 2; w = w / 2
    interp = legvander(2 * t - 1, mesh.order - 1) @ mesh.inv_vander          # (nq, order)
    S = np.empty((len(x), len(mesh.z)), complex); D = np.empty_like(S)
    delta = mesh.ends - mesh.starts
    for i in range(len(mesh.starts)):
        y = mesh.starts[i] + t[:, None] * delta[i]                           # (nq, 2)
        d = x[:, None, :] - y[None, :, :]
        r = np.linalg.norm(d, axis=2)
        dn = (d @ mesh.panel_normal[i]) / r
        ws = mesh.lengths[i] * w
        cols = slice(mesh.order * i, mesh.order * (i + 1))
        S[:, cols] = (-0.25j * hankel2(0, k * r) * ws) @ interp
        D[:, cols] = (-0.25j * k * hankel2(1, k * r) * dn * ws) @ interp
    return S, D


class Problem:
    DIAGNOSTICS = True   # study-only held-out operators and singular values; job.py switches them off so they are not charged

    def __init__(self, outer, core, ghz, eps, mu, order=8, depth=4, panel_wavelengths=1.0, near_order=32):
        self.eps, self.mu = complex(eps), complex(mu)
        self.k0 = 2 * np.pi * ghz * 1e9 / cc.C0; self.k1 = self.k0 * np.sqrt(self.eps * self.mu)
        lam = 2 * np.pi / abs(self.k1)
        self.outer_poly, self.core_poly = np.asarray(outer, float), np.asarray(core, float)
        self.o = cc.make_mesh(methods.split_graded(outer, panel_wavelengths * lam, depth), order, 0)
        self.c = cc.make_mesh(methods.split_graded(core, panel_wavelengths * lam, depth), order, 0)
        self.n, self.m = len(self.o.z), len(self.c.z)
        t = time.perf_counter()
        self.blocks, _ = cc._operators(self.o, self.c, self.k0, self.k1, near_order, False)
        if self.DIAGNOSTICS:
            self.held, self.hx = cc._operators(self.o, self.c, self.k0, self.k1, near_order + 8, True)
        self.assembly_s = time.perf_counter() - t

    def beta(self, pol):
        return self.mu if pol == "TM" else self.eps

    def system(self, pol, angles):
        A = cc._system(self.blocks, pol, self.beta(pol))
        d = np.array([np.cos(np.deg2rad(angles)), np.sin(np.deg2rad(angles))])
        B = np.zeros((len(A), d.shape[1]), complex); B[:self.n] = np.exp(1j * self.k0 * self.o.z @ d)
        return A, B, d

    def far_field(self, x, d):
        u, q = x[:self.n], self.k0 * x[self.n:2 * self.n]
        inc = np.exp(1j * self.k0 * self.o.z @ d)
        return np.sum(self.o.weights[:, None] * inc * (q - 1j * self.k0 * (self.o.normal @ d) * u), axis=0)

    def heldout_residual(self, pol, x, d):
        HA = cc._system(self.held, pol, self.beta(pol))
        r = HA @ x; r[:self.n] -= np.exp(1j * self.k0 * self.hx @ d)
        return float(np.max(abs(r)))

    def identities(self, pol, points_not_in_air, points_not_in_coating, d):
        """Rows (matrix, right-hand side) of the two Green identities at the given points."""
        rows, rhs = [], []
        if len(points_not_in_air):
            S, D = potentials(self.o, self.k0, points_not_in_air)
            rows.append(np.column_stack([-D, self.k0 * S, np.zeros((len(S), self.m))]))
            rhs.append(np.exp(1j * self.k0 * points_not_in_air @ d))
        if len(points_not_in_coating):
            So, Do = potentials(self.o, self.k1, points_not_in_coating)
            Sc, Dc = potentials(self.c, self.k1, points_not_in_coating)
            core = self.k0 * Sc if pol == "TM" else -Dc
            rows.append(np.column_stack([Do, -self.beta(pol) * self.k0 * So, core]))
            rhs.append(np.zeros((len(So), d.shape[1]), complex))
        return np.vstack(rows), np.vstack(rhs)

    def solve(self, pol, angles, probes=None, weight=1.0):
        """probes=None: Codex's square LU solve.  Otherwise least squares with the identities appended.

        probes = dict(core=..., coating=..., air=...) point arrays (any may be empty).
        """
        A, B, d = self.system(pol, angles)
        t = time.perf_counter()
        if probes is None:
            lu = linalg.lu_factor(A, check_finite=False)
            x = linalg.lu_solve(lu, B, check_finite=False)
            extra = dict(rows=len(A))
        else:
            C, G = self.identities(pol, np.vstack([probes["core"], probes["coating"]]), np.vstack([probes["core"], probes["air"]]), d)
            E, F = np.vstack([A, weight * C]), np.vstack([B, weight * G])
            scale = np.linalg.norm(E, axis=0)
            x = linalg.lstsq(E / scale, F, cond=None, lapack_driver="gelsy", check_finite=False)[0] / scale[:, None]
            extra = dict(rows=len(E), fitted_probe_residual=float(np.max(abs(C @ x - G))))
        elapsed = time.perf_counter() - t
        info = dict(solve_s=elapsed, relative_residual=float(np.max(np.linalg.norm(A @ x - B, axis=0) / np.linalg.norm(B, axis=0))),
                    core_trace_peak=float(np.max(abs(x[2 * self.n:]))), **extra)
        if self.DIAGNOSTICS:
            s = linalg.svdvals(A / np.linalg.norm(A, axis=0), check_finite=False)
            info.update(smallest_relative_singular_value=float(s[-1] / s[0]), heldout_collocation_residual=self.heldout_residual(pol, x, d))
        return x, self.far_field(x, d), info, d

    def validation(self, pol, x, d, points):
        C, G = self.identities(pol, np.vstack([points["core"], points["coating"]]), np.vstack([points["core"], points["air"]]), d)
        r = abs(C @ x - G)
        n_air_rows = len(points["core"]) + len(points["coating"])
        return dict(air_identity=float(np.max(r[:n_air_rows])), coating_identity_in_core=float(np.max(r[n_air_rows:n_air_rows + len(points["core"])])),
                    coating_identity_in_air=float(np.max(r[n_air_rows + len(points["core"]):])) if len(points["air"]) else 0.0)


def random_probes(outer, core, seed, counts=(8, 6, 6), clearance=0.12):
    """Uniform random points: counts in (core, coating, air), at least clearance * (smallest body dimension) from every edge."""
    rng = np.random.default_rng(seed)
    lo, hi = outer.min(axis=0), outer.max(axis=0); span = hi - lo
    margin = clearance * min(span)
    groups = dict(core=[], coating=[], air=[])
    while any(len(groups[g]) < n for g, n in zip(groups, counts)):
        p = lo - 0.3 * span + 1.6 * span * rng.random((256, 2))
        ok = (distance(p, outer) > margin) & (distance(p, core) > margin * (0.5 if True else 1))
        in_o, in_c = inside(p, outer), inside(p, core)
        for g, mask in (("core", in_c), ("coating", in_o & ~in_c), ("air", ~in_o)):
            groups[g].extend(p[ok & mask])
        if margin > 0 and len(groups["coating"]) == 0 and rng.random() < 0.05:
            margin *= 0.8                          # thin coatings: relax until points fit
    return {g: np.array(groups[g][:n]).reshape(-1, 2) for g, n in zip(groups, counts)}
