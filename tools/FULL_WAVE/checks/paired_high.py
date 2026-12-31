"""Compare scalar and paired six-point quadrature on a whole axial row strip."""
from time import perf_counter, process_time
import numpy as np
from fullwave.assembly import Operator
from fullwave.topology import index
from .cache_trial import setup
from .metrics import report


def trial(ghz=1.5,count=36):
    base,rows = setup(ghz,count)
    mesh = index(base.t)
    if np.max(abs(mesh.triangles-base.t))>1.e-10:
        raise ValueError('Indexing changed the face order')
    op = Operator(mesh,base.map,base.k0,high=True,share=base.share)
    op.par[11] = 0.
    ref = op.submatrix(rows,threads=1)
    for i in range(4):
        for mode in ((1,0) if i%2 else (0,1)):
            op.par[11]=mode
            t = perf_counter()
            start = process_time()
            raw = op.submatrix(rows,threads=1)
            cpu = process_time()-start
            elapsed = perf_counter()-t
            report('paired_high',t,ghz=ghz,dof=op.size,rows=len(rows),repeat=i,mode=mode,
                   assembly_s=elapsed,process_s=cpu,native_threads=1,
                   relative_frobenius=float(np.linalg.norm(raw-ref)/np.linalg.norm(ref)))


if __name__=='__main__':
    trial()
