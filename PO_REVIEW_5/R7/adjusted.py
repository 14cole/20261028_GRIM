"""Compare a one-fin sheet whose outer tip lies on the finite tip plane."""
from pathlib import Path
import sys,time
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'R1'),str(HERE.parents[1]/'PO_REVIEW_4/R2')]
import geometry as solid
import fixtures as sheet
import direct

n,f=map(int,sys.argv[2:4])
case=sheet.CASES['one']
shift_mm=1.e3*solid.R*(1-np.cos(solid.ANGLE))
sheet.CASES['one']=(*case[:2],case[2]-shift_mm,*case[3:])
# Nominal and compensated meshes have identical topology and root and tip z.
assert round(case[2]*n/10)==round((case[2]-shift_mm)*n/10)
t=sheet.plates('one',n)
np.testing.assert_allclose(t[:,:,0].max(),solid.R*np.cos(solid.ANGLE)+case[2]*.001,atol=1.e-13)
tic=time.process_time()
result=direct.solve('one',n,f)
np.savez_compressed(HERE/f'adjusted_{n}_{f}.npz',**result,cpu_s=time.process_time()-tic,shift_mm=shift_mm)
