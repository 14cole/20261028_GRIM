"""Unchanged interior test on the conical hull and F871 integration rule."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'R5'))
import build,test
def geometry():
    p,i=build.geometry(56,True)
    mask=p[...,2]>1.8288
    xyz=p[mask]
    r=np.linalg.norm(xyz[:,:2],axis=1)
    scale=(2.4384-xyz[:,2])/6
    xyz[:,:2]*=(scale/np.where(r==0,1.,r))[:,None]
    # Match the exact R3 cone radii before the final trigonometric rotation.
    import mesh
    line=mesh.profile(56)[0]
    aft=mesh.profile(32)[0]
    line=np.concatenate([aft[aft[:,1]<=.254],line[line[:,1]>.254]])
    use=line[:,1]>1.8288
    line[use,0]=(2.4384-line[use,1])/6
    line[-1,0]=0.
    w,j=mesh.strip(line,96,10.125)
    np.testing.assert_allclose(w[mask],xyz,atol=1.e-15,rtol=0)
    np.testing.assert_array_equal(p[~mask],w[~mask])
    np.testing.assert_array_equal(i,j)
    z=np.load(HERE.parent/'R3/A_F871.npz')
    np.testing.assert_array_equal(z['meridian'],w[0,:,[0,3]])
    return w,j
def probes():
    p=test.probes()
    fractions=np.repeat([.59,.78,.47],[8,16,31])
    mask=p[:,2]>1.8288
    t=np.deg2rad(12.)
    r=fractions[mask]*(2.4384-p[mask,2])/6
    p[mask,:2]=np.outer(r,[np.cos(t),np.sin(t)])
    return p
def base():
    return np.load(HERE.parent/'R3/A_F871.npz')['bare_modes'][:,:3]
if __name__=='__main__':
    out=Path(sys.argv[1])
    if sys.argv[2]=='build':build.build(out,'cone',10000.,geometry(),(2,4,6))
    else:test.run(out,'cone',geometry(),probes(),base(),HERE)
