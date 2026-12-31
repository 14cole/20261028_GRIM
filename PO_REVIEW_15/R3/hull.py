"""Full PEC vehicle with cylinder in place of the original aft taper."""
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

def tube(z):
    return np.where(np.asarray(z)<=.254,.1016,base_skin(z))

def profile(n,compact=False):
    p,lo=base_profile(n,compact)
    # Enlarge the closing disk while preserving the edge count and root indices.
    disk=(p[:,1]==0)&(p[:,0]<.1016)
    p[disk,0]*=1.5
    return p,lo

def make(case,n,s,t,compact):
    build={'A':stream.make,'B':b.make}[case]
    old=build(n,s,t,compact)
    with patch.object(mesh,'skin',tube),patch.object(mesh,'profile',profile):
        new=build(n,s,t,compact)
    for j in (1,3,4):np.testing.assert_array_equal(old[j],new[j])
    w=new[0]
    np.testing.assert_array_equal(old[0][...,2],w[...,2])
    np.testing.assert_array_equal(old[2][...,2],new[2][...,2])
    r=np.linalg.norm(w[...,:2],axis=-1)
    z=w[...,2]
    if not compact:
        np.testing.assert_array_equal(old[0][z>.254],w[z>.254])
        np.testing.assert_allclose(r[(z>0)&(z<=1.8288)],.1016,atol=1.e-15,rtol=0)
        assert w.shape==(96,871,4,3)
    np.testing.assert_allclose(r[z==0],1.5*np.linalg.norm(old[0][z==0][:,:2],axis=-1),atol=1.e-15,rtol=0)
    f=new[-1]['fin_panels_per_arm']
    tip=new[2][f-n:f]@b.rotation(-12 if case=='A' else -19)
    np.testing.assert_allclose(tip[:,:,0],.1016*np.cos(np.pi/96)+(.018 if case=='A' else .022)*.1016/.024,atol=1.e-15,rtol=0)
    return new

def physical(case,model):
    with patch.object(mesh,'skin',tube):
        return {'A':geometry.physical,'B':b.physical}[case](model)

def run(path,case,grid):
    n,s,t,compact={'F871':(32,16,56,False),'S24':(32,24,56,False),'compact':(2,2,2,True)}[grid]
    model=make(case,n,s,t,compact)
    p,i,ids,mapped,stats=physical(case,model)
    print(case,stats,flush=True)
    with patch.object(mesh,'skin',tube),patch.object(mesh,'profile',profile),patch.object(mesh,'make',b.swept if case=='B' else mesh.make):
        d=stream.run(path,n,s,t,compact=compact)
    d.update(case=case,grid=grid,meridian=model[0][0,:,[0,3]],nose='ogive',aft='cylinder')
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
