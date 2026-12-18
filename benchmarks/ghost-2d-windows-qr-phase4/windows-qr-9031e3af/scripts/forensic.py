"""Replay one intact solve and resolve the retained residual into excitation,
transported basis residual and finite-arithmetic closure. Diagnostic processes only.
"""

import argparse
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from config import RAW, check, dump, environment, read, setup, setup_job
from tables import write

PROBE = RAW / "diagnostics"
STUDIES = {
    "main4": ["s-auto", "t-auto", "w-auto"],
    "switch4": ["s-qr", "t-qr", "w-qr"],
    "main1": ["t-auto", "w-auto"],
    "switch1": ["t-qr", "w-qr"],
    "coatHigh4": ["s-auto", "s-qr"],
    "coatHigh1": ["s-auto", "s-qr"],
}


def measure(label):
    source = RAW / label
    key = label.split("-")[0]
    folder = PROBE / label
    orig = read(source / "worker.json")
    j = orig["job"].copy()
    dense = j["profile"] == "lu"
    if dense:
        j["sources"] = []
    tree = check(setup_job(j))
    import numpy as np

    import observer
    import worker

    assert Path(worker.__file__).parent == Path(__file__).parent
    setup(tree)
    from ghost_backend.linalg import sweep

    assert j["width"] == 256 and j["order"] == "grid"
    folder.mkdir(exist_ok=False)
    dump(folder / "job.json", dict(job=j))
    scale = PROBE / (key + "-lu")
    ref = RAW / (key + "-lu")
    old = observer.dense
    cells = []
    vectors = []
    masks = []

    def scales(root, job, f, b, y, event):
        index = event["index"]
        rows, cols, norm = f._condition_scaling
        assert np.all(rows > 0)
        np.savez(root / f"scale-{index}.npz", rows=rows, cols=cols, norm=norm, matrix_inf=f.matrix_inf)
        old(root, job, f, b, y, event)

    def resolve(f, x, b, r, kw, event):
        # No re-factorization or concatenation of different operator versions.
        tag = (id(f.a), f.a.tolerance)
        state = kw["state"]
        assert state.operator_version == tag[1]
        assert state.owner() is f and kw["rhs"] is b and kw["result"] is x and kw["residual"] is r
        bs, ix = event["pol"], event["index"]
        q, extension, rec, new = (kw[k] for k in ("q", "extension", "recovery", "new_solution"))
        scale_vector = state.scale
        inactive = np.all(b == 0, axis=1)
        previous = state.q * scale_vector[:, None]
        added = q * scale_vector[:, None]
        approximate = previous @ rec + added @ extension
        assert np.array_equal(x, state.x @ rec + new @ extension)
        # Re-evaluate the retained operator on the exact basis vectors.
        # Grouped product rounding belongs to the closure term.
        projected = added - f.a @ new
        transported = projected @ extension
        if len(rec):
            transported += (previous - f.a @ state.x) @ rec
        representation = b - approximate
        remainder = -r - representation - transported
        assert tag == (id(f.a), f.a.tolerance)
        with np.load(scale / f"scale-{ix}.npz", allow_pickle=False) as src:
            rows = src["rows"]
            cols = src["cols"]
            norm = float(src["norm"])
            matinf = float(src["matrix_inf"])
        with np.load(ref / f"comparison-{label}-{ix}.npz", allow_pickle=False) as src:
            ed = src["e_den"]
            pd = src["p_den"]
            target = src["retained_e"]
            true = src["equilibrated"]
            op = src["operator_e"]
        np.testing.assert_allclose(
            (abs(x) * cols[:, None]).sum(0) * norm + (abs(b) / rows[:, None]).sum(0),
            ed,
            rtol=2.0e-12,
            atol=0,
        )
        np.testing.assert_allclose(abs(x).max(0) * matinf + abs(b).max(0), pd, rtol=2.0e-12, atol=0)
        values = {"true": true, "operator": op}
        for name, v in [
            ("representation", representation),
            ("transport", transported),
            ("closure", remainder),
            ("retained", -r),
        ]:
            mass = abs(v) / rows[:, None]
            values[name + "_e"] = mass.sum(0) / ed
            values[name + "_p"] = abs(v).max(0) / pd
            values[name + "_inactive_e"] = mass[inactive].sum(0) / ed
        np.testing.assert_allclose(values["retained_e"], target, rtol=2.0e-12, atol=0)
        # A weighted l1 magnitude before summing basis contributions indicates cancellation.
        values["excitation_abs_sum_e"] = (abs(added) / rows[:, None]).sum(0) @ abs(extension) / ed
        if len(rec):
            values["excitation_abs_sum_e"] += ((abs(previous) / rows[:, None]).sum(0) @ abs(rec)) / ed
        values["rhs_mass_e"] = (abs(b) / rows[:, None]).sum(0) / ed
        values["excitation_l1_ratio"] = values["excitation_abs_sum_e"] / values["rhs_mass_e"]
        result = dict(
            run=label,
            batch=ix,
            pol=bs,
            start=event["start"],
            columns=b.shape[1],
            n=b.shape[0],
            zero=int(inactive.sum()),
            prior=state.q.shape[1],
            added=q.shape[1],
            q_leak=float(np.max(abs(q[inactive]), initial=0)),
            old_q_leak=float(np.max(abs(state.q[inactive]), initial=0)),
            scale_nonzero_median=float(np.median(scale_vector[~inactive])),
            scale_inactive_median=float(np.median(scale_vector[inactive])) if inactive.any() else None,
            denominator_min=float(min(ed)),
            denominator_max=float(max(ed)),
        )
        for name, v in values.items():
            assert np.isfinite(v).all()
            result[name] = float(max(v))
        cells.append(result)
        for i in range(len(ed)):
            vectors.append(
                dict(
                    run=label,
                    batch=ix,
                    pol=bs,
                    angle=event["start"] + i,
                    **{key: v[i] for key, v in values.items()},
                )
            )

    class Probe(observer.Observe):
        @contextmanager
        def hook(self, f, row):
            with super().hook(f, row):
                if dense:
                    yield
                    return
                typ = type(f)
                parent = typ.reconstruction_errors

                def record(obj, x, b, r):
                    measured = parent(obj, x, b, r)
                    if obj is f:
                        frame = sys._getframe(1)
                        try:
                            assert (
                                frame.f_code.co_name == "solve"
                                and Path(frame.f_code.co_filename).resolve()
                                == Path(sweep.__file__).resolve()
                            )
                            resolve(f, x, b, r, frame.f_locals, row)
                        finally:
                            del frame
                    return measured

                with patch.object(typ, "reconstruction_errors", record):
                    yield

        def run_sweep(self, f, b, args, kw, row):
            if j["path"] != "qr":
                return super().run_sweep(f, b, args, kw, row)
            support = sweep._support_qr
            original = sweep._sweep_qr

            def observe(value, *rest):
                active = np.any(value != 0, axis=1)
                chosen = int(active.sum())
                count = chosen if value.shape[1] <= chosen < len(value) else len(value)

                def reduced(a, *args):
                    target = value[active] if count < len(value) else value
                    assert a.shape == target.shape and a.tobytes() == target.tobytes()
                    return original(a, *args)

                with patch.object(sweep, "_sweep_qr", reduced):
                    q, r = support(value, *rest)
                leak = None
                if q is not None:
                    leak = float(np.max(abs(q[~active]), initial=0))
                    if count < len(value):
                        assert leak == 0
                masks.append(
                    dict(
                        run=label,
                        batch=row["index"],
                        pol=row["pol"],
                        n=len(value),
                        columns=value.shape[1],
                        projected_active=chosen,
                        passed=count,
                        zero_row_leakage=leak,
                        entries_bit_exact=True,
                    )
                )
                return q, r

            with patch.object(sweep, "_support_qr", observe):
                return super().run_sweep(f, b, args, kw, row)

    with patch.object(observer, "Observe", Probe), patch.object(observer, "dense", scales):
        worker.main(folder)
    replica = read(folder / "worker.json")
    assert orig["field_sha"] == replica["field_sha"]
    for a, b in zip(orig["batches"], replica["batches"], strict=True):
        assert all(
            a.get(k) == b.get(k)
            for k in (
                "mesh",
                "solution",
                "rhs",
                "retained_r",
                "before",
                "after",
                "accepted_batches",
                "fallback_columns",
            )
        ), (label, a["index"])
    assert len(cells) == len(orig["checks"])
    dump(folder / "attribution.json", dict(batches=cells, columns=vectors, masks=masks))
    print(label, "exact replay", len(vectors), "attributed columns", flush=True)


def launch(keys):
    data = {k: [] for k in ("batches", "columns", "masks")}
    for key in keys:
        for variant in ["lu", *STUDIES[key]]:
            name = key + "-" + variant
            j = read(RAW / name / "done.json")["job"]
            folder = PROBE / name
            if not (folder / "attribution.json").exists():
                env = environment(j["threads"], j["mode"], j["path"])
                sub = folder.parent / "scratch"
                sub.mkdir(parents=True, exist_ok=True)
                env.update(TEMP=str(sub), TMP=str(sub), TMPDIR=str(sub))
                subprocess.run(
                    [sys.executable, "-B", str(Path(__file__).resolve()), "--one", name],
                    env=env,
                    cwd=setup_job(j) / "tools" / "GHOST" / "ghost_backend",
                    check=True,
                )
            raw = read(folder / "attribution.json")
            for table, v in raw.items():
                data[table].extend(v)
    for table, v in data.items():
        write("attribution/" + table, v, zipped=table == "columns")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--one")
    p.add_argument("groups", nargs="*")
    args = p.parse_args()
    if args.one:
        measure(args.one)
    else:
        launch(args.groups or list(STUDIES))
