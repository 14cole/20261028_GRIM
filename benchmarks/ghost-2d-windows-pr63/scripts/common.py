import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

import psutil

if not __debug__:
    raise RuntimeError("Verification requires Python assertions. Disable -O and PYTHONOPTIMIZE.")
SCRIPTS = Path(__file__).resolve().parent
ROOT = Path(os.environ["BENCH_OUTPUT"]).resolve()
if not ROOT.is_dir():
    raise ValueError("Create a private output directory first.")
REVS = {
    "A": "1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5",
    "B": "cbc136f06309194a1c2d9ae699460232b82f7b63",
}
TREES = {k: Path(os.environ["BENCH_TREE_" + k]).resolve() for k in REVS}
source_tree = next((p for p in SCRIPTS.parents if (p / ".git").exists()), SCRIPTS.parent)
for source in [*TREES.values(), source_tree]:
    if ROOT.is_relative_to(source):
        raise ValueError("Choose an output directory outside the checkouts.")
GEO = "b167517986a9d549b024b16f37c692e0ece3382bdcaaf35fe1a036a3c5a82d70"


def stamp():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def write(p, d):
    p.write_text(json.dumps(d, indent=2, allow_nan=False, default=str) + "\n", encoding="utf-8")


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(root, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(root), *args], text=True
    ).strip()


def check(k):
    root = TREES[k]
    assert git(root, "rev-parse", "HEAD") == REVS[k]
    assert git(root, "rev-parse", "--abbrev-ref", "HEAD") == "HEAD"
    if k == "B":
        assert git(root, "show", "-s", "--format=%P", "HEAD") == REVS["A"]
    assert not git(root, "status", "--porcelain", "--untracked-files=all")
    g = root / "tools" / "GHOST"
    assert sha(g / "ghost_backend" / "airfoil.geo") == GEO == sha(root / "airfoil.geo")
    return g


def env(projection=0, threads=1):
    e = {
        k: v
        for k, v in os.environ.items()
        if not k.upper().startswith(("GHOST_", "OPENBLAS_", "MKL_", "OMP_", "PYTHON"))
    }
    e.update(
        PYTHONUTF8="1",
        PYTHONUNBUFFERED="1",
        PYTHONDONTWRITEBYTECODE="1",
        GHOST_HMATRIX_PROJECTION_CHECK=str(projection),
        OPENBLAS_NUM_THREADS=str(threads),
        MKL_NUM_THREADS=str(threads),
        OMP_NUM_THREADS=str(threads),
    )
    return e


def settings(e):
    return {
        k: v
        for k, v in e.items()
        if k.startswith(("GHOST_", "OPENBLAS_", "MKL_", "OMP_", "PYTHON"))
    }


def record(label, command, summary, folder, step):
    with (ROOT / "STATE.md").open("a", encoding="utf-8") as f:
        print(
            f"| {stamp()} | {label} | <code>{command}</code> | {summary} | [{folder}]({folder}/) | {step} |",
            file=f,
        )


def verify_native(g):
    import ctypes as c

    import numpy
    import scipy
    import scipy.linalg
    from ghost_backend.execution.thread_control import threadpool_info
    from ghost_backend.twod.assembly.native import far, library_path
    from ghost_backend.twod.assembly.native.build import (
        REQUIRED_SYMBOLS,
        validate_library,
    )

    assert (
        platform.system() == "Windows"
        and platform.machine().upper() == "AMD64"
        and sys.maxsize > 2**32
    )
    assert sys.version_info[:2] == (3, 13)
    assert (numpy.__version__, scipy.__version__, psutil.__version__) == (
        "2.4.6",
        "1.17.1",
        "7.2.2",
    )
    dll = library_path("far").resolve()
    assert dll == g / "ghost_backend" / "twod" / "assembly" / "native" / "ghost_far.dll"
    entry = next(
        m
        for m in load(g / "NATIVE_LIBRARIES.json")["libraries"]
        if m["path"].endswith("/ghost_far.dll")
    )
    assert sha(dll) == entry["sha256"]
    validate_library(dll, REQUIRED_SYMBOLS["far"])
    assert far.library() is not None
    buf = c.create_unicode_buffer(32768)
    assert c.windll.kernel32.GetModuleFileNameW(c.c_void_p(far._dll()._handle), buf, len(buf))
    assert Path(buf.value).resolve() == dll
    pools = threadpool_info()
    assert len(pools) >= 2 and all(
        p["num_threads"] == int(os.environ["OPENBLAS_NUM_THREADS"])
        for p in pools
        if p["user_api"] == "blas"
    )
    return dict(
        dll=buf.value,
        sha256=sha(dll),
        symbols=REQUIRED_SYMBOLS["far"],
        python=sys.version,
        exe=sys.executable,
        numpy=numpy.__version__,
        scipy=scipy.__version__,
        psutil=psutil.__version__,
        blas=pools,
        geometry=g / "ghost_backend" / "airfoil.geo",
        geometry_sha256=GEO,
        env=settings(os.environ),
    )


if __name__ == "__main__":
    g = Path.cwd().resolve()
    sys.path.insert(0, str(g))
    write(Path(sys.argv[1]), verify_native(g))
