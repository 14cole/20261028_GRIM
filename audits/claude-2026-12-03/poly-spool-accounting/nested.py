"""Lossy dielectric pentagon in air with a nested magneto-dielectric core, explicit panel counts.
python nested.py <outer panels> <inner panels> <out.geo>"""
import sys
import numpy as np
outer, inner, path = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
P = np.array([(-0.16, -0.05), (0.12, -0.07), (0.18, 0.00), (0.09, 0.07), (-0.10, 0.06)])
Q = P.mean(axis=0) + 0.5 * (P - P.mean(axis=0))
lines = ["Title: nested two-material pentagon"]; total = 0
for name, pts, count, props in (("shell", P, outer, "3 {} 0 1 0"), ("core", Q, inner, "5 {} 0 1 2")):
    edges = [(pts[i], pts[(i + 1) % 5]) for i in range(5)]; L = np.array([np.linalg.norm(b - a) for a, b in edges])
    n = np.maximum(1, np.round(count * L / L.sum()).astype(int)) if count > 0 else np.zeros(5, int); total += int(n.sum())
    for i, ((p, q), k) in enumerate(zip(edges[::-1], n[::-1])):      # clockwise: normal points away from the enclosed material
        lines += [f"Segment: {name}{i} {props[0]}", "properties: " + props.format(int(k)), " ".join(f"{v:.17g}" for v in (*q, *p))]
lines += ["IBCS_Resistances:", "", "Dielectrics:", "1 3.0 -0.15 1.0 0.0", "2 5.0 -0.3 1.4 -0.1"]
open(path, "w").write("\n".join(lines) + "\n"); print(path, "panels", total)
