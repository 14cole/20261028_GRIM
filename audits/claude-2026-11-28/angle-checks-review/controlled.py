"""Controlled failures on the real hierarchical factor of the fixture.

  GRIM_ROOT=<tree> python controlled.py <label> <experiment> <out.json>

The script starts the production solve, takes over at the first hierarchical right-hand-side batch
(real factor, real 256 plane-wave columns), runs one experiment through the tree's own sweep solver,
and stops.  A discrepancy between the retained operator and its exact sample rows is injected as
    exact_row_residual += eps * (w^H x)        on every sample row,
with w and eps chosen so that every basis solution stays below the 1e-12 limit while some
reconstructed columns exceed it: a case a basis-only check passes.

  uncorrectable   the discrepancy never goes away
  correctable     the discrepancy disappears once the operator is rebuilt at a tighter tolerance
  production_uncorrectable / production_correctable
                  the same discrepancies, left in place while the public solve continues: does it publish?
  rebuild         first half of the batch is accepted and its basis retained; a rebuild is then
                  forced while the second half's new basis is being solved
"""
import json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
import ghost_backend.twod.solver as solver
import ghost_backend.linalg.sweep as sweep

label, experiment, out_path = sys.argv[1:4]
LIMIT = 1e-12
report = dict(tree=label, experiment=experiment)


class Stop(Exception):
    pass


def true_exact_errors(a, x, b, injection=None):
    """Exact sample-row error per column, my formula, with the injected discrepancy if it is active."""
    stored = a.sample_values @ x[a.order] - b[a.order[a.sample_rows]]
    if injection is not None:
        stored = stored + injection(x)
    xmax, bmax = np.max(abs(x), axis=0), np.max(abs(b), axis=0)
    phys = np.max(abs(stored), axis=0) / np.maximum(a.operator_norm * xmax + bmax, 1e-300)
    rows_s, cols_s = a.compression_rows[a.position], a.compression_columns[a.position]
    den = np.maximum(a.dimensionless_norms[0] * np.max(abs(x) / cols_s[:, None], axis=0) + np.max(abs(b) * rows_s[:, None], axis=0), 1e-300)
    scal = np.max(abs(stored) * rows_s[a.order[a.sample_rows], None], axis=0) / den
    return np.maximum(phys, scal)


def retained_errors(a, x, b):
    r = a @ x - b
    xmax = np.max(abs(x), axis=0)
    lower = max(float(np.max(a.row_norm - a.row_error)), 0.0)
    return np.max(abs(r) + a.row_error[:, None] * xmax[None, :], axis=0) / np.maximum(lower * xmax + np.max(abs(b), axis=0), 1e-300)


