"""Native three-arm experiment. No production git writes."""

from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

if not __debug__:
    raise SystemExit("Run with assertions enabled")
ROOT = Path(__file__).resolve().parents[1]
RAW = Path(os.environ["RF_RAW"]).resolve()
CONTROL = Path(os.environ["RF_BASE"]).resolve()
CANDIDATE = Path(os.environ["RF_CANDIDATE"]).resolve()
PREVIOUS = Path(os.environ["RF_OLD"]).resolve()
PHASE4 = Path(os.environ["RF_PHASE4"]).resolve()
EVIDENCE = Path(os.environ["RF_INPUTS"]).resolve()
PRIOR = EVIDENCE / "benchmarks" / "ghost-2d-windows-reconstruction"
MAIN = "9031e3af37857db4cd78c330b57722d0f03885a4"
PREV = "62c42d35bae5956856ecae67f4eb566c18cd4758"
SOURCE = "97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12"
FROZEN = "8124e8c999a16dcb70fcfab50e171e84a5d6abce"
LIB = "1bf5122fcd5de7a8a09bff11597a3655cf6f240047329ae11aa008ab0e4570ba"
PATCH = "adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c"
TREES = {"B": CONTROL, "Q": PREVIOUS, "R": CANDIDATE}
POL = ("VV", "HH")
FITS = {"s": "standard", "t": "tight", "w": "weighted"}
LIMIT = 1e-12
FIELD = 1e-10
assert len({*TREES.values(), EVIDENCE}) == 4
assert all(
    not RAW.is_relative_to(t) and not ROOT.is_relative_to(t) for t in [*TREES.values(), EVIDENCE]
)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def norm_sha(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_text(path):
    return Path(path).read_text(encoding="utf-8-sig")


def read(path):
    return json.loads(read_text(path))


def dump(path, value):
    def default(x):
        if isinstance(x, Path):
            return x.name
        if hasattr(x, "item"):
            return x.item()
        raise TypeError(str(type(x)))

    Path(path).write_text(
        json.dumps(value, ensure_ascii=True, allow_nan=False, default=default, indent=2) + "\n",
        encoding="utf8",
        newline="\n",
    )


def git(t, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(t), "-c", "core.autocrlf=false", *args], text=True
    ).strip()


def check(t):
    assert git(t, "rev-parse", "HEAD") == (PREV if t == EVIDENCE else MAIN)
    if t != EVIDENCE:
        assert git(t, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"
    assert not git(t, "diff", "--cached", "--name-only")
    state = git(t, "status", "--porcelain", "--untracked-files=all")
    if t == EVIDENCE:
        assert not state
        sums = {
            x.split("  ")[1]: x.split("  ")[0] for x in read_text(PRIOR / "SHA256SUMS.txt").splitlines()
        }
        for k in (
            "scripts/geometry.py",
            "scripts/common.py",
            "scripts/mapped.py",
            "results/geometry.json",
        ):
            assert norm_sha(PRIOR / k) == sums[k]
        return t
    assert t in TREES.values()
    if t == PREVIOUS:
        spec = read(ROOT / "phase4-patch.json")
        assert spec["base"] == MAIN
        expected = spec["files"] | spec["ignored_test"]
        for f, d in expected.items():
            assert norm_sha(t / f) == d, f
    else:
        spec = read(ROOT / "source-manifest.json")
        assert spec["revision"] == MAIN and sha(ROOT / "01-qr-correction-recovery.patch") == PATCH
        expected = spec["hashes"] if t == CANDIDATE else {}
        for f, pair in spec["hashes"].items():
            p = t / f
            assert (sha(p) if p.is_file() else None) == pair[int(t == CANDIDATE)], f
    files = set(git(t, "diff", "--name-only").splitlines()) | set(
        git(t, "ls-files", "--others", "--exclude-standard").splitlines()
    )
    assert files <= set(expected), files - set(expected)
    if t == CONTROL:
        assert not state
    return t


def setup_job(j):
    return TREES[j["arm"]]


def environment(j):
    n = j["threads"]
    assert n in (1, 4)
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
        OMP_NUM_THREADS=str(n),
        MKL_NUM_THREADS=str(n),
        OPENBLAS_NUM_THREADS=str(n),
        GHOST_2D_MIRROR_LU="0",
        GHOST_2D_COATING_POTENTIAL="standard",
        GHOST_HMATRIX_COATING_ACCURACY="tight" if j["mode"] == "tight" else "standard",
        GHOST_HMATRIX_PROJECTION_CHECK="0",
        GHOST_HMATRIX_SHEET_PAIR="separate",
        GHOST_POLYNOMIAL_PAIR="off",
        GHOST_2D_DIRECT_FLUX="0",
        PHASE2_CONTROL=str(CONTROL),
        PHASE2_EXPERIMENT=str(CANDIDATE),
        PHASE2_OUT=str(RAW),
    )
    if j["mode"] == "weighted":
        env["GHOST_HMATRIX_EXPERIMENT"] = "weighted"
    if j["arm"] == "Q":
        env["GHOST_HMATRIX_SUPPORT_QR"] = "1"
    if j.get("tiles"):
        env["GHOST_HMATRIX_MIN_UNKNOWNS"] = "1000000"
    return env


def setup(t):
    g = t / "tools" / "GHOST"
    sys.path[:0] = [str(g), str(PRIOR / "scripts")]
    import geometry
    import scripts.benchmark_twod_asymmetric as bench

    assert Path(geometry.__file__).resolve() == PRIOR / "scripts" / "geometry.py" and bench.ROOT == g
    return g


def fingerprint_inputs(*_):
    parts = [
        "scripts/" + n + ".py" for n in ("config", "runner", "worker", "cases", "metrics", "observer")
    ]
    parts += [
        "phase4-patch.json",
        "source-manifest.json",
        "01-qr-correction-recovery.patch",
        "n5.geo",
        "inputs.json",
    ]
    return {p: sha(ROOT / p) for p in parts}
