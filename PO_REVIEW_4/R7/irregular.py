"""Independent held-out run. Load the same R2 solver with new geometry in this process only."""
from pathlib import Path
import sys
import numpy as np
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'R2'))
import fixtures as fx
import direct
import coupled
fx.CASES['three']=(3,0,20,0,20,-15,-4)
old=fx.geom
def irregular(key,n):
    _,span,root,tip=old(key,n)
    return np.radians([0.,90.,210.]),span,root,tip
fx.geom=coupled.geom=irregular
fx.R=coupled.R=.030
for job in sys.argv[2:]:
    what,n,f,*extra=job.split('/')
    n,f=int(n),int(f)
    if what=='direct':
        res=direct.solve('three',n,f,'flip' in extra)
    elif what=='hybrid':
        res=coupled.run('three',n,f,2*n,64,0,False,True,False)
    elif what=='check':
        res=coupled.run('three',n,f,4*n,48,0,True,True,True)
    else:
        raise ValueError(job)
    np.savez_compressed(base/(job.replace('/','_')+'.npz'),**res)