real = sweep.solve
def takeover(factor, rhs, basis_state=None, setting=None, hint=None):
    if not hasattr(factor.a, "sample_values"):
        return real(factor, rhs, basis_state, setting, hint)
    a = factor.a
    rhs = np.array(rhs, complex)
    tolerance0 = a.tolerance
    report.update(n=int(a.n), columns=int(rhs.shape[1]), operator_tolerance=tolerance0, sample_rows=int(len(a.sample_rows)))
    # Clean pass: the basis this batch produces, and all its solutions.
    state0 = sweep.SweepBasis(256)
    x0 = np.array(real(factor, rhs, state0, "on"))
    basis_x = np.array(state0.x); basis_b = np.array(state0.q * state0.scale[:, None])
    report["clean"] = dict(basis_columns=int(basis_x.shape[1]), max_exact=float(np.max(true_exact_errors(a, x0, rhs))),
                           max_retained=float(np.max(retained_errors(a, x0, rhs))))
    # Choose w (direction of one reconstructed solution) and eps.
    best = None
    for j in np.linspace(0, x0.shape[1] - 1, 24).astype(int):
        w = x0[:, j] / np.linalg.norm(x0[:, j])
        unit = lambda x, w=w: np.ones((len(a.sample_rows), 1)) * (w.conj() @ x)[None, :]
        g_basis = true_exact_errors(a, basis_x, basis_b, unit) ; g_cols = true_exact_errors(a, x0, rhs, unit)
        ratio = float(np.max(g_cols) / np.max(g_basis))
        if best is None or ratio > best[0]:
            best = (ratio, w, float(np.max(g_basis)), g_cols)
    ratio, w, g_basis_max, g_cols = best
    eps = 0.8 * LIMIT / g_basis_max
    armed = dict(on=True, until_rebuild=experiment != "uncorrectable", only_direct=False)
    def active():
        return armed["on"] and not (armed["until_rebuild"] and a.tolerance != tolerance0)
    def injection(x):
        return eps * np.ones((len(a.sample_rows), 1)) * (w.conj() @ x)[None, :]
    original = a.sample_residual
    def patched(x, b):
        residual, rows = original(x, b)
        return (residual + injection(x) if active() else residual), rows
    a.sample_residual = patched
    report["design"] = dict(basis_to_column_error_ratio=ratio, eps=eps,
                            basis_columns_over_limit=int(np.sum(true_exact_errors(a, basis_x, basis_b, injection) > LIMIT)),
                            max_basis_error=float(np.max(true_exact_errors(a, basis_x, basis_b, injection))),
                            requested_columns_over_limit=int(np.sum(true_exact_errors(a, x0, rhs, injection) > LIMIT)),
                            max_requested_error=float(np.max(true_exact_errors(a, x0, rhs, injection))))

    def run(columns, state):
        before = dict(factor.event.get("sweep_compression") or {})
        events = dict(tolerance_before=a.tolerance)
        try:
            x = np.array(real(factor, columns, state, "on"))
            inj = injection if active() else None
            exact = true_exact_errors(a, x, columns, inj)
            events.update(outcome="returned", columns_returned=int(x.shape[1]),
                          returned_columns_over_exact_limit=int(np.sum(~(exact <= LIMIT))), max_exact_error_of_returned=float(np.max(exact)),
                          max_retained_error_of_returned=float(np.max(retained_errors(a, x, columns))),
                          all_finite=bool(np.all(np.isfinite(x))))
        except Exception as exc:
            events.update(outcome="raised " + type(exc).__name__, message=str(exc)[:200])
        after = dict(factor.event.get("sweep_compression") or {})
        events.update(tolerance_after=a.tolerance, rebuilt=a.tolerance != events["tolerance_before"],
                      discrepancy_still_active=bool(active()),
                      solved_columns=after.get("solved_columns", 0) - before.get("solved_columns", 0),
                      fallback_batches=after.get("fallback_batches", 0) - before.get("fallback_batches", 0),
                      fallback_columns=after.get("fallback_columns", 0) - before.get("fallback_columns", 0),
                      retained_basis_after=None if state.q is None else int(state.q.shape[1]),
                      sampled_rejection=factor.event.get("sampled_rejection"))
        return events

    if experiment.startswith("production_"):
        # Leave the discrepancy in place and let the real solve carry on with its own basis state.
        armed["until_rebuild"] = experiment == "production_correctable"
        target = factor
        def watch(f, columns, basis_state=None, setting=None, hint=None):
            x = real(f, columns, basis_state, setting, hint)
            if f is target:
                exact = true_exact_errors(a, np.asarray(x), np.asarray(columns, complex), injection if active() else None)
                report.setdefault("production_batches", []).append(dict(columns=int(np.shape(columns)[1]),
                    returned_columns_over_exact_limit=int(np.sum(~(exact <= LIMIT))), max_exact_error=float(np.max(exact)),
                    operator_tolerance=a.tolerance))
            return x
        sweep.solve = watch
        return watch(factor, rhs, basis_state, setting, hint)
    if experiment in ("uncorrectable", "correctable"):
        report["batch"] = run(rhs, sweep.SweepBasis(256))
    else:
        state = sweep.SweepBasis(256)
        armed["on"] = False
        half = rhs.shape[1] // 2
        report["first_half"] = run(rhs[:, :half], state)
        # Second half: its new basis vectors meet a discrepancy that only a rebuild removes.  Here the
        # discrepancy is made large enough to fail the basis solve itself, which is what forces the rebuild.
        eps *= 50
        armed["on"] = True
        report["second_half"] = run(rhs[:, half:], state)
    raise Stop()
sweep.solve = takeover
for module in list(sys.modules.values()):
    try:
        if module is not None and module is not sweep and module.__dict__.get("solve") is real:
            module.solve = takeover
    except Exception:
        pass

parsed = parse_geometry(fixture.text())
snap = build_geometry_snapshot(*parsed) if isinstance(parsed, tuple) else build_geometry_snapshot(parsed)
try:
    with cpu_allocation_scope(2):
        published = solver.solve_monostatic_rcs_2d(snap, [fixture.GHZ], np.arange(0.0, 360.0, 1.0).tolist(), geometry_units="meters",
            strict_quality_gate=True, execution_options=dict(factorization="compressed", assembly_threads=2, blas_threads=2,
                                                             mesh_strategy="global", basis_order=1))
    meta = published["metadata"]
    report["production"] = dict(outcome="published", linear_backend=meta.get("linear_backend"),
        rows={k: len(list(v)) for k, v in published["co_solved_samples"].items()},
        residual_norm_max=meta.get("residual_norm_max"), warnings=meta.get("warnings"))
except Stop:
    pass
except Exception as exc:
    report["production"] = dict(outcome="raised " + type(exc).__name__, message=str(exc)[:300])
json.dump(report, open(out_path, "w"), indent=1, default=str)
print(json.dumps(report, indent=1, default=str))
