"""Fixtures for the Dense RAM review (mine, not Codex's).

bean        one homogeneous lossy magnetic body with an indented, asymmetric outline (single-dielectric formulation)
bean_pec    the same body next to a PEC ellipse (multi-region formulation; control)
coated      a lossy coating on a core that is half PEC and half impedance (weighted boundary; control)
"""
import numpy as np


def _lines(p):
    return [" ".join(f"{v:.17g}" for v in (*a, *b)) for a, b in zip(p[:-1], p[1:])]


def _bean(sides, scale=1.0, center=(0.0, 0.0), turn=0.4):
    t = -2 * np.pi * np.arange(sides + 1) / sides
    r = 0.05 * scale * (1 + 0.28 * np.cos(t) + 0.17 * np.sin(2 * t + 0.6) + 0.06 * np.cos(5 * t))
    x, y = r * np.cos(t) * 1.5, r * np.sin(t)
    c, s = np.cos(turn), np.sin(turn)
    return np.column_stack((center[0] + c * x - s * y, center[1] + s * x + c * y))


MATERIAL = "1 3.1 -0.4 1.6 -0.2"


def bean(sides=384, n=2):
    return "\n".join(["Title: bean", "Segment: bean 3", f"properties: 3 {n} 0 1 0"] + _lines(_bean(sides)) +
                     ["IBCS_Resistances:", "", "Dielectrics:", MATERIAL]) + "\n"


def bean_pec(sides=384, n=2):
    t = -2 * np.pi * np.arange(sides // 2 + 1) / (sides // 2)
    pec = np.column_stack((0.19 + 0.04 * np.cos(t), 0.03 + 0.02 * np.sin(t)))
    return "\n".join(["Title: bean and conductor", "Segment: bean 3", f"properties: 3 {n} 0 1 0"] + _lines(_bean(sides)) +
                     ["Segment: body 2", f"properties: 2 {n} 0 0 0"] + _lines(pec) +
                     ["IBCS_Resistances:", "", "Dielectrics:", MATERIAL]) + "\n"


def coated(sides=256, n=2):
    outer, core = _bean(sides), _bean(sides, scale=0.55)
    half = sides // 2
    return "\n".join(["Title: coated half-impedance core", "Segment: coat 3", f"properties: 3 {n} 0 1 0"] + _lines(outer) +
                     ["Segment: core_pec 4", f"properties: 4 {n} 0 1 0"] + _lines(core[:half + 1]) +
                     ["Segment: core_ibc 4", f"properties: 4 {n} 10 1 0"] + _lines(core[half:]) +
                     ["IBCS_Resistances:", "10 constant 90 -35 0 0", "", "Dielectrics:", MATERIAL]) + "\n"
