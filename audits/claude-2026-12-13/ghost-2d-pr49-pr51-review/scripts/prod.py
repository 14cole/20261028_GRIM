"""Launch the production local workflow (mesh certification) with reviewer settings.
usage: prod.py ROOT FRD_DIR OUT_DIR FREQS ANGLES STRATEGY FACTORIZATION [CERT=1] [ORDER=1]"""
import sys
ROOT, FRD_DIR, OUTPUT_DIR = sys.argv[1:4]
FREQUENCIES_GHZ = [float(v) for v in sys.argv[4].split(',')]
AZIMUTHS_DEG = [float(v) for v in sys.argv[5].split(',')]
OPN_DIR = FRD_DIR + '/../OPN'
GEOMETRY_UNITS = 'meters'
MESH_STRATEGY = sys.argv[6]; FACTORIZATION = sys.argv[7]
MESH_CERTIFICATION = (sys.argv[8] if len(sys.argv) > 8 else '1') == '1'
BASIS_ORDER = int(sys.argv[9]) if len(sys.argv) > 9 else 1
MESH_GRADING = True; ACCURACY_TARGET = 'standard'
PANELS_PER_WAVELENGTH = None; PANELS_PER_PRIMITIVE = None; ENFORCE_MESH_DENSITY = True
WORKERS = 1; PLANNING_WORKERS = 1; MAX_SOLVE_GB = None
if __name__ == '__main__':
    sys.path.insert(0, ROOT)
    from ghost_backend.runs.local_twod_driver import run
    run(globals(), ROOT + '/ghost_backend/run_local_monostatic.py')
