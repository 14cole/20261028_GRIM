"""Check jump entries, attenuation bounds and every per-query routing destination/weight."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

import numpy as np

p = argparse.ArgumentParser()
p.add_argument("root", type=Path)
p.add_argument("geo", type=Path)
p.add_argument("GHz", type=float)
p.add_argument("out", type=Path)
p.add_argument("--units", default="meters")
a=p.parse_args()
sys.path.insert(0,str(a.root/"tools/GHOST"))
from ghost_backend.compressed.regional_coefficients import PreparedOracle
old_init = PreparedOracle.__init__
checks = {}
def digest_matrix_plan(matrix, error, groups):
    h = hashlib.sha256()
    def write(item):
        packed = np.ascontiguousarray(item)
        h.update(str((packed.shape, packed.dtype.str)).encode())
        h.update(packed.tobytes())
    write(matrix)
    write(error)
    for k, pairs, masks, coefficients, extra in groups:
        write(complex(k))
        for pair, mask, coef, addition in zip(pairs,masks,coefficients,extra):
            write(mask)
            if coef is not None:
                write(coef)
            for output in [*pair,*addition]:
                write(output.row_ids)
                write(output.column_ids)
                write(len(output.routes))
                for r,c,w in output.routes:
                    write(r)
                    write(c)
                    if w is not None:
                        write(w)
    return h.hexdigest()

class Done(BaseException):
    pass

def capture(oracle,*args,**kwargs):
    old_init(oracle,*args,**kwargs)
    if oracle.pol in checks:
        return
    rng=np.random.default_rng(1709)
    indices=np.arange(oracle.n)
    selections=[
        (indices[:70],indices[16:99]),
        (indices[::23],indices[::33][::-1]),
        (rng.choice(indices,71,replace=False),rng.choice(indices,53,replace=False)),
        (np.asarray([],int),indices[:1]),
        (indices[-1:],np.asarray([],int)),
    ]
    checks[oracle.pol] = {"n":oracle.n, "digests":[digest_matrix_plan(*oracle.get_with_error(r,c,assemble=False)) for r,c in selections]}
    if len(checks) == 2:
        raise Done
PreparedOracle.__init__ = capture
with tempfile.TemporaryDirectory() as d:
    sys.argv = ["job.py",str(a.root),str(a.geo),str(a.GHz),str(Path(d)/"scratch"),"--cores","1","--units",a.units]
    try:
        runpy.run_path(str(Path(__file__).resolve().parents[1]/"job.py"),run_name="__main__")
    except Done:
        pass
if set(checks) != {"TE","TM"}:
    raise RuntimeError("Both regional polarizations must be captured")
a.out.write_text(json.dumps(checks,indent=2)+"\n")
