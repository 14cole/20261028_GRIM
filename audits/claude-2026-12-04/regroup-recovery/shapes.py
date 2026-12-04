"""My fixtures.  python shapes.py chevron|strip <panels> <out.geo>   |   python shapes.py coated <panels per interface> <out.geo>"""
import sys
import numpy as np
kind, total, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def ring(P, count, seg, props):
    P = np.asarray(P, float); x, y = P[:, 0], P[:, 1]
    if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0: P = P[::-1]                       # counter-clockwise
    edges = [(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]; L = np.array([np.linalg.norm(b - a) for a, b in edges])
    n = np.maximum(1, np.round(count * L / L.sum()).astype(int)); out = []
    for i, ((p, q), k) in enumerate(zip(edges[::-1], n[::-1])):                              # emitted clockwise, as in my earlier fixtures
        out += [f"Segment: {seg}{i} {props[0]}", "properties: " + props.format(int(k)), " ".join(f"{v:.17g}" for v in (*q, *p))]
    return out, int(n.sum()), float(L.sum())
PENT = np.array([(-0.16, -0.05), (0.12, -0.07), (0.18, 0.00), (0.09, 0.07), (-0.10, 0.06)])
if kind == "chevron": body, n, L = ring([(0.5, 0), (-0.3, 0.3), (-0.1, 0), (-0.3, -0.3)], total, "side", "2 {} 0 0 0"); diel = []
if kind == "strip": body, n, L = ring([(-0.25, -0.0125), (0.25, -0.0125), (0.25, 0.0125), (-0.25, 0.0125)], total, "side", "2 {} 0 0 0"); diel = []
if kind == "coated":
    core, n1, L = ring(PENT, total, "core", "4 {} 0 1 0"); coat, n2, _ = ring(PENT.mean(0) + 1.03 * (PENT - PENT.mean(0)), total, "coat", "3 {} 0 1 0")
    body, n, diel = coat + core, n1 + n2, ["1 3.0 -0.3 1.0 0.0"]
open(path, "w").write("\n".join(["Title: " + kind] + body + ["IBCS_Resistances:", "", "Dielectrics:"] + diel) + "\n")
print(path, "panels", n, "perimeter %.4f m" % L, "10 panels per wavelength at %.2f GHz" % (0.299792458 / (10 * L / (n if kind != "coated" else n / 2))))
