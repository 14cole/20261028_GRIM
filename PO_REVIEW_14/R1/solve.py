"""Planar-trapezoid closed-surface magnetic integral equation. SI units."""
from pathlib import Path
import ctypes as ct
import sys,time,tempfile,resource
import numpy as np
from scipy.fft import fft,ifft
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EL=np.array([-60,0,60])
def rot(a):
    c,s=np.cos(a),np.sin(a)
    return np.array([[c,s,0],[-s,c,0],[0,0,1]])

def geometry(name):
    if name.startswith('ball'):
        u=int(name[4:])
        t=np.linspace(0,np.pi,u+1)
        r=.1016*np.sin(t)
        r[-1]=0.
        z=.083-.1016*np.cos(t)
        M=2*u
        b=np.pi/M
        p=np.stack([r*np.cos(b),-r*np.sin(b),z],1)
        q=p.copy()
        q[:,1]*=-1
        f=np.stack([p[:-1],q[:-1],q[1:],p[1:]],1)
        return f,M,[0,u]
    z=np.load(ROOT/'PO_REVIEW_13/R9/wall.npz')['coordinates']
    old=np.load(ROOT/'PO_REVIEW_12/R9/346.npz')['coordinates']
    np.testing.assert_array_equal(z,old)
    assert z.shape==(871,4,3)
    cuts=np.array([0,14,68,647,871])
    np.testing.assert_allclose(z[cuts[1:]-1,2,2],[0,.254,1.8288,2.4384])
    if name=='wall':return z,96,cuts
    # Halve selected cells at both sides of the sharp aft rim and shoulder.
    # This preserves every original facet, including the polygonal ogive.
    grade=int(name[4:])
    ids={13,14,67,68,870}
    a=[];ends=[0]
    for j,f in enumerate(z):
        s=np.array([0,1])
        if j in ids:
            s=np.r_[0,2.**np.arange(-grade,1)]
            if j in (13,67,870):s=1-s[::-1]
        p=f[None,:2]+s[:,None,None]*(f[None,3:1:-1]-f[None,:2])
        a.extend(np.concatenate([p[:-1],p[1:,::-1]],1))
        if j+1 in cuts:ends.append(len(a))
    return np.array(a),96,ends

def frames(z,M):
    norm=lambda v: np.linalg.norm(v,axis=-1,keepdims=True)
    p=z.mean(axis=1)
    u=z[:,1]+z[:,2]-z[:,0]-z[:,3]
    v=(z[:,2]+z[:,3]-z[:,0]-z[:,1])/2
    a=u/norm(u)
    b=v/norm(v)
    n=np.cross(a,b)
    w0,w1=norm(z[:,1]-z[:,0]),norm(z[:,2]-z[:,3])
    h=norm(v)
    check=np.stack([p-v/2-a*w0/2,p-v/2+a*w0/2,p+v/2+a*w1/2,p+v/2-a*w1/2],1)
    np.testing.assert_allclose(z,check,rtol=0,atol=2.e-15)
    np.testing.assert_allclose(norm(n),1,atol=1.e-14,rtol=0)
    np.testing.assert_allclose(z[:,1:3],z[:,[0,3]]@rot(2*np.pi/M),atol=3.e-15,rtol=0)
    assert n[0,2]<0 and n[-1,2]>0
    F=np.stack([p,a,b,n],1)
    W=np.stack([F@rot(2*np.pi*j/M) for j in range(M)])
    return np.concatenate([W.reshape(M,len(z),12),np.broadcast_to(np.hstack([w0,w1,h]),(M,len(z),3))],2)

