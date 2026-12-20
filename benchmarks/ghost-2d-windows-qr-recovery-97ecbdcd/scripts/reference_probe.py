"""Sensitivity to FP64 reference roundoff at preselected edges. No delivered fields change."""

# ruff: noqa: E402
import sys
import math
from decimal import Decimal, localcontext
from unittest.mock import patch

from checks import context
from config import RAW, POL, FIELD, LIMIT, read, dump

out, job = context()
import numpy as np
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.linalg.refined_lu import linear_precision
from cases import definition
from metrics import mesh_hash, section
from columns import fields


def projection(sample, x):
    """Re-evaluate matched far fields for supplied densities in the same batch layout."""
    mesh = sample["mesh"]
    assert sample["observation_angles"] is None and sample["project"]

    def apply(density, potential, mask):
        return sample["rcs"]._farfield_linear_density_many(
            mesh,
            density,
            sample["k0"],
            sample["angles"][sample["start"] : sample["stop"]],
            potential,
            element_mask=mask,
            projection="matched",
            order=sample["order"],
            prepared_projection=None,
        )

    n = len(mesh.nodes)
    field = apply(
        x[:n] if sample["density_builder"] is None else sample["density_builder"](x),
        sample["potential"],
        sample["element_mask"],
    )
    if sample["second_potential"] is not None:
        double = sample["second_density_builder"]
        field += apply(
            x[n:] if double is None else double(x),
            sample["second_potential"],
            sample["second_element_mask"],
        )
    assert field.shape == (x.shape[1],) and np.isfinite(field).all()
    return field


def parts(a):
    c = 134217729.0 * a
    hi = c - (c - a)
    return a, hi, a - hi


def products(u, v):
    a, ah, al = u
    b, bh, bl = v
    p = a * b
    low = al * bl - (((p - ah * bh) - al * bh) - ah * bl)
    return p, low


def decimal_check(A, x, b):
    with localcontext() as ctx:
        ctx.prec = 96
        real, imag = Decimal(float(b.real)), Decimal(float(b.imag))
        for a, t in zip(A, x, strict=True):
            ar, ai, xr, xi = map(
                Decimal.from_float, map(float, (a.real, a.imag, t.real, t.imag))
            )
            real -= ar * xr - ai * xi
            imag -= ar * xi + ai * xr
        return complex(float(real), float(imag))


