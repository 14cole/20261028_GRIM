"""Untimed decomposition in original column order. Never assign to solver arrays."""

from time import perf_counter

import numpy as np
from common import write


def mx(a):
    return np.max(np.abs(a), axis=0)


def pos(a):
    return np.maximum(a, 1e-300)


def decompose(obs, f, v, errors, sampled):
    state = v["state"]
    old = v["existing"]
    q = np.column_stack((state.q, v["q"]))
    u = q * state.scale[:, None]
    x = np.column_stack((state.x, v["new_solution"]))
    c = np.vstack((v["recovery"], v["extension"]))
    b, y, r = v["rhs"], v["result"], v["residual"]
    row, den = f._dimensionless_denominator(y, b)
    _, bd = f._dimensionless_denominator(x, u)
    col = f.a.compression_columns[f.a.position]
    ur = f.a @ x - u
    bp = f.physical_errors(x, u, ur)
    bs = f.sampled_errors(x, u)
    be = mx(ur * row[:, None]) / bd
    physical = f.physical_errors(y, b, r)
    scaled = mx(r * row[:, None]) / den
    bare = mx(r) / pos(f.a.operator_norm * mx(y) + mx(b))
    kind = getattr(f.a.oracle, "kind", type(f.a.oracle).__name__)
    if kind != "sheet_dielectric":
        np.testing.assert_allclose(
            np.maximum.reduce((physical, scaled, bare, sampled)), errors, rtol=5e-14, atol=0
        )
    z = obs.batch
    assert q.shape[1] == old + v["rank"] and len(z["angles"]) == c.shape[1]
    xmag = mx(x / col[:, None])
    umag = mx(u * row[:, None])
    basis = []
    for k in range(len(be)):
        basis.append(
            dict(
                k=k,
                old=int(k < old),
                physical=bp[k],
                dim=be[k],
                sample=bs[k],
                den=bd[k],
                peak_c=mx(c[k]),
                peak_amp=np.max(abs(c[k]) * bd[k] / den),
                weighted_x=mx(x[:, k] / col),
                weighted_u=mx(u[:, k] * row),
            )
        )
    active = np.any(b != 0, axis=1)
    span = mx(q.T)
    level = row * state.scale
    columns = []
    nr = len(den)
    width = max(1, (8 << 20) // (16 * len(x)))
    for i in range(0, nr, width):
        f.checkpoint()
        sl = slice(i, min(i + width, nr))
        cj = c[:, sl]
        dj = den[sl]

        def norm(a):
            return mx(a * row[:, None]) / dj

        exc = u @ cj - b[:, sl]
        prop = ur @ cj
        diff = r[:, sl] - exc - prop
        old_prop = norm(ur[:, :old] @ cj[:old]) if old else np.zeros(len(dj))
        new_prop = norm(ur[:, old:] @ cj[old:])
        old_x = mx((x[:, :old] @ cj[:old]) / col[:, None]) if old else np.zeros(len(dj))
        new_x = mx((x[:, old:] @ cj[old:]) / col[:, None])
        mag = pos(mx(y[:, sl] / col[:, None]))
        weights = abs(cj) * bd[:, None] / dj
        weighted = weights * be[:, None]
        h = np.argmax(abs(r[:, sl]) * row[:, None], axis=0)
        # Decompose at the controlling full-system dimensionless residual row.
        terms = ur[h, :].T * cj * row[h] / dj
        j = np.arange(len(h))
        dom = np.argmax(abs(terms), axis=0)
        t = terms[dom, j]
        wsum = abs(terms).sum(axis=0)
        leakage = np.sum(abs(cj) * xmag[:, None], axis=0) / mag
        rhs_cancel = np.sum(abs(cj) * umag[:, None], axis=0) / pos(mx(b[:, sl] * row[:, None]))
        yy = y[h, i + j]
        xc = x[h, :].T * cj
        representative = pos(mx(b[:, sl] * row[:, None]))
        values = dict(
            row=h,
            dim_den=dj,
            row_b=abs(b[h, i + j]),
            row_active=active[h].astype(int),
            row_q=span[h],
            row_s=state.scale[h],
            row_r=row[h],
            row_u=abs(exc[h, j]),
            row_weight=level[h],
            weighted_rhs=representative,
            early_bound=norm(exc) * dj / representative,
            zero_leak=mx((exc * row[:, None]) * (~active[:, None])) / dj,
            live_leak=mx((exc * row[:, None]) * active[:, None]) / dj,
            exc_dim=norm(exc),
            exc_rel=mx(exc) / pos(mx(b[:, sl])),
            basis_dim=norm(prop),
            round_dim=norm(diff),
            retained_dim=old_prop,
            new_dim=new_prop,
            retained_x=old_x / mag,
            new_x=new_x / mag,
            weighted_bound=weighted.sum(axis=0),
            max_amp=weights.max(axis=0),
            dom=dom,
            dom_c=abs(cj[dom, j]),
            dom_amp=weights[dom, j],
            dom_dim=be[dom],
            dom_term=abs(t),
            dom_fraction=abs(t) / pos(scaled[sl]),
            row_cancel=wsum / pos(abs(terms.sum(axis=0))),
            x_row_cancel=abs(xc).sum(axis=0) / pos(abs(yy)),
            x_growth=leakage,
            rhs_growth=rhs_cancel,
            exc_at_row=abs(exc[h, j]) * row[h] / dj,
            round_at_row=abs(diff[h, j]) * row[h] / dj,
            signed_projection=(t * np.conj(r[h, i + j] * row[h] / dj)).real / pos(scaled[sl] ** 2),
        )
        for jj in j:
            k = int(i + jj)
            columns.append(
                dict(
                    local=k,
                    index=z["start"] + k,
                    angle=z["angles"][k],
                    failed=int(errors[k] > 1e-12 or not np.isfinite(errors[k])),
                    checked=errors[k],
                    physical=physical[k],
                    bare=bare[k],
                    dim=scaled[k],
                    sample=sampled[k],
                    **{key: arr[jj].item() for key, arr in values.items()},
                )
            )

    def cond(a):
        _, tri = np.linalg.qr(a, mode="reduced")
        return float(np.linalg.cond(tri))

    d = dict(
        position=z["position"],
        batch=z["number"],
        start=z["start"],
        rank=v["rank"],
        retained=old,
        frob=v["error"],
        kind=kind,
        q_orth=float(np.linalg.norm(q.conj().T @ q - np.eye(q.shape[1]), ord=2)),
        scaled_q_condition=cond(row[:, None] * u),
        scaled_x_condition=cond(x / col[:, None]),
        scale_max=state.scale.max(),
        scale_min=state.scale.min(),
        rows_max=row.max(),
        rows_min=row.min(),
        inactive=int(np.sum(~active)),
        q_inactive=float(np.max(span[~active], initial=0)),
        min_active_ds=level[active].min(),
        max_active_ds=level[active].max(),
        max_idle_ds=float(np.max(level[~active], initial=0)),
        basis=basis,
        columns=columns,
        finished=perf_counter(),
    )
    write(obs.out / ("diagnosis-%03d.json" % z["number"]), d)
