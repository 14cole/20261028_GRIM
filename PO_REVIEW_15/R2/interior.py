"""Interior electric tests, physical edge scales and a direct dense audit."""
import ctypes as ct
from model import *
from scipy.fft import fft,ifft
from scipy.linalg import qr,solve_triangular

def locations(name):
    # Keep the same axial and radial stations as in the bare study. Rotate the
    # sample pairs by a nonrepeating angle at each station. Four copies cover
    # each ring, and the second site is 15° away (quadrature for mode 6).
    pts=[]
    for count,frac,shift in [(8,.59,.5),(16,.78,.37),(31,.47,.21)]:
        z=.022+2.31*(np.arange(count)+shift)/count
        if name=='compact':z=.035+.185*(np.arange(2)+shift)/2
        r=mesh.skin(z)*frac
        for u,v in zip(r,z):
            deg=(12+len(pts)*137.50776405)%90
            a=np.deg2rad(deg)
            pts.append([u*np.cos(a),u*np.sin(a),v])
    z=np.array(pts)
    fit=24 if name!='compact' else 4
    shift=np.pi/12
    c,s=np.cos(shift),np.sin(shift)
    b=z[:fit]@np.array([[c,s,0],[-s,c,0],[0,0,1]])
    return np.vstack([z[:fit],b,z[fit:]]),fit*2

