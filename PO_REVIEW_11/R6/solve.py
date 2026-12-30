"""Smooth controls for the two 1 MHz offsets in R3."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
f=float(sys.argv[1])
if len(sys.argv)==2:
    sys.path.insert(0,str(HERE.parent/'R2'))
    import control as q
    line=q.smooth.profile(f,8)
    out=q.diagnostic(line,f,8,'cfie')
    np.savez_compressed(HERE/f'cfie_{f:g}.npz',profile=line,GHz=f,**out)
else:
    sys.path.insert(0,str(HERE.parent/'R1'))
    import magnetic as q
    result=q.solve(sys.argv[2],'hull',f,8,.82*f/10,12,m=32)
    np.savez_compressed(HERE/f'mfie_{f:g}.npz',**result)
