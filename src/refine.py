"""Polarization ablations and fit-seed variations in the research tree."""
import sys
from unittest.mock import patch
import probe,transfer,model
from audit import grid
from ghost_backend.compressed.hmatrix import HMatrixOperator
def run(case,n,seed,mode):
    angles=probe.inputs(n) if case in ('grain','dual') else grid(case)
    init=HMatrixOperator.__init__
    def reset(self,*args,**kwargs):
        if seed:kwargs['seed']=seed
        return init(self,*args,**kwargs)
    with patch.object(HMatrixOperator,'__init__',reset):
        probe.experiment(n,case,*angles,mode,'refine',stem='s'+str(seed))
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
