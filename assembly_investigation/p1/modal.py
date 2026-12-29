"""Independent axisymmetric Maxwell reference by interior magnetic dipole rings.
Compile with g++ -O3 -ffast-math -shared -fPIC kernel.cpp -o kernel.so
Coordinates here are inches. Internally exp(-i wt). Output exp(+i wt).
"""
from pathlib import Path
import ctypes as ct
import numpy as np
from scipy.special import jv
from scipy.linalg import solve
from numpy import pi,cos,sin,sqrt

def kernel(k,Z,M,tests,sources,order):
    fn=ct.CDLL(str(Path(__file__).with_name('kernel.so'))).rings
    fn.argtypes=[ct.c_double]*3+[ct.c_int]*4+[ct.c_void_p]*4
    fn.restype=None
    u,w=np.polynomial.legendre.leggauss(order)
    q=np.ascontiguousarray(np.c_[u+1,w]/2)
    out=np.zeros((M+1,2*len(tests),2*len(sources)),complex)
    a,b=map(np.ascontiguousarray,(tests,sources))
    fn(k,Z.real,Z.imag,M,len(a),len(b),order,*[p.ctypes.data for p in (q,a,b,out)])
    return out.reshape(M+1,N2:=len(tests),2,-1)[:,:,::-1].reshape(M+1,N2*2,-1)

def plane(k,Z,M,t,az):
    # phi=0 in observation plane, axis along global +y. Even and odd
    # Fourier coefficients of tangential E - Z n x H for (V,H).
    s,c=cos(np.radians(az)),sin(np.radians(az))
    r,z,n,h=t.T[:,:,None]
    ms=np.arange(-1,M+2)[:,None,None]
    B=(-1j)**ms*jv(ms,k*r*s)*np.exp(-1j*k*z*c)
    C,S=(B[:-2]+B[2:])/2,(B[:-2]-B[2:])/(2j)
    T=h*c*C+n*s*B[1:-1]
    return np.stack([np.stack([-h*S+Z*c*S,T-Z*C],axis=2),
                     np.stack([C-Z*T,c*S-Z*h*S],axis=2)],axis=2).reshape(M+1,2*len(t),-1)

def solve_body(profile,f,az,Z=0.,order=12,margin=8,check=True):
    k=2*pi*f*1e9*.0254/299792458
    t,p,v=profile
    M=int(np.ceil(k*t[:,0].max()))+margin
    K=kernel(k,Z,M,t,p,order)
    inc=plane(k,Z,M,t,az)
    recv=plane(k,0,M,p,az).reshape(M+1,2*len(p),2,-1)[:,:,::-1,:].copy()
    recv[:,:,0]*=-1
    recv=recv.reshape(M+1,2*len(p),-1)
    if check:
        Kv=kernel(k,Z,M,v,p,order+2)
        residual=plane(k,Z,M,v,az)
    F=0
    for m in range(M+1):
        a=solve(K[m],-inc[m],assume_a='gen',check_finite=False)
        # Evaluate receive mode -m. V t and H b are odd.
        b=recv[m].copy()
        b[1::2,:len(az)]*=-1
        b[::2,len(az):]*=-1
        F+= (1 if m==0 else 2)*(b*a).sum(axis=0)
        if check: residual[m]+=Kv[m]@a
    rms=0.
    if check:
        rms=np.sqrt((abs(residual[0])**2+2*(abs(residual[1:])**2).sum(0)).mean(0)*2).max()
    return np.conj(F.reshape(2,-1))*sqrt(4*pi)*.0254, rms, (len(t),M)

def sphere(a,N,depth):
    def surface(d):
        t=(np.arange(N)+d)*pi/N
        return np.c_[a*sin(t),-a*cos(t),sin(t),-cos(t)]
    x=surface(.5)
    y=x.copy()
    y[:,:2]*=1-depth/a
    return x,y,surface(.81)

def mie(a,f,Z):
    # PEC and scalar Leontovich sphere using spherical Riccati functions.
    from scipy.special import spherical_jn as J, spherical_yn as Y
    x=2*pi*f*1e9*.0254*a/299792458
    n=np.arange(1,48)
    j=x*J(n,x); h=j+1j*x*Y(n,x)
    jp=J(n,x)+x*J(n,x,True); hp=jp+1j*(Y(n,x)+x*Y(n,x,True))
    A=(jp+1j*Z*j)/(hp+1j*Z*h)
    B=(j-1j*Z*jp)/(h-1j*Z*hp)
    return sqrt(pi)*a*.0254/x*abs(np.sum((-1)**n*(2*n+1)*(A-B)))

if __name__=='__main__':
    for Z in [0.,.3+.1j]:
        for f in [.75,2,5]:
            F,e,size=solve_body(sphere(3.,36,.65),f,np.arange(0,181,15),Z,16,14)
            print(Z,f,size,e,abs(F).min(),abs(F).max(),mie(3,f,Z))
