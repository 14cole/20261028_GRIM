"""Withheld fixtures for the precision review (metres).  Geometry text comes from the writer of the earlier
study (../../claude-2026-11-29/discretization-study/mixed.py): closed contours drawn clockwise."""
import os, sys
from pathlib import Path
import numpy as np
STUDY = Path(__file__).resolve().parents[2] / "claude-2026-11-29" / "discretization-study"
sys.path.insert(0, str(STUDY))
import mixed, fixtures, methods   # noqa: E402  (methods needs GRIM_ROOT)

NOTCH = np.array([(-0.07, -0.03), (0.08, -0.035), (0.02, 0.0), (0.075, 0.04), (-0.065, 0.03)])
TWIN_A = fixtures.rectangle(0.05985, 0.04, (-0.030075, 0.0))      # x in [-0.06, -0.00015]
TWIN_B = fixtures.rectangle(0.04985, 0.04, (0.025075, 0.005))     # x in [0.00015, 0.05], y in [-0.015, 0.025]
TRI_CORE = np.array([(-0.04, -0.02), (0.05, -0.012), (-0.01, 0.035)])
TRI_OUTER = np.array([(-0.06, -0.032), (0.078, -0.02), (-0.012, 0.055)])
PENT = np.array([(-0.04, -0.03), (0.035, -0.035), (0.055, 0.01), (0.0, 0.045), (-0.05, 0.02)])


def loop(v):
    v = np.asarray(v, float)[::-1]
    return list(v) + [v[0]]


# name: (GHz, chains, media, scale)
FIXTURES = {
    "notch": (3.0, [("notch", 2, 0, 0, loop(NOTCH))], {}, 1.0),
    "twin": (4.0, [("a", 2, 0, 0, loop(TWIN_A)), ("b", 2, 0, 0, loop(TWIN_B))], {}, 1.0),
    "coated_tri": (3.5, [("coating", 3, 1, 0, loop(TRI_OUTER)), ("core", 4, 1, 0, loop(TRI_CORE))], {1: (4.0 - 0.4j, 1.0)}, 1.0),
    "junction": (3.0, [c for c in mixed.CHAINS if c[0] != "rod"], {k: v for k, v in mixed.MEDIA.items() if k != 3}, 0.6),
    "diel_pent": (5.0, [("body", 3, 1, 0, loop(PENT))], {1: (2.6, 1.0)}, 1.0),
    "wedge": (2.5, [("coating", 3, 1, 0, loop(fixtures.OUTER)), ("core", 4, 1, 0, loop(fixtures.CORE))], {1: (3.2 - 0.15j, 1.0)}, 1.0),
    # bodies for the corner-spacing check only
    "gap": (2.5, [("coating", 3, 1, 0, loop(fixtures.get("gap")[0])), ("core", 4, 1, 0, loop(fixtures.CORE))], {1: (3.2 - 0.15j, 1.0)}, 1.0),
    "mixed15": (15.0, mixed.CHAINS, mixed.MEDIA, 1.0),
    "mixed25": (2.5, mixed.CHAINS, mixed.MEDIA, 1.0),      # from the earlier study: shipping certified 1.6e-4 at a 1e-4 policy
}


def shortest_wavelength(name):
    ghz, _, media, _ = FIXTURES[name]
    n = max([1.0] + [abs(np.sqrt(complex(e) * complex(m))) for e, m in media.values()])
    return fixtures.C0 / (ghz * 1e9) / n


def text(name, density=20, layers=0, fixed=None, count=None, ratio=0.5):
    """density: points per wavelength.  layers: corner grading of the input.  fixed: element length for a fixed
    mesh (references).  count: fixed number of elements on every submitted edge (coarse fixed-count encoding)."""
    ghz, chains, media, scale = FIXTURES[name]
    t = mixed.text(media=media, scale=scale, density=density, layers=layers, ratio=ratio, fixed=fixed, chains=chains)
    if count:
        t = "\n".join((" ".join(l.split()[:2] + [str(count)] + l.split()[3:]) if l.startswith("properties:") else l) for l in t.splitlines()) + "\n"
    return t


if __name__ == "__main__":
    print("coated_tri gap %.2f mm" % (1e3 * fixtures.min_gap(TRI_OUTER, TRI_CORE)))
    for n in FIXTURES: print(n, FIXTURES[n][0], "GHz, shortest wavelength %.1f mm" % (1e3 * shortest_wavelength(n)))
