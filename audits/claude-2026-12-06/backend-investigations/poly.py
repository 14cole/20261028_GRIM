"""Closed conductor polygons with automatic panel density.  python poly.py pentagon|strip|chevron <scale> <tilt deg> <out.geo>"""
import sys
import numpy as np
kind, scale, tilt, path = sys.argv[1], float(sys.argv[2]), np.deg2rad(float(sys.argv[3])), sys.argv[4]
P = dict(pentagon=[(-0.16, -0.05), (0.12, -0.07), (0.18, 0.00), (0.09, 0.07), (-0.10, 0.06)],
         strip=[(-0.25, -0.0125), (0.25, -0.0125), (0.25, 0.0125), (-0.25, 0.0125)],
         chevron=[(-0.3, -0.3), (0.5, 0), (-0.3, 0.3), (-0.1, 0)])[kind]
P = scale * np.asarray(P, float) @ np.array([[np.cos(tilt), np.sin(tilt)], [-np.sin(tilt), np.cos(tilt)]])       # counter-clockwise input
edges = [(P[i], P[(i + 1) % len(P)]) for i in range(len(P))]; lines = ["Title: %s conductor, automatic density" % kind]
for i, (p, q) in enumerate(edges[::-1]):                                                                       # emitted clockwise, as in my fixed-mesh fixtures
    lines += [f"Segment: side{i} 2", "properties: 2 0 0 0 0", " ".join(f"{v:.17g}" for v in (*q, *p))]
open(path, "w").write("\n".join(lines + ["IBCS_Resistances:", "", "Dielectrics:"]) + "\n"); print(path, "perimeter %.4f m" % sum(np.linalg.norm(b - a) for a, b in edges))
