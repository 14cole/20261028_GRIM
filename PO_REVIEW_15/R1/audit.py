"""Independent patch, symmetry and geometry checks on A9, A12 and B."""
import numpy as np
from flux import coefficients,MODES

def peak(a):
    return float(np.max(abs(a)))

def subspace(Y):
    Z=np.linalg.qr(Y)[0]
    return Z@Z.transpose(0,2,1)

def audit(label,record):
    p=record['sides']
    H,W,x,f,w=coefficients(p)
    if 'H' in record:
        np.testing.assert_allclose(H,record['H'],rtol=0,atol=1.e-12)
        # QR column signs may differ by implementation.
        for mode in ('L','G','D'):
            cols=list(MODES[mode])
            np.testing.assert_allclose(subspace(W[:,:,cols]),
                                       subspace(record['W'][:,:,cols]),rtol=0,atol=1.e-12)

    # Reindex each quadrilateral, including the opposite winding. Check
    # subspaces because a rotation can exchange the coordinate directions.
    shift=0.
    for sign in [1,-1]:
        for i in range(4):
            ids=(i+sign*np.arange(4))%4
            edge=ids if sign>0 else (ids-1)%4
            ray=ids if sign>0 else (ids-2)%4
            A,B,*_=coefficients(p[:,ids])
            shift=max(shift,peak(A-sign*H[:,ray][:,:,edge]))
            for mode in ['L','G','D']:
                idx=list(MODES[mode])
                shift=max(shift,peak(subspace(B[:,:,idx])-subspace(W[:,ray][:,:,idx])))

    # Integrate the outward flux of a random affine radial field on
    # the four boundary edges and on the four rays to the center.
    rng=np.random.default_rng(1501)
    def random(*dims):
        shape=(len(p),1,*dims)
        return rng.normal(size=shape)+1j*rng.normal(size=shape)
    a,b=random(2),random(1)
    def flux(z,y):
        J=a+b*(z+y)/2
        r=y-z
        return J[:,:,0]*r[:,:,1]-J[:,:,1]*r[:,:,0]
    y=np.roll(x,-1,axis=1)
    exact=flux(y,0.)
    affine=peak((H@flux(x,y)[:,:,None])[:,:,0]-exact)/peak(exact)

    # Test the four exterior basis vectors and all interior divergence
    # patterns. Compare the two new charge columns to direct integrals.
    div=np.eye(4)+H-np.roll(H,1,axis=1)
    shares=peak(div-f[:,:,None])
    d=W-np.roll(W,1,axis=1)
    loop=peak(d[:,:,0])
    centers=(x+y)/3
    linear=f[:,:,None]*(centers-(centers*f[:,:,None]).sum(1,keepdims=True))
    slopes=peak(subspace(d[:,:,1:])-subspace(linear))
    orthogonal=peak(W.transpose(0,2,1)@W-np.eye(3))
    checks=dict(reindex=shift,affine=affine,divergence=shares,circulation=loop,
                slopes=slopes,orthogonality=orthogonal)
    assert max(checks.values())<2.e-10,checks
    return dict(drawing=label,patches=len(p),**checks,
                separation_um=separation(record)*1.e6)

def separation(data):
    u,v=data['ratio']
    a,b,c,d=data['sides'].transpose(1,0,2)
    P,Q=a+u[:,None]*(c-a),b+v[:,None]*(d-b)
    diff=P-Q
    assert min(u.min(),v.min(),(1-u).min(),(1-v).min())>0
    np.testing.assert_allclose(data['points'],[P,Q],rtol=0,atol=1.e-13)
    assert max(peak((diff*(c-a)).sum(1)),peak((diff*(d-b)).sum(1)))<1.e-15
    return np.linalg.norm(diff,axis=1).max()

def bound(base,fine):
    # Each fin has 42 longitudinal panel strips plus 54 tip patches.
    # Undo the winding of the second side face and the first end face.
    def strips(data,n):
        patches=data['sides'].reshape(4,n*42+54,4,3)
        p=patches[:,:-54].copy().reshape(4,n,42,4,3)
        rev=np.r_[np.tile([0,1],18),np.tile([1,0],3)].astype(bool)
        p[:,:,rev]=p[:,:,rev][:,:,:,[2,1,0,3],:]
        return p,patches[:,-54:]
    a,tip=strips(base,9)
    b,tip12=strips(fine,12)
    np.testing.assert_array_equal(tip,tip12)
    # Reconstruct both grids from the *same* 42 root/tip generators.
    # A convex combination bounds the deviation at any interior point.
    begin=a[:,0,:,[0,0,3,3]].transpose(1,2,0,3)
    end=a[:,-1,:,[1,1,2,2]].transpose(1,2,0,3)
    def deviation(p,n):
        t=(np.arange(n)[:,None]+[0,1,1,0])[None,:,None,:,None]/n
        exact=begin[:,None]*(1-t)+end[:,None]*t
        return np.linalg.norm(exact-p,axis=-1).max()
    d9,d12=deviation(a,9),deviation(b,12)
    assert max(d9,d12)<1.e-12,(d9,d12)
    return dict(max9_m=d9,max12_m=d12,
                bound_um=(separation(base)+separation(fine)+d9+d12)*1.e6)
