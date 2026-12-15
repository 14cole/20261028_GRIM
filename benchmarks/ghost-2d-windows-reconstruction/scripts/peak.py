"""Bound the process high water using Windows event counters, independent of interval sampling."""

import hashlib
import inspect
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from common import OUT, load
from fields import MiB, table


def observe_norms(obs, relative, f, args, kwargs):
    """Read only this thread's original NumPy norm entry and return, preserving the numerical path."""
    norm = inspect.unwrap(np.linalg.norm)
    target = norm.__code__
    assert sys.getprofile() is None

    def profile(frame, event, arg):
        if frame.f_code is not target or event not in ("call", "return"):
            return
        x = frame.f_locals["x"]
        assert frame.f_locals["axis"] in (0, (0,)) and x.ndim == 2
        kind = "complex" if x.dtype.kind == "c" else "real"
        obs.mark(
            "norm_" + kind + ("_begin" if event == "call" else "_end"),
            rows=x.shape[0],
            columns=x.shape[1],
            array_bytes=x.nbytes,
            dtype=x.dtype.name,
        )

    sys.setprofile(profile)
    try:
        return relative(f, *args, **kwargs)
    finally:
        sys.setprofile(None)


def instrument(obs):
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor

    relative = HMatrixFactor.relative_errors
    detail = obs.profile == "memory-norm"
    if detail:
        from common import write

        norm = inspect.unwrap(np.linalg.norm)
        text = inspect.getsource(norm)
        write(
            obs.out / "norm-source.json",
            dict(
                numpy=np.__version__,
                norm_lf_sha256=hashlib.sha256(text.encode()).hexdigest(),
                has_conjugate_product="(x.conj() * x).real" in text,
                relative_lf_sha256=hashlib.sha256(inspect.getsource(relative).encode()).hexdigest(),
            ),
        )

    def marked(f, *args, **kwargs):
        frame = sys._getframe(1)
        try:
            name = frame.f_code.co_filename
            sweep = name.endswith("sweep.py") or name == "<pinned GHOST sweep research>"
        finally:
            del frame
        if sweep and obs.batch is not None:
            obs.mark("relative_begin")
            value = (
                observe_norms(obs, relative, f, args, kwargs)
                if detail
                else relative(f, *args, **kwargs)
            )
            obs.mark("relative_end")
            return value
        return relative(f, *args, **kwargs)

    HMatrixFactor.relative_errors = marked


def high(root):
    job = load(root / "done.json")
    for b in load(root / "batches.json"):
        for idx, e in enumerate(b["events"]):
            if e["peak"] == job["peak_bytes"]:
                before = b["events"][idx - 1] if idx > 0 else None
                return dict(
                    run=root.name,
                    mode=job["mode"],
                    profile=job["profile"],
                    GHz=b["position"],
                    pol=["VV", "HH"][(b["number"] % 4) // 2],
                    start=b["start"],
                    count=b["count"],
                    n=b["n"],
                    event=e["name"],
                    previous=before["name"] if before else None,
                    peak_MiB=e["peak"] / MiB,
                    rss_MiB=e["rss"] / MiB,
                    previous_peak_MiB=before["peak"] / MiB if before else None,
                    previous_rss_MiB=before["rss"] / MiB if before else None,
                    window_s=e["t"] - before["t"] if before else None,
                )
    return dict(
        run=root.name,
        mode=job["mode"],
        profile=job["profile"],
        peak_MiB=job["peak_bytes"] / MiB,
        event="outside",
    )


def collect(design, dest):
    out = []
    details = []
    sources = []
    for name, mode, case, profile in design["jobs"]:
        root = OUT / name
        if (
            not (root / "done.json").exists()
            or case.startswith("geometry-")
            or profile not in ("timing", "memory", "memory-norm")
        ):
            continue
        out.append(high(root))
        if profile in ("memory", "memory-norm"):
            if profile == "memory-norm":
                sources.append(dict(run=name, **load(root / "norm-source.json")))
            for batch in load(root / "batches.json"):
                for event in batch["events"]:
                    details.append(
                        dict(
                            run=name,
                            mode=mode,
                            GHz=batch["position"],
                            pol="VV" if batch["number"] % 4 < 2 else "HH",
                            start=batch["start"],
                            event=event["name"],
                            columns=event.get("columns"),
                            rows=event.get("rows"),
                            dtype=event.get("dtype"),
                            array_bytes=event.get("array_bytes"),
                            seconds=event["t"] - batch["events"][0]["t"],
                            rss_MiB=event["rss"] / MiB,
                            private_MiB=event["private"] / MiB,
                            high_MiB=event["peak"] / MiB,
                        )
                    )
    table(dest / "peak.csv", out)
    table(dest / "peak_detail.csv", details)
    table(dest / "norm-source.csv", sources)
    totals = defaultdict(int)
    for rec in out:
        totals[
            (rec.get("GHz"), rec.get("pol"), rec.get("start"), rec.get("previous"), rec["event"])
        ] += 1
    print(dict(totals))


if __name__ == "__main__":
    collect(load(Path(sys.argv[1])), Path(sys.argv[2]))
