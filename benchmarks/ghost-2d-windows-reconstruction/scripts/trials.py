"""Independent dense checks of rejected and intermediate trial columns.

Used only by the untimed two-step capture and matching dense reference. No
diagnostic column is written back or passed into another solver.
"""

import hashlib

import numpy as np
from common import load, write


def rhs_hash(b):
    return hashlib.sha256(b.tobytes()).hexdigest()


def snapshot(obs, f, caller, scope, x, b, r, errors, sampled, limit):
    from experiment import generation

    if caller == "_sheet_refine":
        # The observer already logged the internal whole-sheet solve check.
        # Its basis RHS are not angular trial columns. The caller still checks
        # and accepts or rejects that operation under the original policy.
        return
    record = obs.batch
    pol, start = divmod(sum(batch["count"] for batch in obs.batches), 361)
    assert pol < 2 and start == record["start"]
    if caller == "solve":
        step = 0
        cols = np.flatnonzero(errors > limit)
        if not len(cols):
            return
        local = cols
    elif caller == "repair":
        step = 1
        cols = np.arange(len(errors))
        local = scope["which"]
    elif caller == "second":
        step = 2
        cols = np.arange(len(errors))
        local = scope["which"][scope["sub"]]
    else:
        raise AssertionError(caller)
    assert sampled is not None and len(local) == len(cols)
    assert all(np.isfinite(v).all() for v in (errors, sampled))
    assert record["before"] == generation(f)
    assert (local >= 0).all() and (local < record["count"]).all()
    for first in range(0, len(cols), 16):
        f.checkpoint()
        selected = slice(first, first + 16)
        k = cols[selected]
        xx, bb, rr = x[:, k], b[:, k], r[:, k]
        assert all(np.isfinite(v).all() for v in (xx, bb, rr))
        rows, den = f._dimensionless_denominator(xx, bb)
        global_ids = start + local[selected]
        assert [record["angles"][j] for j in local[selected]] == global_ids.tolist()
        path = obs.out / f"trial-{pol}-{start}-{step}-{global_ids[0]}.npz"
        assert not path.exists()
        np.savez(
            path,
            start=start,
            step=step,
            angle=global_ids,
            rhs=np.array([rhs_hash(bb[:, j]) for j in range(len(k))]),
            x=xx,
            residual=rr,
            checked=errors[k],
            sampled=sampled[k],
            physical=f.physical_errors(xx, bb, rr),
            dimensionless=np.max(abs(rr) * rows[:, None], axis=0) / den,
        )
        del xx, bb, rr


def audit(case, base, out, f, pol, sl, rhs, y, final):
    """Apply the original dense operator to the exact trial x, in small slices."""
    dest = out / "trial-errors.json"
    records = load(dest) if dest.exists() else []
    batches = load(base / "batches.json")
    offset = 0
    recovered = {}
    for b in batches:
        p, start = divmod(offset, 361)
        assert start == b["start"]
        if p == pol:
            passed = any(e["name"] == "repaired" for e in b["events"])
            assert not passed or b["before"] == b["after"]
            recovered[start] = passed
        offset += b["count"]
    assert offset == 722
    for path in sorted(base.glob(f"trial-{pol}-*.npz")):
        with np.load(path, allow_pickle=False) as observed:
            idx = observed["angle"]
            sel = np.flatnonzero((idx >= sl.start) & (idx < sl.stop))
            if not len(sel):
                continue
            f.checkpoint()
            start = int(observed["start"])
            step = int(observed["step"])
            ids = idx[sel]
            k = ids - sl.start
            assert all(
                rhs_hash(rhs[:, j]) == observed["rhs"][i] for i, j in zip(sel, k, strict=True)
            )
            b = rhs[:, k]
            trial = observed["x"][:, sel]
            retained = observed["residual"][:, sel]
            exact = f.a @ trial - b
            assert np.isfinite(exact).all()
            dense = f.backward_errors_by_column(trial, b, exact)
            kept = f.backward_errors_by_column(trial, b, retained)
            difference = f.backward_errors_by_column(trial, b, exact - retained)
            reference = y[:, k]
            norms = np.linalg.norm(reference, axis=0)
            assert (norms > 0).all()
            relative = np.linalg.norm(trial - reference, axis=0) / norms
            movement = np.linalg.norm(trial - final[:, k], axis=0) / norms
            assert all(np.isfinite(v).all() for v in (dense, kept, difference, relative, movement))
            for j, i in enumerate(sel):
                passed = float(observed["checked"][i]) <= 1e-12
                used = passed and recovered[start]
                if used:
                    assert step >= 1 and np.array_equal(trial[:, j], final[:, k[j]])
                records.append(
                    dict(
                        case=case,
                        pol=["VV", "HH"][pol],
                        start=start,
                        angle=int(ids[j]),
                        step=step,
                        checked=float(observed["checked"][i]),
                        sampled=float(observed["sampled"][i]),
                        physical=float(observed["physical"][i]),
                        dimensionless=float(observed["dimensionless"][i]),
                        accepted=used,
                        retained_physical=float(kept[0][j]),
                        retained_equilibrated=float(kept[1][j]),
                        discrepancy_physical=float(difference[0][j]),
                        discrepancy_equilibrated=float(difference[1][j]),
                        dense_physical=float(dense[0][j]),
                        dense_equilibrated=float(dense[1][j]),
                        dense_failed=max(float(e[j]) for e in dense) > 1e-12,
                        relative_x_L2=float(relative[j]),
                        relative_movement=float(movement[j]),
                    )
                )
            del trial, retained, b, exact, reference
    if records:
        write(dest, records)
