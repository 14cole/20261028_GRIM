"""Fixtures as chain lists (polyline, left region, right region); 0 air, -1 conductor; left | right as in GHOST's table."""
import numpy as np
PEC = -1
MEDIA = {1: (3.2 - 0.25j, 1.2 - 0.1j), 2: (5.5 - 0.6j, 1.0), 3: (2.6 - 0.05j, 1.0)}


def mixed():
    """Asymmetric conductor with a notch; a two-material coating from J1 to J2 with a seam Q-Qo; a detached
    trapezoidal bar of a third material 0.5 mm below the coating's lower face."""
    P = np.array([(-0.15, -0.04), (0.10, -0.06), (0.16, -0.01), (0.13, 0.05), (0.02, 0.06), (0.00, 0.02), (-0.03, 0.07), (-0.14, 0.05)])
    J1 = P[0] + 0.3 * (P[1] - P[0]); J2 = P[2] + 0.6 * (P[3] - P[2]); Q = P[1] + 0.4 * (P[2] - P[1])
    A, B, Qo, D, E = map(np.array, ((-0.06, -0.056), (0.104, -0.069), (0.1298, -0.0469), (0.170, -0.012), (0.150, 0.030)))
    t = (B - A) / np.linalg.norm(B - A); n = np.array([t[1], -t[0]])                      # n points away from the coating (down)
    b = [A + 0.03 * t + 0.0005 * n, A + 0.11 * t + 0.0005 * n, A + 0.11 * t + 0.0075 * n, A + 0.03 * t + 0.0125 * n]
    chains = [([J1, P[0], P[7], P[6], P[5], P[4], P[3], J2], 0, PEC),      # bare conductor, air on the left
              ([Q, P[1], J1], 1, PEC), ([J2, P[2], Q], 2, PEC),            # coated conductor
              ([Qo, B, A, J1], 0, 1), ([J2, E, D, Qo], 0, 2),              # coating outer faces
              ([Q, Qo], 2, 1),                                            # material seam
              ([b[0], b[1], b[2], b[3], b[0]], 0, 3)]                      # detached bar
    return chains, dict(MEDIA)


def plain():
    """Convex conductor with unequal sides (control)."""
    P = np.array([(-0.16, -0.05), (0.12, -0.07), (0.18, 0.00), (0.09, 0.07), (-0.10, 0.06)])
    return [([*P[::-1], P[-1]], 0, PEC)], {}
