"""Verify the solver's actual LP64 binding, record Dense LU orders and call the public runner."""
from pathlib import Path
import ctypes
import functools
import hashlib
import json
import os
import runpy
import sys
import time

import numpy as np
import scipy
from scipy import linalg
from scipy.linalg import _flapack
from threadpoolctl import threadpool_info

class DlInfo(ctypes.Structure):
    _fields_ = [("filename", ctypes.c_char_p), ("base", ctypes.c_void_p),
                ("symbol", ctypes.c_char_p), ("address", ctypes.c_void_p)]

entry = ctypes.CDLL(_flapack.__file__).scipy_zgetrf_
libdl = ctypes.CDLL(None)
libdl.dladdr.argtypes = [ctypes.c_void_p, ctypes.POINTER(DlInfo)]
loc = DlInfo()
assert libdl.dladdr(ctypes.cast(entry, ctypes.c_void_p), ctypes.byref(loc))
path = Path(os.fsdecode(loc.filename)).resolve()
with path.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
expected = {
    "stock": "8fb864c29cac4b25f6e2c139491ea96f2724dde42d51394f84e9c4a622e34790",
    "candidate": "b2dfe24b9aa11cf1d1cec8edbca9423b50cfd186b486d59dd4efe45826261a98",
}
script, mode, root, geometry, freq, out, *args = sys.argv
assert digest == expected[mode]
def actual():
    entry, = [q for q in threadpool_info() if Path(q["filepath"]).resolve() == path]
    assert entry["architecture"] == "Haswell" and entry["num_threads"] in (1,2)
    return entry

info = dict(python=sys.version, numpy=np.__version__, scipy=scipy.__version__, library_sha256=digest,
            library=actual(), affinity=sorted(os.sched_getaffinity(0)),
            model=next(r.split(":", 1)[-1].strip() for r in Path("/proc/cpuinfo").read_text().splitlines() if r.startswith("model name")),
            geometry_sha256=hashlib.sha256(Path(geometry).read_bytes()).hexdigest(), lu=[])
baseline = linalg.lu_factor
@functools.wraps(baseline)
def observer(mat,*args,**kwargs):
    if len(mat) >= 1000:
        raise RuntimeError("Small comparison exceeded its declared size")
    lib = actual()
    start = time.monotonic()
    result = baseline(mat, *args, **kwargs)
    info["lu"].append(dict(n=len(mat), seconds=time.monotonic()-start, threads=lib["num_threads"], dtype=str(mat.dtype)))
    return result
linalg.lu_factor = observer
driver = Path(__file__).resolve().parents[1]/"inner.py"
sys.argv = [str(driver), root, geometry, freq, out, *args]
try:
    runpy.run_path(str(driver),run_name="__main__")
finally:
    Path(out+".binding.json").write_text(json.dumps(info,indent=2)+"\n")
