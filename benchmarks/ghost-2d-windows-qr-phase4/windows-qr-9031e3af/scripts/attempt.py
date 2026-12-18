"""Airfoil diagnostic replays. Discarded trials are never delivered or used for recovery.

Rebuild the real proposals under the audited solver, trace the original check, and
compare discarded batches only against independent LU. This is not a timing run.
"""

import argparse
import msvcrt
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from config import LIMIT, RAW, check, dump, environment, read, setup, setup_job, sha
from tables import write

ROOT = RAW / "attempts"
VARIANTS = ("s-auto", "s-qr", "w-auto", "w-qr")


def one(name):
    import numpy as np
    import psutil

    import observer
    import worker
    from metrics import compare, fetch, fingerprint

    assert Path(worker.__file__).parent == Path(__file__).parent
    prior = RAW / name
    original = read(prior / "worker.json")
    j = dict(original["job"])
    assert j["degree"] == 1 and j["width"] == 256 and j["order"] == "grid" and j["threads"] == 4
    tag = name.split("-")[0]
    is_lu = j["profile"] == "lu"
    if is_lu:
        j["sources"] = []
    base = check(setup_job(j))
    setup(base)
    from ghost_backend.linalg import sweep

    dest = ROOT / name
    dest.mkdir(exist_ok=False)
    dump(dest / "job.json", dict(job=j))
    batches, vectors, dense_records = [], [], []
    parent_dense = observer.dense
    clock = time.perf_counter()
    cpu = time.process_time()

    def capture(f, x, b, r, errors, sampled, kw, row):
        # Inspect the exact reconstructed x at the caller's error test, before retry.
        assert kw["rhs"] is b and kw["result"] is x and kw["residual"] is r
        state = kw["state"]
        operator = (id(f.a), f.a.tolerance)
        assert state.owner() is f and state.operator_version == operator[1]
        assert type(f).__name__ == "HMatrixFactor"
        n, m = x.shape
        ix = row["index"]
        assert row["n"] == n and row["logical_count"] == m and row["rhs"] == fingerprint(b)
        assert np.isfinite(x).all() and np.isfinite(r).all()
        width = max(1, (4 << 20) // (x.dtype.itemsize * n))
        physical, dimensionless, combined, scaled_den, phys_den = np.empty((5, m))
        for start in range(0, m, width):
            f.checkpoint()
            z = slice(start, start + width)
            xx, bb, rr = x[:, z], b[:, z], r[:, z]
            physical[z] = f.physical_errors(xx, bb, rr)
            combined[z], _ = f._backward_errors(xx, bb, rr, 0)
            scale, scaled_den[z] = f._dimensionless_denominator(xx, bb)
            dimensionless[z] = (abs(rr) * scale[:, None]).max(0) / scaled_den[z]
            phys_den[z] = np.maximum(f.matrix_inf * abs(xx).max(0) + abs(bb).max(0), 1e-300)
        assert np.all(np.isfinite(scale)) and np.all(scale > 0) and np.all(scaled_den > 0)
        np.testing.assert_array_equal(np.maximum.reduce([physical, combined, sampled]), errors)
        assert (dimensionless <= combined).all()
        # Weighted residuals with original version and actual coefficient maps.
        q, extension, old, new = (kw[k] for k in ("q", "extension", "recovery", "new_solution"))
        assert np.array_equal(x, state.x @ old + new @ extension)
        scale0 = state.scale[:, None]
        previous = state.q * scale0
        added = q * scale0
        new_r = added - f.a @ new
        first = previous @ old
        represented = first + added @ extension
        del first
        representation = b - represented
        del represented
        transport = new_r @ extension
        basis_max = (abs(new_r) * scale[:, None]).max(0)
        factors = abs(extension)
        if len(old):
            old_r = previous - f.a @ state.x
            transport += old_r @ old
            basis_max = np.concatenate([(abs(old_r) * scale[:, None]).max(0), basis_max])
            factors = np.vstack((abs(old), factors))
        closure = -r - representation - transport
        assert operator == (id(f.a), f.a.tolerance)
        all_terms = basis_max[:, None] * factors / scaled_den[None, :]
        biggest = all_terms.argmax(0)
        best = factors[biggest, np.arange(m)]
        inactive = ~np.any(b != 0, axis=1)
        controlling = (abs(r) * scale[:, None]).argmax(0)
        data = dict(
            checked=errors,
            sampled=sampled,
            retained_physical_bound=physical,
            dimensionless=dimensionless,
            internal_combined=combined,
            retained_physical=abs(r).max(0) / phys_den,
            scaled_den=scaled_den,
            largest_basis_upper=all_terms.max(0),
            sum_basis_upper=all_terms.sum(0),
            largest_weight=factors.max(0),
            dominant_basis=biggest,
            weight_of_dominant=best,
            dominant_row=controlling,
            dominant_row_unexcited=inactive[controlling].astype(int),
        )
        for key, v in (
            ("representation", representation),
            ("transport", transport),
            ("closure", closure),
        ):
            matrix = abs(v) * scale[:, None]
            data[key] = matrix.max(0) / scaled_den
            data[key + "_inactive"] = matrix[inactive].max(0, initial=0) / scaled_den
            data[key + "_dominant"] = matrix[controlling, np.arange(m)] / scaled_den
        assert all(len(v) == m and np.isfinite(v).all() for v in data.values())
        assert np.allclose(data["dimensionless"], np.maximum(data["dimensionless"], 0), atol=0)
        failed = errors > LIMIT
        for k in range(m):
            vectors.append(
                dict(
                    run=name,
                    batch=ix,
                    pol=row["pol"],
                    angle=row["start"] + k,
                    failed=int(failed[k]),
                    **{a: t[k].item() for a, t in data.items()},
                )
            )
        if failed.any():
            # Only a copy is saved. The actual solve executes its own recovery.
            np.save(dest / f"discarded-{ix}-x.npy", x, allow_pickle=False)
            np.save(dest / f"discarded-{ix}-r.npy", -r, allow_pickle=False)
        else:
            np.save(dest / f"accepted-{ix}-r.npy", -r, allow_pickle=False)
        mem = psutil.Process().memory_info()
        batches.append(
            dict(
                run=name,
                batch=ix,
                pol=row["pol"],
                start=row["start"],
                columns=m,
                dofs=n,
                tolerance=operator[1],
                active=int((~inactive).sum()),
                previous=old.shape[0],
                added=extension.shape[0],
                accepted_by_check=not failed.any(),
                miss=int(failed.sum()),
                sampled_rows=len(f.a.sample_rows),
                seed=int(f.a.validation_seed),
                memory_after_inspection=mem.rss,
                attempt_x=fingerprint(x),
                attempt_retained_r=fingerprint(-r),
                **{
                    k: float(max(t))
                    for k, t in data.items()
                    if k not in ("dominant_row", "dominant_basis")
                },
            )
        )
        assert operator == (id(f.a), f.a.tolerance)

    class Probe(observer.Observe):
        @contextmanager
        def hook(self, f, row):
            with super().hook(f, row):
                if is_lu:
                    yield
                    return
                typ = type(f)
                parent = typ.reconstruction_errors

                def recorded(obj, x, b, r):
                    actual = parent(obj, x, b, r)
                    if obj is f:
                        frame = sys._getframe(1)
                        try:
                            assert (
                                frame.f_code.co_name == "solve"
                                and Path(frame.f_code.co_filename).resolve()
                                == Path(sweep.__file__).resolve()
                            )
                            capture(f, x, b, r, *actual, frame.f_locals, row)
                        finally:
                            del frame
                    return actual

                with patch.object(typ, "reconstruction_errors", recorded):
                    yield

    def discarded(root, job, f, b, y, event):
        parent_dense(root, job, f, b, y, event)
        begin = event["start"]
        end = begin + event["count"]
        for variant in VARIANTS:
            source = tag + "-" + variant
            src = ROOT / source
            result = read(src / "summary.json")
            assert read(src / "input.json") == read(dest / "input.json")
            recap = read(src / "worker.json")
            for a in result["batches"]:
                if a["miss"] == 0 or a["pol"] != event["pol"]:
                    continue
                index = a["batch"]
                bb = recap["batches"][index]
                assert event["mesh"] == bb["mesh"] and bb["fallback_columns"] == a["columns"]
                lo = max(bb["start"], begin)
                hi = min(bb["start"] + bb["count"], end)
                if hi <= lo:
                    continue
                subset = slice(lo - bb["start"], hi - bb["start"])
                sec = slice(lo - begin, hi - begin)
                bx = fetch(src, bb, "b")[:, subset]
                assert np.array_equal(b[:, sec], bx)

                def get(what):
                    v = np.load(
                        src / f"discarded-{index}-{what}.npy", mmap_mode="r", allow_pickle=False
                    )
                    assert v.shape == (event["n"], bb["count"])
                    assert fingerprint(v) == a["attempt_x" if what == "x" else "attempt_retained_r"]
                    return v[:, subset]

                x, r = get("x"), get("r")
                data = compare(f, bx, x, y[:, sec], r)
                for k in range(hi - lo):
                    dense_records.append(
                        dict(
                            run=source,
                            lu=name,
                            batch=index,
                            pol=a["pol"],
                            angle=lo + k,
                            **{key: float(v[k]) for key, v in data.items()},
                        )
                    )
                del x, r, bx

    with patch.object(observer, "Observe", Probe), patch.object(observer, "dense", discarded):
        worker.main(dest)
    replica = read(dest / "worker.json")
    assert replica["field_sha"] == original["field_sha"]
    assert read(prior / "input.json") == read(dest / "input.json")
    if is_lu and j.get("mapped"):
        assert all(v["released"] and v["matrix_charged_in_full"] for v in read(dest / "mapping.json"))
    for a, b in zip(original["batches"], replica["batches"], strict=True):
        assert all(
            a.get(k) == b.get(k)
            for k in (
                "mesh",
                "before",
                "after",
                "rhs",
                "solution",
                "retained_r",
                "fallback_columns",
                "accepted_batches",
                "solved_columns",
            )
        )
    for a in batches:
        b = replica["batches"][a["batch"]]
        assert a["miss"] == b["failed_count"]
        assert a["tolerance"] == b["before"] == b["after"]
        assert bool(a["miss"]) == bool(b["fallback_columns"])
        assert (a["attempt_x"] == b["solution"]) == (not a["miss"])
        if not a["miss"]:
            # Subtraction in the opposite order can produce a different sign on exact zeros.
            test = np.load(dest / f"accepted-{b['index']}-r.npy", allow_pickle=False, mmap_mode="r")
            final = fetch(dest, b, "r")
            assert fingerprint(test) == a["attempt_retained_r"]
            assert np.array_equal(test, final)
            signed = 0
            for t, v in ((test.real, final.real), (test.imag, final.imag)):
                flips = np.signbit(t) != np.signbit(v)
                assert not np.any(t[flips] != 0)
                signed += int(flips.sum())
            a["residual_signed_zero_differences"] = signed
            a["residual_identical_values"] = True
            del final, test
    mem = psutil.Process().memory_info()
    dump(
        dest / "summary.json",
        dict(
            batches=batches,
            vectors=vectors,
            dense=dense_records,
            process=dict(
                run=name,
                elapsed=time.perf_counter() - clock,
                cpu=time.process_time() - cpu,
                field=replica["field_sha"],
                exact_replay=True,
                peak_rss=mem.peak_wset,
                peak_commit=mem.peak_pagefile,
                record=sha(dest / "worker.json"),
            ),
        ),
    )
    print(
        name,
        "exact replay",
        len(vectors),
        "checked",
        sum(v["miss"] for v in batches),
        "rejected",
        len(dense_records),
        "independent LU",
        flush=True,
    )


def launch(names):
    for name in names:
        src = RAW / name
        j = read(src / "done.json")["job"]
        dest = ROOT / name
        if (dest / "summary.json").exists():
            assert read(dest / "summary.json")["process"]["record"] == sha(dest / "worker.json")
            continue
        sub = ROOT / "scratch"
        sub.mkdir(parents=True, exist_ok=True)
        env = environment(j["threads"], j["mode"], j["path"])
        env.update(TEMP=str(sub), TMP=str(sub), TMPDIR=str(sub))
        subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--one", name],
            env=env,
            cwd=setup_job(j) / "tools" / "GHOST" / "ghost_backend",
            check=True,
        )


