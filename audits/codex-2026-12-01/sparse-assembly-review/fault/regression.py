"""A fast sampled-row gate contract on a known operator, including a held-out control."""
from pathlib import Path
import os,sys
import numpy as np

sys.path.insert(0,str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'))
from ghost_backend.compressed.hmatrix import HMatrixOperator, HMatrixRejected, OPERATOR_ERROR_LIMIT

class KnownOperator:
    def __init__(self,n):
        self.n=n
        x=np.arange(n)/n
        self.left=(1+x*.25)*np.exp(3j*x)
        self.right=(.9+x*.1)*np.exp(-2j*x)/n
    def get_with_error(self,rows,cols):
        a=self.left[rows,None]*self.right[None,cols]+np.equal.outer(rows,cols)
        return a,np.zeros(a.shape)

def trial(sampled):
    n=512
    target=KnownOperator(n)
    x=np.arange(n)/n
    op=HMatrixOperator(target,np.column_stack((x,.02*np.sin(6*x))),leaf=64)
    assert op.evidence['sampled_row_error'] < OPERATOR_ERROR_LIMIT
    block=max(op.far,key=lambda b:(b.stop-b.start)*len(b.columns))
    indices=np.arange(block.start,block.stop)
    choices=indices[np.isin(indices,op.sample_rows)==sampled]
    assert len(choices)
    i=choices[len(choices)//2]
    block.u[i-block.start]*=2
    cols=np.arange(n)
    physical_row=op.order[i]
    exact=target.get_with_error([physical_row],op.order)[0][0]
    actual=op._get_positions(np.array([i]),cols)[0]
    measured=float(np.linalg.norm(actual-exact,ord=1)/np.linalg.norm(exact,ord=1))
    assert measured>1e-3
    op._norms()
    try:
        op._validate()
    except HMatrixRejected:
        return 'rejected',measured
    # Permit later strengthened validation to catch the held-out control too.
    # A sampled error rate is evidence only about the rows actually inspected.
    assert not sampled
    assert op.scaled_sampled_row_error<=OPERATOR_ERROR_LIMIT
    return 'passed sampled check',measured

if __name__=='__main__':
    outcome,e=trial(True);assert outcome=='rejected'
    print('Sampled control',outcome,'exact row error',e)
    print('Held-out control',*trial(False))
