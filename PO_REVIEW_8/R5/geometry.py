"""Concentric metal spheres and coaxial test pieces, dimensions in meters."""
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
AZ=np.arange(0.,360.,5.)
THETA=np.arange(0.,181.,5.)
C=.299792458
D=(3.2-.09j,1.+0j)
M=(5.6-1.2j,1.7-.36j)
AIR=(1.+0j,1.+0j)
STACKS={'DM':[(.017,D),(.018,M)],'MD':[(.017,M),(.018,D)],
        'airM':[(.017,AIR),(.018,M)],'single':[(.018,M)]}
CORE=.015
FS=[3,6,10]
def layer_text(stack,n):
    s='title: concentric shells\n'
    for idx,r in enumerate([CORE]+[r for r,m in stack]):
        theta=np.linspace(0.,np.pi,n+1)
        pos=r*np.stack([np.sin(theta),np.cos(theta)],axis=1)
        pos[[0,-1],0]=0.
        t,i,j=(4,1,0) if idx==0 else ((3,idx,0) if idx==len(stack) else (5,idx+1,idx))
        s+=f'segment: interface{idx} {t}\nproperties: {t} 1 0 {i} {j}\n'
        for a,b in zip(pos[:-1],pos[1:]):
            s+=' '.join(f'{x:.16g}' for x in [*a,*b])+'\n'
    s+='IBCS_Resistances:\nDielectrics:\n'
    for j,(_,(e,m)) in enumerate(stack,1):
        s+=f'{j} {e.real} {e.imag} {m.real} {m.imag}\n'
    return s
def db(a):
    return 10*np.log10(4*np.pi*abs(a)**2)
def sweep(b):
    # Axis +x, look in xy. VV is perpendicular to the meridian.
    assert b.shape==(len(THETA),2)
    return b[np.minimum(AZ,360-AZ).astype(int)//5,::-1]
