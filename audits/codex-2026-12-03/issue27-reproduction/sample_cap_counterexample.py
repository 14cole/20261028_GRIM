"""Synthetic positive-definite symmetric block matrix: a sampled lower estimate is not a bound."""
import json
from pathlib import Path
import numpy as np
from ghost_backend.compressed.memory import sample_operator
from ghost_backend.compressed.operator import StreamedOperator
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope
D=Path(__file__).resolve().parent
tile=96
g=16
n=tile*g
xy=np.column_stack((np.arange(n), np.zeros(n)))
class Oracle:
    n=n
    dropped_routes=0
    process_tiles=False
    def __init__(self,mask):
        self.mask=mask
        self.calls=0
        self.entries=0
    def get_with_error(self,rows,cols):
        self.calls+=1;self.entries+=len(rows)*len(cols)
        i,j=int(rows[0]//tile),int(cols[0]//tile)
        result=(rows[:,None]%tile == cols[None,:]%tile).astype(complex)
        result *= (g+1 if i==j else float(self.mask[i,j]))
        return result,np.zeros(result.shape)
def build(seed):
    m=np.triu(np.random.default_rng(seed).uniform(size=(g,g))<.65,1)
    return m|m.T|np.eye(g,dtype=bool)
with cpu_allocation_scope(1),execution_scope(dict(factorization='compressed',assembly_threads=1,blas_threads=1)):
    for seed in range(120):
        m=build(seed); src=Oracle(m)
        shell=StreamedOperator(src,xy,tile=tile,assemble=False)
        r=sample_operator(src,xy,tile)
        actual=shell.bytes + 16*tile*tile*int(m.sum())
        low = 2*r['operator_bytes']-r['operator_allowance_bytes']
        if low <= actual*1.035: continue
        cap=(low+actual)//2
        op=StreamedOperator(Oracle(m),xy,tile=tile,budget=cap)
        assert op.bytes == actual and len(op.tiles)==g*g and actual < cap < low
        summary=dict(seed=seed,unknowns=n,groups=g,tile=tile,sampled=r['samples'],hard_cap_bytes=cap,
            operator_expected=r['operator_bytes'],upper=r['operator_allowance_bytes'],heuristic_low=low,
            true_retained=op.bytes,assembled_tiles=len(op.tiles),compressed=op.compressed,
            positive_definite_by='block diagonal dominance, diagonal 17 I, each off-diagonal 0 or I',
            bands=r['bands'])
        print(json.dumps(summary,indent=2));(D/'cap_counterexample.json').write_text(json.dumps(summary,indent=2)); break
    else: raise ValueError('No example found')
