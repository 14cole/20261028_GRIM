"""Exercise the Python compatibility path with the original RC1 near library."""
from pathlib import Path
import runpy,sys
sys.path.insert(0,'rc')
from ghost_backend.twod.assembly.native import construction as c
from ghost_backend.twod.assembly.native import near
path=(Path('stock/ghost_backend/twod/assembly/native')/near.library_path('near').name).resolve()
near._dll.cache_clear()
near._mode.cache_clear()
near.library_path=lambda _:path
assert near.available()
assert all(not hasattr(near._dll(),k) for k in ['ghost_poly_shared','ghost_wave_recur','ghost_wave_moments'])
runpy.run_path('q/drive.py',run_name='__main__')
import numpy as np
d=Path(sys.argv[4])
y=np.load(d/(sys.argv[5]+'.npy'),allow_pickle=False)
x=np.load(Path('data/audit')/sys.argv[2]/'main.npy',allow_pickle=False)
assert np.array_equal(x,y)
print('RC1 library, fallback, identical fields',sys.argv[2])
