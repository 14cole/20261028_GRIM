"""Fresh implementation of per-body scattering maps for separated conductor polygons.
Each distinct body: Nyström solve (../methods-survey/nystrom_pec.py) for scaled regular waves
J_n(k r) e^{i n theta} |H_n(k R)| about the body's disk centre; outgoing coefficients from boundary moments
b_m = (-i/4) [ integral d_n(psi~_m) u  -  integral psi~_m q ],  psi~_m = J_m(k r) e^{-i m theta}.
Bodies are coupled by Graf translations of outgoing into regular waves.  exp(+i omega t), H^(2)."""
import time
import numpy as np
from scipy.special import hankel2, jv, jvp
import nystrom_pec
import t2_fixtures


class Refusal(Exception):
    pass


def local_map(poly_centred, R, ghz, L, order, depth):
    """scaled map That[m, n] = b_m * h_m for incident psi_n * h_n, both polarizations"""
    b = nystrom_pec.Bodies([poly_centred], ghz, order, depth, 0.5); k = b.k; N = np.arange(-L, L + 1); h = abs(hankel2(N, k * R))
    def waves(pts, normal=None):
        r = np.hypot(pts[:, 0], pts[:, 1]); th = np.arctan2(pts[:, 1], pts[:, 0]); e = np.exp(1j * th[:, None] * N[None, :])
        val = jv(N[None, :], k * r[:, None]) * e
        if normal is None: return val, None
        rx, ry = pts[:, 0] / r, pts[:, 1] / r; nr = normal[:, 0] * rx + normal[:, 1] * ry; nt = -normal[:, 0] * ry + normal[:, 1] * rx
        der = (k * jvp(N[None, :], k * r[:, None]) * nr[:, None] + 1j * N[None, :] * jv(N[None, :], k * r[:, None]) / r[:, None] * nt[:, None]) * e
        return val, der
    val, der = waves(b.z, b.normal); inc = val * h; vin, _ = waves(b.inside); n = len(b.z); out = {}
    # TM: combined field, u_s = (D - i eta S) phi
    A = 0.5 * np.eye(n) + b.D - 1j * k * b.S; phi = np.linalg.solve(A, -inc)
    out["TM"] = (-0.25j) * ((np.conj(der) - 1j * k * np.conj(val)) * b.w[:, None]).T @ phi * h[:, None]
    # TE: direct second kind with interior extinction rows
    u, *_ = np.linalg.lstsq(np.vstack((0.5 * np.eye(n) - b.D, -b.Di)), np.vstack((inc, vin * h)), rcond=None)
    out["TE"] = (-0.25j) * (np.conj(der) * b.w[:, None]).T @ u * h[:, None]
    return out, len(b.z)


def solve(polys, ghz, L, order, depth, angles_deg, groups=None):
    """returns fields and a cost record.  Refuses when enclosing disks intersect (unless grouped explicitly)."""
    t0 = time.perf_counter(); k = 2 * np.pi * ghz * 1e9 / 299792458.0; N = np.arange(-L, L + 1); w = len(N)
    dk = t2_fixtures.disks(polys)
    if any(np.linalg.norm(a[0] - c[0]) <= a[1] + c[1] for i, a in enumerate(dk) for c in dk[:i]): raise Refusal("enclosing disks intersect")
    maps, keys, unknowns = {}, [], []
    for p, (c, R) in zip(polys, dk):
        key = np.round(p - c, 12).tobytes(); keys.append(key)
        if key not in maps: maps[key], nu = local_map(p - c, R, ghz, L, order, depth); unknowns.append(nu)
    t_local = time.perf_counter() - t0; t1 = time.perf_counter()
    th = np.deg2rad(angles_deg); d = np.array([np.cos(th), np.sin(th)]); hs = [abs(hankel2(N, k * R)) for _, R in dk]
    inc = (1j) ** N[:, None] * np.exp(-1j * N[:, None] * th); far = (1j) ** N[:, None] * np.exp(1j * N[:, None] * th)
    phases = [np.exp(1j * k * c @ d) for c, _ in dk]; orders = np.arange(-2 * L, 2 * L + 1); fields = {}; cond = {}
    for pol in ("TE", "TM"):
        M = np.eye(w * len(polys), dtype=complex); rhs = np.empty((w * len(polys), len(th)), complex)
        for i, (ci, Ri) in enumerate(dk):
            Ti = maps[keys[i]][pol]; si = slice(i * w, (i + 1) * w); rhs[si] = Ti @ (inc * phases[i] / hs[i][:, None])
            for j, (cj, Rj) in enumerate(dk):
                if i == j: continue
                dx, dy = ci - cj; hh = hankel2(orders, k * np.hypot(dx, dy)) * np.exp(1j * orders * np.arctan2(dy, dx))
                M[si, j * w:(j + 1) * w] -= Ti @ ((hh[N[None, :] - N[:, None] + 2 * L] / hs[i][:, None]) / hs[j][None, :])
        x = np.linalg.solve(M, rhs); cond[pol] = float(np.linalg.cond(M))
        fields[pol] = -4j * sum(phases[i] * (far * x[i * w:(i + 1) * w] / hs[i][:, None]).sum(0) for i in range(len(polys)))
    return fields, dict(distinct_maps=len(maps), local_unknowns=unknowns, local_s=t_local, translations=len(polys) * (len(polys) - 1), coupled_s=time.perf_counter() - t1, coupled_size=w * len(polys), condition=cond)
