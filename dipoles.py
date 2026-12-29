"""Additional refutation after seeing large errors in the first variation.
Independent 3-D vector volume solver for modest dielectric contrasts.
No symmetry reduction. Lengths in meters. e^(+jwt).
"""
from reference import *
from scipy.fft import fftn,ifftn,next_fast_len
from scipy.special import spherical_jn as j, spherical_yn as y

def mie(a,chi):
    x=k*a
    m=np.sqrt(1+chi)
    n=np.arange(1,18)
    def psi(f,z):
        return np.array([z*f(n,z),f(n,z)+z*f(n,z,True)])
    u,v=psi(j,m*x)
    p,q=psi(j,x)
    r,s=psi(j,x)-1j*psi(y,x)
    A=(m*u*q-p*v)/(m*u*s-r*v)
    B=(u*q-m*p*v)/(u*s-m*r*v)
    return 1j/(2*k)*np.sum((-1.)**n*(2*n+1)*(A-B))

def solve(name,chi,h,angle,pol):
    # Fractional occupancy via subcell samples. Cartesian z is symmetry axis.
    L=.05 if name=='sphere' else .065
    shape=np.ceil(np.array([.05,.05,L])/h).astype(int)*2
    axes=np.array([next_fast_len(2*n) for n in shape])
    xyz=np.indices(shape).reshape(3,-1).T
    centers=(xyz-(shape-1)/2)*h
    def inside(x,y,z):
        rho=np.hypot(x,y)
        if name=='sphere': return rho*rho+z*z<L*L
        t,r=profile(name,12 if name=='ogive' else 1).T
        mask=(abs(z)<=L)&(rho<np.interp(z,t,r))
        if name=='shell': mask&=(abs(z)>.8*L)|(rho>.042*.6)
        return mask
    fill=sum(inside(*(centers+shift*h).T).astype(float)
             for shift in (np.indices((4,)*3).reshape(3,-1).T-1.5)/4)/64
    mask=fill>0
    loc=tuple(xyz[mask].T)
    a=np.deg2rad(angle)
    wave=exp(1j*k*(centers[mask]@[sin(a),0,cos(a)]))
    V=np.array([0,1,0]) if pol=='HH' else np.array([cos(a),0,-sin(a)])
    U=np.cross(V,[sin(a),0,cos(a)])
    f=chi*fill[mask,None]
    alpha=f*h**3/(1+f/3+1j*(k*h)**3*f/(6*pi))
    # Dyadic electric field of a unit dipole. Remove self cell.
    d=np.meshgrid(*[np.fft.fftfreq(n)*n*h for n in axes],indexing='ij',sparse=True)
    R=np.sqrt(sum(x*x for x in d))
    R[0,0,0]=1
    G=exp(-1j*k*R)/(4*pi*R)
    G[0,0,0]=0
    A=G*(k*k-(1+1j*k*R)/R**2)
    B=G*(-k*k+3*(1+1j*k*R)/R**2)/R**2
    kernel={(i,l):fftn((A if i==l else 0)+B*d[i]*d[l]) for i in range(3) for l in range(i,3)}
    E=wave[:,None]*V
    P=alpha*E
    for count in range(20):
        src=np.zeros(axes,complex)
        F=[]
        for q in P.T:
            src[loc]=q
            F.append(fftn(src))
        scatter=np.column_stack([ifftn(sum(kernel[min(i,l),max(i,l)]*F[l] for l in range(3)))[loc] for i in range(3)])
        new=alpha*(E+scatter)
        residual=np.max(abs(P-new))/np.max(abs(P))
        P=new
        if residual<1e-9: break
    assert residual<1e-9
    amp=k*k/(4*pi)*(wave@P)
    return amp@V,amp@U,count+1,residual

if __name__=='__main__':
    for name in ['sphere','flat','cone','ogive','shell']:
        for h in [.008,.005,.0035]:
            for pol in ['HH','VV']:
                a=37 if name=='sphere' else (90 if name=='flat' else 45)
                chi=.1 if name=='sphere' else .01
                out=solve(name,chi,h,a,pol)
                print(name,h,pol,a,*out,'error',abs(out[0]/mie(.05,chi)-1) if name=='sphere' else '',flush=True)
