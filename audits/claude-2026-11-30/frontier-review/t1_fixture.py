"""Test 1 fixture `held`: conductor core in a two-medium coating with a partial 0.4 mm close gap and four
junctions (metres).  python t1_fixture.py <dir> writes the literal held.geo (20 points per wavelength)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "claude-2026-11-29/discretization-study"))
import mixed

C = np.array([(-0.030, -0.012), (0.028, -0.016), (0.034, 0.010), (-0.022, 0.018)])
GAP = float(__import__("os").environ.get("HELD_GAP", 0.0004))    # 0.4 mm; HELD_GAP overrides for the held-out controller variant


def on(a, b, x):
    a, b = np.asarray(a, float), np.asarray(b, float); return a + (x - a[0]) / (b[0] - a[0]) * (b - a)


Oa = on(C[0], C[1], -0.002) - (0, GAP); Ob = on(C[0], C[1], 0.026) - (0, GAP)
O = np.array([(-0.042, -0.022), Oa, Ob, (0.044, -0.024), (0.046, 0.016), (-0.030, 0.028)])
XC = -0.012
Jb, Jt = on(O[0], O[1], XC), on(O[4], O[5], XC); Kb, Kt = on(C[0], C[1], XC), on(C[2], C[3], XC)
MEDIA = {1: (2.8 - 0.2j, 1.0), 2: (4.5 - 0.3j, 1.3 - 0.15j)}
# (name, type, positive medium, negative medium, polyline, per-edge face tag); closed contours drawn clockwise
CHAINS = [
    ("outer_left", 3, 1, 0, [Jb, O[0], O[5], Jt], [None, None, None]),
    ("outer_right", 3, 2, 0, [Jt, O[4], O[3], O[2], O[1], Jb], [None, None, None, "outer", None]),
    ("cut_low", 5, 1, 2, [Jb, Kb], [None]),
    ("cut_high", 5, 1, 2, [Kt, Jt], [None]),
    ("core_left", 4, 1, 0, [Kb, C[0], C[3], Kt], [None, None, None]),
    ("core_right", 4, 2, 0, [Kt, C[2], C[1], Kb], [None, None, "inner"]),
]
C0 = 299792458.0


def shortest_wavelength(ghz):
    return C0 / (ghz * 1e9) / max(abs(np.sqrt(complex(e) * complex(m))) for e, m in MEDIA.values())


def text(density=20, layers=0, fixed=None, face=(1, 1)):
    """density: points per wavelength (Automatic input).  fixed: element length for a fixed mesh; layers: corner
    grading toward every vertex and junction; face = (outer, inner) refinement of the two close-gap faces."""
    lines = ["Title: held"]; mult = dict(outer=face[0], inner=face[1])
    for name, kind, pos, neg, pts, tags in CHAINS:
        lines += [f"Segment: {name} {kind}", f"properties: {kind} {1 if fixed else -int(density)} 0 {pos} {neg}"]
        for a, b, tag in zip(pts[:-1], pts[1:], tags):
            a, b = np.asarray(a, float), np.asarray(b, float)
            t = mixed.breaks(float(np.linalg.norm(b - a)), layers, 0.5, fixed / mult.get(tag, 1)) if (layers or fixed) else np.array([0.0, 1.0])
            lines += [" ".join(f"{x:.17g}" for x in (*(a + s0 * (b - a)), *(a + s1 * (b - a)))) for s0, s1 in zip(t[:-1], t[1:])]
    lines += ["IBCS_Resistances:", "", "Dielectrics:"]
    for i, (e, m) in sorted(MEDIA.items()):
        e, m = complex(e), complex(m); lines.append(f"{i} {e.real:.17g} {e.imag:.17g} {m.real:.17g} {m.imag:.17g}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    open(f"{sys.argv[1]}/held.geo", "w").write(text())
    print("Oa", Oa, "Ob", Ob, "Jb", Jb, "Jt", Jt, "Kb", Kb, "Kt", Kt, "shortest wavelength at 3 GHz %.1f mm" % (1e3 * shortest_wavelength(3.0)))