def midpoints(model):
    # Between opposite broad faces at six actual mesh vertices on each arm.
    p,i,a,j,t,m=model
    n=m['n'];s=m['span_cells']
    if m['compact']:return np.empty((0,3))
    ids=(np.array([3,6])[:,None]*s//8*n+n*np.array([1,2,3])[None,:]//4).ravel()
    assert np.min(np.linalg.norm(a[ids,0]-a[ids+n*s,0],axis=-1))>.004
    return .5*(a[ids,0]+a[ids+n*s,0])

def scale(p,i):
    # Half the length of the corresponding integrated tangent on either panel.
    p=p.reshape(-1,4,3);i=i.reshape(-1,4)
    u,v,w,x=p.transpose(1,0,2)
    width=np.linalg.norm(v+w-u-x,axis=1)/4
    height=np.linalg.norm(w+x-u-v,axis=1)/4
    vals=np.stack([width,width,height,height],axis=1)
    return np.bincount(abs(i).ravel(),weights=vals.ravel())[1:]

def kernel(out,p,i,k,loc,n=5,dipole=False):
    ptr,I,D=ct.c_void_p,ct.c_int,ct.c_double
    fn=ct.CDLL(str((out/'inside.so').resolve())).interior
    fn.argtypes=[ptr,ptr,I,I,D,ptr,I,I,I,ptr]
    fn.restype=None
    p=np.ascontiguousarray(p,dtype=float).reshape(-1,4,3)
    i=np.ascontiguousarray(i,dtype=np.int32).reshape(-1,4)
    loc=np.ascontiguousarray(loc,dtype=float)
    h=int(abs(i).max())
    a=np.zeros((3*len(loc),h),complex)
    fn(p.ctypes.data,i.ctypes.data,len(p),h,k,loc.ctypes.data,len(loc),n,dipole,a.ctypes.data)
    return a

def waves(out,p,i,k,loc,d,e,root_count):
    # Preallocate the FFT array. Limit the physical interior operator to four
    # locations at once, including on the full 167,136-flux wall.
    M,L=p.shape[:2];h=2*L-1
    w=len(e);r=3*len(loc)
    B=np.zeros((M,h,w+r+root_count),complex)
    b=whole.drive(p,i,d,e,k,4).reshape(M,h,w)
    B[:,:,:w]=fft(b,axis=0,overwrite_x=True)
    del b
    for start in range(0,len(loc),4):
        z=loc[start:start+4]
        op=kernel(out,p,i,k,z).T.reshape(M,h,-1)
        B[:,:,w+3*start:w+3*(start+len(z))]=fft(op,axis=0,overwrite_x=True)
    return B

def orbit(loc,d,e,k):
    t=[];axes=[]
    for j in range(4):
        P=mesh.rotate(loc,j)
        R=mesh.rotate(np.eye(3),j)
        wave=np.exp(1j*k*(P@d.T)).repeat(2,axis=1)
        t.append((wave[:,None,:]*(R@e.T)).reshape(-1,len(e)))
        axes.append(R)
    return np.asarray(t),np.array(axes)

def dense(out,model,k,rule,loc,nfit,d,e,filters):
    """Number each physical edge again, delete all dummy sectors and solve
    the rectangular system by a full unpivoted QR for multiple look columns."""
    q,i,ids,mapped,checks=geometry.physical(model)
    z=whole.matrix(q,i,q,i,k,rule)
    b=whole.drive(q,i,d,e,k)
    s=scale(q,i)
    L=kernel(out,q,i,k,np.vstack([mesh.rotate(loc,j) for j in range(4)]))
    g,axes=orbit(loc,d,e,k)
    L=(axes[:,None]@L.reshape(4,len(loc),3,-1)).reshape(4,3*len(loc),-1)
    amp=[];energy=[];res=[]
    for width,weight in filters:
        cut=int(width*nfit*3)
        Z=np.vstack([z/s[:,None],weight*L[:,:cut].reshape(-1,len(z))])
        B=np.vstack([b/s[:,None],weight*g[:,:cut].reshape(-1,len(e))])
        Q,R=qr(Z,mode='economic')
        X=solve_triangular(R,Q.conj().T@B)
        amp.append(-np.sum(b*X,axis=0)/(4*np.pi))
        energy.append(np.linalg.norm((z@X-b)/s[:,None],axis=0)**2)
        root=X[abs(mapped)-1]*np.sign(mapped)[:,:,None]
        res.append(np.concatenate([g-L@X,-root],axis=1))
    return dict(direct=np.array(amp),dense_energy=energy,dense_interior=res,
                dense_edges=len(z),dense_panels=len(q))

# Full length arrays are retained for each incident column. The second half
# of the fitted points is omitted in the last variant.
VARIANTS=[(0,0.),(1,.1),(1,1.),(1,10.),(.5,1.)]
def constrain(gram,transfer,residual,base,nfit,grid):
    diag=[];amps=[];energy=[];left=[]
    for width,weight in VARIANTS:
        count=int(width*nfit*3)
        correction=0.;cost=0.
        r=residual.copy()
        if count:
            for j,(A,T) in enumerate(zip(gram,transfer)):
                q=4*weight**2
                K=A[:count,:count]
                x=whole.solve(K+np.eye(count)/q,r[j,:count],diag)
                correction=correction+np.sum(T[:,:count].T*x,axis=0)
                r[j]-=A[:,:count]@x
                cost=cost+np.sum(x.conj()*(K@x),axis=0).real
                np.testing.assert_allclose(r[j,:count],x/q,atol=2.e-7,rtol=1.e-6)
        amps.append(base-correction/(4*np.pi))
        energy.append(np.broadcast_to(cost,base.shape))
        left.append(ifft(r,axis=0)*4)
    return np.asarray(amps),np.asarray(energy),np.asarray(left),np.array(diag)

def extra_samples(gram,transfer,gap,base,nfit,nbody,nprobe,unknowns):
    """Fit 192 wall sites plus either the first or last 12 fin sites.
    Columns outside the selected subset remain observations only."""
    a=[];surf=[];body=[];wall=[];near=[];far=[];roots=[];diag=[]
    rms=lambda t:np.sqrt(np.mean(abs(t)**2,axis=(0,1))).reshape(18,3,2)
    assert nprobe==nbody+18 and nfit==48
    for start in (nbody,nbody+9):
        order=np.r_[0:3*nfit,start:start+9]
        # Only the selected rows of the Gram matrix enter the solve. All
        # rows enter the independent residual and terminal flux updates.
        r=gap.copy()
        f=base.copy()
        cost=0.
        for j,(A,T) in enumerate(zip(gram,transfer)):
            H=A[:,order]
            K=H[order]
            u=whole.solve(K+np.eye(len(order))/4,gap[j,order],diag)
            f-=np.sum(T[:,order].T*u,axis=0)/(4*np.pi)
            r[j]-=H@u
            cost=cost+np.sum(u.conj()*(K@u),axis=0).real
            np.testing.assert_allclose(r[j,order],u/4,atol=2.e-7,rtol=1.e-6)
        r=ifft(r,axis=0)*4
        a.append(np.tile(f.reshape(18,3,2),(4,1,1)))
        surf.append(np.sqrt(cost/unknowns).reshape(18,3,2))
        body.append(rms(r[:,:3*nfit]))
        wall.append(rms(r[:,3*nfit:nbody]))
        near.append(rms(r[:,nbody:nbody+9]))
        far.append(rms(r[:,nbody+9:nprobe]))
        roots.append(-r[:,nprobe:])
    return dict(extra_amp=a,extra_surface=surf,extra_inner=body,extra_held=wall,
                extra_near=near,extra_far=far,extra_roots=roots,extra_diag=diag)
