"""Full vehicle with a straight cone in place of the tangent ogive."""
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_13/R5'))
import drawing as b
from drawing import stream,mesh,geometry,oracle,whole
base_skin=mesh.skin
base_profile=mesh.profile

def cone(z):
    return np.where(z>1.8288,(2.4384-z)/6,base_skin(z))

def profile(n,compact=False):
    p,lo=base_profile(n,compact)
    if compact:
        # Close the truncated tail with a deliberately coarse two-cell cone.
        p=np.vstack([p[:-1],[[.0508,.3048],[0.,.3556]]])
    return p,lo

def make(case,n,s,t,compact):
    build={'A':stream.make,'B':b.make}[case]
    old=build(n,s,t,compact)
    with patch.object(mesh,'skin',cone),patch.object(mesh,'profile',profile):
        new=build(n,s,t,compact)
    for j in ((2,3) if compact else (2,3,4)):np.testing.assert_array_equal(old[j],new[j])
    w=new[0]
    if not compact:
        np.testing.assert_array_equal(old[1],new[1])
        np.testing.assert_array_equal(old[0][:,:-224],w[:,:-224])
        np.testing.assert_array_equal(old[0][...,2],w[...,2])
        v=w[:,-224:]
        np.testing.assert_allclose(np.linalg.norm(v[...,:2],axis=-1),(2.4384-v[...,2])/6,atol=1.e-15,rtol=0)
        assert w.shape==(96,871,4,3) and abs(v[...,2].min()-1.8288)<1.e-14
    return new

def run(path,case,grid):
    n,s,t,compact={'F871':(32,16,56,False),'S24':(32,24,56,False),'compact':(2,2,2,True)}[grid]
    model=make(case,n,s,t,compact)
    p,i,ids,mapped,stats={'A':geometry.physical,'B':b.physical}[case](model)
    print(case,stats,flush=True)
    with patch.object(mesh,'skin',cone),patch.object(mesh,'profile',profile),patch.object(mesh,'make',b.swept if case=='B' else mesh.make):
        d=stream.run(path,n,s,t,compact=compact)
    d.update(case=case,grid=grid,meridian=model[0][0,:,[0,3]],nose='cone')
    np.testing.assert_array_equal(ids,d['root_ids'])
    if compact:
        directions,bases=whole.looks(d['az'],d['el'])
        k=2*np.pi*10/.299792458
        total,x,ad,asym=oracle.direct(p,i,k,d['rule'],directions,bases)
        phys=x[abs(mapped)-1]*np.sign(mapped)[:,:,None]
        roots=np.fft.fft(phys,axis=0)
        w=model[0].reshape(-1,4,3)
        wi,_,_=geometry.incidence(w)
        bare,_,bd,bsym=oracle.direct(w,wi,k,d['rule'],directions,bases)
        d.update(direct_total=total,direct_bare=bare,direct_roots=roots[:,:,:108],
                 direct_diag=np.array([ad,bd]),direct_symmetry=np.array([asym,bsym]))
        b.direct_check(d)
    np.savez_compressed(HERE/(case+'_'+grid+'.npz'),**d)

if __name__=='__main__':run(*sys.argv[1:])
