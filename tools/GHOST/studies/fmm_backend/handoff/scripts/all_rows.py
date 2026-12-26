"""Compare the FMM with GHOST's exact matrix on every row, not on a sample.

    python all_rows.py airfoil 3 TM TE            # 8,666 unknowns, all rows
    python all_rows.py airfoil 8 TM --near 10046  # 22,794 unknowns, selected rows only

For each polarization it takes the matrix that GHOST's Dense backend assembles on
the same mesh and reports, over all rows and 361 angles (0 to 360 degrees
inclusive):

* operator error, in the two norms GHOST's Compressed acceptance check uses;
* physical and equilibrated backward error of the FMM solution;
* field difference from a scaled and refined dense LU solve, relative to the peak.

``--near ROW`` is for systems too large for Dense. It measures the operator error
only, on the 400 unknowns closest to ROW and on every 25th row, with exact
coefficients from GHOST's oracle.
"""
import argparse
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np
from scipy.linalg import lu_factor, lu_solve

STUDY = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY))
import systems
from systems import capture, solver, study_scope
from backend import PROFILES, FMMFactor, FMMOperator
from ghost_backend.linalg.workspace import equilibrated_backward_errors, equilibrated_scaling_and_norm_1

LIMIT = 1e-11       # hmatrix.OPERATOR_ERROR_LIMIT


class _Assembled(Exception):
    pass


def production_dense(name, frequency, polarization):
    """The matrix that GHOST's Dense backend assembles for this case."""
    snapshot, directory, units, _ = systems.geometry(name)
    snapshot = systems.specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=20))
    found = {}

    def stop(mesh, matrix, *rest, **kwargs):
        found['matrix'] = matrix
        raise _Assembled
    with study_scope(factorization='dense'), patch.object(solver, '_solve_fields', stop):
        try:
            solver.solve_monostatic_rcs_2d_single_polarization(snapshot, [frequency], [0.], polarization,
                material_base_dir=directory, geometry_units=units, max_panels=200000)
        except _Assembled:
            pass
    return np.asfortranarray(found['matrix'])


def summary(errors, rows=None):
    rows = np.arange(len(errors)) if rows is None else rows
    return dict(worst=float(errors.max()), worst_row=int(rows[errors.argmax()]), median=float(np.median(errors)),
                rows=len(errors), rows_over_limit=int((errors > LIMIT).sum()))


def selected(name, frequency, polarization, profile, row):
    """Operator error on rows around one unknown and on an even spread of rows."""
    s = capture(name, frequency, polarization)
    n = s.n
    operator = FMMOperator(s.oracle, s.coordinates, s.radius, PROFILES[profile], [], 4)
    distance = np.linalg.norm(s.coordinates-s.coordinates[row], axis=1)
    close = np.sort(np.argsort(distance, kind='stable')[:400])
    rows = np.union1d(close, np.arange(0, n, 25))
    difference, size = np.zeros(len(rows)), np.zeros(len(rows))
    width = max(1, min(64, 16*1024**2//(24*n)))       # the oracle's limit on one query
    for start in range(0, len(rows), width):
        part = rows[start:start+width]
        exact = s.oracle.get(part, np.arange(n))
        e = np.zeros((n, len(part)), complex)
        e[part, np.arange(len(part))] = 1
        difference[start:start+width] = abs(operator.adjoint(e).conj().T-exact).sum(1)
        size[start:start+width] = abs(exact).sum(1)
    error, near = difference/size.max(), np.isin(rows, close)
    return dict(geometry=name, ghz=frequency, polarization=polarization, profile=profile, unknowns=n,
                plain_operator_error=dict(near_row=summary(error[near], rows[near]), every_25th=summary(error[~near], rows[~near])))


def audit(name, frequency, polarization, profile):
    clock = [time.perf_counter()]

    def lap():
        clock.append(time.perf_counter())
        return round(clock[-1]-clock[-2], 1)
    s = capture(name, frequency, polarization)
    n, angles = s.n, np.arange(361.)
    out = dict(geometry=name, ghz=frequency, polarization=polarization, profile=profile, unknowns=n)
    operator = FMMOperator(s.oracle, s.coordinates, s.radius, PROFILES[profile], [], 4)
    factor = FMMFactor(operator)
    b = np.asarray(s.rhs(angles), complex)
    x = factor.solve(b)
    out['fmm_seconds'] = lap()
    a = production_dense(name, frequency, polarization)
    out['exact_assembly_seconds'] = lap()
    check = np.arange(0, n, max(1, n//16))
    out['oracle_agreement'] = float(abs(a[check]-s.oracle.get(check, np.arange(n))).max()/abs(a[check]).max())

    rows, columns, norm = scaling = equilibrated_scaling_and_norm_1(a)
    difference, scaled, size, scaled_size = (np.zeros(n) for _ in range(4))
    for start in range(0, n, 64):
        stop = min(n, start+64)
        e = np.zeros((n, stop-start), complex)
        e[np.arange(start, stop), np.arange(stop-start)] = 1
        exact, error = abs(a[:, start:stop]), abs(operator @ e-a[:, start:stop])
        weight = 1/columns[start:stop]
        difference += error.sum(1); scaled += error @ weight/rows
        size += exact.sum(1); scaled_size += exact @ weight/rows
    plain, scaled = difference/size.max(), scaled/scaled_size.max()
    out['operator'] = dict(plain=summary(plain), scaled=summary(scaled))
    out['operator_seconds'] = lap()

    residual = b-a @ x
    physical = abs(residual).max(0)/(size.max()*abs(x).max(0)+abs(b).max(0))
    out['backward_error'] = dict(physical=float(physical.max()), equilibrated=float(
        equilibrated_backward_errors(x, b, residual, scaling).max()), columns=len(angles))
    # Rows of a coated body differ by up to 1e7 in size. An unscaled LU of such a
    # matrix is itself wrong by about 2e-10 of the peak, so scale and refine.
    scaled = np.asfortranarray(a/rows[:, None]); scaled /= columns
    factor = lu_factor(scaled, overwrite_a=True)
    solve = lambda r: lu_solve(factor, r/rows[:, None])/columns[:, None]
    reference = solve(b)
    first = s.project(reference, angles)
    reference += solve(b-a @ reference)
    dense = s.project(reference, angles)
    out['row_scale_range'] = float(rows.max()/rows.min())
    out['reference_change_in_refinement'] = float(abs(first-dense).max()/abs(dense).max())
    out['field_error'] = float(abs(s.project(x, angles)-dense).max()/abs(dense).max())
    out['lu_seconds'] = lap()
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('geometry'); p.add_argument('frequency', type=float); p.add_argument('polarizations', nargs='+')
    p.add_argument('--profile', default='compact'); p.add_argument('--near', type=int, metavar='ROW')
    o = p.parse_args()
    with study_scope():
        for polarization in o.polarizations:
            result = (audit(o.geometry, o.frequency, polarization, o.profile) if o.near is None
                      else selected(o.geometry, o.frequency, polarization, o.profile, o.near))
            print(json.dumps(result), flush=True)
