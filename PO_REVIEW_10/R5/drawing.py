"""Prospective third drawing. Parameters fixed before any field is calculated."""
import sys,inspect,os
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
SPECS=(7.25,16.,18.,46.,-1.75,6.)
def change(ds):
    g=ds.geo
    a,h,p,q,s,t=SPECS
    g.CASES['full']=(4,[(a+90*i,h,p,q,s) for i in range(4)])
    g.TIP_MM=t/ds.long.factor

def tab(mode):
    sys.path[:0]=[str(REPO/'PO_REVIEW_8/R4'),str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST')]
    from ghost_backend.twod.assembly.native import phase
    import fast
    import po
    change(fast.ds)
    po.long.HERE=HERE
    exec(inspect.getsource(po.run).replace('[3.,5.,10.]','[3.,5.]'),vars(po))
    po.run(3,mode)

def setup_whole():
    sys.path.insert(0,str(REPO/'PO_REVIEW_9/R1'))
    import whole,mesh
    source=inspect.getsource(mesh.make)
    old='(12.,.018,.004,.022,0.,.005)'
    a,h,p,q,s,t=SPECS
    new=repr((a,h/1000,p/1000,q/1000,s/1000,t/1000))
    assert source.count(old)==1
    exec(source.replace(old,new),vars(mesh))
    whole.make=mesh.make
    return whole

def whole(path,f,grid):
    whole=setup_whole()
    whole.library(path)
    n,M,order={'C':(20,96,(2,4,6)),'D':(24,96,(2,4,6)),
               'order':(20,96,(3,5,8)),'angle':(20,192,(2,4,6))}[grid]
    v=whole.calc(n,M,f,'C',order)
    np.savez_compressed(HERE/f'ref_{f}_{grid}.npz',**v)

if __name__=='__main__':
    mode=sys.argv[2]
    if mode in ('po','option'):tab(mode)
    elif mode=='whole':whole(sys.argv[1],int(sys.argv[3]),sys.argv[4])
    else:
        from importlib.util import spec_from_file_location,module_from_spec
        spec=spec_from_file_location('trial',HERE.parent/'R1/solver.py')
        trial=module_from_spec(spec)
        spec.loader.exec_module(trial)
        n,p,M=(4,8,16) if mode=='reduced' else (5,12,24)
        trial.trial('C',int(sys.argv[3]),n,p,M,'direct' if mode=='direct' else 'compact',HERE,modify=change)
