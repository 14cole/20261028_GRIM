"""Geometry files.  python geos.py dense <panels> <out.geo>     conductor polygon, explicit panel counts (same mesh at every frequency)"""
import sys
import numpy as np


def dense(total, path):
    P = np.array([(-0.16, -0.05), (0.12, -0.07), (0.18, 0.00), (0.09, 0.07), (-0.10, 0.06)])            # counter-clockwise, about 0.96 m around
    edges = [(P[i], P[(i + 1) % 5]) for i in range(5)]; L = np.array([np.linalg.norm(b - a) for a, b in edges]); n = np.maximum(1, np.round(total * L / L.sum()).astype(int))
    lines = ["Title: conductor polygon with explicit panel counts"]
    for i, ((p, q), k) in enumerate(zip(edges[::-1], n[::-1])):                  # clockwise travel: air on the left
        lines += [f"Segment: side{i} 2", f"properties: 2 {int(k)} 0 0 0", " ".join(f"{v:.17g}" for v in (*q, *p))]
    lines += ["IBCS_Resistances:", "", "Dielectrics:"]; open(path, "w").write("\n".join(lines) + "\n"); print(path, "panels", int(n.sum()))


if __name__ == "__main__":
    if sys.argv[1] == "dense": dense(int(sys.argv[2]), sys.argv[3])
    if sys.argv[1] == "mixed":                       # python geos.py mixed <top GHz> <panels per wavelength> <layers> <out.geo>
        from pathlib import Path
        here = Path(__file__).resolve().parent
        sys.path[:0] = [str(here.parents[1] / "claude-2026-12-01" / "sparse-assembly"), str(here.parents[1] / "claude-2026-11-30" / "survey-rebuttal")]
        import shapes, multi
        ch, med = shapes.mixed(); text = multi.geo(ch, med, fixed=(1 / float(sys.argv[3]), int(sys.argv[4])), ghz=float(sys.argv[2]))
        open(sys.argv[5], "w").write(text); print(sys.argv[5], "panels", sum(1 for line in text.splitlines() if len(line.split()) == 4 and line[0] in "-0123456789"))
    if sys.argv[1] == "thin":                        # python geos.py thin <panels> <out.geo>   open S-shaped thin magnetic lossy layer, explicit one-panel primitives
        n = int(sys.argv[2]); R1, R2 = 0.15, 0.11
        t = np.linspace(0, 1, n + 1); half = n // 2; pts = []
        for i, u in enumerate(t):
            if i <= half: a = np.pi * (i / half); pts.append((-R1 * np.cos(a) - 0.0 + R1 * 0, R1 * np.sin(a)))            # upper arc from (-R1,0) to (R1,0)
            else: a = np.pi * ((i - half) / (n - half)); pts.append((R1 + R2 - R2 * np.cos(a), -R2 * np.sin(a)))             # lower arc from (R1,0) to (R1+2R2,0)
        lines = ["Title: S-shaped thin magnetic lossy layer", "Segment: layer 1", "properties: 1 1 10 0 0"]
        lines += [" ".join(f"{v:.17g}" for v in (*p, *q)) for p, q in zip(pts[:-1], pts[1:])]
        lines += ["IBCS_Resistances:", "10 thin_dielectric 0.0002 2", "", "Dielectrics:", "2 4.0 -0.3 1.5 -0.2"]
        open(sys.argv[3], "w").write("\n".join(lines) + "\n"); print(sys.argv[3], "panels", n)
