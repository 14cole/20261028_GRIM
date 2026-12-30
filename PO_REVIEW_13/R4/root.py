"""Change only the thickness subdivision and the two adjacent skin cells."""
from pathlib import Path
from unittest.mock import patch
import sys,time
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_12/R1'))
import stream,geometry,oracle
from stream import mesh,whole

def split(q,axis):
    # Split along u (0) or v (1) without moving any point off the bilinear face.
    if axis==1:q=q[[0,3,2,1]]
    edge=q[[0,3]][None]+np.linspace(0,1,4)[:,None,None]*(q[[1,2]]-q[[0,3]])[None]
    out=np.stack([edge[:-1,0],edge[1:,0],edge[1:,1],edge[:-1,1]],axis=1)
    return out if axis==0 else out[:,[0,3,2,1]]

def collar(q,side):
    # A 1-to-3 transition on the flat wall panel of the polygonal frustum.
    # x=0 is its outer edge. x=1 touches the fin. y runs across the thickness.
    if side:q=q[[3,2,1,0]]
    def pt(x,y):
        return (1-x)*((1-y)*q[0]+y*q[1])+x*((1-y)*q[3]+y*q[2])
    a,b,c,d=q
    l,r=pt(.5,1/3),pt(.5,2/3)
    g,h=pt(1.,1/3),pt(1.,2/3)
    return np.array([[a,b,r,l],[b,c,h,r],[l,r,h,g],[a,l,g,d]])

def model(compact=False):
    n,s,t=(2,2,2) if compact else (32,16,56)
    original=stream.make(n,s,t,compact)
    p,idx,arm,ie,touched,old=original
    M,L=p.shape[:2]
    count=old['fin_panels_per_arm']
    lo=mesh.profile(n,compact)[1]
    hi=lo+n
    end=2*n*s
    assert count==end+2*s+n
    patches=np.vstack([collar(p[0,lo-1],0),collar(p[0,hi],1)])
    faces=np.vstack([arm[:end],*[split(q,int(j<2*s)) for j,q in enumerate(arm[end:count])]])
    assert len(faces)==end+3*(2*s+n)
    a,b=lo-1,hi+1
    neighbor=np.concatenate([p[-1,a:b],p[1,a:b],p[0,[a-1,b]]])
    q,j,K,tr=mesh.connect(np.concatenate([faces,patches]),neighbor)
    touch=np.unique(np.abs(idx[0,a:b]))-1
    assert len(touch)==3*(n+2)+1 and tr==2*n+6
    panels=M*L+4*(len(faces)+8-(n+2))
    N=M*(2*L-1)+4*(K-len(touch))
    assert N==2*panels-M
    # Physical roots between fins and skin have the same count as the edges
    # on the exterior of the enlarged opening, but they are different edges.
    roots=np.intersect1d(abs(j[:len(faces)]),abs(j[len(faces):]))-1
    assert len(roots)==2*n+6 and min(roots)>=0
    meta=dict(old,panels=panels,unknowns=N,fin_panels_per_arm=len(faces),root_edges=4*tr,
              collar_panels=8,thickness_cells=3,lo=a,hi=b)
    return (p,idx,q,j,touch,meta),roots

def physical(m,roots):
    p,idx,q,j,touch,meta=m
    n=meta['fin_panels_per_arm']
    M,L=p.shape[:2]
    h=2*L-1
    keep=np.ones((M,L),bool)
    keep[::24,meta['lo']:meta['hi']]=False
    out=[p[keep]]
    kills=np.unique(abs(idx[~keep]))
    np.testing.assert_array_equal(kills,np.sort(np.concatenate([touch+1+k*M*h//4 for k in range(4)])))
    t=np.where(np.isin(abs(idx),kills),0,idx)
    signs=[]
    K=np.max(abs(j))
    for k in range(4):
        r=k*24
        a,b=meta['lo'],meta['hi']
        ii=np.r_[np.full(b-a,(r-1)%M),np.full(b-a,r+1),r,r]
        jj=np.r_[a:b,a:b,a-1,b]
        x=mesh.rotate(q,k)
        y=j+np.sign(j)*(M*h+k*K)
        np.testing.assert_allclose(x[n+8:],p[ii,jj],atol=2.e-15,rtol=0)
        assert ((t[ii,jj]==0)&(y[n+8:]!=0)).sum()==len(ii)
        t[ii,jj]+=y[n+8:]
        out.append(x[:n+8])
        signs.append(y[:n+8])
    surface=np.concatenate(out)
    ix,pairs,nv=geometry.incidence(surface)
    agreed=np.concatenate([t[keep],*signs])
    np.testing.assert_array_equal(agreed==0,ix==0)
    A,B=agreed.ravel()[pairs].T
    assert np.all(A==-B) and len(np.unique(abs(A)))==len(pairs)==meta['unknowns']
    assert len(surface)==meta['panels']
    physical_ids=[]
    for k in range(4):
        flux=M*h+K*k+roots+1
        pos=np.argsort(abs(A))[np.searchsorted(np.sort(abs(A)),flux)]
        np.testing.assert_array_equal(abs(A[pos]),flux)
        physical_ids.append((pos+1)*np.sign(A[pos]))
    return surface,ix,np.array(physical_ids),nv

def calculate(folder,compact):
    m,roots=model(compact)
    p,idx,q,j,touch,meta=m
    surface,ix,physical_ids,nv=physical(m,roots)
    old=stream.build_cross
    def cross(file,arm,ie,wall,ii,*args,**kw):
        # The two original collar panels overlap their replacements. Their
        # four traces are constrained to zero. Omit exactly these inactive
        # source panels and the original footprint from the cross block.
        copy=ii.copy()
        deleted=copy[0,meta['lo']:meta['hi']]
        assert np.isin(abs(deleted)-1,touch).all()
        deleted[:]=0
        old(file,arm,ie,wall,copy,*args,**kw)
    # The last rows contain all collar and exterior traces. Override only
    # the reported current selection in a local copy of the R12 stream driver.
    from driver import run
    with patch.object(stream,'build_cross',cross):
        z=run(folder,m,roots)
    assert np.array_equal(z['root_ids'],roots)
    z.update(vertices=nv)
    if compact:
        d,e=whole.looks(z['az'],z['el'])
        k=2*np.pi*10/.299792458
        t=time.process_time()
        f,x,diag,sym=oracle.direct(surface,ix,k,(2,4,6),d,e)
        coeff=np.fft.fft(x[abs(physical_ids)-1]*np.sign(physical_ids)[:,:,None],axis=0)
        z.update(direct=f,physical_roots=coeff,direct_diag=diag,direct_sym=sym,direct_cpu=time.process_time()-t)
        print('Direct agreement',whole.relative(f,z['amp']),whole.relative(coeff[:,:,:108],z['roots']))
        assert whole.relative(f,z['amp'])<1.e-8 and whole.relative(coeff[:,:,:108],z['roots'])<1.e-8
    np.savez_compressed(HERE/('compact.npz' if compact else 'T3.npz'),**z)
if __name__=='__main__':calculate(sys.argv[1],'compact' in sys.argv)
