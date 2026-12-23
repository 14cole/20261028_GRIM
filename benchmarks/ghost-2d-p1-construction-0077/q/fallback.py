"""Simulate old CPUs or missing far and scatter entry points within one test process."""
from pathlib import Path
import ctypes, sys, runpy, os
sys.path[:0]=[sys.argv[1],'challenge']
from ghost_backend.twod import operators
from ghost_backend.twod.assembly.native import far
mode=sys.argv[5]
if mode=='python':
    operators._NATIVE_FAR=False
    far.tile_library=lambda:None
    far.scatter_library=lambda:None
elif mode=='scalar':
    dll=ctypes.CDLL(str(Path('logs/scalar.so').resolve()))
    far._dll=lambda:dll
    for f in (far.library,far.tile_library,far.flux_library):f.cache_clear()
elif mode=='flags':
    os.environ.update(GHOST_HMATRIX_PROJECTION_CHECK='1',GHOST_2D_DIRECT_FLUX='1')
else:
    raise ValueError(mode)
runpy.run_path('q/drive.py',run_name='__main__')
