"""Fixtures as chain lists (polyline, left region, right region); 0 air, -1 conductor.  Left | right follows GHOST's table."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "frontier-review"))
PEC = -1


def held():
    import t1_fixture as h
    side = {3: lambda pos, neg: (0, pos), 5: lambda pos, neg: (pos, neg), 4: lambda pos, neg: (pos, PEC)}
    return [(pts, *side[kind](pos, neg)) for name, kind, pos, neg, pts, tags in h.CHAINS], dict(h.MEDIA)


def loop(pts):
    return [np.asarray(p, float) for p in pts] + [np.asarray(pts[0], float)]


def oblique():
    """Conductor quadrilateral in one coating.  The outer contour has a reentrant tip T 0.25 mm above the middle of the
    core's top face, and from T an 18 mm outer face inclined 4 degrees to the core face (gap 0.25 -> 1.5 mm)."""
    C = np.array([(-0.025, -0.010), (0.025, -0.012), (0.028, 0.010), (-0.022, 0.012)])          # counter-clockwise
    tau = (C[2] - C[3]) / np.linalg.norm(C[2] - C[3]); nrm = np.array([-tau[1], tau[0]]); M = 0.5 * (C[2] + C[3])
    T = M + 0.00025 * nrm; a = np.deg2rad(4.0); R = T + 0.018 * (np.cos(a) * tau + np.sin(a) * nrm)
    O = [(-0.036, -0.020), (0.038, -0.022), (0.040, 0.020), R, T, (-0.004, 0.024), (-0.034, 0.022)]   # counter-clockwise
    return [(loop(O), 1, 0), (loop(C), PEC, 1)], {1: (3.2 - 0.25j, 1.2 - 0.1j)}


TRI_MEDIA = {1: (2.5 - 0.1j, 1.0), 2: (4.0 - 0.3j, 1.0), 3: (6.0 - 0.5j, 1.2 - 0.1j)}
P = np.array([(-0.030, -0.018), (0.012, -0.026), (0.034, -0.004), (0.020, 0.024), (-0.014, 0.028), (-0.036, 0.006)])
J = np.array((0.002, 0.003)); A_ = P[0] + 0.6 * (P[1] - P[0]); B_ = P[2] + 0.5 * (P[3] - P[2])


def tri(variant="real"):
    """Three sectors meeting at J and at A (on an edge), B (on an edge) and P5 (a corner) of the outer contour.
    variants: real | same12 (media 1 = 2, seam kept) | noseam (media 1 = 2, seam J-B deleted) | air (no contrast) |
    reversed (every chain reversed, sides swapped)."""
    media = dict(TRI_MEDIA)
    if variant in ("same12", "noseam"): media[2] = media[1]
    if variant == "air": media = {i: (1.0, 1.0) for i in media}
    ch = [([A_, P[1], P[2], B_], 1, 0), ([B_, P[3], P[4], P[5]], 2, 0), ([P[5], P[0], A_], 3, 0),
          ([J, A_], 1, 3), ([J, B_], 2, 1), ([J, P[5]], 3, 2)]
    if variant == "noseam":
        ch = [([A_, P[1], P[2], B_, P[3], P[4], P[5]], 1, 0), ([P[5], P[0], A_], 3, 0), ([J, A_], 1, 3), ([J, P[5]], 3, 1)]; media = {1: media[1], 3: media[3]}
    if variant == "reversed": ch = [(pts[::-1], right, left) for pts, left, right in ch][::-1]
    return ch, media


def codex_junction(variant="contrast"):
    """Codex's oblique two-material seam (junction/witness.py; geometry and media copied from its source), 5 GHz."""
    NW, NE, SW, SE = np.array([-.034, .021]), np.array([.035, .019]), np.array([-.027, -.022]), np.array([.039, -.019])
    top, bottom = np.array([-.004, .018]), np.array([.006, -.025]); m1, m2 = (2.7 - .11j, 1.1 - .025j), (5.4 - .34j, 1.45 - .12j)
    if variant == "plain": return [([bottom, SW, NW, top, NE, SE, bottom], 0, 1)], {1: m1}
    ch = [([bottom, SW, NW, top], 0, 1), ([top, NE, SE, bottom], 0, 2), ([bottom, top], 1, 2)]
    if variant == "reverse": ch[2] = ([top, bottom], 2, 1)
    return ch, {1: m1, 2: m1 if variant == "equal" else m2}
