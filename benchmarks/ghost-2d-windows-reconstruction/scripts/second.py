"""One optional extra correction on columns that did not pass the first repair.

Only private, bounded gathers are touched. The caller commits a chunk only after
its original checks and can discard the entire batch on any numerical refusal.
"""

import numpy as np


def record(obs, f, columns, x, b, residual, errors, sample, step):
    if obs.profile != "diagnose":
        return
    rows, den = f._dimensionless_denominator(x, b)
    obs.mark(
        "correction-pass",
        step=step,
        indices=columns.tolist(),
        checked=errors.tolist(),
        sampled=sample.tolist(),
        physical=f.physical_errors(x, b, residual).tolist(),
        dimensionless=(np.max(abs(residual) * rows[:, None], axis=0) / den).tolist(),
    )


def second(obs, f, current, inv, which, x, b, r, errors, sample, limit):
    from ghost_backend.execution.memory_budget import admit_phase

    if (
        not current()
        or sample is None
        or not np.isfinite(errors).all()
        or not np.isfinite(sample).all()
    ):
        return False
    record(obs, f, which, x, b, r, errors, sample, 1)
    sub = np.flatnonzero((errors > limit) | (sample > limit))
    if not len(sub):
        return current()
    obs.mark("second-begin", indices=which[sub].tolist(), maximum=float(errors[sub].max()))
    admit_phase("solve")
    f.checkpoint()
    if not current():
        return False
    try:
        delta = inv.apply(r[:, sub], solve=True, trans=0)
    except (np.linalg.LinAlgError, FloatingPointError, RuntimeWarning):
        return False
    f.checkpoint()
    if not current() or not np.isfinite(delta).all():
        return False
    xx = x[:, sub] - delta
    del delta
    if not np.isfinite(xx).all():
        return False
    bb = b[:, sub]
    rr = f.a @ xx - bb
    if not current() or not np.isfinite(rr).all():
        return False
    ee, ss = f.reconstruction_errors(xx, bb, rr)
    f.checkpoint()
    if not current() or ss is None or not np.isfinite(ee).all() or not np.isfinite(ss).all():
        return False
    record(obs, f, which[sub], xx, bb, rr, ee, ss, 2)
    bad = (ee > limit) | (ss > limit)
    obs.mark(
        "second-checked",
        columns=len(sub),
        failed=int(np.sum(bad)),
        maximum=float(np.max(ee)),
        sampled=float(np.max(ss)),
    )
    if not current() or np.any(bad):
        return False
    # The caller owns all four scratch arrays. No new solve, operator rebuild
    # or third pass is permitted here.
    x[:, sub], r[:, sub] = xx, rr
    errors[sub], sample[sub] = ee, ss
    return True
