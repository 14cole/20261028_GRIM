#!/usr/bin/env python3
"""Local monostatic 2-D RCS sweep (no SLURM).

From the repository root, edit the configuration below and run:

    cd tools/GHOST
    python ghost_backend/run_local_monostatic.py

The workflow, scheduling and worker machinery live in
ghost_backend/runs/local_twod_driver.py.
"""
import sys

# ===============================================================================
# CONFIG
# ===============================================================================

# Set the input folders to your FRD/OPN geometry collections. Each is searched
# recursively; an empty folder is allowed. Relative paths below assume tools/GHOST
# as the working directory. See RUN_PROFILES.md for a one-file example.
FRD_DIR = "ghost_backend/geometry/geometries/FRD"
OPN_DIR = "ghost_backend/geometry/geometries/OPN"

# Sweep.
FREQUENCIES_GHZ = [2.0, 4.0, 6.0, 8.0, 10.0]
AZIMUTHS_DEG    = [0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0]

# Output root. A new run_YYYYMMDD_HHMMSS/ subfolder is created inside.
OUTPUT_DIR = "ghost_backend/results/rcs_runs"

GEOMETRY_UNITS = "inches"        # "inches" | "meters"

# Mesh:
#   Automatic: MESH_CERTIFICATION=True, MESH_STRATEGY="adaptive".
#   Fixed, compared with a finer mesh: True and "global" or "local"; compares two meshes at BASIS_ORDER.
#   Fixed, not checked: False and "global" or "local"; one mesh per frequency at BASIS_ORDER.
# The difference of two runs, such as a gap less the skin without it, needs a fixed mesh.
MESH_CERTIFICATION = False
MESH_STRATEGY = "local"          # "global": one controlling wavelength; "local": adjacent materials
BASIS_ORDER = 3                  # 1 (linear), 2 (quadratic), 3 (cubic) on fixed meshes; 1 with thin layers
MESH_GRADING = True              # grade corners, open ends and material junctions
ACCURACY_TARGET = "standard"     # "standard" | "tight"; used for mesh comparisons

# A fixed mesh that is not checked only. With both counts None, each primitive uses its saved N.
# Set one positive count to override all primitives for this run. Keep the other None.
PANELS_PER_WAVELENGTH = None     # e.g. 10, equivalent to N=-10
PANELS_PER_PRIMITIVE = None      # e.g. 4 before optional corner grading
ENFORCE_MESH_DENSITY = True      # False permits a coarser fixed mesh

# Linear solver, independent of the mesh.
FACTORIZATION = "automatic"     # "automatic" | "dense" | "compressed"

# Optional resource caps. Threads and memory admission remain automatic.
WORKERS = None                    # max concurrent solves; None = all allocated logical CPUs, subject to CPU/RAM admission
PLANNING_WORKERS = None           # processes for the mesh/storage planning; None = min(8, CPUs), 1 = serial
MAX_SOLVE_GB = None               # per-solve RAM ceiling in GiB; None = from available RAM

# ===============================================================================


if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(
        description='Run the local 2-D monostatic frequency sweep.',
        epilog='Edit CONFIG in this script before running. See tools/GHOST/RUN_PROFILES.md.',
    ).parse_args()
    from pathlib import Path
    if sys.version_info < (3, 10):
        raise SystemExit("GHOST requires Python 3.10 or newer; see ghost_backend/hpc/check_environment.py.")
    _here = Path(__file__).resolve().parent
    if _here.name == "ghost_backend":
        sys.path.insert(0, str(_here.parent))
    from ghost_backend.runs.local_twod_driver import run
    run(globals(), __file__)
