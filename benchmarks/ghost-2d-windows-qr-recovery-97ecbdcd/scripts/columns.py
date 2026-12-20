"""Validate and export every returned angular column relative to the independent dense solve."""

import math

import numpy as np

from config import FIELD, LIMIT, POL, RAW, read
import hashlib

from tables import write

ERROR_KEYS = "physical equilibrated retained_p retained_e operator_p operator_e p_num p_den e_num e_den relative_L2".split()
BAD_LIMITS = dict(physical=LIMIT, equilibrated=LIMIT, field=FIELD)
PEAKS = "physical equilibrated field retained_e operator_e retained_p operator_p relative_L2".split()


def fields(name):
    folder = RAW / name
    a = np.load(folder / "fields.npy", allow_pickle=False)
    assert a.shape == (len(read(folder / "input.json")["angles"]), 2)
    assert a.dtype == np.complex128 and np.isfinite(a).all()
    assert (
        hashlib.sha256(a.tobytes()).hexdigest() == read(folder / "done.json")["field"]
    )
    return a


def maximum(grid, arr):
    i = int(np.argmax(arr))
    return float(arr[i]), i, grid[i]


def load_arrays(file, cols, names):
    with np.load(file, allow_pickle=False) as v:
        assert set(v.files) == set(names)
        result = {k: v[k] for k in names}
        for a in result.values():
            assert a.shape == (cols,) and np.isfinite(a).all() and np.min(a) >= 0
        return result


