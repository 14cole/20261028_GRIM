"""Second reference for Codex's `twin` case: shipping solver, fixed third order, graded mesh with both gap faces refined.
python cx_ref_ghost.py <lambda divisor> <layers> <face divisor> <out>"""
import sys, json, time
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "precision-review"), str(Path(__file__).resolve().parents[2] / "claude-2026-11-29/discretization-study")]
import fx, mixed
from fx import methods
div, layers, face, out = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
shift = np.array([.0172, -.0091]); A = np.arange(0.0, 360.0, 2.0); lam = 299792458.0 / 5e9
twin = [np.array([[0, 0], [.034, 0], [.034, .012], [0, .012]]) + shift, np.array([[.004, .0124], [.044, .0124], [.044, .026], [.004, .026]]) + shift]
gap_edges = {(0, 2), (1, 0)}                      # top edge of the lower rectangle, bottom edge of the upper one (counter-clockwise index)
lines = ["Title: twin reference"]
for b, poly in enumerate(twin):
    lines += [f"Segment: body{b}", "properties: 2 1 0 0 0"]; n = len(poly); rows = []
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]; t = mixed.breaks(float(np.linalg.norm(q - p)), layers, 0.5, lam / div / (face if (b, i) in gap_edges else 1))
        rows += [(p + s0 * (q - p), p + s1 * (q - p)) for s0, s1 in zip(t[:-1], t[1:])]
    lines += [" ".join(f"{x:.17g}" for x in (*e, *s)) for s, e in reversed(rows)]      # clockwise
text = "\n".join(lines) + "\nIBCS_Resistances:\n\nDielectrics:\n"
t = time.perf_counter(); r = methods.ghost(text, 5.0, A, threads=2, factorization="dense", basis_order=3)
np.savez(out + ".npz", TE=r["TE"], TM=r["TM"]); json.dump(dict(r["info"], seconds=time.perf_counter() - t), open(out + ".json", "w"), indent=1, default=str); print(out, r["info"])
