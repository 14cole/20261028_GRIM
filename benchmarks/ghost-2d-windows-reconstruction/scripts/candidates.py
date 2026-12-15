"""Explicit, in-memory research variants. No automatic imports or edits to GHOST.

The exact pinned sweep is the source of truth. Fail on a changed source file
or ambiguous injection site. The existing whole-batch branch remains intact.
"""

import hashlib
import inspect
from pathlib import Path

import numpy as np
from experiment import generation

SWEEP_SHA = "02e469c83b15128281cf1a766e45325c4b397e9cf536aab96bfe24ddff4264b0"


def repair(obs, f, version, x, b, r, errors, sampled, failed, limit):
    """One bounded correction. Partial updates are discarded on any failure."""
    from ghost_backend.execution.memory_budget import admit_phase

    idx = np.flatnonzero(failed)
    obs.mark("repair", bad=idx.tolist())

    def abort(reason):
        obs.mark("unrecovered", reason=reason)
        return False

    if not np.isfinite(errors).all() or generation(f) != version:
        return abort("nonfinite-or-stale")
    inv = f.factor

    def current():
        return inv is f.factor and generation(f) == version

    admit_phase("solve")
    f.checkpoint()
    # No call to inverse()/solve() on a subset. Those may rebuild the operator.
    # Bound individual gathered work arrays irrespective of the requested batch.
    width = max(1, min(64, (32 << 20) // (len(x) * x.itemsize)))
    for first in range(0, len(idx), width):
        which = idx[first : first + width]
        f.checkpoint()
        if not current():
            return abort("version-before")
        try:
            correction = inv.apply(r[:, which], solve=True, trans=0)
        except (np.linalg.LinAlgError, FloatingPointError, RuntimeWarning):
            return abort("inverse-numerical-failure")
        f.checkpoint()
        if not current() or not np.isfinite(correction).all():
            return abort("invalid-correction")
        xx = x[:, which] - correction
        del correction
        bb = b[:, which]
        rr = f.a @ xx - bb
        if not current() or not np.isfinite(xx).all() or not np.isfinite(rr).all():
            return abort("invalid-residual")
        ee, ss = f.reconstruction_errors(xx, bb, rr)
        f.checkpoint()
        if obs.mode == "twice-refine":
            from second import second

            if not second(obs, f, current, inv, which, xx, bb, rr, ee, ss, limit):
                return abort("second-recheck")
        elif (
            obs.profile == "diagnose"
            and current()
            and ss is not None
            and np.isfinite(ee).all()
            and np.isfinite(ss).all()
        ):
            from second import record

            record(obs, f, which, xx, bb, rr, ee, ss, 1)
        if (
            not current()
            or ss is None
            or not np.isfinite(ee).all()
            or not np.isfinite(ss).all()
            or np.any(ee > limit)
            or np.any(ss > limit)
        ):
            return abort("recheck")
        if obs.profile == "diagnose":
            rows, den = f._dimensionless_denominator(xx, bb)
            obs.mark(
                "corrected-columns",
                indices=which.tolist(),
                checked=ee.tolist(),
                sampled=ss.tolist(),
                physical=f.physical_errors(xx, bb, rr).tolist(),
                dimensionless=(np.max(abs(rr) * rows[:, None], axis=0) / den).tolist(),
            )
        x[:, which], r[:, which] = xx, rr
        errors[which], sampled[which] = ee, ss
        del xx, bb, rr, ee, ss
    if not current() or not np.isfinite(errors).all() or np.any(errors > limit):
        return abort("final")
    obs.mark(
        "repaired",
        columns=len(idx),
        corrected=float(errors[idx].max()),
        maximum=float(errors.max()),
    )
    return True


def orthogonal(old, q, coeff):
    """Block projection plus small Cholesky QR. Map coefficients back into both spans."""
    import scipy.linalg as la

    mix = old.conj().T @ q
    z = q - old @ mix
    again = old.conj().T @ z
    z -= old @ again
    try:
        upper = la.cholesky(z.conj().T @ z, lower=False)
        if np.min(abs(np.diag(upper))) < 0.5:
            return None
        clean = la.solve_triangular(upper.T, z.T, lower=True).T
    except (la.LinAlgError, ValueError):
        return None
    return clean, upper @ coeff, (mix + again) @ coeff


def screen(obs, f, state, b, remainder):
    """Cheap upper estimate of the excitation term, not an acceptance test."""
    from ghost_backend.twod.constants import DENSE_LINEAR_BACKWARD_ERROR_MAX

    row = f.a.compression_rows[f.a.position]
    ratio = np.max(abs(remainder) * (row * state.scale)[:, None], axis=0)
    ratio /= np.maximum(np.max(abs(b) * row[:, None], axis=0), 1e-300)
    risk = np.flatnonzero(ratio > DENSE_LINEAR_BACKWARD_ERROR_MAX)
    obs.mark("screen", risk=risk.tolist(), maximum=float(np.max(ratio)))
    return bool(len(risk))


def install(obs, sweep):
    from ghost_backend.compressed.hmatrix import HMatrixOperator
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor

    assert (
        hashlib.sha256(Path(sweep.__file__).read_text(encoding="utf-8").encode()).hexdigest()
        == SWEEP_SHA
    )
    assert obs.mode in {
        "refine",
        "twice-refine",
        "direct",
        "balance",
        "unit",
        "mask",
        "compact",
        "screen",
        "probe",
        "precheck",
        "mask-refine",
        "compact-refine",
        "orthogonal",
        "discard",
    }
    original = sweep.solve
    if obs.mode == "direct":

        def direct(factor, rhs, basis_state=None, setting=None, hint=None):
            return original(factor, rhs, basis_state, setting="off", hint=hint)

        sweep.solve = direct
        return
    src = inspect.getsource(original)

    def edit(anchor, fragment):
        nonlocal src
        assert src.count(anchor) == 1, anchor
        src = src.replace(anchor, fragment)

    rebuild = HMatrixOperator.rebuild

    def counted(a, tolerance):
        a.research_epoch = getattr(a, "research_epoch", 0) + 1
        return rebuild(a, tolerance)

    HMatrixOperator.rebuild = counted
    # Original checks and evidence surround these edits. Non-H factors use original.
    edit(
        "    state.bind(factor)",
        """    state.bind(factor)
    _version=_generation(factor)
    if state.q is not None and state.q.shape[1] and getattr(state,"research_version",None)!=_version:
        _obs.mark("stale-entry")
        state.q=state.x=state.scale=None
    state.research_version=_version""",
    )
    if obs.mode in ("balance", "unit"):
        assert src.count("state.reset(rhs)") == 2
        src = src.replace("state.reset(rhs)", "_reset(factor,state,rhs)")
    if obs.mode.startswith("compact") or obs.mode == "orthogonal":

        def compact(value, threshold, rank_limit, evidence, checkpoint):
            # Restrict the QR only to the exact support of the projected remainder.
            active = np.any(value != 0, axis=1)
            if not np.any(active) or np.all(active) or active.sum() < value.shape[1]:
                return sweep._sweep_qr(value, threshold, rank_limit, evidence, checkpoint)
            checkpoint()
            small, coeff = sweep._sweep_qr(
                value[active], threshold, rank_limit, evidence, checkpoint
            )
            if small is None:
                return None, None
            q = np.zeros((len(value), small.shape[1]), dtype=complex, order="F")
            q[active] = small
            obs.mark("compact", skipped=int((~active).sum()))
            return q, coeff

        assert src.count("_sweep_qr(") == 2
        src = src.replace("_sweep_qr(", "_compact(")
    else:
        compact = None
    if obs.mode == "orthogonal":
        edit(
            "    remainder -= q @ extension",
            """    if existing and rank:
        factor.checkpoint()
        replacement=_orthogonal(state.q,q,extension)
        if replacement is not None:
            q,extension,offset=replacement
            recovery+=offset
            remainder=scaled-state.q@recovery
            del offset,replacement
            _obs.mark("reorthogonalized")
    remainder -= q @ extension""",
        )
    if obs.mode.startswith("mask"):
        edit(
            "    remainder -= q @ extension",
            """    inactive=~np.any(remainder!=0,axis=1)
    _obs.mark("mask",skipped=int(inactive.sum()),removed=float(np.max(abs(q[inactive]),initial=0.)))
    q[inactive]=0.
    del inactive
    remainder -= q @ extension""",
        )
    if obs.mode in ("balance", "unit"):
        # Preserve the original row-scaled Frobenius check as well.
        edit(
            "    error = _frobenius_norm(remainder)/norm",
            """    error = _frobenius_norm(remainder)/norm
    orig = _frobenius_norm(remainder*(state.scale/state.original_scale)[:,None])
    error=max(error,orig/max(_frobenius_norm(rhs/state.original_scale[:,None]),1e-300))""",
        )
    predict = screen
    if obs.mode == "probe":
        from probe import probe

        predict = probe
    if obs.mode in ("screen", "probe"):
        edit(
            "    scaled = remainder = correction = None\n    new_solution =",
            """    if _screen(_obs,factor,state,rhs,remainder):
        scaled=remainder=correction=recovery=q=extension=None
        state.q=state.x=state.scale=None
        evidence['retained_basis_columns']=0
        evidence['fallback_batches']+=1
        evidence['fallback_columns']+=count
        if auto:
            _auto_outcome(evidence,hint,False)
        return _direct(factor,rhs,evidence,count)
    scaled = remainder = correction = None
    new_solution =""",
        )
    edit(
        "    result = state.x @ recovery + new_solution @ extension",
        """    if _generation(factor)!=_version:
        _obs.mark("stale-basis")
        state.q=state.x=state.scale=None
        evidence['retained_basis_columns']=0
        evidence['fallback_batches']+=1
        evidence['fallback_columns']+=count
        evidence['solved_columns']+=rank
        if auto:
            _auto_outcome(evidence,hint,False)
        del new_solution,q,extension,recovery
        return _direct(factor,rhs,evidence,count)
    result = state.x @ recovery + new_solution @ extension""",
    )
    if obs.mode == "precheck":
        edit(
            "    scaled = remainder = correction = None\n    new_solution =",
            """    _rows=factor.a.compression_rows[factor.a.position]
    _leak=np.max(abs(remainder)*(_rows*state.scale)[:,None],axis=0)
    scaled = remainder = correction = None
    new_solution =""",
        )
        edit(
            "    residual = factor.a @ result - rhs",
            """    from ghost_backend.twod.constants import DENSE_LINEAR_BACKWARD_ERROR_MAX
    _,_den=factor._dimensionless_denominator(result,rhs)
    _risk=np.flatnonzero(_leak/_den>DENSE_LINEAR_BACKWARD_ERROR_MAX)
    _obs.mark("screen",risk=_risk.tolist(),maximum=float(np.max(_leak/_den)))
    if len(_risk):
        state.q=state.x=state.scale=None
        evidence['retained_basis_columns']=0
        evidence['fallback_batches']+=1
        evidence['fallback_columns']+=count
        if auto:
            _auto_outcome(evidence,hint,False)
        del result,new_solution,q,extension,recovery
        return _direct(factor,rhs,evidence,count)
    residual = factor.a @ result - rhs""",
        )
    anchor = "        if np.any(failed) or (existing and state.operator_version != version):"
    edit(
        anchor,
        """        if (_obs.mode.endswith("refine") or _obs.mode=="discard") and np.any(failed) and _generation(factor)==_version:
            if _repair(_obs,factor,_version,result,rhs,residual,errors,sampled,failed,DENSE_LINEAR_BACKWARD_ERROR_MAX):
                failed = ~np.isfinite(errors) | (errors > DENSE_LINEAR_BACKWARD_ERROR_MAX)
        if _generation(factor)!=_version or np.any(failed) or (existing and state.operator_version != version):""",
    )
    if obs.mode == "discard":
        edit(
            "    if sampled is not None:\n        version",
            """    _discard=False
    if sampled is not None:
        version""",
        )
        edit(
            "                failed = ~np.isfinite(errors) | (errors > DENSE_LINEAR_BACKWARD_ERROR_MAX)",
            """                _discard=True
                failed = ~np.isfinite(errors) | (errors > DENSE_LINEAR_BACKWARD_ERROR_MAX)""",
        )
        edit(
            "    evidence['retained_basis_columns'] = state.q.shape[1]",
            """    if _discard:
        state.q=state.q[:,:0].copy()
        state.x=state.x[:,:0].copy()
        state.scale=None
        _obs.mark("discarded")
    evidence['retained_basis_columns'] = state.q.shape[1]""",
        )

    def reset(f, state, rhs):
        state.reset(rhs)
        state.original_scale = state.scale.copy()
        if obs.mode == "balance":
            weights = f.a.compression_rows[f.a.position]
            assert np.isfinite(weights).all() and np.all(weights > 0)
            state.scale = 1.0 / weights
        elif obs.mode == "unit":
            state.scale[:] = 1.0

    namespace = dict(
        vars(sweep),
        _obs=obs,
        _generation=generation,
        _reset=reset,
        _repair=repair,
        _orthogonal=orthogonal,
        _compact=compact,
        _screen=predict,
    )
    exec(compile(src, "<pinned GHOST sweep research>", "exec"), namespace)
    experimental = namespace["solve"]

    def dispatch(factor, rhs, basis_state=None, setting=None, hint=None):
        target = experimental if isinstance(factor, HMatrixFactor) else original
        return target(factor, rhs, basis_state, setting=setting, hint=hint)

    sweep.solve = dispatch
