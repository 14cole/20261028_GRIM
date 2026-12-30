"""96 × 8 inch target. Lengthen the cylinder and ogive and mesh both independently."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'R5'),str(HERE.parent/'R6')]
import vehicle as g
factor=.1016/.024
original_exterior=g.exterior
original_seams=g.seams
original_junction=g.junction

def radius(z):
    z=np.asarray(z)
    r=.1016
    rn=.6096
    rho=(rn**2+r**2)/(2*r)
    return np.where(z<=.254,(.016+.008*z/.254)*factor,np.where(z<1.8288,r,
        np.maximum(0.,r+np.sqrt(np.maximum(0.,rho**2-(z-1.8288)**2))-rho)))

def profile(n):
    z=np.r_[np.linspace(0,.254,5*n+1),np.linspace(.254,1.8288,31*n+1)[1:],np.linspace(1.8288,2.4384,12*n+1)[1:]]
    r=radius(z)
    r[-1]=0.
    disk=np.linspace(0,.016*factor,round(4*n/3)+1)[:-1]
    return np.column_stack([np.r_[disk,r],np.r_[disk*0,z]])

def exterior(key,n,flip=False,**opts):
    # The base fixture constructs the triangular root belt in 24 mm radius units.
    # Build the entire shape in that frame to preserve exact shared vertices.
    rescale=lambda z:radius(z*factor)/factor
    g.profile,g.skin=lambda j:profile(j)/factor,rescale
    try:
        t=original_exterior(key,n,flip,**opts)
    finally:g.profile,g.skin=profile,radius
    return t*factor

def configure():
    g.THETA=np.pi/96
    g.TIP_MM=5/factor
    g.CASES['full']=(4,[(12+90*i,18,4,22,0) for i in range(4)])
    g.circ=lambda n:16*n
    g.profile,g.skin,g.exterior=profile,radius,exterior
    g.seams=lambda n,p:tuple(factor*i for i in original_seams(n,p))

if __name__=='__main__':
    configure()
    import sectors
    n,f,M=map(int,sys.argv[2:5])
    flip='flip' in sys.argv
    mult=2 if 'double' in sys.argv else 1
    data=sectors.solve4('full',n,f,M,flip=flip,mult=mult)
    np.savez_compressed(HERE/(f'full_{n}_{f}_{M}'+('_flip' if flip else '')+('_double' if mult==2 else '')+'.npz'),**data)
