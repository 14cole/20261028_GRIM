"""Electrically small, heavily sampled two-body target: a PEC ellipse and a lossy dielectric rod.

Small in wavelengths so that hundreds of incident angles span a low-rank space; many unknowns so the
hierarchical Compressed operator is used.
"""
import numpy as np

GHZ = 1.5


def text(pec_sides=720, rod_sides=360, n=4):
    t = -2 * np.pi * np.arange(pec_sides + 1) / pec_sides
    pec = np.column_stack((0.16 * np.cos(t) + 0.02 * np.cos(3 * t), 0.07 * np.sin(t)))      # slightly lobed ellipse
    u = -2 * np.pi * np.arange(rod_sides + 1) / rod_sides
    rod = np.column_stack((0.27 + 0.05 * np.cos(u), 0.11 + 0.035 * np.sin(u)))
    line = lambda p: [" ".join(f"{v:.17g}" for v in (*a, *b)) for a, b in zip(p[:-1], p[1:])]
    return "\n".join(["Title: angle-check target", "Segment: body 2", f"properties: 2 {n} 0 0 0"] + line(pec) +
                     ["Segment: rod 3", f"properties: 3 {n} 0 1 0"] + line(rod) +
                     ["IBCS_Resistances:", "", "Dielectrics:", "1 3.4 -0.25 1 0"]) + "\n"
