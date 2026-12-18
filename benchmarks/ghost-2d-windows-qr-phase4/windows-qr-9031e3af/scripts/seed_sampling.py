"""Replay the two real validation draws on the P3 skewed control.

Changes only the source of the 63-bit draw in the private worker, using two
recorded draws. Never substitutes sample rows, residuals or admission results.
Measured separately from the randomized runs. No solver file is edited here.
"""

import argparse
import msvcrt
import random
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from config import RAW, ROOT, check, dump, norm_sha, read, setup, setup_job
from design import PLANS, job, save, task

# Initial samples observed, respectively, on coatSkewP3-w-auto and
# T32-coatSkewP3-wQR-r03A. The latter also records the independent second draw.
DRAWS = {"omit": 5475402387370179783, "include": 4301725588168052841}
SECOND = 4318624578852667525
ROW = 2842
TIMER = "T32-coatSkewP3-wQR-r03A"
BASE = "coatSkewP3-w-auto"
VARIANTS = ("w-auto", "w-qr", "w-off", "w-idle", "t-qr", "s-qr")
TIMED = {
    "ordinary": (("omit", "w-auto"), ("include", "w-auto")),
    "support": (("omit", "w-qr"), ("include", "w-qr")),
    "direct": (("omit", "w-off"), ("include", "w-off")),
    "hitQR": (("include", "w-auto"), ("include", "w-qr")),
    "missQR": (("omit", "w-auto"), ("omit", "w-qr")),
}
PHASES = ("replay/observed", "replay/conditional")


def name(draw, n, v):
    return f"R{draw}{n}-{v}"


def plans():
    (PLANS / "replay").mkdir(exist_ok=True)
    observed, timed = [], []
    for n in (4, 1):
        cell = task("Rskew" + str(n), case="coatSkew", degree=3, threads=n)
        sources = []
        for draw in DRAWS:
            for variant in VARIANTS:
                label = name(draw, n, variant)
                observed.append(job(cell, variant, "capture", label, draw=draw))
                sources.append(label)
        observed.append(
            job(
                cell,
                "s-off",
                "lu",
                cell["key"] + "-lu",
                sources=sources,
                disk=False,
                mapped=False,
                separate=False,
            )
        )
    rng = random.Random(2026121601)
    for repeat in range(1, 5):
        order = [(n, tag) for n in (1, 4) for tag in TIMED]
        rng.shuffle(order)
        seq = "AB" if repeat % 2 else "BA"
        for n, tag in order:
            cell = task("Rskew" + str(n), case="coatSkew", degree=3, threads=n)
            group = cell["key"] + "-" + tag
            pair = group + f"-r{repeat:02d}"
            for side in seq:
                draw, v = TIMED[tag][int(side == "B")]
                timed.append(
                    job(
                        cell,
                        v,
                        "plain",
                        pair + side,
                        draw=draw,
                        capture=name(draw, n, v),
                        ref=cell["key"] + "-lu",
                        group=group,
                        phase="conditional",
                        contrast=tag,
                        pair=pair,
                        side=side,
                        repeat=repeat,
                        sequence=seq,
                    )
                )
    for key, items in zip(PHASES, (observed, timed)):
        save(key, items)


