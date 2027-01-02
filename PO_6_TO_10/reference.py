"""Reproduce the independent 6 GHz check or a missing bare 10 GHz reference.

Set BOARD, PRODUCT and RUN as for run.py. Pass the path to tools/FULL_WAVE
from the separate Codex checkout after "check". Everything built goes into RUN.
"""

import os
import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np

PRODUCT = Path(os.environ["PRODUCT"]).resolve()
RUN = Path(os.environ["RUN"]).resolve()
BOARD = Path(os.environ["BOARD"]).resolve() / "orchestration"
TRIAL = BOARD / "reviews/full_wave_long_bodies"


def independent(solver):
    draw = RUN / "seven_drawing.npy"
    cad = RUN / "seven_cad.npy"
    subprocess.run([sys.executable, BOARD / "reviews/codex_full_wave/seven_fins.py", draw], check=True)
    np.save(cad, np.load(draw)[:, :, [1, 2, 0]])
    driver = BOARD / "cross_review/results/full_wave_solvers/run_codex.py"
    subprocess.run(
        [
            sys.executable,
            "-u",
            driver,
            cad,
            "6",
            RUN / "check.npz",
            "like=B",
            "fin_refine=true",
            "tip_refine=true",
            "grading=0.5",
            "near_tolerance=0.01",
            "threads=2",
        ],
        check=True,
        cwd=solver,
        env=dict(os.environ, OPENBLAS_NUM_THREADS="2"),
    )


def missing(name):
    import shutil

    from GRIM_Backend.po.calculation import full_wave as fw

    assert name in ("codex", "canards")
    draw = RUN / f"{name}_96.npy"
    subprocess.run(
        [sys.executable, BOARD / "reviews/PO_full_wave_trial/cad.py", name, "96", draw], check=True
    )
    # Build the orchestrator's trial outside either checkout.
    native = RUN / "native"
    native.mkdir(exist_ok=True)
    for src in ("full_wave.c", "even_mesh.c"):
        shutil.copyfile(PRODUCT / "GRIM_Backend/po/calculation/native" / src, native / src)
    for change in ("three_points.diff", "electric_only.diff"):
        subprocess.run(
            ["patch", "full_wave.c"], input=(TRIAL / change).read_bytes(), check=True, cwd=native
        )
    subprocess.run(
        [
            "gcc",
            "-std=gnu99",
            "-O3",
            "-march=native",
            "-fno-math-errno",
            "-shared",
            "-fPIC",
            "full_wave.c",
            "even_mesh.c",
            "-lm",
            "-o",
            "full_wave.linux-x86_64.so",
        ],
        check=True,
        cwd=native,
    )
    source = fw.__file__
    try:
        fw.__file__ = str(RUN / "trial.py")
        fw._library()  # Cached for this process only.
    finally:
        fw.__file__ = source
    program = TRIAL / "packed_planes.py"
    sys.argv = [
        str(program),
        str(PRODUCT),
        str(draw),
        "10",
        "side=0.22",
        "tol=0.001",
        "half",
        "leaf=768",
        "threads=3",
        f"out={RUN}/{name}_10.npz",
    ]
    runpy.run_path(str(program), run_name="__main__")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        independent(sys.argv[2])
    else:
        missing(sys.argv[1])