def audit(reference):
    lu = RAW / reference
    desc = read(lu / "input.json")
    grid = desc["angles"]
    n = len(grid)
    job = read(lu / "worker.json")
    assert job["job"]["profile"] == "lu"
    ref = fields(reference)
    measured = job["job"]["sources"]
    maps = measured
    assert len(set(maps)) == len(maps)
    data = {k: fields(k) for k in maps}
    out = []
    rows = []
    refs = []
    summaries = []
    for pi, pol in enumerate(POL):
        blocks = [b for b in job["batches"] if b["pol"] == pol]
        assert [
            i for b in blocks for i in range(b["start"], b["start"] + b["count"])
        ] == list(range(n))
        assert len({b["mesh"] for b in blocks}) == 1
        v = ref[:, pi]
        denom = float(np.max(np.abs(v)))
        assert math.isfinite(denom) and denom > 0
        full = {k: [] for k in maps}
        for b in blocks:
            idx = b["index"]
            width = b["count"]
            assert b["factor"] == "DenseFactor"
            dense = load_arrays(
                lu / f"lu-{idx}.npz", width, ["physical", "equilibrated"]
            )
            assert (
                max(dense["physical"]) == b["lu_physical"] <= LIMIT
                and max(dense["equilibrated"]) == b["lu_equilibrated"] <= LIMIT
            )
            for i in range(width):
                pos = b["start"] + i
                refs.append(
                    dict(
                        lu=reference,
                        pol=pol,
                        position=pos,
                        angle=grid[pos],
                        batch=idx,
                        physical=dense["physical"][i],
                        equilibrated=dense["equilibrated"][i],
                        real=v[pos].real,
                        imag=v[pos].imag,
                        peak=denom,
                    )
                )
            for k, z in zip(measured, b["checks"], strict=True):
                a = load_arrays(lu / f"comparison-{k}-{idx}.npz", width, ERROR_KEYS)
                assert z["source"] == k and z["rhs_exact"]
                for prefix, name in (("p", "physical"), ("e", "equilibrated")):
                    f = a[name]
                    assert (
                        max(f) == z[name] and int(sum(f > LIMIT)) == z[prefix + "_miss"]
                    )
                    assert np.all(a[prefix + "_den"] > 0)
                    independent = a[prefix + "_num"] / a[prefix + "_den"]
                    np.testing.assert_allclose(f, independent, rtol=2.0e-12, atol=0)
                    assert np.array_equal(f > LIMIT, independent > LIMIT)
                    rk, ok = a["retained_" + prefix], a["operator_" + prefix]
                    assert np.all(f <= (rk + ok) * (1 + 2.0e-12)) and np.all(
                        abs(rk - ok) <= f + (rk + ok) * 2.0e-12
                    )
                full[k].append(a)
        for k, u in data.items():
            assert read(RAW / k / "input.json") == desc
            w = read(RAW / k / "worker.json")
            j = w["job"]
            assert j["profile"] == "capture"
            own = [e for e in w["batches"] if e["pol"] == pol]
            assert all(
                e["n"] == blocks[0]["n"] and e["mesh"] == blocks[0]["mesh"] for e in own
            )
            vals = {
                name: np.concatenate([p[name] for p in full[k]]) for name in ERROR_KEYS
            }
            vals["field"] = np.abs(u[:, pi] - v) / denom
            vals.update(real=u[:, pi].real, imag=u[:, pi].imag)
            assert all(r.shape == (n,) and np.isfinite(r).all() for r in vals.values())
            summary = dict(
                run=k,
                lu=reference,
                pol=pol,
                case=j["case"],
                key=j["key"],
                mode=j["mode"],
                arm=j["arm"],
                rhs=j["rhs"],
                backend=w["backend"],
                diagnostic=bool(j.get("diagnostic")),
                gate=w["gate"],
                dense_gate=job["gate"],
                ref_threads=job["job"]["threads"],
                threads=j["threads"],
                degree=j["degree"],
                width=j["width"],
                first=grid[0],
                last=grid[-1],
                freq=j["freq"],
                n=blocks[0]["n"],
                columns=n,
                mesh=blocks[0]["mesh"],
                peak=denom,
                lu_physical=max(b["lu_physical"] for b in blocks),
                lu_equilibrated=max(b["lu_equilibrated"] for b in blocks),
                relative_field_L2=float(
                    np.linalg.norm(u[:, pi] - v) / np.linalg.norm(v)
                ),
            )
            for name in PEAKS:
                peak, ix, angle = maximum(grid, vals[name])
                summary[name] = peak
                summary[name + "_angle"] = angle
                summary[name + "_index"] = ix
            ix = summary["equilibrated_index"]
            for name in ("retained_e", "operator_e", "physical", "field"):
                summary[name + "_at_e"] = float(vals[name][ix])
            assert summary["equilibrated"] > 0
            miss = {m: vals[m] > lim for m, lim in BAD_LIMITS.items()}
            bad = np.logical_or.reduce(list(miss.values()))
            for name, tests in dict(
                miss,
                any=bad,
                retained_e=vals["retained_e"] > LIMIT,
                operator_e=vals["operator_e"] > LIMIT,
            ).items():
                summary[name + "_miss"] = int(tests.sum())
            summary["hidden_e"] = int(
                ((vals["retained_e"] <= LIMIT) & miss["equilibrated"]).sum()
            )
            summary["all_limits"] = bool(not bad.any())
            summary["accepted"] = bool(
                not bad.any() and w["gate"] and job["gate"] and not j.get("diagnostic")
            )
            for suffix, name in (("p", "physical"), ("e", "equilibrated")):
                rr = vals["retained_" + suffix] > LIMIT
                op = vals["operator_" + suffix] > LIMIT
                invalid = miss[name]
                for cat, mask in (
                    ("retained_only", rr & ~op),
                    ("operator_only", op & ~rr),
                    ("both", op & rr),
                    ("sum", ~op & ~rr),
                ):
                    summary[suffix + "_" + cat] = int(np.sum(invalid & mask))
                assert (
                    sum(
                        summary[suffix + "_" + cat]
                        for cat in ("retained_only", "operator_only", "both", "sum")
                    )
                    == summary[name + "_miss"]
                )
            summaries.append(summary)
            for e in own:
                start = e["start"]
                end = start + e["count"]
                entry = dict(
                    run=k,
                    lu=reference,
                    pol=pol,
                    batch=e["index"],
                    start=start,
                    count=end - start,
                    logical_count=e["logical_count"],
                    start_angle=grid[start],
                    end_angle=grid[end - 1],
                )
                for m, tests in dict(miss, any=bad).items():
                    entry[m + "_miss"] = int(tests[start:end].sum())
                for m in PEAKS:
                    entry[m], _, entry[m + "_angle"] = maximum(
                        grid[start:end], vals[m][start:end]
                    )
                out.append(entry)
                for pos in range(start, end):
                    rows.append(
                        dict(
                            run=k,
                            pol=pol,
                            position=pos,
                            angle=grid[pos],
                            batch=e["index"],
                            **{key: x[pos] for key, x in vals.items()},
                        )
                    )
    assert len(rows) == 2 * len(maps) * n and len(refs) == 2 * n
    return summaries, out, rows, refs


def export(reference, folder):
    summary, batches, records, refs = audit(reference)
    write("columns/" + reference, records, folder, zipped=True)
    write("dense/" + reference, refs, folder, zipped=True)
    return summary, batches