def interpolation(h,cuts,nb):
    # Stencil stops at each corner. Nodes are at parametric midpoints.
    L=len(h)
    c=np.zeros((L,3,3));pos=np.zeros((L,3),np.int32)
    s=h.cumsum()-h/2
    if nb==1:
        pos[:,0]=np.arange(L)
        c[:,0,0]=1.
    else:
        for lo,hi in zip(cuts,cuts[1:]):
            for j in range(lo,hi):
                first=min(hi-3,max(lo,j-1))
                pos[j]=k=np.arange(first,first+3)
                t=(s[k]-s[j])/h[j]+.5
                c[j]=np.linalg.inv(np.vander(t,3,increasing=True)).T
    np.testing.assert_allclose(c.sum(1),np.broadcast_to([1.,0.,0.],(L,3)),atol=1.e-10)
    return np.ascontiguousarray(c),pos

def rule(n):
    x,w=np.polynomial.legendre.leggauss(n)
    return np.r_[x+1,w]/2

def moments(F,k,c,pos,na,nb,az,order=5):
    M,L=F.shape[:2]
    a,b=np.meshgrid(np.deg2rad(az),np.deg2rad(EL),indexing='ij')
    a,b=a.flatten(),b.flatten()
    d=np.stack([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)],-1)
    h=np.stack([-np.sin(a),np.cos(a),a*0],-1)
    e=np.stack([np.cross(h,d),h],1).reshape(-1,3)
    H=-np.cross(np.repeat(d,2,axis=0),e)
    p,u,v,n=F[:,:,:12].reshape(M,L,4,3).transpose(2,0,1,3)
    w0,w1,length=F[:,:,12:].transpose(2,0,1)
    ew=np.exp(1j*k*(p@d.T)).repeat(2,axis=2)
    rhs=np.stack([v@H.T,-u@H.T],2)*ew[:,:,None,:]
    # n x H resolves as (-H_v,H_u) in (u,v).
    rhs=-rhs
    out=np.zeros_like(rhs)
    x,w=np.split(rule(order),2)
    for j,y in enumerate(x):
        width=(1-y)*w0+y*w1
        src=p+v*(length*(y-.5))[:,:,None]
        weight=w[j]*length*width
        interp=c@np.array([1,y,y*y])
        tmp=np.zeros((M,L,na,len(d)),complex)
        for t,wt in zip(x-.5,w):
            coef=np.array([1.]) if na==1 else np.array([t*(t-1)/2,1-t*t,t*(t+1)/2])
            z=src+u*(width*t)[:,:,None]
            wave=np.exp(1j*k*(z@d.T))*weight[:,:,None]*wt
            tmp+=wave[:,:,None,:]*coef[None,None,:,None]
        for e1 in range(na):
            T=np.stack([u@e.T,v@e.T],2)*tmp[:,:,e1,None,:].repeat(2,axis=-1)
            T=np.roll(T,e1-na//2,axis=0)
            for s in range(nb):
                # A one-sided stencil may put several panels on the same node.
                for i in range(0,L,4):
                    ids=pos[i:i+4,s]
                    for a1,ii in enumerate(ids,i):
                        out[:,ii]+=interp[a1,s]*T[:,a1]
    return rhs,out*(-1j*k/(4*np.pi))

def solve(z,b):
    fac=lu_factor(np.asfortranarray(z),overwrite_a=True,check_finite=False)
    x=lu_solve(fac,b,check_finite=False)
    rc,info=zgecon(fac[0],np.linalg.norm(z,1))
    assert info==0 and rc>0
    return x,[1/rc,np.linalg.norm(z@x-b)/np.linalg.norm(b)]

def test(lib,name,freq,kind,far,near,outdir,dense=False):
    t0=time.process_time();w0=time.perf_counter()
    z,M,cuts=geometry(name)
    L=len(z);P=2*L
    assert M%2==0
    F=frames(z,M)
    na,nb=map(int,kind)
    k=2*np.pi*freq/299.792458
    c,pos=interpolation(F[0,:,-1],cuts,nb)
    az=np.arange(0,360//np.gcd(360,5*M)*5,5)
    if name.startswith('ball'):az=np.arange(0,15,5)
    assert M==96 or name.startswith('ball')
    rhs,out=moments(F,k,c,pos,na,nb,az)
    b=fft(rhs.reshape(M,P,-1),axis=0)
    receive=fft(out.reshape(M,P,-1),axis=0)
    fn=ct.CDLL(str(Path(lib).resolve())).rows
    I,D,A=ct.c_int,ct.c_double,ct.c_void_p
    fn.argtypes=[I,I,I,I,A,A,A,I,I,D,I,A,I,A,A]
    fn.restype=None
    g,q=rule(far),rule(near)
    diag=[];orders=[]
    with tempfile.TemporaryFile() as work:
        width=16*P*P
        count=M//2+1
        work.truncate(width*count)
        sym=0.
        for lo in range(0,L,40):
            hi=min(lo+40,L)
            row=np.zeros((hi-lo,M,L,2,2),complex)
            fn(M,L,lo,hi,F.ctypes.data,c.ctypes.data,pos.ctypes.data,na,nb,k,
                far,g.ctypes.data,near,q.ctypes.data,row.ctypes.data)
            if dense:
                assert L<40
                original=row.transpose(0,3,1,2,4).reshape(P,M,P)
                mat=np.concatenate([np.roll(original,j,axis=1).reshape(P,-1) for j in range(M)])
                direct,dd=solve(mat,rhs.reshape(M*P,-1))
                direct=np.sum(direct*out.reshape(M*P,-1),axis=0).reshape(-1,3,2)
            # Fourier projection of the physical block-circulant matrix.
            a=ifft(row,axis=1,overwrite_x=True)*M
            for m in range(count):
                sub=a[:,m].transpose(0,2,1,3).reshape(-1,P)
                if m>0:
                    y=a[:,-m].transpose(0,2,1,3).reshape(-1,P)
                    y[1::2,::2]*=-1
                    y[::2,1::2]*=-1
                    sym=max(sym,np.max(abs(sub-y)))
                slab=np.memmap(work,dtype=complex,mode='r+',offset=m*width+2*lo*P*16,shape=sub.shape)
                slab[:]=sub
                del slab
            del a,row,sub,y
        assembly=time.process_time()-t0
        print('assembled',name,freq,kind,far,assembly,sym,flush=True)
        for m in range(count):
            Z=np.memmap(work,dtype=complex,mode='r',offset=m*width,shape=(P,P))
            if m in [0,M//2]:
                B=b[m]
                C=receive[-m]
            else:
                B=np.hstack([b[m],b[-m]])
                C=np.hstack([receive[-m],receive[m]])
                B[1::2,b.shape[-1]:]*=-1
                C[1::2,b.shape[-1]:]*=-1
            X,stat=solve(Z,B)
            val=np.sum(C*X,axis=0).reshape(-1,len(az),3,2).sum(0)/M
            orders.append(val);diag.append(stat)
            del Z
    amp=np.sum(orders,axis=0)
    if dense:
        print('dense',np.linalg.norm(direct-amp)/np.linalg.norm(direct))
        np.testing.assert_allclose(direct,amp,rtol=1.e-9,atol=1.e-12)
    cpu=time.process_time()-t0;wall=time.perf_counter()-w0
    print(name,kind,far,'done',cpu,wall,diag[6],np.max(diag,axis=0))
    print(10*np.log10(4*np.pi*abs(amp[0])**2),flush=True)
    data=dict(amp=amp,orders=orders,diag=diag,coordinates=z,az=az,el=EL,MHz=freq,kind=kind,
        shape=name,M=M,far=far,near=near,cut=cuts,assembly=assembly,cpu=cpu,wall=wall,
        disk=width*count,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,sym=sym)
    if dense:data.update(direct=direct,dense_diag=dd)
    np.savez_compressed(Path(outdir)/f'{name}_{kind}_{far}_{freq:.10g}.npz',**data)

if __name__=='__main__':
    lib,name,f,kind,far,near=sys.argv[1:7]
    test(lib,name,float(f),kind,int(far),int(near),sys.argv[7] if len(sys.argv)>7 else HERE,name=='ball12')
