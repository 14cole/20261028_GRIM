"""Ring groove in PEC circular cylinder of infinite extent.
Independent 3D cylindrical mode matching. x = axial z, units of width, exp(-i omega t).
Broadside illumination only. Subtract identical intact cylinder analytically.
"""
from reference import *

def wall(m,g,r,h,neumann=False):
    """Log derivative of I+C K annulus state at r with inner PEC condition."""
    x=g*r
    y=g*(r-h)
    a=sp.ive(m+1,x)/sp.ive(m,x)+m/x
    b=-sp.kve(m+1,x)/sp.kve(m,x)+m/x
    f=np.exp(y-x+(y-x).real)*sp.kve(m,x)/sp.ive(m,x)*sp.ive(m,y)/sp.kve(m,y)
    if neumann:
        f*= (sp.ive(m+1,y)/sp.ive(m,y)+m/y)/(-sp.kve(m+1,y)/sp.kve(m,y)+m/y)
    return g*(a-b*f)/(1-f)

def contour(k,N,T=12,Q=12,imag=.35):
    def path(edges,q):
        a,b=np.array(edges[:-1])[:,None],np.array(edges[1:])[:,None]
        x,w=sp.roots_legendre(q)
        return ((a+b+(b-a)*x)/2).ravel(), ((b-a)*w/2).ravel()
    x0,w0=path([0,-1j*k*imag,k*(1-1j*imag),k*(2-1j*imag),2*k],2*Q)
    x1,w1=path(2*k+2*np.pi*np.arange(1+T*N//2),Q)
    return np.r_[x0,x1],np.r_[w0,w1]/np.pi

def one(m,k,r,h,er,mr,N,x,w,Pc,Ps):
    # Walls: Ez even and Ephi odd extensions at aperture ends.
    n=np.pi*np.arange(N+1)
    g=np.sqrt(n*n-k*k*er*mr+0j)
    du=wall(m,g,r,h)
    dv=wall(m,g[1:],r,h,True)
    l=m/r
    q2=-g*g
    # Map aperture [Ez,Ephi] to [Hphi,Hz] from inside.
    Vu=-l*n[1:]/(k*mr*dv)
    Ve=1j*q2[1:]/(k*mr*dv)
    Hu=1j*k*er*du/q2
    Hu[1:]+=1j*l*n[1:]*Vu/q2[1:]
    He=1j*l*n[1:]*Ve/q2[1:]
    # Outside radial derivative. The contour goes below the branch at +k.
    g=np.sqrt(x*x-k*k+0j)
    g=np.where((g.real==0)&(g.imag>0),-g,g)
    D=l-g*sp.kve(m+1,g*r)/sp.kve(m,g*r)
    q2=k*k-x*x
    # Parity combines positive and negative axial Fourier wave numbers.
    # Pc=cosine transforms of cos modes, Ps=transforms of sin modes at +x.
    C,S=Pc,Ps
    # P(-x)=conj(P(conj(x))) by analyticity.
    Cminus=C*((-1.)**np.arange(N+1))[:,None]
    Sminus=S*((-1.)**np.arange(N))[:,None]
    off=1j*w*x*l/(k*D)
    A=(C*(1j*w*(k*k*D*D-(l*x)**2)/(k*q2*D)))@Cminus.T
    B=-(C*off)@Sminus.T
    F=(S*off)@Cminus.T
    G=(S*(1j*w*q2/(k*D)))@Sminus.T
    A-=np.diag(Hu)
    B[1:]-=np.diag(He)
    F[:,1:]-=np.diag(Vu)
    G-=np.diag(Ve)
    # Incident plus PEC background tangential H. Omit (-i)^m until far field.
    H=sp.hankel1(m,k*r)
    D0=k*sp.h1vp(m,k*r)/H
    d=-2j/(np.pi*r*H)
    s,c=project(np.array([0.]),N)
    rhs=np.zeros((2*N+1,2),complex)
    rhs[:N+1,0]=-1j*d/k*c[:,0]
    rhs[N+1:,1]=-d/D0*s[:,0]
    sol=solve(np.block([[A,B],[F,G]]),rhs)
    out_u=c[:,0]@sol[:N+1]
    out_v=1j*k/D0*(s[:,0]@sol[N+1:])
    return -1j*(-1.)**m/(np.pi*H)*np.array([out_u,out_v])

def ring(radius,width,er,mr,N=20,T=12,Q=12,extra=12,imag=.35,depth=DEPTH):
    k=K*width
    r=radius/width
    x,w=contour(k,N,T,Q,imag)
    S,C=project(x,N)
    f=np.array([one(m,k,r,depth/width,er,mr,N,x,w,C,S)
                for m in range(int(np.ceil(k*r))+extra+1)])
    return width*(f[0]+2*f[1:].sum(axis=0))

def line(radius,width,er,mr,N=40,Q=64,coupled=False):
    # Integrate the lit half circumference. At broadside, global TM is
    # groove TE, global TE is groove TM. The conical matrix is diagonal here.
    a,w=sp.roots_legendre(Q)
    phi=np.pi/4*(a+1)
    def value(t):
        k=K if coupled else K*np.cos(t)
        t=np.rad2deg(t) if coupled else 0.
        return groove(k,t,er,mr,width,N=N)[-1].diagonal()[::-1]
    f=np.array([value(t) for t in phi])
    return (-1j*radius/4)*(w*np.exp(-2j*K*radius*np.cos(phi)))@f
