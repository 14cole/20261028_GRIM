"""Resolve the circular conducting controls directly in GHOST."""
from pathlib import Path
import csv
import sys
import os
import time
import resource

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools/GHOST')]

AZ = np.arange(0,181,5)
FREQ = (1,3,5,10)
SHAPES = {
    "straight": [[0,-20],[20,-20],[20,40],[30,40],[30,-40],[0,-40]],
    "flare": [[0,-20],[13,-20],[13,5],[20,40],[30,40],[30,-40],[0,-40]],
}
POLS = ("VV","HH")


def mesh(shape, f, level):
    profile = np.asarray(SHAPES[shape])*1e-3
    count = np.ceil(np.linalg.norm(np.diff(profile,axis=0),axis=1)*14*f/.299792458).astype(int)
    return np.concatenate([np.linspace(a,b,n*level,endpoint=False)
                           for a,b,n in zip(profile,profile[1:],count)] + [profile[-1:]])


def main():
    from ghost_backend.bor.solver import solve_bor
    with (HERE/"reference.csv").open("w") as handle, (HERE/"resources.csv").open("w") as metrics:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow("shape GHz ppw az_deg el_deg pol re_m im_m".split())
        stats = csv.writer(metrics, lineterminator="\n")
        stats.writerow("shape GHz ppw elements max_m condition residual seconds peak_MiB".split())
        for shape in SHAPES:
            for f in FREQ:
                for level in (1,2):
                    points = mesh(shape,f,level)
                    start = time.perf_counter()
                    res = solve_bor(points,f*1e9,AZ,formulation="cfie",workers=1)
                    elapsed = time.perf_counter()-start
                    assert res["mode_converged"] and not res["warnings"], res["warnings"]
                    # Meridian is the horizontal plane for a +x axis and elevation zero.
                    amp = np.array([res["amp_hh"],res["amp_vv"]]).T
                    assert np.isfinite(amp).all()
                    for az,pair in zip(AZ,amp):
                        for pol,val in zip(POLS,pair):
                            writer.writerow([shape,f,14*level,az,0,pol,val.real,val.imag])
                    stats.writerow([shape,f,14*level,len(points)-1,res["modes_used"],res["max_cond"],
                                    res["linear_residual"],elapsed,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
                    print(shape,f,level,len(points)-1,round(elapsed,2),flush=True)
                    metrics.flush()
                    handle.flush()


if __name__=="__main__":
    main()
