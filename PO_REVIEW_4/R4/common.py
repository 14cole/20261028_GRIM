"""Shared dimensions and angle conventions for the annular fin control."""
import csv
from pathlib import Path
import os
for name in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[name]="1"
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CASES={'center':(0,34),'offset':(10,29)}
FREQ=(3,5)
POLS=('VV','HH')
EL=np.arange(-90,91,2.5)
AZ=np.arange(5.,360.,5.)
AZ_CUT_EL=25.
LOOKS=np.r_[np.c_[np.zeros(len(EL)),EL],np.c_[AZ,np.full(len(AZ),AZ_CUT_EL)]]
IDX=((LOOKS[:,1]+90)/2.5).astype(int)
assert np.array_equal(EL[IDX],LOOKS[:,1])

def path(case,fin=True,piece=60):
    h,r=CASES[case]
    top,bot=(30,-30) if piece==60 else (h+piece/2,h-piece/2)
    assert -30<=bot<h-5<h+5<top<=30
    root=[(20,h+5),(20,h-5)]
    if fin:root[1:1]=[(r,h+5),(r,h-5)]
    return .001*np.array([(0,top),(20,top),*root,(20,bot),(0,bot)])

def mesh(p,step,n=1):
    count=np.ceil(np.linalg.norm(np.diff(p,axis=0),axis=1)/step-1.e-10).astype(int)*n
    return np.concatenate([np.linspace(a,b,k,endpoint=False) for a,b,k in zip(p,p[1:],count)]+[p[-1:]])

def db(x):
    return 10*np.log10(4*np.pi*np.abs(x)**2+1.e-100)

def write(file,rows):
    with (HERE/file).open('w') as o:
        w=csv.DictWriter(o,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
