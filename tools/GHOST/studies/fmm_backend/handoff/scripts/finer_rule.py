"""Are GHOST's coefficients of quadratic and cubic elements, or the FMM's, the exact ones?

    python handoff/scripts/finer_rule.py [DEGREE [FACTOR]]      # about four minutes, from studies/fmm_backend

A thin wing section with a lossy coating, 0.18 m at 10 GHz, on the first mesh of GHOST's default mode. Solves
with GHOST's matrix, with GHOST's own code using FACTOR times as many integration points, and with the FMM's.
"""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
import numpy as np
from scipy.linalg import lu_factor, lu_solve

import backend
import systems
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import polynomial_quadrature

WAVE = .0299792458


def wing(chord, thickness=.12, coating=.06*WAVE, count=400):
    """GHOST geometry text: an elliptic metal section and the outline of its coating."""
    a, b = chord/2, chord*thickness/2
    fine = np.linspace(0, 2*np.pi, 20001)
    length = np.r_[0, np.cumsum(np.hypot(np.diff(a*np.cos(fine)), np.diff(b*np.sin(fine))))]
    t = -np.interp(np.linspace(0, length[-1], count+1), length, fine)       # clockwise
    metal, normal = np.c_[a*np.cos(t), b*np.sin(t)], np.c_[b*np.cos(t), a*np.sin(t)]
    outside = metal+coating*normal/np.linalg.norm(normal, axis=1)[:, None]
    lines = ['Title: coated wing']
    for name, properties, points in (('metal', '4 -20 0 1 0', metal), ('outside', '3 -20 0 1 0', outside)):
        points[-1] = points[0]
        lines += ['Segment: '+name, 'properties: '+properties]
        lines += [' '.join('{:.17g}'.format(v) for v in (*p, *q)) for p, q in zip(points, points[1:])]
    return '\n'.join(lines+['IBCS_Resistances:', 'Dielectrics:', '1 6.0 -1.5 1.4 -0.6', ''])


def main():
    degree, factor = (int(v) for v in (sys.argv[1:]+['3', '2'][len(sys.argv)-1:])[:2])
    snapshot, moments = build_geometry_snapshot(*parse_geometry(wing(6*WAVE))), polynomial_quadrature._moments
    angles, fields = np.array([0., 37., 80., 90., 120., 180.]), {}
    with patch.object(systems, 'geometry', lambda name: (snapshot, '.', 'meters', .09)), \
            systems.study_scope(degree=degree, mesh_strategy='local'):
        system = systems.capture('wing', 10., 'TE', degree=degree, coarsening=8.)
        with backend.installed('direct'):
            fmm = backend.runtime.hierarchical(system.oracle, system.coordinates)[0] @ np.eye(system.n, dtype=complex)
        matrices = {'GHOST': systems.dense_matrix(system)}
        with patch.object(polynomial_quadrature, '_moments', lambda tasks, pairs, k, derivative, order, *a, **options:
                          moments(tasks, pairs, k, derivative, factor*order, *a, **options)):
            matrices['GHOST, {} times the points'.format(factor)] = systems.dense_matrix(system)
        right = system.rhs(angles)
        for name, matrix in dict(matrices, FMM=fmm).items():
            factors = lu_factor(matrix)
            x = lu_solve(factors, right)
            x += lu_solve(factors, right-matrix @ x)
            fields[name] = system.project(x, angles)
    print('P{}, {} unknowns. Largest difference from the FMM:'.format(degree, system.n))
    for name, matrix in matrices.items():
        print('  {:28s} coefficients {:.1e} of the row, fields {:.1e} of the peak'.format(
            name, (abs(matrix-fmm)/abs(fmm).max(1)[:, None]).max(), abs(fields[name]-fields['FMM']).max()/abs(fields['FMM']).max()))


if __name__ == '__main__':
    main()
