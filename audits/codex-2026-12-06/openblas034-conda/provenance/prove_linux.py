from pathlib import Path
import ctypes
import ctypes.util
import hashlib
import json
import sys

import numpy as np
import scipy
from scipy.linalg import _flapack, lu_factor, lu_solve
from threadpoolctl import threadpool_info

class DlInfo(ctypes.Structure):
    _fields_ = [("dli_fname", ctypes.c_char_p), ("dli_fbase", ctypes.c_void_p),
                ("dli_sname", ctypes.c_char_p), ("dli_saddr", ctypes.c_void_p)]

db = ctypes.CDLL(ctypes.util.find_library('dl'))
db.dladdr.argtypes = [ctypes.c_void_p, ctypes.POINTER(DlInfo)]
dll = ctypes.CDLL(_flapack.__file__)
A = np.array([[1.5+0.2j, 2.-0.4j],[2.2+0.5j, -1.3+0.12j]],dtype=np.complex128,order='F')
b = np.array([1+0.5j, -2.3+1.3j]); x = lu_solve(lu_factor(A),b)
entry=None
for name in ('scipy_zgetrf_', 'zgetrf_'):
    if hasattr(dll, name):
        ptr=getattr(dll,name)
        record=DlInfo()
        if db.dladdr(ctypes.cast(ptr,ctypes.c_void_p),ctypes.byref(record)):
            path = Path(record.dli_fname.decode()).resolve()
            entry=name
            break
if entry is None:
    raise RuntimeError("Unable to resolve complex LU provider from the loaded SciPy extension")
api = ctypes.CDLL(str(path))
def value(suffix, rtype):
    for prefix in ('scipy_openblas_', 'openblas_'):
        try: f=getattr(api,prefix+suffix); break
        except AttributeError: pass
    else: raise LookupError(suffix)
    f.restype=rtype; r = f()
    return r.decode() if isinstance(r,bytes) else r
print(json.dumps(dict(
    python=sys.version,scipy=scipy.__version__,numpy=np.__version__,lu_entry=entry,
    provider=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    configuration=value('get_config',ctypes.c_char_p),kernel=value('get_corename',ctypes.c_char_p),
    threads=value('get_num_threads',ctypes.c_int),residual=float(np.linalg.norm(A@x-b)/np.linalg.norm(b)),
    libraries=threadpool_info()), indent=2))
