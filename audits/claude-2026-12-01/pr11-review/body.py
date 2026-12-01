"""My narrow-gap body and a plain control, as chain lists (polyline, left region, right region); 0 air, -1 conductor."""
import numpy as np
PEC = -1
PLACE = {"O": (0.0, (0.0, 0.0)), "A": (34.0, (41.3, -27.9)), "B": (214.0, (-3120.0, 4975.0))}       # rotation in degrees, translation in metres


def loop(pts): return [np.asarray(p, float) for p in pts] + [np.asarray(pts[0], float)]


def offset(C, d):
    """Counter-clockwise polygon C with edge i (C[i] -> C[i+1]) moved outward by d[i]."""
    n = len(C); lines = []
    for i in range(n):
        a, b = C[i], C[(i + 1) % n]; t = (b - a) / np.linalg.norm(b - a); nrm = np.array([t[1], -t[0]]); lines.append((a + d[i] * nrm, t))
    out = []
    for i in range(n):
        (p, t), (q, u) = lines[i - 1], lines[i]; s = np.linalg.solve(np.c_[t, -u], q - p)[0]; out.append(p + s * t)
    return np.array(out)


def gapped():
    """Conductor quadrilateral in a closed lossy coating 0.15 / 0.30 / 0.20 / 0.25 mm thick on its four faces, and a detached
    lossy bar under the lower face: 22 mm top face against the coating's 50 mm face, air gap opening from 0.10 to 0.22 mm."""
    C = np.array([(-0.025, -0.010), (0.025, -0.012), (0.028, 0.010), (-0.022, 0.012)])
    O = offset(C, [0.00015, 0.00030, 0.00020, 0.00025])
    t = (O[1] - O[0]) / np.linalg.norm(O[1] - O[0]); n = np.array([t[1], -t[0]])                 # n points down, away from the body
    b0 = O[0] + 0.012 * t + 0.00010 * n; b1 = O[0] + 0.034 * t + 0.00022 * n                      # bar's top face, right to left when counter-clockwise
    B = [b0, b0 + 0.002 * t + 0.006 * n, b1 - 0.003 * t + 0.0045 * n, b1]
    return [(loop(O), 1, 0), (loop(C), PEC, 1), (loop(B), 2, 0)], {1: (3.2 - 0.25j, 1.2 - 0.1j), 2: (5.5 - 0.6j, 1.0)}


def plain():
    """Convex conductor with unequal sides and no thin gap (mapping control)."""
    P = np.array([(-0.026, -0.011), (0.024, -0.013), (0.029, 0.004), (0.010, 0.013), (-0.021, 0.011)])
    return [(loop(P), PEC, 0)], {}


def placed(name, where):
    chains, media = globals()[name](); ang, T = PLACE[where]; a = np.deg2rad(ang); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return [([R @ np.asarray(p) + np.array(T) for p in pts], l, r) for pts, l, r in chains], media
