#!/usr/bin/env python3
"""HPC monostatic 2-D RCS sweep (SLURM).

From the repository root, edit the configuration below and run:

    cd tools/GHOST
    python ghost_backend/run_hpc_monostatic.py

The workflow, scheduling and worker machinery live in
ghost_backend/hpc/twod_driver.py.
"""
import sys

# ===============================================================================
# CONFIG -- the only section most users need to edit
# ===============================================================================

# Set the input folders to your FRD/OPN geometry collections. Each is searched
# recursively; an empty folder is allowed. Relative paths below assume tools/GHOST
# as the working directory. See RUN_PROFILES.md for a one-file example.
FRD_DIR = "ghost_backend/geometry/geometries/FRD"
OPN_DIR = "ghost_backend/geometry/geometries/OPN"

# Requested sweep.
FREQUENCIES_GHZ = [2.0, 4.0, 6.0, 8.0, 10.0]
AZIMUTHS_DEG    = [0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0]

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

# Output root. A new run_YYYYMMDD_HHMMSS/ subfolder is created inside.
OUTPUT_DIR = "ghost_backend/results/rcs_runs"

# --- How much of the cluster to use ----------------------------------------
# Each submission contains N_NODES one-node array tasks. At most N_NODES x
# N_JOBS tasks can run concurrently, subject to ARRAY_THROTTLE and site limits.
# Tasks share the work queue and claim geometry/frequency units as they finish.
N_NODES = 1
N_JOBS  = 1

# Cap on array tasks running at once (SLURM's `--array=...%N`). None = no cap.
ARRAY_THROTTLE = None

# Worker processes for the submit-time mesh/storage planning (one geometry per
# task; the plan is identical whatever the count). None = GHOST_PLANNING_WORKERS
# or min(8, usable CPUs); 1 = serial. Sweeps below four geometries plan serially.
PLANNING_WORKERS = None

# ===============================================================================
# SLURM allocation and job environment. Threads and memory admission remain
# automatic; numerical choices above are captured for planning and workers.
# ===============================================================================

# --- SLURM resources (per array task = one node) ---------------------------
SLURM_PARTITION = "compute"
SLURM_ACCOUNT   = None            # e.g. "my_project"; None to omit
SLURM_QOS       = None
SLURM_TIME      = None            # None = no walltime limit; or "HH:MM:SS"
CORES_PER_NODE  = None            # None = request whole node via --exclusive
                                  # (pool size auto-detected from SLURM env).
                                  # Or set an integer, e.g. 32.
MEM_PER_NODE    = "0"             # "0" = ALL memory of the node (SLURM idiom;
                                  # recommended with --exclusive). None = omit
                                  # the directive -> cluster default applies
                                  # (often DefMemPerCPU ~3.5G x CPUs, which can
                                  # be far less than node RAM). Or e.g. "64G".
MAX_WORKERS_PER_NODE = None       # Hard ceiling on concurrent solves per node.
                                  # None = one per allocated core. The memory
                                  # budget below is usually the binding
                                  # constraint, so this rarely needs setting.
MAX_SOLVE_GB    = None            # Optional RAM ceiling in GiB for one solve.
                                  # None uses the detected memory budget. Set an explicit
                                  # site allocation with MEM_PER_NODE when needed.
SLURM_MAIL_TYPE = None            # e.g. "END,FAIL"
SLURM_MAIL_USER = None
SLURM_EXTRA_SBATCH = []  # type: List[str]  # raw extra lines, e.g. "--constraint=intel"

JOB_PROLOGUE = []  # type: List[str]

PYTHON_EXE    = sys.executable           # interpreter used inside the job
SUBMIT        = True                     # False -> write .slurm files but don't sbatch

# ===============================================================================


if __name__ == "__main__":
    from pathlib import Path
    if sys.version_info < (3, 10):
        raise SystemExit("GHOST requires Python 3.10 or newer; see ghost_backend/hpc/check_environment.py.")
    _here = Path(__file__).resolve().parent
    _runtime = _here / "runtime"
    if "--worker" in sys.argv[:-1]:
        _runtime = Path(sys.argv[sys.argv.index("--worker") + 1]).resolve() / "runtime"
    if (_runtime / "ghost_backend" / "execution" / "paths.py").is_file():
        sys.path.insert(0, str(_runtime))
    elif _here.name == "ghost_backend":
        sys.path.insert(0, str(_here.parent))
    from ghost_backend.hpc.twod_driver import run
    run(globals(), __file__)
