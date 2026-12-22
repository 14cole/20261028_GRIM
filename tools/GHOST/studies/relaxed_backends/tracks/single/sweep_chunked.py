"""Angular-basis solve with bounded workspace, for the relaxed accuracy target.

Same idea as ghost_backend.linalg.sweep.solve: the plane-wave right-hand sides
of a batch span a space of much smaller dimension, so only an orthonormal basis
is solved. Differences:
  * the basis threshold is a parameter (production 2e-15);
  * all passes over the full batch work on CHUNK columns at a time;
  * the residual of every reconstructed column is formed from the measured
    residuals of the basis solutions, r = R c - (b - Q c), instead of one more
    operator product per angle (identical in exact arithmetic);
  * a batch without a usable basis is solved directly DIRECT columns at a time.
"""
import numpy as np
import scipy.linalg as la

CHUNK, DIRECT = 32, 64


def basis_of(value, threshold, limit):
    from ghost_backend.linalg.sweep import _qr_basis
    q, _ = _qr_basis(value, threshold, max_rank=limit)
    return q


def make(rhstol, gate):
    def direct(factor, rhs, evidence):
        n, count = rhs.shape
        if count <= DIRECT:
            return factor.solve(rhs)
        out, relative = np.empty((n, count), complex, order='F'), []
        for s in range(0, count, DIRECT):
            out[:, s:s+DIRECT] = factor.solve(rhs[:, s:s+DIRECT])
            relative.append(factor.relative_residual)
        factor.relative_residual = np.concatenate(relative)
        return out

    def solve(factor, rhs, basis_state=None, setting=None, hint=None):
        from ghost_backend.linalg.sweep import SweepBasis, _evidence, mode
        from ghost_backend.twod.constants import EPS
        setting = mode() if setting is None else setting
        rhs = np.asarray(rhs, complex)
        n, count = rhs.shape
        factor.checkpoint()
        evidence = _evidence(factor, setting)
        evidence['input_columns'] += count
        state = basis_state if basis_state is not None else SweepBasis(count)
        state.bind(factor)
        if setting == 'off' or evidence.get('auto_suspended') or count < 32 and state.q is None:
            evidence['solved_columns'] += count
            return direct(factor, rhs, evidence)
        if state.scale is None:
            state.reset(rhs)
            state.r = np.empty((n, 0), complex)
        scale = state.scale[:, None]
        pieces = [slice(s, min(count, s+CHUNK)) for s in range(0, count, CHUNK)]
        norms = np.sqrt(sum(float(np.sum(np.abs(rhs[:, c]/scale)**2)) for c in pieces))
        threshold = rhstol*max(norms, 1e-300)
        capacity = 256
        # A basis as large as the batch costs no more solves than the batch itself
        # and serves the following batches; beyond half of a full batch it does not pay.
        limit = min(capacity-state.q.shape[1], count-1 if count <= 64 else int(np.ceil(.5*count))-1)

        def split(q, columns):
            """Coordinates on q and the remainder of scaled right-hand sides."""
            value = rhs[:, columns]/scale
            coordinates = q.conj().T @ value
            value -= q @ coordinates
            again = q.conj().T @ value
            value -= q @ again
            return coordinates+again, value

        q, recovery, accepted = state.q, None, False
        ids = np.arange(0)
        for attempt in range(8):
            # Check the present span on every column; the worst columns extend it.
            recovery, missed = np.empty((q.shape[1], count), complex), np.empty(count)
            for c in pieces:
                recovery[:, c], rest = split(q, c)
                missed[c] = np.sum(np.abs(rest)**2, axis=0)
            rest = None
            if np.sqrt(missed.sum()) <= threshold:
                accepted = True
                break
            room = limit-(q.shape[1]-state.q.shape[1])
            if room <= 0:
                break
            if attempt == 0 and not state.q.shape[1]:
                ids = np.unique(np.linspace(0, count-1, min(64, count)).astype(int))
            else:
                ids = np.argsort(-missed)[:min(64, count)]
            _, value = split(q, ids)
            extension = basis_of(value, .25*threshold*np.sqrt(len(ids)/count), room)
            value = None
            if extension is None:
                break
            if q.shape[1]:
                extension -= q @ (q.conj().T @ extension)
                extension = la.qr(extension, mode='economic', check_finite=False)[0]
            q = np.column_stack((q, extension))
        if not accepted:
            evidence['fallback_batches'] += 1
            evidence['solved_columns'] += count
            evidence['auto_suspended'] = 'fallback'
            evidence['attempted_rank'] = int(q.shape[1])
            state.scale = state.q = state.x = state.r = None
            q = recovery = None
            return direct(factor, rhs, evidence)
        old = state.q.shape[1]
        rank = q.shape[1]-old
        if rank:
            fresh = q[:, old:]*scale
            solution = np.empty_like(fresh)
            for s in range(0, rank, DIRECT):
                solution[:, s:s+DIRECT] = factor.solve(fresh[:, s:s+DIRECT])
            defect = np.empty_like(fresh)
            for s in range(0, rank, DIRECT):
                defect[:, s:s+DIRECT] = factor.a.matmul(solution[:, s:s+DIRECT])-fresh[:, s:s+DIRECT]
            state.x, state.r = np.column_stack((state.x, solution)), np.column_stack((state.r, defect))
            solution = defect = fresh = None
        state.q = q
        evidence['solved_columns'] += rank
        evidence['accepted_batches'] += 1
        evidence['reused_basis_batches'] += int(old > 0)
        evidence['retained_basis_columns'] = q.shape[1]
        evidence['max_rhs_error'] = max(evidence['max_rhs_error'], float(np.sqrt(missed.sum())/max(norms, 1e-300)))
        result, relative = np.empty((n, count), complex), np.empty(count)
        worst = 0.
        for c in pieces:
            x = state.x @ recovery[:, c]
            residual = state.r @ recovery[:, c]
            residual += (q @ recovery[:, c])*scale
            residual -= rhs[:, c]
            errors = np.maximum(factor.physical_errors(x, rhs[:, c], residual),
                                factor._backward_errors(x, rhs[:, c], residual, 0)[0])
            errors = np.maximum(errors, factor.sampled_errors(x, rhs[:, c]))
            worst = max(worst, float(np.max(errors)))
            relative[c] = factor.relative_errors(x, rhs[:, c], residual)
            result[:, c] = x
        if not np.isfinite(worst) or worst > gate:
            raise RuntimeError('Reconstructed sweep failed its backward-error check ({:.3g}).'.format(worst))
        evidence['max_reconstructed_backward_error'] = max(evidence['max_reconstructed_backward_error'], worst)
        factor.relative_residual = relative
        factor.event['max_backward_error'] = max(factor.event['max_backward_error'], worst)
        factor.event['max_relative_residual'] = max(factor.event['max_relative_residual'], float(np.max(relative)))
        return result
    return solve
