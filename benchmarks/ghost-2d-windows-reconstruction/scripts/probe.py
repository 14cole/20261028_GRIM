"""One inverse application to estimate the denominator before committing to a full basis solve."""

import numpy as np
from experiment import generation


def probe(obs, f, state, b, remainder):
    from ghost_backend.execution.memory_budget import admit_phase
    from ghost_backend.twod.constants import DENSE_LINEAR_BACKWARD_ERROR_MAX as limit

    version = state.research_version
    inverse = f.factor
    f.checkpoint()
    rows = f.a.compression_rows[f.a.position]
    leak = np.max(abs(remainder) * (rows * state.scale)[:, None], axis=0)
    j = int(np.argmax(leak))

    def result(risk, reason, value=None, columns=0):
        obs.mark(
            "screen",
            risk=[j] if risk else [],
            maximum=value,
            probe_index=j,
            probe_columns=columns,
            probe_reason=reason,
            probe_leak=float(leak[j]) if np.isfinite(leak[j]) else None,
        )
        return risk

    def current():
        return version == generation(f) and inverse is f.factor

    if not current() or not np.isfinite(leak).all():
        return result(True, "invalid-entry")
    column = b[:, j : j + 1].copy()
    rhs_term = max(1e-300, float(np.max(abs(column[:, 0]) * rows)))
    # Only the largest weighted numerator is tested. A missed risk is still
    # subject to every original reconstruction check.
    if leak[j] <= limit * rhs_term:
        return result(False, "small-numerator", float(leak[j] / rhs_term))
    admit_phase("solve")
    f.checkpoint()
    if not current():
        return result(True, "changed-at-admission")
    try:
        guess = inverse.apply(column, solve=True, trans=0)
    except (np.linalg.LinAlgError, FloatingPointError, RuntimeWarning):
        return result(True, "numerical-refusal", columns=1)
    f.checkpoint()
    if not current() or not np.isfinite(guess).all():
        return result(True, "invalid-hint", columns=1)
    _, den = f._dimensionless_denominator(guess, column)
    if not current() or not np.isfinite(den).all() or np.any(den <= 0):
        return result(True, "invalid-denominator", columns=1)
    # This scalar is used only to decline an attempt. Nothing from the inverse
    # application is returned, retained as a basis or spliced into a solution.
    with np.errstate(over="ignore"):
        estimate = float(leak[j] / den[0])
    if not np.isfinite(estimate):
        return result(True, "invalid-estimate", columns=1)
    return result(estimate > limit, "estimated", estimate, 1)
