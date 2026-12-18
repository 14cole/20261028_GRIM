"""Separate observer for tile-backed CompressedFactor reconstruction.

Only instrumentation changes. The original observer and original measurements
remain immutable. A missing H-matrix sample is never replaced with a number.
"""

import argparse
import subprocess
import sys

from config import RAW, ROOT, dump, norm_sha, read
from ladder import prepare as prepare_ladder
from prepare_lab import prepare as prepare_lab


def observed():
    original = (ROOT / "scripts" / "observer.py").read_text(encoding="utf8")
    checks = """                assert len(errors) == len(sampled) == b.shape[1]
                assert np.isfinite(errors).all() and np.isfinite(sampled).all()"""
    new = """                assert len(errors) == b.shape[1] and np.isfinite(errors).all()
                if sampled is None:
                    assert type(f).__name__ == "CompressedFactor"
                else:
                    assert len(sampled) == b.shape[1] and np.isfinite(sampled).all()"""
    field = "sampled=sampled.tolist(),"
    assert original.count(checks) == original.count(field) == 1
    return original.replace(checks, new).replace(
        field, "sampled=None if sampled is None else sampled.tolist(),"
    )


def prepare(name):
    assert name in ("lab", "ladder")
    source = RAW / name
    expected = (prepare_lab if name == "lab" else prepare_ladder)()
    target = RAW / ("tile_" + name)
    (target / "scripts").mkdir(parents=True, exist_ok=True)
    for item in expected:
        rel = "scripts/" + item if item.endswith(".py") else item
        dest = target / rel
        value = observed().encode("utf8") if item == "observer.py" else (source / rel).read_bytes()
        if dest.exists():
            assert value == dest.read_bytes()
        else:
            dest.write_bytes(value)
        if item == "observer.py":
            expected[item] = norm_sha(dest)
        assert expected[item] == norm_sha(dest)
    dump(target / "frozen.json", expected)
    return target


def adapter(job):
    c = job["case"]
    if c.startswith("circle") and c not in ("circleN64", "circleN128"):
        return "tile_lab"
    if c.startswith(("coatHighN", "coatSkewN")):
        return "ladder" if job["label"] == "coatSkewN24P3-w-off" else "tile_ladder"
    return "lab"


def plan(path):
    for root in ("lab", "ladder", "tile_lab", "tile_ladder"):
        jobs = [r["label"] for r in read(path) if adapter(r) == root]
        if not jobs:
            continue
        target = RAW / root
        prepare(root.removeprefix("tile_"))
        print(path.stem, root, len(jobs), flush=True)
        subprocess.run(
            [sys.executable, "-B", str(target / "scripts" / "runner.py"), str(path), "--jobs", *jobs],
            check=True,
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("plans", nargs="*")
    args = p.parse_args()
    if not args.plans:
        prepare("lab")
    for name in args.plans:
        assert name in (
            "17-circle",
            "33-coarsen",
            "39-fine",
            "40-finecost",
            "41-boundary",
            "42-boundarycost",
            "smallerBoundary",
            "smallerE",
            "boundaryWindows",
            "coarseWindows",
            "smallerLab",
            "smallerLadder",
        )
        plan(
            ROOT
            / (
                "subsets"
                if (name.startswith("smaller") or name in ("coarseWindows", "boundaryWindows"))
                else "plans"
            )
            / (name + ".json")
        )
