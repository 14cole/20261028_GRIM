"""Compare complex, outward, integrated fin-to-wall fluxes on unlike grids."""
from pathlib import Path
import sys
from contextlib import nullcontext
import numpy as np
HERE=Path(__file__).resolve().parent
R15=HERE.parents[1]/'PO_REVIEW_15'
sys.path.insert(0,str(R15/'R2'))
import model
from model import mesh
CHORD=.1524
Z0=.0508
R=.1016
def shape(z,half):
    return R*(5+z/.254)/6 if half else R*(2+z/.254)/3
def quadlines(m,ids):
    arm,ix=m[2][-66:],m[3][-66:]
    row,col=np.nonzero(ix)
    assert len(row)==66 and (ix[row,col]<0).all()
    order=np.argsort(abs(ix[row,col]))
    np.testing.assert_array_equal(abs(ix[row,col])[order]-1,ids)
    ends=np.array([[0,3],[1,2],[0,1],[3,2]])[col]
    line=arm[row[:,None],ends][order]
    return np.concatenate([mesh.rotate(line,j) for j in range(4)])
def controls(case,half):
    if half:
        sys.path.insert(0,str(HERE.parent/'R3'))
        from half import half_slope
        region=half_slope()
    else:region=nullcontext()
    out={}
    with region:
        for tag,name in zip(['F871','S24'],['standard','fine'] if case=='A' else ['swept','fineB']):
            path=HERE.parent/'R3'/(case+'_'+tag+'.npz') if half else R15/'R5'/(name+'.npz')
            z=np.load(path)
            m=model.vehicle(name)
            x=quadlines(m,z['root_ids'])
            if tag=='F871':xyz=x
            else:np.testing.assert_array_equal(xyz,x)
            for j,k in [(0,tag),(2,'fit_'+tag)]:
                out[k]=(z['amp'][j],z['roots'][j].reshape(264,108))
    return xyz,out

def maps(xyz,case,half,nbin,triangle):
    """Rows per fin: two generatrices, then the short ends at each z."""
    ang=np.deg2rad(12 if case=='A' else 19)
    # Assign segments to arms by midpoint in the same global frame.
    h=xyz.mean(1)
    j=np.rint((np.arctan2(h[:,1],h[:,0])-ang)/(np.pi/2)).astype(int)%4
    r=np.linalg.norm(xyz[:,:,:2],axis=-1)
    np.testing.assert_allclose(r,shape(xyz[:,:,2],half),atol=2.e-10,rtol=0)
    theta=ang+j*np.pi/2
    offset=np.arctan2(xyz[:,:,1],xyz[:,:,0])-theta[:,None]
    offset=np.angle(np.exp(1j*offset))
    assert abs(offset).max()<np.pi/96+1.e-9
    lo,hi=np.sort((xyz[:,:,2]-Z0)/CHORD,axis=1).T
    along=hi-lo>.001
    np.testing.assert_allclose(abs(offset[along]),np.pi/96,atol=1.e-9,rtol=0)
    np.testing.assert_allclose((hi-lo)[along],1/(18 if triangle else 32),atol=1.e-9,rtol=0)
    end=~along
    np.testing.assert_allclose(lo[end],lo[end].round(),atol=1.e-9,rtol=0)
    np.testing.assert_allclose(abs(np.diff(offset[end],axis=1)),np.pi/(144 if triangle else 48),atol=1.e-9,rtol=0)
    assert sum(end)==(24 if triangle else 8)
    q=np.zeros((4,2*nbin+2,len(xyz)))
    breaks=np.linspace(0.,1.,nbin+1)
    side=(offset.mean(1)>0).astype(int)
    for i in range(len(xyz)):
        if end[i]:
            q[j[i],2*nbin+int(round(lo[i])),i]=1.
        else:
            length=np.maximum(0.,np.minimum(breaks[1:],hi[i])-np.maximum(breaks[:-1],lo[i]))
            q[j[i],side[i]*nbin:(side[i]+1)*nbin,i]=length/(hi[i]-lo[i])
    np.testing.assert_allclose(q.sum((0,1)),1.,atol=3.e-9,rtol=0)
    np.testing.assert_allclose(q.sum(2)[:,:2*nbin],(18 if triangle else 32)/nbin,rtol=0,atol=1.e-8)
    np.testing.assert_allclose(q.sum(2)[:,2*nbin:],3 if triangle else 1,rtol=0,atol=1.e-9)
    if nbin==2:np.testing.assert_allclose(q,q.round(),atol=1.e-8,rtol=0)
    return q.reshape(-1,len(xyz))

def operators(root_xyz,case,half):
    qxyz,ref=controls(case,half)
    out={}
    for n in [2,18]:
        T=maps(root_xyz,case,half,n,True)
        W=maps(qxyz,case,half,n,False)
        out[n]=(T,{k:W@r for k,(a,r) in ref.items()})
    return {k:a for k,(a,r) in ref.items()},out
def norm(x):return np.linalg.norm(x,axis=0)
def relative(u,v):return norm(u-v)/norm(v)
def repeat(v):return np.tile(v.reshape(-1),4)
def measures(root,ops):
    d={}
    for n,(T,r) in ops.items():
        u=T@root.reshape(168,108)
        for k,v in r.items():
            d[k+'_r'+str(n)]=repeat(relative(u,v))
            d[k+'_inphase'+str(n)]=repeat(np.sum(u*v.conj(),axis=0).real/(norm(u)*norm(v)))
        d['plain_span_r'+str(n)]=repeat(relative(r['S24'],r['F871']))
        d['fit_span_r'+str(n)]=repeat(relative(r['fit_S24'],r['fit_F871']))
        d['fit_shift_r'+str(n)]=repeat(relative(r['fit_F871'],r['F871']))
    return d
