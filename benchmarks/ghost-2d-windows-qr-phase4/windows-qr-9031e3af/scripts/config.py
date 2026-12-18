"""Frozen configuration. No solver edits or global settings."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = "9031e3af37857db4cd78c330b57722d0f03885a4"
PREV = "62c42d35bae5956856ecae67f4eb566c18cd4758"
CONTROL = Path(os.environ["QR_BASE"]).resolve()
CANDIDATE = Path(os.environ["QR_PATCH"]).resolve()
EVIDENCE = Path(os.environ["FIT_EVIDENCE"]).resolve()
RAW = Path(os.environ["QR_RAW"]).resolve()
PRIOR = EVIDENCE / "benchmarks" / "ghost-2d-windows-reconstruction"
TREES = (CONTROL, CANDIDATE, EVIDENCE)
if sys.flags.optimize:
    raise SystemExit("Enable assertions")
assert len(set(TREES)) == 3 and all(t != RAW and t not in RAW.parents for t in TREES)
POL = ("VV", "HH")
LIMIT = 1e-12
FIELD = 1e-10


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def norm_sha(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def dump(path, obj):
    Path(path).write_text(
        json.dumps(obj, indent=2, allow_nan=False, default=str) + "\n", encoding="utf8"
    )


def git(tree, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(tree), *args], text=True
    ).strip()


def check(tree):
    assert tree in TREES
    assert git(tree, "rev-parse", "HEAD") == (PREV if tree == EVIDENCE else MAIN)
    if tree != EVIDENCE:
        assert git(tree, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"
    state = git(tree, "status", "--porcelain", "--untracked-files=all")
    if tree == CANDIDATE:
        spec = read(ROOT / "patch.json")
        assert spec["base"] == MAIN and state
        assert not git(tree, "diff", "--cached", "--name-only")
        files = set(git(tree, "diff", "--name-only").splitlines())
        files.update(git(tree, "ls-files", "--others", "--exclude-standard").splitlines())
        assert files == set(spec["files"]), files
        for file, h in spec["files"].items():
            assert norm_sha(tree / file) == h, file
    else:
        assert not state, state
    if tree == EVIDENCE:
        inventory = {
            line.split("  ")[1]: line.split("  ")[0]
            for line in (PRIOR / "SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
        }
        for file in (
            "scripts/geometry.py",
            "scripts/common.py",
            "results/geometry.json",
            "results/environment.json",
        ):
            assert norm_sha(PRIOR / file) == inventory[file]
    return tree


def environment(n, mode, path="auto"):
    assert n in (1, 4) and mode in ("standard", "tight", "weighted")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.upper().startswith(
            ("GHOST_", "PYTHON", "MKL_", "OPENBLAS_", "OMP_", "BLIS_", "NUMEXPR_")
        )
    }
    env.update(
        PYTHONUTF8="1",
        PYTHONUNBUFFERED="1",
        PYTHONDONTWRITEBYTECODE="1",
        OPENBLAS_NUM_THREADS=str(n),
        MKL_NUM_THREADS=str(n),
        OMP_NUM_THREADS=str(n),
        GHOST_HMATRIX_EXPERIMENT="weighted" if mode == "weighted" else "standard",
        GHOST_HMATRIX_COATING_ACCURACY="tight" if mode == "tight" else "standard",
        GHOST_2D_COATING_POTENTIAL="standard",
        GHOST_HMATRIX_PROJECTION_CHECK="0",
        GHOST_HMATRIX_SHEET_PAIR="separate",
        GHOST_2D_MIRROR_LU="0",
        GHOST_POLYNOMIAL_PAIR="off",
        GHOST_2D_DIRECT_FLUX="0",
        PHASE2_CONTROL=str(CONTROL),
        PHASE2_EXPERIMENT=str(CANDIDATE),
        PHASE2_OUT=str(RAW),
    )
    if path in ("qr", "qroff", "idle", "idleoff"):
        spec = read(ROOT / "patch.json")
        if path in ("qr", "qroff"):
            env.update(spec["enable"])
        else:
            env.update(spec["disable"])
    return env


def setup(tree):
    g = tree / "tools" / "GHOST"
    sys.path[:0] = [str(g), str(PRIOR / "scripts")]
    import geometry
    import scripts.benchmark_twod_asymmetric as bench

    assert Path(geometry.__file__).resolve() == PRIOR / "scripts" / "geometry.py"
    assert bench.ROOT == g
    return g


LIB = "1bf5122fcd5de7a8a09bff11597a3655cf6f240047329ae11aa008ab0e4570ba"
FITS = {"s": "standard", "t": "tight", "w": "weighted"}
PATHS = ("off", "auto", "idle", "qr", "idleoff", "qroff")


def patched(path):
    return path in ("qr", "idle", "qroff", "idleoff")


def setup_job(j):
    return CANDIDATE if patched(j["path"]) else CONTROL


def fingerprint_inputs(patched_tree):
    fs = [
        ROOT / "scripts" / n
        for n in (
            "config.py",
            "cases.py",
            "observer.py",
            "metrics.py",
            "worker.py",
            "runner.py",
            "resources.py",
        )
    ]
    fs.append(ROOT / "snapshots.json")
    if patched_tree:
        fs.append(ROOT / "patch.json")
    return {f.name: norm_sha(f) for f in fs}
