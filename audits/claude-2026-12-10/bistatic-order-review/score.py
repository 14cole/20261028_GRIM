"""Scoring helpers: analytic bistatic series (off-centre cylinder) and grid metrics."""
import numpy as np, json
from series import reflection_coefficients, C0
from fixtures import INC, OBS, C, M, eq_area_radius
POL = {"VV": "TE", "HH": "TM"}
def analytic(pol, f, b, a, eps, scale=1.0, inc=INC, obs=OBS):
    """Stored amplitude B = -4j P on the [inc, obs] grid. scale multiplies both radii (polygon bound)."""
    k = 2 * np.pi * f * 1e9 / C0
    n, r = reflection_coefficients(pol, k, b * scale, (a * scale if a else a), eps, 1.0)
    keep = np.isfinite(r); n, r = n[keep], r[keep]
    pi, ps = np.radians(inc)[:, None], np.radians(obs)[None, :]
    P = np.tensordot(((-1.0) ** np.abs(n)) * r, np.exp(1j * n[:, None, None] * (ps - pi)[None]), 1)
    shift = np.exp(1j * k * (C[0] * (np.cos(pi) + np.cos(ps)) + C[1] * (np.sin(pi) + np.sin(ps))))
    return -4j * P * shift
def epeak(F, R): return float(np.max(np.abs(F - R)) / np.max(np.abs(R)))
def erms(F, R): return float(np.linalg.norm(F - R) / np.linalg.norm(R))
SH_I = [i for i, a in enumerate(INC)]; SH_O = [OBS.index(a) for a in INC]
def reciprocity(F):
    sub = F[:, SH_O]                     # 7x7 on shared angles
    return float(np.max(np.abs(sub - sub.T)) / np.max(np.abs(F)))
def controls(F, R):
    """Error if the solver had (a) swapped roles, (b) sorted receivers, (c) conjugated."""
    sw = F.copy(); sw[:, SH_O] = F[:, SH_O].T
    order = np.argsort(OBS)
    return dict(swapped=epeak(sw, R), sorted_receivers=epeak(F[:, order], R), conjugate=epeak(np.conj(F), R))
