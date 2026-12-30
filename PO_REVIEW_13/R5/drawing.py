"""Run the Round 12 streamed solver on the second fin geometry with a direct replay."""
from pathlib import Path
from unittest.mock import patch
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
R12=HERE.parents[1]/'PO_REVIEW_12'
sys.path.insert(0,str(R12/'R1'))
import stream,geometry,oracle
from stream import mesh,whole

# Insert drawing B in both calls to mesh.make in stream.make, leaving the
# independent fixed-aft and forward-meridian checks active.
build=mesh.make
def swept(n,M,default,compact=False,radial=0):
    assert default is False
    return build(n,M,True,compact=compact,radial=radial)

def rotation(deg):
    c,s=np.cos(np.deg2rad(deg)),np.sin(np.deg2rad(deg))
    return np.array([[c,s,0],[-s,c,0],[0,0,1]])

def physical(model):
    wall,index,arm,ie,touch,meta=model
    n=int(meta['n'])
    f=int(meta['fin_panels_per_arm'])
    # Identify the actual tip faces before any change of coordinates.
    tip=arm[f-n:f]@rotation(-19.)
    np.testing.assert_allclose(tip[:,:,0],mesh.skin(.127)*np.cos(np.pi/96)+.022*.1016/.024,
        atol=2.e-15,rtol=0)
    np.testing.assert_allclose([tip[:,:,1].min(),tip[:,:,1].max()],
        .00125*.1016/.024+np.array([-.002,.002]),atol=2.e-15,rtol=0)
    np.testing.assert_allclose([tip[:,:,2].min(),tip[:,:,2].max()],[.0127,.1143],atol=2.e-15,rtol=0)
    # The R12 topology checker expects footprints at 12 degrees, so use
    # its rigid frame only for the checks and the incidence map.
    audit=(wall@rotation(-7.),index,arm@rotation(-7.),ie,touch,meta)
    q,ix,ids,mapped,stats=geometry.physical(audit)
    assert stats['trace_edges']==8*(n+1)
    # Restore the original B coordinates for the dense check.
    q=q@rotation(7.)
    return q,ix,ids,mapped,stats

def make(n=32,s=16,t=56,compact=False):
    with patch.object(mesh,'make',swept):
        model=stream.make(n,s,t,compact)
    # Confirm fin dimensions and connectivity against the R9 drawing.
    z=build(n,96,True,compact=compact,radial=s)
    for k in [2,3]:np.testing.assert_array_equal(model[k],z[k])
    return model

def run(path,n=32,s=16,t=56,compact=False,rule=(2,4,6)):
    model=make(n,s,t,compact)
    p,i,ids,mapped,stats=physical(model)
    print('drawing B',stats,flush=True)
    with patch.object(mesh,'make',swept):
        d=stream.run(path,n,s,t,compact=compact,rule=rule)
    d['case']='swept'
    np.testing.assert_array_equal(ids,d['root_ids'])
    if compact:
        directions,bases=whole.looks(d['az'],d['el'])
        k=2*np.pi*10/.299792458
        total,x,ad,asym=oracle.direct(p,i,k,rule,directions,bases)
        phys=x[abs(mapped)-1]*np.sign(mapped)[:,:,None]
        roots=np.fft.fft(phys,axis=0)
        w=model[0].reshape(-1,4,3)
        wi,_,_=geometry.incidence(w)
        bare,_,bd,bsym=oracle.direct(w,wi,k,rule,directions,bases)
        d.update(direct_total=total,direct_bare=bare,direct_roots=roots[:,:,:108],
                 direct_diag=np.array([ad,bd]),direct_symmetry=np.array([asym,bsym]))
        direct_check(d)
    return d

def direct_check(d):
    for field,ref in [('amp','direct_total'),('bare','direct_bare'),('roots','direct_roots')]:
        err=whole.relative(d[field],d[ref])
        print('compact',field,'relative error',err,flush=True)
        assert err<1.e-9
    assert d['direct_diag'][:,1].max()<1.e-9 and d['direct_symmetry'].max()<1.e-9

if __name__=='__main__':
    path,name=sys.argv[1:]
    if name=='compact':data=run(path,2,2,2,compact=True)
    elif name=='F871':data=run(path)
    elif name=='S24':data=run(path,s=24)
    elif name=='H871':data=run(path,rule=(3,5,8))
    else:raise ValueError(name)
    np.savez_compressed(HERE/(name+'.npz'),**data)