def compensated(A, x, b, f):
    # Split binary64 products before summation, including b in the same sums.
    out = np.empty_like(b)
    xr, xi = parts(x.real), parts(x.imag)
    for start in range(0, len(A), 48):
        f.checkpoint()
        idx = slice(start, start + 48)
        ar, ai = parts(A.real[idx]), parts(A.imag[idx])
        rr, ri = products(ar, xr)
        ii, ir = products(ai, xi)
        z = np.concatenate((b.real[idx, None], -rr, -ri, ii, ir), axis=1)
        out.real[idx] = [math.fsum(row.tolist()) for row in z]
        rr, ri = products(ar, xi)
        ii, ir = products(ai, xr)
        z = np.concatenate((b.imag[idx, None], -rr, -ri, -ii, -ir), axis=1)
        out.imag[idx] = [math.fsum(row.tolist()) for row in z]
    assert np.isfinite(out).all()
    tests = sorted({0, len(x) // 2, len(x) - 1, int(abs(out).argmax())})
    err = max(abs(out[k] - decimal_check(A[k], x, b[k])) for k in tests)
    assert err <= 2e-15 * max(abs(out)), (tests, err)
    return out, tests, float(err)


def target(key):
    if key in ("full032", "boundary1w256", "boundary4w256"):
        return "HH", [68, 69, 221, 222, 268]
    if key in ("nested200t1", "nested200t4"):
        return "VV", [138]
    if key == "nested100t4":
        return "VV", [54, 55, 119, 120, 121, *range(211, 225)]
    raise ValueError(key)


def examine(key):
    pol, angles = target(key)
    ip = POL.index(pol)
    ref = key + "-lu"
    source = read(RAW / ref / "worker.json")
    spec = source["job"]
    assert (
        spec["threads"] == job["threads"]
        and not spec["separate"]
        and not spec.get("diagnostic")
    )
    s, base, opts, desc = definition(spec)
    grid = desc["angles"]
    assert grid == list(range(361))
    recorded = fields(ref)
    peak = max(abs(recorded[:, ip]))
    peak_at = int(abs(recorded[:, ip]).argmax())
    assert abs(np.partition(abs(recorded[:, ip]), -2)[-2]) <= peak
    targets = sorted(set(angles + [peak_at]))
    selected = [
        n
        for n in spec["sources"]
        if ("nested100" not in key or n.endswith("s"))
        and ("nested200" not in key or n.endswith("w"))
    ]
    jobs = {n: read(RAW / n / "worker.json") for n in selected}
    arrays = {n: fields(n)[:, ip] for n in jobs}
    rows = []
    corrections = []
    pos = [0]
    original = sweep.solve

    def observe(f, b, *a, **kw):
        idx, lo = divmod(pos[0], len(grid))
        y = original(f, b, *a, **kw)
        pos[0] += b.shape[1]
        hi = lo + b.shape[1]
        js = [i - lo for i in targets if lo <= i < hi]
        if idx != ip or not js:
            return y
        sample = sys._getframe(1).f_locals
        assert type(f).__name__ == "DenseFactor" and f.mirror is None
        assert (lo, hi) == (sample["start"], sample["stop"])
        assert len(b) <= 3500
        mh = mesh_hash(sample["mesh"])
        assert (abs(projection(sample, y) - recorded[lo:hi, ip]) / peak).max() < FIELD
        residual = np.zeros_like(y)
        proof = []
        for j in js:
            r, checked, err = compensated(f.a, y[:, j], b[:, j], f)
            residual[:, j] = r
            proof.append((checked, err))
        f.checkpoint()
        delta = np.zeros_like(y)
        delta[:, js] = f._solve_lu(residual[:, js])
        second_rhs = residual[:, js] - f.a @ delta[:, js]
        p, e = f.backward_errors_by_column(delta[:, js], residual[:, js], second_rhs)
        assert max(p) <= LIMIT and max(e) <= LIMIT
        second = np.zeros_like(y)
        second[:, js] = f._solve_lu(second_rhs)
        first = projection(sample, delta) / peak
        second_field = projection(sample, second) / peak
        updated = projection(sample, y + delta)
        for k, j in enumerate(js):
            corrections.append(
                dict(
                    key=key,
                    pol=pol,
                    angle=lo + j,
                    mesh=mh,
                    checked_rows=proof[k][0],
                    decimal_difference=proof[k][1],
                    residual=float(max(abs(residual[:, j]))),
                    delta_relative=float(
                        np.linalg.norm(delta[:, j]) / np.linalg.norm(y[:, j])
                    ),
                    physical=p[k],
                    equilibrated=e[k],
                    second_rhs_peak=max(abs(second_rhs[:, k])),
                    first_field=abs(first[j]),
                    second_field=abs(second_field[j]),
                    reference_reproject_error=abs(
                        (updated[j] - recorded[lo + j, ip]) / peak - first[j]
                    ),
                )
            )
        for label, meta in jobs.items():
            events = [v for v in meta["batches"] if v["pol"] == pol]
            assert all(v["mesh"] == mh for v in events)
            bx, x, _ = section(RAW / label, events, pol, lo, hi)
            assert np.array_equal(bx, b)
            diff = x - y
            projected = projection(sample, diff) / peak
            better = projection(sample, (diff - delta) - second) / peak
            for j in js:
                i = lo + j
                saved = (arrays[label][i] - recorded[i, ip]) / peak
                rows.append(
                    dict(
                        run=label,
                        lu=ref,
                        pol=pol,
                        angle=i,
                        is_peak_reference=peak_at == i,
                        raw=abs(saved),
                        raw_re=saved.real,
                        raw_im=saved.imag,
                        raw_fail=bool(abs(saved) > FIELD),
                        projected=abs(projected[j]),
                        projection_change=abs(saved - projected[j]),
                        delta_re=first[j].real,
                        delta_im=first[j].imag,
                        refined=abs(better[j]),
                        refined_re=better[j].real,
                        refined_im=better[j].imag,
                        refined_fail=bool(abs(better[j]) > FIELD),
                        sensitivity=abs(saved - better[j]),
                        linear_closure=abs(
                            projected[j] - first[j] - second_field[j] - better[j]
                        ),
                        dense_peak=peak,
                    )
                )
        print(key, js, len(jobs), "arm comparisons", flush=True)
        return y

    args = dict(
        geometry_snapshot=s,
        frequencies_ghz=[spec["freq"]],
        elevations_deg=grid,
        geometry_units=desc["units"],
        material_base_dir=base,
        compute_condition_number=True,
        strict_quality_gate=True,
    )
    with (
        patch.object(sweep, "solve", observe),
        execution_scope(opts, limit_blas=True),
        compact_samples(),
        linear_precision("double"),
    ):
        result = solve_monostatic_rcs_2d(**args)
    assert (
        result["metadata"]["quality_gate"]["passed"]
        and len(rows) == len(jobs) * len(targets)
        and pos[0] == 2 * len(grid)
    )
    return dict(key=key, checks=corrections, comparisons=rows, peak_angle=peak_at)


result = []
for case in sys.argv[1:]:
    result.append(examine(case))
    dump(out / "interim.json", result)
dump(out / "result.json", result)
