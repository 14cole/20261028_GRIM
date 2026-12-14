import sys
FRD_DIR = "SCRATCH/prod/in/FRD"; OPN_DIR = "SCRATCH/prod/in/OPN"
FREQUENCIES_GHZ = [1.0, 1.5]; AZIMUTHS_DEG = [0.0, 30.0, 60.0]
OUTPUT_DIR = "SCRATCH/prod/out"; GEOMETRY_UNITS = "meters"
MESH_CERTIFICATION = False; MESH_STRATEGY = "global"; BASIS_ORDER = 1; MESH_GRADING = True; ACCURACY_TARGET = "standard"
PANELS_PER_WAVELENGTH = None; PANELS_PER_PRIMITIVE = None; ENFORCE_MESH_DENSITY = True
FACTORIZATION = "automatic"; WORKERS = 1; PLANNING_WORKERS = 1; MAX_SOLVE_GB = None
if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    from ghost_backend.runs.local_twod_driver import run
    run(globals(), __file__)
