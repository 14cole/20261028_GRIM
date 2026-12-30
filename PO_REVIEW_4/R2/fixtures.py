"""PEC cylinder and zero-thickness radial sheets. All coordinates in meters."""
from pathlib import Path
import sys,time,resource
import numpy as np
from scipy.sparse import csr_matrix
from scipy.linalg import lu_factor, lu_solve
from scipy.linalg.lapack import zgecon

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AZ=np.arange(0,360,5)
EL=np.array([0.,15.,35.])
R=.020
# Number of sheets, first azimuth, span, bottom and top of root, bottom and top of tip (mm).
CASES={'one':(1,0,20,-10,10,-10,10),'pair':(2,30,30,-10,10,-19,-5),
       'four':(4,0,15,-20,0,-21,-9)}
def panel(a,b,c,d,flip=False):
    return [[a,b,d],[b,c,d]] if flip else [[a,b,c],[a,c,d]]

def geom(key,n):
    nf,alpha,h,z0,z1,a,b=CASES[key]
    return 2*np.pi*np.arange(nf)/nf+np.radians(alpha),h*.001,np.linspace(z0,z1,2*n+1)*.001,np.linspace(a,b,2*n+1)*.001

def plates(key,n,flip=False):
    phi,h,z,tip=geom(key,n)
    tri=[]
    for p in phi:
        def xyz(x,j):
            return [(R+x*h)*np.cos(p),(R+x*h)*np.sin(p),z[j]+x*(tip[j]-z[j])]
        xn=round(h/.01*n)
        for x,y in zip(np.arange(xn)/xn,np.arange(1,xn+1)/xn):
            for j in range(len(z)-1):
                tri.extend(panel(xyz(x,j),xyz(y,j),xyz(y,j+1),xyz(x,j+1),flip))
    return np.array(tri)

def body(n,flip=False):
    sides=12*n
    z=np.linspace(-.030,.030,n*6+1)
    radii=np.linspace(0,R,2*n+1)
    tri=[]
    def xyz(a,r,z):
        p=2*np.pi*(a%sides)/sides
        return [r*np.cos(p),r*np.sin(p),z]
    for a in range(sides):
        for u,v in zip(z,z[1:]):
            tri.extend(panel(xyz(a,R,u),xyz(a+1,R,u),xyz(a+1,R,v),xyz(a,R,v),flip))
        for h in [z[0],z[-1]]:
            cap=[[[0,0,h],xyz(a,radii[1],h),xyz(a+1,radii[1],h)]]
            for u,v in zip(radii[1:],radii[2:]):
                cap.extend(panel(xyz(a,u,h),xyz(a,v,h),xyz(a+1,v,h),xyz(a+1,u,h),flip))
            tri.extend(cap if h>0 else [t[::-1] for t in cap])
    return np.array(tri)

