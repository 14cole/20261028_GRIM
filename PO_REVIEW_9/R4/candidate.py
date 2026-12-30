"""Run the prior connected method on the round-eight swept shape at 3 GHz."""
from pathlib import Path
import os,sys,inspect
HERE=Path(__file__).resolve().parent
R8=HERE.parents[1]/'PO_REVIEW_8'
sys.path[:0]=[str(R8/'R4'),str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST')]
mode=sys.argv[2]
if mode in ('po','option'):
    from ghost_backend.twod.assembly.native import phase
import fast
if mode in ('po','option'):
    import po
    po.long.HERE=HERE
    exec(inspect.getsource(po.run).replace('[3.,5.,10.]','[3.]'),vars(po))
g=fast.ds.geo
g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
g.TIP_MM=4/fast.ds.long.factor
fast.HERE=fast.fixed.HERE=HERE
if mode in ('po','option'):
    po.run(3,mode)
elif mode=='reduced':
    fast.run('full',4,3)
elif mode=='std':
    fast.fixed.solve(5,3,12,mode)
else:raise ValueError(mode)
