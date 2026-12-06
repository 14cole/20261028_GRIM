"""Print the OpenBLAS build, core type and thread count that NumPy and SciPy actually loaded."""
import ctypes, glob, os, numpy, scipy, scipy.linalg
out = {}
for name, pkg in (("numpy", numpy), ("scipy", scipy)):
    for path in glob.glob(os.path.join(os.path.dirname(pkg.__file__), "..", f"{name}.libs", "*openblas*")):
        lib = ctypes.CDLL(path)
        for pre in ("scipy_", ""):
            for suf in ("64_", ""):
                try:
                    f = getattr(lib, f"{pre}openblas_get_corename{suf}"); f.restype = ctypes.c_char_p
                    g = getattr(lib, f"{pre}openblas_get_config{suf}"); g.restype = ctypes.c_char_p
                    n = getattr(lib, f"{pre}openblas_get_num_threads{suf}")
                    out[name] = dict(lib=os.path.basename(path), core=f().decode(), config=g().decode(), threads=n(), symbol_suffix=suf or "(LP64)"); break
                except AttributeError: pass
import json; print(json.dumps(out, indent=1))
