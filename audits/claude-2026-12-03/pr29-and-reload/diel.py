"""Homogeneous lossy magneto-dielectric pentagon in air, explicit panel counts.  python diel.py <panels> <out.geo>"""
import sys
import numpy as np
total, path = int(sys.argv[1]), sys.argv[2]
P = np.array([(-0.16, -0.05), (0.12, -0.07), (0.18, 0.00), (0.09, 0.07), (-0.10, 0.06)])
edges = [(P[i], P[(i + 1) % 5]) for i in range(5)]; L = np.array([np.linalg.norm(b - a) for a, b in edges]); n = np.maximum(1, np.round(total * L / L.sum()).astype(int))
lines = ["Title: homogeneous magneto-dielectric pentagon"]
for i, ((p, q), k) in enumerate(zip(edges[::-1], n[::-1])):                  # clockwise: material behind the air-pointing normal
    lines += [f"Segment: side{i} 3", f"properties: 3 {int(k)} 0 1 0", " ".join(f"{v:.17g}" for v in (*q, *p))]
lines += ["IBCS_Resistances:", "", "Dielectrics:", "1 4.0 -0.2 1.5 -0.1"]; open(path, "w").write("\n".join(lines) + "\n"); print(path, "panels", int(n.sum()))