def export():
    inputs = sorted(ROOT.glob("*/summary.json"))
    cols = {}
    replay = []
    batches = []
    dense = []
    for p in inputs:
        a = read(p)
        assert a["process"]["record"] == sha(p.parent / "worker.json")
        replay.append(a["process"])
        for b in a["batches"]:
            key = b["run"], b["batch"]
            w = read(RAW / key[0] / "worker.json")
            real = w["batches"][key[1]]
            assert real["pol"] == b["pol"] and real["start"] == b["start"]
            b.update(
                real_failed=real["failed_count"],
                retry_s=real["retry_s"],
                pre_rejection_s=real["pre_rejection_s"],
                angular_s=real["angular_s"],
            )
            batches.append(b)
        for r in a["vectors"]:
            key = r["run"], r["pol"], r["angle"]
            assert key not in cols and r["failed"] == int(r["checked"] > LIMIT)
            cols[key] = r
        dense.extend(a["dense"])
    discarded = {}
    for r in dense:
        key = r["run"], r["pol"], r["angle"]
        assert key not in discarded
        discarded[key] = r
        r.update(failed=cols[key]["failed"], checked=cols[key]["checked"])
        for k, t in (("physical", "p"), ("equilibrated", "e")):
            assert abs(r[k] - r[t + "_num"] / r[t + "_den"]) <= r[k] * 2e-12
    for b in batches:
        label = b["run"]
        records = [r for (k, p, i), r in cols.items() if k == label and r["batch"] == b["batch"]]
        assert len(records) == b["columns"] and sum(r["failed"] for r in records) == b["miss"]
        direct = [t for (k, p, i), t in discarded.items() if k == label and t["batch"] == b["batch"]]
        if label.startswith("air") and b["miss"]:
            assert len(direct) == b["columns"]

            def hit(t):
                return t["physical"] > LIMIT or t["equilibrated"] > LIMIT

            b.update(
                trial_P=max(t["physical"] for t in direct),
                trial_E=max(t["equilibrated"] for t in direct),
                trial_P_miss=sum(t["physical"] > LIMIT for t in direct),
                trial_E_miss=sum(t["equilibrated"] > LIMIT for t in direct),
                missed_by_product=sum(hit(t) and not t["failed"] for t in direct),
                product_only=sum(not hit(t) and bool(t["failed"]) for t in direct),
            )
        else:
            assert not direct
    write("attempts/replays", replay)
    write("attempts/batches", batches)
    write("attempts/checks", list(cols.values()), zipped=True)
    write("attempts/discarded", dense, zipped=True)
    print(
        len(batches),
        "original checks",
        len(cols),
        "reconstructions",
        len(dense),
        "discarded trial columns",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--one")
    cli.add_argument("--pilot", action="store_true")
    cli.add_argument("--export", action="store_true")
    cli.add_argument("freq", nargs="*", type=int)
    args = cli.parse_args()
    if args.one:
        one(args.one)
    elif args.export:
        export()
    else:
        with (RAW / "campaign.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            if args.pilot:
                launch(["storagememory-s-auto"])
            else:
                for i in args.freq or [9, 8, 10, *range(1, 8)]:
                    assert 1 <= i <= 10
                    names = [f"air{i}t4-" + v for v in VARIANTS]
                    launch(names)
                    if any(
                        b["miss"] for n in names for b in read(ROOT / n / "summary.json")["batches"]
                    ):
                        launch([f"air{i}t4-lu"])
        export()
