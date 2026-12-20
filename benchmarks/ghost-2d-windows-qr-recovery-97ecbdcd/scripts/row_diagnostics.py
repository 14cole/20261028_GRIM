"""Localize backward errors in original row order with a second, fresh dense assembly."""

# ruff: noqa: E402
from collections import defaultdict
import sys
from unittest.mock import patch

from checks import context
from config import dump, read, RAW, POL, LIMIT

out, job = context()

import numpy as np
from ghost_backend.execution.options import execution_scope
from ghost_backend.linalg import sweep
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.linalg.refined_lu import linear_precision
from geometry import separate
from cases import definition
from metrics import mesh_hash, section
from columns import fields

results = []


def examine(ref, names):
    original = sweep.solve
    source = read(RAW / ref / "worker.json")
    spec = source["job"]
    assert job["threads"] == spec["threads"] and not spec.get("diagnostic")
    s, base, opts, desc = definition(spec)
    recorded = fields(ref)
    work = {name: read(RAW / name / "worker.json") for name in names}
    targets = defaultdict(dict)
    for name in names:
        assert name in spec["sources"]
        assert read(RAW / name / "input.json") == desc
        arr = fields(name)
        for ip, pol in enumerate(POL):
            ev = [b for b in source["batches"] if b["pol"] == pol]
            pe = defaultdict(list)
            for b in ev:
                with np.load(
                    RAW / ref / f"comparison-{name}-{b['index']}.npz",
                    allow_pickle=False,
                ) as f:
                    for k in ("physical", "equilibrated"):
                        pe[k].append(f[k])
            pe = {k: np.concatenate(v) for k, v in pe.items()}
            pe["field"] = abs(arr[:, ip] - recorded[:, ip]) / max(abs(recorded[:, ip]))
            for metric, a in pe.items():
                i = int(np.argmax(a))
                targets[(name, pol)].setdefault(i, []).append(
                    dict(measure=metric, peak=a[i])
                )
    cursor = [0]

    def observe(f, b, *args, **kw):
        offset = cursor[0]
        index, begin = divmod(offset, len(desc["angles"]))
        assert type(f).__name__ == "DenseFactor"
        frame = sys._getframe(1)
        mesh = mesh_hash(frame.f_locals["mesh"])
        del frame
        y = original(f, b, *args, **kw)
        pol = POL[index]
        end = begin + b.shape[1]
        rs, cs, norm = f._condition_scaling
        for name in names:
            pts = targets[name, pol]
            subset = sorted(k for k in pts if begin <= k < end)
            if not subset:
                continue
            events = [v for v in work[name]["batches"] if v["pol"] == pol]
            assert all(v["mesh"] == mesh for v in events)
            sample = np.asarray(events[0].get("hm_rows", []), int)
            assert len(set(sample)) == len(sample) > 0
            bx, x, r0 = section(RAW / name, events, pol, begin, end)
            assert np.array_equal(bx, b)
            # Match the complete dense multiplication shape for the current admitted batch.
            residual = b - f.a @ x
            p, e = f.backward_errors_by_column(x, b, residual)
            for k in subset:
                j = k - begin
                denom_p = f.matrix_inf * abs(x[:, j]).max() + abs(b[:, j]).max()
                denom_e = norm * abs(cs * x[:, j]).sum() + (abs(b[:, j]) / rs).sum()
                rec = dict(
                    run=name,
                    pol=pol,
                    position=k,
                    angle=desc["angles"][k],
                    n=len(x),
                    mesh=mesh,
                    peak_of=pts[k],
                    sample_count=len(sample),
                    physical=p[j],
                    equilibrated=e[j],
                    relative_l2=float(
                        np.linalg.norm(x[:, j] - y[:, j]) / np.linalg.norm(y[:, j])
                    ),
                )
                for tag, value in (
                    ("dense", residual[:, j]),
                    ("retained", r0[:, j]),
                    ("operator", residual[:, j] - r0[:, j]),
                ):
                    raw = abs(value) / denom_p
                    scaled = abs(value) / rs / denom_e
                    top = np.argsort(-scaled, kind="stable")[:8]
                    rec[tag] = dict(
                        physical=raw.max(),
                        equilibrated=scaled.sum(),
                        max_physical_row=int(raw.argmax()),
                        max_equilibrated_row=int(scaled.argmax()),
                        max_p_sampled=bool(raw.argmax() in sample),
                        max_e_sampled=bool(scaled.argmax() in sample),
                        sample_p_contribution=raw[sample].max(),
                        sample_e_contribution=scaled[sample].sum(),
                        rows_over_physical=int((raw > LIMIT).sum()),
                        sampled_over_physical=int((raw[sample] > LIMIT).sum()),
                        top_e_rows=top.tolist(),
                        top_e_contributions=scaled[top].tolist(),
                    )
                assert np.isclose(rec["dense"]["physical"], p[j], rtol=2e-13, atol=0)
                assert np.isclose(
                    rec["dense"]["equilibrated"], e[j], rtol=2e-13, atol=0
                )
                results.append(rec)
            del bx, x, r0, residual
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
    assert val["metadata"]["quality_gate"]["passed"] and cursor[0] == 2 * len(
        desc["angles"]
    )
    print(ref, len(names), "capture(s) rechecked", flush=True)
    dump(out / "intermediate.json", results)


requests = defaultdict(list)
for name in sys.argv[1:]:
    requests[name.rsplit("-", 1)[0] + "-lu"].append(name)
for reference, labels in requests.items():
    examine(reference, labels)
dump(out / "result.json", results)
