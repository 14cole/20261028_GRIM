"""Least-squares Trefftz solver for 2-D scattering by polygons: outgoing Hankel sources clustered toward every
corner inside the body ("lightning" poles) plus a multipole expansion per body.  exp(+i omega t), H^(2), metres.
TM: total field zero on a conductor.  TE: normal derivative zero.  No mesh and no singular integrals."""
import time
import numpy as np
from scipy.special import hankel2

C0 = 299792458.0


def ccw(poly):
    p = np.asarray(poly, float); x, y = p[:, 0], p[:, 1]
    return p if np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)) > 0 else p[::-1]


def corner_data(poly):
    """per vertex: unit bisector pointing into the polygon, and the shorter adjacent edge length"""
    prev, nxt = np.roll(poly, 1, 0), np.roll(poly, -1, 0)
    a, b = poly - prev, nxt - poly
    la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
    na = np.column_stack((-a[:, 1], a[:, 0])) / la[:, None]; nb = np.column_stack((-b[:, 1], b[:, 0])) / lb[:, None]
    s = na + nb
    return s / np.linalg.norm(s, axis=1)[:, None], np.minimum(la, lb)


def inside_distance(poly, v, b):
    """distance from vertex v along direction b to the first other edge of the polygon"""
    best = np.inf
    for p, q in zip(poly, np.roll(poly, -1, 0)):
        e = q - p; den = b[0] * e[1] - b[1] * e[0]
        if abs(den) < 1e-14: continue
        w = p - v; t = (w[0] * e[1] - w[1] * e[0]) / den; s = (w[0] * b[1] - w[1] * b[0]) / den
        if t > 1e-9 and -1e-9 <= s <= 1 + 1e-9: best = min(best, t)
    return best


def sources(poly, k, n_pole, n_multi, sigma=4.0, reach=0.45):
    """list of (centre, order m) basis functions for one body"""
    bis, short = corner_data(poly); out = []
    for v, b, L in zip(poly, bis, short):
        d0 = reach * min(L, inside_distance(poly, v, b))
        d = d0 * np.exp(-sigma * (np.sqrt(n_pole) - np.sqrt(np.arange(1, n_pole + 1))))
        for dj in d:
            for m in (0, 1, -1): out.append((v + dj * b, m))
    c = poly.mean(0)
    out += [(c, m) for m in range(-n_multi, n_multi + 1)]
    return out


def point_in(poly, x):
    inside = False
    for p, q in zip(poly, np.roll(poly, -1, 0)):
        if (p[1] > x[1]) != (q[1] > x[1]) and x[0] < p[0] + (x[1] - p[1]) * (q[0] - p[0]) / (q[1] - p[1]): inside = not inside
    return inside


def boundary_distance(poly, x):
    best = np.inf
    for p, q in zip(poly, np.roll(poly, -1, 0)):
        e = q - p; t = np.clip(np.dot(x - p, e) / np.dot(e, e), 0, 1); best = min(best, np.linalg.norm(x - p - t * e))
    return best


def ring(poly, offset, spacing_ratio=1.0, orders=(0,)):
    """sources on lines parallel to every edge at depth `offset` inside the body, spaced by offset * spacing_ratio"""
    out = []
    for p, q in zip(poly, np.roll(poly, -1, 0)):
        e = q - p; L = np.linalg.norm(e); n_in = np.array([-e[1], e[0]]) / L
        n = max(1, int(np.ceil(L / (offset * spacing_ratio))))
        for t in (np.arange(n) + 0.5) / n:
            x = p + t * e + offset * n_in
            if point_in(poly, x) and boundary_distance(poly, x) > 0.7 * offset: out += [(x, m) for m in orders]
    return out


def samples(poly, k, n_pole, sigma=4.0, per_wavelength=24, per_pole=3, shift=0.0):
    """boundary points with normals and arc weights: uniform plus geometric clustering toward both ends of each edge"""
    X, N, W, R = [], [], [], []
    for p, q in zip(poly, np.roll(poly, -1, 0)):
        e = q - p; L = np.linalg.norm(e); n = np.array([e[1], -e[0]]) / L
        nu = max(8, int(np.ceil(per_wavelength * L * k / (2 * np.pi))))
        t = (np.arange(nu) + 0.5 + shift) / nu
        g = 0.5 * np.exp(-np.linspace(0.0, sigma * np.sqrt(n_pole) + 3.0, per_pole * n_pole) * (1 + 0.013 * shift) - 0.3 * shift / (per_pole * n_pole))
        t = np.unique(np.r_[t, g, 1 - g]); t = t[(t > 0) & (t < 1)]
        edges = np.r_[0, 0.5 * (t[1:] + t[:-1]), 1]
        X.append(p + t[:, None] * e); N.append(np.tile(n, (len(t), 1))); W.append(L * np.diff(edges)); R.append(L * np.minimum(t, 1 - t))
    return np.vstack(X), np.vstack(N), np.concatenate(W), np.concatenate(R)


