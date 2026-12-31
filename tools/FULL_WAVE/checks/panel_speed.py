"""Time the same representative Galerkin rows with two Green function kernels."""
import argparse
from time import perf_counter
import numpy as np

from fullwave.direct import row_plan
from fullwave.solver import Options, _model, _preflight
from .baseline import fixture
from .metrics import report


def trial(ghz, trials):
    t, _, _, _ = fixture('rocket',ghz)
    options = Options(quality='survey')
    scene = _model(t,np.zeros(len(t),int),('',),None,{},'.',options,None,ghz)
    p = _preflight(scene,ghz,360,options,None,None)
    rows = row_plan(p.blocks)[0]
    subset = rows[::max(1,len(rows)//256)][:256]
    operator = p.operator
    rng = np.random.default_rng(451)
    # Clustered rows preserve the normal locality of the native assembler.
    lo = rng.integers(len(rows)-len(subset))
    selected = rows[lo:lo+len(subset)]
    def run(mode):
        operator.par[11] = mode
        return operator.submatrix(selected,threads=4)
    truth = run(0)
    for i in range(trials):
        for mode in [[1,0],[0,1]][i%2]:
            start = perf_counter()
            approx = run(mode)
            elapsed = perf_counter()-start
            diff = abs(approx-truth)
            report('air_rows',start,ghz=ghz,dof=operator.size,rows=len(selected),
                   trial=i,mode=mode,assembly_s=elapsed,
                   relative_complex_peak=float(diff.max()/abs(truth).max()),
                   relative_frobenius=float(np.linalg.norm(diff)/np.linalg.norm(truth)))
            del approx


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--ghz',type=float,default=1.5)
    parser.add_argument('--trials',type=int,default=3)
    args = parser.parse_args()
    trial(args.ghz,args.trials)
