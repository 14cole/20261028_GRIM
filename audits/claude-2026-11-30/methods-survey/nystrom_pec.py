"""High-order panel Nyström for conductors (one or several polygons), direct formulations, with the interior
extinction residual as an error indicator that needs no second mesh.
Layer potentials: Codex's `layers` (../../claude-2026-11-29/discretization-study/vendor/codex_coated.py).
Outside:  u = u_inc + D u - S q.   Inside a conductor the same expression must vanish (extinction).
TM: u = 0 on the surface,  S q = u_inc.      TE: q = 0,  (1/2 - D) u = u_inc.
GRIM_ROOT=<0ebf027> python nystrom_pec.py -> results/nystrom_pec.json"""
import json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "precision-review"))
import fx
from fx import methods
import codex_coated as cc
import trefftz


class Bodies:
    def __init__(self, polys, ghz, order, depth, panel_wavelengths=1.0, near_order=32):
        t0 = time.perf_counter()
        self.k = 2 * np.pi * ghz * 1e9 / cc.C0; lam = 2 * np.pi / self.k; self.polys = [trefftz.ccw(p) for p in polys]
        self.meshes = [cc.make_mesh(methods.split_graded(p, panel_wavelengths * lam, depth), order, 0) for p in self.polys]
        self.z = np.vstack([m.z for m in self.meshes]); self.w = np.concatenate([m.weights for m in self.meshes]); self.normal = np.vstack([m.normal for m in self.meshes])
        self.near = near_order; n = len(self.z); self.S = np.empty((n, n), complex); self.D = np.empty((n, n), complex)
        body = np.concatenate([np.full(len(m.z), i) for i, m in enumerate(self.meshes)]); col = 0
        for i, m in enumerate(self.meshes):
            owner = np.where(body == i, np.concatenate([mm.owner for mm in self.meshes]), -1)
            tt = np.concatenate([np.tile(mm.t, len(mm.starts)) for mm in self.meshes])
            S, D = cc.layers(m, self.z, self.k, near_order, owner, tt)
            self.S[:, col:col + len(m.z)], self.D[:, col:col + len(m.z)] = S, D; col += len(m.z)
        # interior check points: each polygon shrunk toward its centroid
        pts = []
        for p in self.polys:
            c = p.mean(0)
            for s in (0.35, 0.7):
                q = c + s * (p - c)
                for a, b in zip(q, np.roll(q, -1, 0)): pts += [a + t * (b - a) for t in (0.1, 0.37, 0.63, 0.9)]
        self.inside = np.array(pts); col = 0
        self.Si = np.empty((len(pts), n), complex); self.Di = np.empty((len(pts), n), complex)
        for m in self.meshes:
            S, D = cc.layers(m, self.inside, self.k, near_order); self.Si[:, col:col + len(m.z)], self.Di[:, col:col + len(m.z)] = S, D; col += len(m.z)
        self.assembly_s = time.perf_counter() - t0

    def solve(self, pol, angles_deg, method="plain", eta=None, chief_weight=1.0):
        """method: plain (first kind for TM, second kind for TE; both have interior resonances),
        cfie (TM only: u_s = (D - i eta S) phi, second kind, no resonances),
        chief (plain equations plus the interior extinction rows, least squares)."""
        t0 = time.perf_counter(); a = np.deg2rad(angles_deg); d = np.array([np.cos(a), np.sin(a)]); k = self.k; n = len(self.z)
        inc = np.exp(1j * k * self.z @ d); inc_in = np.exp(1j * k * self.inside @ d); nd = self.normal @ d
        if method == "cfie":
            if pol != "TM": raise ValueError("cfie here is for TM only")
            eta = k if eta is None else eta
            A = 0.5 * np.eye(n) + self.D - 1j * eta * self.S; phi = np.linalg.solve(A, -inc)
            ext = inc_in + (self.Di - 1j * eta * self.Si) @ phi          # total field inside is not zero for an indirect density; reported only
            F = np.sum(self.w[:, None] * inc * (1j * eta - 1j * k * nd) * phi, axis=0); self.cond = float(np.linalg.cond(A))
            return F, np.max(abs(ext), axis=0), time.perf_counter() - t0
        A, Ai, sign = (self.S, self.Si, -1.0) if pol == "TM" else (0.5 * np.eye(n) - self.D, self.Di, 1.0)
        if method == "plain":
            x = np.linalg.solve(A, inc)
        else:                                                           # rows: boundary equation, then extinction  u_inc + sign * Ai x = 0
            x, *_ = np.linalg.lstsq(np.vstack((A, -sign * chief_weight * Ai)), np.vstack((inc, chief_weight * inc_in)), rcond=None)
        ext = inc_in + sign * Ai @ x; self.cond = float(np.linalg.cond(A))
        F = np.sum(self.w[:, None] * inc * (x if pol == "TM" else -1j * k * nd * x), axis=0)
        return F, np.max(abs(ext), axis=0), time.perf_counter() - t0


if __name__ == "__main__":
    A = np.arange(0.0, 360.0, 2.0); rows = []
    z = np.load("../precision-review/results/ref/notch.npz"); zt = np.load("../controller-review/results/twin_fields.npz")
    cases = (("notch", [fx.NOTCH], 3.0, {p: z["ref_" + p] for p in ("TE", "TM")}), ("twin", [fx.TWIN_A, fx.TWIN_B], 4.4, {p: zt[f"ref_4.4_{p}"] for p in ("TE", "TM")}))
    for name, polys, ghz, ref in cases:
        for order, depth, pw in ((4, 2, 0.5), (4, 6, 0.5), (6, 6, 0.5), (8, 8, 0.5), (8, 12, 0.5), (10, 12, 0.5), (12, 16, 0.5), (16, 20, 0.5), (16, 28, 0.5)):
            b = Bodies(polys, ghz, order, depth, pw)
            for pol in ("TE", "TM"):
                F, ext, sec = b.solve(pol, A); e = abs(F - ref[pol]) / np.max(abs(ref[pol]))
                rows.append(dict(fixture=name, pol=pol, order=order, depth=depth, unknowns=len(b.z), assembly_s=b.assembly_s, solve_s=sec, true_error=float(e.max()),
                                 extinction_max=float(ext.max()), rank_correlation=float(np.corrcoef(np.argsort(np.argsort(e)), np.argsort(np.argsort(ext)))[0, 1])))
                print(name, pol, order, depth, len(b.z), "true %.2e  extinction %.2e  ratio %.2f  corr %.2f  %.1f+%.1f s" % (e.max(), ext.max(), e.max() / ext.max(), rows[-1]["rank_correlation"], b.assembly_s, sec), flush=True)
            json.dump(rows, open("results/nystrom_pec.json", "w"), indent=1)