def matrices(key,n,whole=False,flip=False,other=False):
    # The scalar coefficient of each half basis is its integrated outward flux.
    plate=plates(key,n,flip)
    t=plate if not whole else np.concatenate([body(n,flip),plate])
    t=np.ascontiguousarray(t)
    nb=len(t)-len(plate)
    xyz,vid=np.unique(t.reshape(-1,3).round(12),axis=0,return_inverse=True)
    v=vid.reshape(-1,3)
    e=np.stack([np.roll(v,1,axis=1),np.roll(v,-1,axis=1)],axis=2).reshape(-1,2)
    ids,inv,num=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True,return_counts=True)
    assert num.max()==(3 if whole else 2)
    root=(np.abs(np.linalg.norm(xyz[ids][:,:,:2],axis=2)-R)<1e-9).all(axis=1)&(np.abs(xyz[ids][:,0,2]-xyz[ids][:,1,2])>1.e-8)
    hit=np.flatnonzero((num==3) if whole else (root&(num==1)))
    nf=CASES[key][0]
    assert len(hit)==nf*2*n
    if whole:
        assert root[hit].all()
        assert (np.nonzero(num[inv.ravel()]==1)[0]>=nb*3).all()
    mids=xyz[ids[hit]].mean(1)
    phi=np.arctan2(mids[:,1],mids[:,0])%(2*np.pi)
    ordered=np.lexsort((mids[:,2],np.round(phi,8)))
    hit=hit[ordered]
    phi=phi[ordered]
    az,_,z,_=geom(key,n)
    np.testing.assert_allclose(phi,np.repeat(az,2*n),atol=1e-9)
    np.testing.assert_allclose(mids[ordered,2],np.tile((z[1:]+z[:-1])/2,nf),atol=1e-10)
    # Paired ordinary halves share one signed row. An open outer edge gets
    # zero coefficient. At a T, three positive halves use the zero-sum subspace.
    perm=np.zeros(len(num),dtype=int)
    ordinary=num==2
    count=int(ordinary.sum())
    perm[ordinary]=np.arange(1,count+1)
    ed=perm[inv.ravel()]*np.sign(e[:,1]-e[:,0])
    irow=list(range(count));icol=irow.copy();val=[1]*count
    nraw=count
    if whole:
        assert np.all(np.bincount(abs(ed),weights=np.sign(ed))==0)
        for j,k in enumerate(hit):
            a,b,c=np.flatnonzero(inv.ravel()==k)
            assert a<b<3*nb<=c
            if other:a,b=b,a
            ed[[a,b,c]]=nraw+np.arange(1,4)
            irow.extend([nraw,nraw+1,nraw,nraw+2])
            icol.extend([count+j,count+j,count+len(hit)+j,count+len(hit)+j])
            val.extend([1,-1,-1,1])
            nraw+=3
        count+=len(hit)
    else:
        for j,k in enumerate(hit):
            ed[inv.ravel()==k]=nraw+1
            irow.append(nraw);icol.append(count+j);val.append(1)
            nraw+=1
    ed[ed==0]=nraw+1
    ed=np.ascontiguousarray(ed.reshape(-1,3),dtype=np.int32)
    P=csr_matrix((val,(irow,icol)),shape=(nraw+1,count+len(hit)),dtype=float)
    check=P.T@np.bincount(abs(ed.ravel())-1,weights=np.sign(ed.ravel()))
    np.testing.assert_array_equal(check,np.r_[np.zeros(count),np.zeros(len(hit)) if whole else np.ones(len(hit))])
    return t,ed,P,len(hit)

def system(fw,t,ed,P,f,quality=0):
    k=2*np.pi*f/.299792458
    q,r,s=(fw.q3,fw.q7,fw.quad(8)) if quality==0 else (fw.q7,fw.quad(5),fw.quad(12))
    n=P.shape[0]
    matrix=np.zeros((n,n),complex)
    fw.fill(t.ctypes.data,len(t),n,ed.ctypes.data,q.ctypes.data,len(q),r.ctypes.data,len(r),
            s.ctypes.data,len(s),k,matrix.ctypes.data)
    Z=(P.T@(P.T@matrix).T).T
    del matrix
    assert np.max(abs(Z-Z.T))<1.e-11*np.max(abs(Z))
    d,v,h=fw.grid(AZ,EL)
    B=np.zeros((n,len(d),2),complex)
    for a,b,c,w in (fw.q7 if quality==0 else fw.quad(5)):
        x=t[:,0]*a+t[:,1]*b+t[:,2]*c
        phase=np.exp(1j*k*(x@d.T))*w*.5
        for j in range(3):
            e=ed[:,j]
            for pol,F in enumerate([v,h]):
                np.add.at(B[:,:,pol],abs(e)-1,((x-t[:,j])@F.T)*phase*np.sign(e[:,None]))
    return Z,P.T@B.reshape(n,-1)

def factor(A):
    lu=lu_factor(A,check_finite=True)
    inverse,rc=zgecon(lu[0],np.linalg.norm(A,1))
    assert rc==0 and inverse>0
    return lu,1/inverse

def field(B,X):
    return (-np.sum(B*X,axis=0)/(4*np.pi)).reshape(len(AZ),len(EL),2)
