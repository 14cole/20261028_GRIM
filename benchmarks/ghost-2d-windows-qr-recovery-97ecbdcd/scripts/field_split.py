"""Transfer the two measured residuals through a fresh dense LU and the actual field map."""

# ruff: noqa: E402
import sys
from collections import defaultdict
from unittest.mock import patch

from checks import context
from config import RAW, POL, FIELD, LIMIT, read, dump, sha
from tables import write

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
from geometry import separate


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


def examine(ref, names):
    source = read(RAW / ref / "worker.json")
    spec = source["job"]
    assert job["threads"] == spec["threads"] and not spec.get("diagnostic")
    s, base, opts, desc = definition(spec)
    count = len(desc["angles"])
    recorded = fields(ref)
    work = {name: read(RAW / name / "worker.json") for name in names}
    for name in names:
        assert name in spec["sources"] and read(RAW / name / "input.json") == desc
    results = []
    cursor = [0]
    original = sweep.solve

    def observe(f, b, *args, **kw):
        index, start = divmod(cursor[0], count)
        pol = POL[index]
        stop = start + b.shape[1]
        sample = sys._getframe(1).f_locals
        assert type(f).__name__ == "DenseFactor" and len(b) <= 17496 and f.mirror is None
        assert (sample["start"], sample["stop"]) == (start, stop)
        mh = mesh_hash(sample["mesh"])
        y = original(f, b, *args, **kw)
        assert np.isfinite(y).all()
        peak = max(abs(recorded[:, index]))
        y0 = recorded[start:stop, index]
        ly = projection(sample, y)
        drift_y = (ly - y0) / peak
        assert max(abs(drift_y)) <= FIELD

        def transfer(r):
            f.checkpoint()
            z = f._solve_lu(r)
            p, e = f.backward_errors_by_column(z, r, r - f.a @ z)
            assert np.isfinite(z).all() and max(p) <= LIMIT and max(e) <= LIMIT
            return projection(sample, z) / peak

        dy = transfer(b - f.a @ y)
        for name in names:
            events = [v for v in work[name]["batches"] if v["pol"] == pol]
            assert all(v["mesh"] == mh for v in events)
            bx, x, r0 = section(RAW / name, events, pol, start, stop)
            assert np.array_equal(b, bx)
            if not np.any(r0):
                retained = np.zeros(stop - start, dtype=complex)
            else:
                retained = -transfer(r0)
            op = -transfer((b - f.a @ x) - r0)
            # Directly project the difference to avoid subtracting near-equal fields.
            projected = projection(sample, x - y) / peak
            saved = fields(name)[start:stop, index]
            drift_x = (projection(sample, x) - saved) / peak
            assert max(abs(drift_x)) <= FIELD
            measured = (saved - y0) / peak
            for j, theta in enumerate(desc["angles"][start:stop]):
                data = dict(run=name, lu=ref, pol=pol, angle=theta, peak=peak)
                comp = dict(
                    measured=measured[j],
                    projected=projected[j],
                    retained=retained[j],
                    operator=op[j],
                    dense=dy[j],
                    reproject_x=drift_x[j],
                    reproject_y=drift_y[j],
                )
                for label, value in comp.items():
                    data[label + "_re"] = float(value.real)
                    data[label + "_im"] = float(value.imag)
                    data[label] = float(abs(value))
                data["closure"] = float(abs(measured[j] - retained[j] - op[j] - dy[j]))
                data["projection_roundoff"] = float(abs(measured[j] - projected[j]))
                results.append(data)
            del x, bx, r0
        cursor[0] += b.shape[1]
        return y

    arguments = dict(
        geometry_snapshot=s,
        frequencies_ghz=[spec["freq"]],
        elevations_deg=desc["angles"],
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
        val = (
            separate(arguments, out, False)
            if spec["separate"]
            else solve_monostatic_rcs_2d(**arguments)
        )
    assert val["metadata"]["quality_gate"]["passed"] and cursor[0] == 2 * count
    assert len(results) == 2 * count * len(names)
    print(ref, len(results), "terms checked", flush=True)
    return results


requests = defaultdict(list)
for name in sys.argv[1:]:
    requests[name.rsplit("-", 1)[0] + "-lu"].append(name)
assert len(requests)
items = []
for ref, names in requests.items():
    items.extend(examine(ref, names))
write("field_split", items, out, zipped=True)
path = out / "field_split.csv.gz"
dump(
    out / "result.json",
    dict(
        columns=len(items),
        file=path.name,
        digest=sha(path),
        max_closure=max(v["closure"] for v in items),
        max_projection_roundoff=max(v["projection_roundoff"] for v in items),
    ),
)
