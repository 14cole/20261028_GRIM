"""Calibrate the F032 sensitivity method afresh, then inspect other near-limit angles."""

from unittest.mock import patch
import math
import sys

# The executable probe runs its named calibration on import, with this process's B context.
assert sys.argv[1:] in (["full032"], ["boundary1w256"])
import reference_probe as probe  # noqa: E402
from config import ROOT, RAW, LIMIT, read, dump  # noqa: E402


requests = [
    ("full032", "HH", list(range(190, 204))),
    ("full040", "HH", [21, 199, 200, 201, 202]),
    ("full046", "VV", [294, 295, 296]),
    ("full089", "HH", [139]),
    ("full091", "HH", [2, 3, 4, 11, 12, 13]),
    ("full093", "VV", [66, 83]),
    ("full093", "HH", [83]),
]
cal = sys.argv[1]
if cal == "boundary1w256":
    requests = [
        ("full079", "HH", [68, 69, 221, 222, 268, *range(190, 204)]),
        ("full103", "HH", [139]),
        ("full107", "HH", [2, 3, 4, 11, 12, 13]),
        ("full115", "HH", [83]),
    ]
tag = "precise32" if cal == "full032" else "precise32t1"
old = read(ROOT / f"results/diagnostics/{tag}.json")["results"][0]
now = probe.result[0]
assert probe.job["threads"] == (4 if cal == "full032" else 1)
assert now["key"] == old["key"] == cal


def comparison(item):
    return {(v["run"], v["angle"]): v for v in item["comparisons"]}


first, second = comparison(old), comparison(now)
assert first.keys() == second.keys()
assert all(first[k]["raw"] == second[k]["raw"] for k in first)
variation = max(abs(first[k]["refined"] - second[k]["refined"]) for k in first)
report = dict(calibration=now, refined_delta=variation, extra=[])
for key, pol, angles in requests:
    with patch.object(probe, "target", return_value=(pol, angles)):
        result = probe.examine(key)
    if key == "full032":
        assert result["peak_angle"] == old["peak_angle"]
        result["comparisons"] = [
            r for r in result["comparisons"] if not r["is_peak_reference"]
        ]
        result["checks"] = [
            r for r in result["checks"] if r["angle"] != result["peak_angle"]
        ]
    report["extra"].append(result)
    dump(probe.out / "additional.json", report)


# Recompute actual delivered residuals on both sides of the equilibrated
# crossings. Use a second assembly in B and compensated complex dot products.
def check_equations(key, fits, wanted):
    np = probe.np
    ref = key + "-lu"
    spec = read(RAW / ref / "worker.json")["job"]
    assert spec["threads"] == probe.job["threads"] and not spec["separate"]
    s, base, opts, desc = probe.definition(spec)
    assert desc["angles"] == list(range(361))
    names = [key + "-" + arm + fit for arm in "BR" for fit in fits]
    assert all(name in spec["sources"] for name in names)
    cursor = [0]
    result = []
    original = probe.sweep.solve

    def observe(f, b, *args, **kw):
        idx, start = divmod(cursor[0], 361)
        cursor[0] += b.shape[1]
        stop = start + b.shape[1]
        y = original(f, b, *args, **kw)
        selected = [j for j in wanted if start <= j < stop]
        if idx != 1 or not selected:
            return y
        assert type(f).__name__ == "DenseFactor" and f.mirror is None and len(b) <= 5832
        ctx = sys._getframe(1).f_locals
        assert (start, stop) == (ctx["start"], ctx["stop"])
        mh = probe.mesh_hash(ctx["mesh"])
        rs, cs, norm = f._condition_scaling
        for name in names:
            events = [
                x
                for x in read(RAW / name / "worker.json")["batches"]
                if x["pol"] == "HH"
            ]
            assert all(x["mesh"] == mh for x in events)
            for angle in selected:
                z, x, ret = probe.section(RAW / name, events, "HH", angle, angle + 1)
                z, x, ret = z[:, 0], x[:, 0], ret[:, 0]
                assert np.array_equal(z, b[:, angle - start])
                r, checked, delta = probe.compensated(f.a, x, z, f)
                den_p = f.matrix_inf * max(abs(x)) + max(abs(z))
                den_e = norm * math.fsum(abs(cs * x)) + math.fsum(abs(z) / rs)
                rec = dict(
                    lu=ref,
                    run=name,
                    pol="HH",
                    angle=angle,
                    n=len(x),
                    mesh=mh,
                    checked_rows=checked,
                    decimal_difference=delta,
                    peak_residual=max(abs(r)),
                )
                for k, v in (
                    ("compensated_", r),
                    ("retained_", ret),
                    ("operator_", r - ret),
                ):
                    rec[k + "physical"] = float(max(abs(v)) / den_p)
                    rec[k + "equilibrated"] = float(math.fsum(abs(v) / rs) / den_e)
                rec["compensated_fail"] = (
                    max(rec["compensated_physical"], rec["compensated_equilibrated"])
                    > LIMIT
                )
                result.append(rec)
            print(name, selected, "compensated equations", flush=True)
        return y

    with (
        patch.object(probe.sweep, "solve", observe),
        probe.execution_scope(opts, limit_blas=True),
        probe.compact_samples(),
        probe.linear_precision("double"),
    ):
        obj = probe.solve_monostatic_rcs_2d(
            geometry_snapshot=s,
            frequencies_ghz=[spec["freq"]],
            elevations_deg=desc["angles"],
            geometry_units=desc["units"],
            material_base_dir=base,
            compute_condition_number=True,
            strict_quality_gate=True,
        )
    assert obj["metadata"]["quality_gate"]["passed"] and cursor[0] == 722
    assert len(result) == len(wanted) * len(names)
    return result


checks = (
    [
        ("full092", "t", [237]),
        ("full093", "w", [83, 84, 85, 86]),
        ("full005", "w", [205]),
        ("primary4", "tw", [74]),
    ]
    if cal == "full032"
    else [("full111", "t", [237]), ("full115", "w", [83, 84, 85, 86])]
)
report["equations"] = []
for key, fits, angles in checks:
    report["equations"].extend(check_equations(key, fits, angles))
    dump(probe.out / "additional.json", report)
dump(probe.out / "result.json", report)
