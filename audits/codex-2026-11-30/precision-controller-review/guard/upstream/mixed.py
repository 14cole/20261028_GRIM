"""Mixed-material fixture and a general GHOST geometry writer with optional corner grading.

Body (metres, before scaling): the wedge conductor of fixtures.py inside the same six-sided outer contour, with the
coating cut by the line x = 0 into a left region (medium 1) and a right region (medium 2); plus a separate
triangular dielectric rod (medium 3) 9 mm from the coating.  Four junctions where three media meet.

text(media, scale, density, layers, ratio, fixed)  ->  GHOST geometry text
  density  points per wavelength for GHOST's own meshing (negative-N convention)
  layers   0: edges as submitted.  > 0: every edge is written as collinear primitives, the pieces touching each
           vertex of the drawing (corners and junctions) halved (ratio 0.5) `layers` times toward it.
  fixed    None: every primitive keeps the wavelength-based density, so Automatic may coarsen or refine it.
           h (metres at scale 1 are NOT implied: h is absolute): uniform pieces of length <= h, one element each.
"""
import numpy as np
import fixtures

O, C = fixtures.OUTER, fixtures.CORE
Ob, Ot = np.array([0.0, -0.024 + (95 / 145) * -0.006]), np.array([0.0, 0.032 - (46 / 138) * 0.001])
Cb, Ct = np.array([0.0, -0.015 - (85 / 130) * 0.007]), np.array([0.0, 0.020 + (40 / 120) * 0.004])
ROD = np.array([[0.060, 0.047], [0.100, 0.041], [0.086, 0.066]])       # counter-clockwise
MEDIA = {1: (3.2 - 0.15j, 1.0), 2: (2.4 - 0.1j, 1.5 - 0.2j), 3: (5.0 - 0.3j, 1.0)}
SAME = {1: (3.2 - 0.15j, 1.0), 2: (3.2 - 0.15j, 1.0)}                   # identity check: reproduces the wedge

# (name, type, pos, neg, polyline in drawing order); closed contours are drawn clockwise
CHAINS = [
    ("outer_left", 3, 1, 0, [Ob, O[0], O[5], Ot]),
    ("outer_right", 3, 2, 0, [Ot, O[4], O[3], O[2], O[1], Ob]),
    ("cut_low", 5, 1, 2, [Ob, Cb]),          # drawn toward +y: left-hand normal points into the left region
    ("cut_high", 5, 1, 2, [Ct, Ot]),
    ("core_left", 4, 1, 0, [Cb, C[0], C[4], Ct]),
    ("core_right", 4, 2, 0, [Ct, C[3], C[2], C[1], Cb]),
    ("rod", 3, 3, 0, [ROD[0], ROD[2], ROD[1], ROD[0]]),
]


def breaks(length, layers, ratio, h):
    n = 1 if h is None else max(1, int(np.ceil(length / h)))
    end = (1.0 / n) * ratio ** np.arange(1, layers + 1)
    return np.unique(np.r_[np.arange(n + 1) / n, end, 1 - end])


def text(media=MEDIA, scale=1.0, density=20, layers=0, ratio=0.5, fixed=None, rod=True, chains=None):
    lines = ["Title: mixed"]
    for name, kind, pos, neg, pts in (chains or CHAINS):
        if name == "rod" and not rod: continue
        lines += [f"Segment: {name} {kind}", f"properties: {kind} {1 if fixed else -int(density)} 0 {pos} {neg}"]
        for a, b in zip(pts[:-1], pts[1:]):
            a, b = scale * np.asarray(a, float), scale * np.asarray(b, float)
            t = breaks(float(np.linalg.norm(b - a)), layers, ratio, fixed) if (layers or fixed) else np.array([0.0, 1.0])
            for s0, s1 in zip(t[:-1], t[1:]):
                lines.append(" ".join(f"{x:.17g}" for x in (*(a + s0 * (b - a)), *(a + s1 * (b - a)))))
    lines += ["IBCS_Resistances:", "", "Dielectrics:"]
    for i, (e, m) in sorted(media.items()):
        e, m = complex(e), complex(m)
        lines.append(f"{i} {e.real:.17g} {e.imag:.17g} {m.real:.17g} {m.imag:.17g}")
    return "\n".join(lines) + "\n"


def wedge_text(**kw):
    """The single-coating wedge through the same writer (closed loops, clockwise)."""
    chains = [("coating", 3, 1, 0, list(O[::-1]) + [O[-1]]), ("core", 4, 1, 0, list(C[::-1]) + [C[-1]])]
    return text(media={1: (3.2 - 0.15j, 1.0)}, chains=chains, **kw)


def shortest_wavelength(ghz, media=MEDIA):
    return fixtures.C0 / (ghz * 1e9) / max(abs(np.sqrt(complex(e) * complex(m))) for e, m in media.values())