def basis(src, X, N, k):
    """values and normal derivatives of H_m(k r) e^{i m theta} for every source at every point"""
    c = np.array([s[0] for s in src]); m = np.array([s[1] for s in src])
    d = X[:, None, :] - c[None, :, :]; r = np.hypot(d[..., 0], d[..., 1]); th = np.arctan2(d[..., 1], d[..., 0])
    V, G = np.empty(r.shape, complex), np.empty(r.shape, complex)
    for mm in np.unique(m):
        j = m == mm; kr = k * r[:, j]; ph = np.exp(1j * mm * th[:, j])
        h = hankel2(mm, kr); dh = 0.5 * (hankel2(mm - 1, kr) - hankel2(mm + 1, kr))
        rx, ry = d[:, j, 0] / r[:, j], d[:, j, 1] / r[:, j]
        nr = N[:, None, 0] * rx + N[:, None, 1] * ry; nt = -N[:, None, 0] * ry + N[:, None, 1] * rx
        V[:, j] = h * ph; G[:, j] = (k * dh * nr + 1j * mm * h / r[:, j] * nt) * ph
    return V, G


def far(src, k, angles_deg):
    c = np.array([s[0] for s in src]); m = np.array([s[1] for s in src]); a = np.deg2rad(angles_deg)
    d = np.column_stack((np.cos(a), np.sin(a)))
    return (1j ** m)[None, :] * np.exp(1j * np.outer(a, m)) * np.exp(1j * k * d @ c.T)


class Conductor:
    def __init__(self, bodies, ghz, n_pole=30, n_multi=None, sigma=4.0, per_wavelength=24, offsets=(), spacing_ratio=1.0, extra=()):
        t0 = time.perf_counter()
        self.k = 2 * np.pi * ghz * 1e9 / C0; self.bodies = [ccw(b) for b in bodies]
        self.src = []
        for b in self.bodies:
            R = np.max(np.linalg.norm(b - b.mean(0), axis=1))
            self.src += sources(b, self.k, n_pole, int(np.ceil(self.k * R)) + 12 if n_multi is None else n_multi, sigma)
            for off in offsets: self.src += ring(b, off, spacing_ratio)
        self.src += list(extra)
        fit = [samples(b, self.k, n_pole, sigma, per_wavelength) for b in self.bodies]
        chk = [samples(b, self.k, n_pole, sigma, per_wavelength, shift=0.37) for b in self.bodies]
        self.fit = [np.concatenate([f[i] for f in fit]) for i in range(4)]; self.chk = [np.concatenate([f[i] for f in chk]) for i in range(4)]
        self.Vf, self.Gf = basis(self.src, self.fit[0], self.fit[1], self.k)
        self.Vc, self.Gc = basis(self.src, self.chk[0], self.chk[1], self.k)
        self.setup_s = time.perf_counter() - t0

    def solve(self, pol, angles_deg, corner_power=None):
        """returns far field (unnormalised), fit residual and held-out residual per angle (weighted L2, relative)"""
        t0 = time.perf_counter(); k = self.k; a = np.deg2rad(angles_deg); d = np.column_stack((np.cos(a), np.sin(a)))
        def data(pts):
            X, N, W, R = pts; inc = np.exp(1j * k * X @ d.T)
            cp = (0.0 if pol == "TM" else 1.0) if corner_power is None else corner_power      # Neumann rows scaled by (k r_corner)^p
            return (-inc if pol == "TM" else -1j * k * (N @ d.T) * inc), (np.sqrt(W) * np.minimum(1.0, k * R) ** cp)[:, None]
        A = self.Vf if pol == "TM" else self.Gf
        rhs, w = data(self.fit); Aw = A * w; scale = np.linalg.norm(Aw, axis=0)
        coef, *_ = np.linalg.lstsq(Aw / scale, rhs * w, rcond=1e-14); coef = coef / scale[:, None]
        res_fit = np.linalg.norm((A @ coef - rhs) * w, axis=0) / np.linalg.norm(rhs * w, axis=0)
        rhs_c, wc = data(self.chk); Ac = self.Vc if pol == "TM" else self.Gc
        res_chk = np.linalg.norm((Ac @ coef - rhs_c) * wc, axis=0) / np.linalg.norm(rhs_c * wc, axis=0)
        F = np.einsum("aj,ja->a", far(self.src, k, angles_deg), coef)
        self.info = dict(unknowns=len(self.src), rows=len(self.fit[0]), solve_s=time.perf_counter() - t0, coef_norm=float(np.max(np.linalg.norm(coef, axis=0))))
        self.coef = coef
        return F, res_fit, res_chk