def observe(handlers, hm):
    import numpy as np
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor

    assemble, measured = hm._assemble, HMatrixFactor.sampled_errors
    processes, checks = [], []
    slots = {}

    def instrumented(oracle, targets):
        start = time.perf_counter()
        result = assemble(oracle, targets)
        duration = time.perf_counter() - start
        first = targets[0]
        sample = first.order[first.sample_rows]
        assert all(np.array_equal(sample, f.order[f.sample_rows]) for f in targets)
        assert all(
            f.fetch_entries == first.fetch_entries and f.fetch_calls == first.fetch_calls
            for f in targets
        )
        ids = [slots.setdefault(id(f), len(slots)) for f in targets]
        processes.append(
            dict(
                event=len(processes),
                targets=ids,
                count=len(targets),
                seconds=duration,
                coefficients=first.fetch_entries,
                queries=first.fetch_calls,
                tolerance=first.tolerance,
                contains=bool(ROW in sample),
                seed=first.validation_seed,
                rows=sample.tolist(),
            )
        )
        return result

    def trace(obj, x, b):
        # Inspect the very residual the solver used, with its original product layout.
        held = []
        method = type(obj.a).sample_residual

        def expose(a, x0, b0):
            val = method(a, x0, b0)
            assert a is obj.a and x is x0 and b is b0
            held.append(val)
            return val

        with patch.object(type(obj.a), "sample_residual", expose):
            err = measured(obj, x, b)
        ((residual, rows),) = held
        ax, ab = np.abs(x), np.abs(b)
        denominator = np.maximum(obj.a.operator_norm * ax.max(axis=0) + ab.max(axis=0), 1e-300)
        scaling, scale_den = obj._dimensionless_denominator(x, b)
        p = np.abs(residual) / denominator
        scaled = np.abs(residual) * scaling[rows, None] / scale_den
        both = np.maximum(p, scaled)
        np.testing.assert_allclose(both.max(0), err, rtol=3e-15, atol=0)
        i, column = map(int, np.unravel_index(both.argmax(), both.shape))
        caller = sys._getframe(1)
        op = caller.f_code.co_name
        assert op in ("inverse", "reconstruction_errors")
        limit = caller.f_locals.get("limit")
        start, retained, version, proposed = None, None, None, None
        path = []
        while caller is not None:
            fn = caller.f_code.co_name
            module = caller.f_globals.get("__name__", "")
            if module.startswith("ghost_backend."):
                path.append(fn)
            if fn == "solve" and module == "ghost_backend.linalg.sweep":
                local = caller.f_locals
                retained, proposed = local.get("existing"), local.get("rank")
                version = getattr(local.get("state"), "operator_version", None)
                del local
            if fn == "_solve_fields":
                start = caller.f_locals.get("start")
                break
            caller = caller.f_back
        del caller
        checks.append(
            dict(
                index=len(checks),
                target=slots[id(obj.a)],
                operator=obj.a.tolerance,
                seed=obj.a.validation_seed,
                role=op,
                start=start,
                retained=retained,
                version=version,
                proposed=proposed,
                width=b.shape[1],
                limit=limit,
                maximum=float(err.max()),
                p_peak=float(p.max()),
                scaled_peak=float(scaled.max()),
                responsible=int(rows[i]),
                local=column,
                p=float(p[i, column]),
                scaled=float(scaled[i, column]),
                would_rebuild=bool(err.max() > limit) if limit is not None else False,
                path=" ".join(path),
            )
        )
        return err

    handlers.enter_context(patch.object(hm, "_assemble", instrumented))
    handlers.enter_context(patch.object(HMatrixFactor, "sampled_errors", trace))
    return processes, checks


def child(folder):
    import worker

    record = read(folder / "job.json")["job"]
    assert record["profile"] in ("plain", "capture")
    assert Path(worker.__file__).resolve() == ROOT / "scripts" / "worker.py"
    setup(setup_job(record))
    from ghost_backend.compressed import hmatrix as hm

    sequence = [DRAWS[record["draw"]], SECOND]
    given = []

    def recorded(k):
        assert k == 63 and len(given) < len(sequence)
        given.append(sequence[len(given)])
        return given[-1]

    processes, checks = [], []
    with ExitStack() as handlers:
        handlers.enter_context(patch.object(hm, "secrets", SimpleNamespace(randbits=recorded)))
        if record["profile"] == "capture":
            processes, checks = observe(handlers, hm)
        worker.main(folder)
    # Preserve unmodified metadata and both actual draws. No assertion about
    # which of the samples should pass is made by the launcher.
    entry = dict(driver=norm_sha(__file__), given=given, assembly=processes, checks=checks)
    assert given and len(given) <= 2
    if record["profile"] == "capture":
        assert [v["seed"] for v in processes] == given and checks
    import json

    import numpy as np

    def serial(x):
        if isinstance(x, np.generic):
            return x.item()
        raise TypeError(type(x))

    dump(folder / "draw.json", json.loads(json.dumps(entry, default=serial, allow_nan=False)))


def launch(which):
    import runner

    # Change only the worker entry point in the private controller. The frozen
    # runner, worker, observer, setup and all product import paths remain intact.
    driver = RAW / "seed_driver"
    path = driver / "scripts" / "worker.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    source = (
        "import sys\nfrom pathlib import Path\nsys.path.insert(0, "
        + repr(str(ROOT / "scripts"))
        + ")\nfrom seed_sampling import child\nchild(Path(sys.argv[1]))\n"
    )
    if not path.exists():
        path.write_text(source, encoding="utf8", newline="\n")
    assert path.read_text(encoding="utf8") == source
    jobs = read(PLANS / (PHASES[which] + ".json"))
    with (RAW / "campaign.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        for j in jobs:
            folder = RAW / j["label"]
            lu = j["profile"] == "lu"
            if not (folder / "done.json").exists():
                if lu:
                    assert all((RAW / n / "done.json").is_file() for n in j["sources"])
                    runner.execute(j)
                else:
                    if j["profile"] == "plain":
                        assert (RAW / j["capture"] / "done.json").is_file()
                        assert (RAW / j["ref"] / "done.json").is_file()
                    with patch.object(runner, "ROOT", driver):
                        runner.execute(j)
            d = read(folder / "done.json")
            assert d["job"] == j and d["exit"] == 0
            if not lu:
                assert read(folder / "draw.json")["driver"] == norm_sha(__file__)
            check(setup_job(j))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["plan", "accuracy", "cost"])
    args = parser.parse_args()
    plans()
    if args.mode != "plan":
        launch(int(args.mode == "cost"))
