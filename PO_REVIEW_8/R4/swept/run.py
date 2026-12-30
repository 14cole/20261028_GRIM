"""Prospective transfer test on a different fixed, full-size vehicle."""
from pathlib import Path
import sys,inspect
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import os
if sys.argv[2] in ("po","option"):
    sys.path.insert(0,str(Path(os.environ["GRIM_ROOT"])/"tools/GHOST"))
    from ghost_backend.twod.assembly.native import phase
import fast
g=fast.ds.geo
if sys.argv[2] in ('po','option'):
    import po
    po.long.HERE=HERE
    src=inspect.getsource(po.run).replace('[3.,5.,10.]','[5.]')
    exec(src,vars(po))
g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
g.TIP_MM=4/fast.ds.long.factor
tag=sys.argv[2]
fast.fixed.HERE=HERE
if tag in ('po','option'):
    po.run(3,tag)
elif tag=='trial':
    fast.HERE=HERE
    fast.run('full',4,5)
else:
    fast.fixed.solve(int(sys.argv[3]),5,12,tag)
