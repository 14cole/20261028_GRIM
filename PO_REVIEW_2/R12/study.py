"""Fixed six-run workload shared by R12 and R13. SI units throughout."""
import os
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from GRIM_Backend.tests.test_assembly_features import box,write_stl
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1
COATS=[ROOT/'GRIM_Backend/po/example'/f'{c}_100mil.csv' for c in ['magnetic','dielectric']]
FREQ=np.linspace(1,10,50)
AZ=np.arange(360)
EL=np.array([0,10,20,30])
def fixtures(folder):
    for name,taper,offset in [('rectangular',1.,0.),('tapered',.55,0.),('swept',.55,-.045)]:
        t=box((.105,.18,.005))
        tip=t[:,:,0]>0
        t[:,:,1][tip]=t[:,:,1][tip]*taper+offset
        path=folder/(name+'.stl')
        write_stl(path,t)
        for coat in COATS:
            yield path,coat
