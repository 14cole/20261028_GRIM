"""Bind native libraries, Python, source inputs and the reference allocator to the records."""

import sys
from importlib.metadata import version
from pathlib import Path

from config import (
    CANDIDATE,
    CONTROL,
    LIB,
    MAIN,
    PREV,
    PRIOR,
    RAW,
    ROOT,
    dump,
    norm_sha,
    read,
    setup_job,
    sha,
)
from tables import OUT


def runtime(name):
    src = read(RAW / name / "native.json")
    pools = []
    for pool in src["blas"]:
        file = Path(pool["filepath"])
        pools.append(
            dict(
                library=file.name,
                distribution=file.parent.name,
                digest=sha(file),
                **{k: v for k, v in pool.items() if k not in ("filepath", "num_threads")},
            )
        )
    return dict(
        binary=Path(src["dll"]).name,
        blas=pools,
        **{
            k: src[k]
            for k in (
                "sha256",
                "symbols",
                "python",
                "numpy",
                "scipy",
                "psutil",
                "geometry_sha256",
                "affinity",
                "cutoff",
                "limit",
                "op_limit",
                "potential",
            )
        },
    )


def observations():
    for category in ("plans", "subsets", "sequences"):
        for plan in sorted((ROOT / category).glob("*.json")):
            for j in read(plan):
                if not (RAW / j["label"] / "done.json").is_file():
                    continue
                for job in j.get("steps", [j]):
                    yield category, job, RAW / job["label"]
    for record in sorted((RAW / "latency").glob("*/replay/worker.json")):
        if (record.parent.parent / "complete.json").exists():
            yield "latency", read(record)["job"], record.parent
    for category, completion in (
        ("attempts", "summary.json"),
        ("row-check", "proof.json"),
        ("row-blocks", "trace.json"),
        ("field-trace", "balance.json"),
        ("roundoff", "sensitivity.json"),
        ("assembly-delta", "delta.json"),
        ("angle-probe", "probe.json"),
        ("mesh-precision", "precision.json"),
    ):
        for record in sorted((RAW / category).glob("*/" + completion)):
            if not record.parent.name.startswith("failed-"):
                yield category, read(record.parent / "worker.json")["job"], record.parent


def check_all():
    spec = runtime("main1-s-auto")
    seen = 0
    counts = {}
    for category, job, folder in observations():
        counts[category] = counts.get(category, 0) + 1
        v = read(folder / "native.json")
        assert Path(v["dll"]).resolve().is_relative_to(setup_job(job))
        assert v["sha256"] == LIB
        assert all(spec[k] == v[k] for k in spec if k not in ("binary", "blas"))
        assert len(v["blas"]) == len(spec["blas"]) and len(v["blas"]) >= 2
        for a, b in zip(v["blas"], spec["blas"], strict=True):
            assert int(a["num_threads"]) == job["threads"]
            assert b["library"] == Path(a["filepath"]).name
            assert all(a[k] == b[k] for k in a if k not in ("filepath", "num_threads"))
        seen += 1
    for t in (CONTROL, CANDIDATE):
        assert sha(t / "tools" / "GHOST" / "ghost_backend" / "airfoil.geo") == spec["geometry_sha256"]
    ref = read(RAW / "storage" / "build.json")
    assert ref["binary_sha256"] == sha(RAW / "storage" / "owned_storage.pyd")
    assert ref["source_lf_sha256"] == norm_sha(PRIOR / "scripts" / "owned_storage.c")
    assert (
        ref["restored_handler"]
        and ref["invalid_sizes_rejected"] == 5
        and ref["owned_allocations_released"] == 3
    )
    spec.update(
        observations=counts,
        main=MAIN,
        evidence=PREV,
        allocator=ref,
        python_binary=sha(Path(sys._base_executable)),
        executable=Path(sys._base_executable).name,
        packages={k: version(k) for k in ("numpy", "scipy", "psutil")},
        phase2={
            s: norm_sha(PRIOR / "scripts" / s)
            for s in (
                "common.py",
                "geometry.py",
                "mapped.py",
                "owned_storage.c",
                "build_storage.py",
                "watch.py",
                "native_watch.py",
                "thread-state.ps1",
            )
        },
    )
    dump(OUT / "platform.json", spec)
    print("native versions verified", seen, "jobs")


if __name__ == "__main__":
    check_all()
