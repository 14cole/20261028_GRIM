"""Independent PEC scattering references. Units are meters. exp(+i omega t).
Rows VV, HH. Polygon gives sqrt(width), disk gives far-field length."""
from functools import lru_cache
import numpy as np
from scipy.special import j1, y1, jv, jvp, hankel2, h2vp, spherical_jn, roots_legendre
K = 2*np.pi/.299792458
ANGLES = np.arange(361)/2
THETA = np.deg2rad(ANGLES)
LOOK = np.array([np.cos(THETA),np.sin(THETA)])

def layer(points, normals, weights, kernel=None):
    """Direct Nyström quadrature for log-free separate Helmholtz layer problems.
    kernel equals dG/dn_y. K is the double layer, K' its bilinear adjoint.
    Neither representation is immune to interior eigenvalues, so test refinement.
    """
    plane = np.exp(1j*K*(points@LOOK))
    dn = (1j*K*(normals@LOOK))*plane
    if kernel is None:
        # Circle, outward normal. Diagonal curvature limit.
        radius = np.linalg.norm(points[0])
        r = np.linalg.norm(points[:,None]-points,axis=2)
        np.fill_diagonal(r,1.)
        kernel = 1j*K/4*(j1(K*r)-1j*y1(K*r))*r/(2*radius)
        np.fill_diagonal(kernel,-1/(4*np.pi*radius))
    identity = np.eye(len(weights))*.5
    U = np.linalg.solve(identity+kernel*weights,-plane)
    Q = np.linalg.solve(-identity+kernel.T*weights,-dn)
    return np.array([weights@(plane*Q),weights@(dn*U)])/(2*np.sqrt(K))

def polygon(points, order=9, levels=12):
    """Clockwise closed PEC polygon. Quadrature spaced geometrically from each corner."""
    z,w = roots_legendre(order)
    b = np.r_[0,.5*.25**np.arange(levels-1,-1,-1)]
    b = np.r_[b,1-b[-2::-1]]
    t = (b[:-1,None]+np.diff(b)[:,None]*(1+z)/2).ravel()
    q = (np.diff(b)[:,None]*w/2).ravel()
    v = np.diff(points,axis=0)
    length = np.linalg.norm(v,axis=1)
    norm = np.array([-v[:,1],v[:,0]]).T/length[:,None]
    p = (points[:-1,None]+v[:,None]*t[:,None]).reshape(-1,2)
    weights = (length[:,None]*q).ravel()
    kernel = np.zeros((len(p),len(p)),complex)
    def side(i): return slice(i*len(t),(i+1)*len(t))
    for i in range(len(v)):
        for h in range(i):
            d = p[side(i),None]-p[None,side(h)]
            r = np.hypot(d[:,:,0], d[:,:,1])
            factor = -.25j*K*(j1(K*r)-1j*y1(K*r))/r
            kernel[side(i),side(h)] = factor*(d@norm[h])
            kernel[side(h),side(i)] = (-factor*(d@norm[i])).T
    return layer(p,np.repeat(norm,len(t),axis=0),weights,kernel)

def circle_check(z=3.7):
    m = np.arange(-50,51)
    exact = 2/np.sqrt(K)*np.abs([np.sum((-1.)**m*f(m,z)/g(m,z))
                        for f,g in [(jvp,h2vp),(jv,hankel2)]])
    for n in [100,200,400]:
        phi = np.arange(n)*2*np.pi/n
        normal = np.stack([np.cos(phi),np.sin(phi)],axis=1)
        out = layer(z/K*normal,normal,np.full(n,2*np.pi*z/(K*n)))
        print('circle',n,'max relative magnitude error', np.max(abs(abs(out)/exact[:,None]-1),axis=1))

def grid(a,b,n):
    t,w = roots_legendre(n)
    return a+(b-a)*(1+t)/2, w*(b-a)/2

def disk(a, n=9, m_extra=10, xmax=550, gauss=12, theta=THETA):
    """Independent spectral disk EFIE in circular components. See DERIVATION.md."""
    h = K*a
    mmax = int(np.ceil(h))+m_extra
    lmax = mmax+2*n+2
    # x=q*a, sin(t)=x/h for propagating, x=sqrt(h²+t²) for evanescent.
    t,wt = grid(0,np.pi/2,max(32,int(h)+gauss))
    s,ws = grid(0,4,gauss+10)
    # Equal intervals at large transverse frequency with static tail removed.
    z,w = grid(0,4,gauss)
    s = np.r_[s,(np.arange(4,xmax,4)[:,None]+z).ravel()]
    ws = np.r_[ws,np.tile(w,len(np.arange(4,xmax,4)))]
    xe = np.hypot(h,s)
    x = np.r_[h*np.sin(t),xe]
    wr = np.r_[wt*np.cos(t)**2/(2*np.sin(t)) + .5j*wt*np.cos(t),
               -.5j/h*ws*(s/xe)**2+.5j/h*ws*s/xe]
    wtang = np.r_[.5*h*h*wt*np.sin(t)-.5j*h*h*wt*np.cos(t),
                  .5j*h*ws*(1-s/xe)]
    ell = np.arange(lmax)
    J = spherical_jn(ell[:,None],x)
    def matrix(w,scale):
        return (J*w)@J.T + np.diag(scale*np.pi/(2*(2*ell+1)))
    R = matrix(wr,-.5j/h)
    T = matrix(wtang,.5j*h)
    far = spherical_jn(ell[:,None],h*np.sin(theta))
    answer = np.zeros((2,len(theta)),complex)
    for m in range(mmax+1):
        low = abs(m-1)
        l = np.r_[low+2*np.arange(n),m+1+2*np.arange(n)]
        f = (-1.)**((l-low)//2)
        radial = (.5*f)*np.eye(lmax)[:,l]
        tang = radial*np.repeat([-1,1],n)
        # Eliminate first coefficient using zero sum at the rim.
        radial = radial[:,1:]-radial[:,[0]]
        tang = tang[:,1:]-tang[:,[0]]
        # x*radial represented by adjacent-order Bessel recurrence.
        charge = np.zeros_like(radial)
        for i in range(low,l.max(),2):
            v = radial[i]-charge[i-1]/(2*i-1) if i>low else radial[i]
            charge[i+1] = v*(2*i+3)
        A = charge.T@R@charge+tang.T@T@tang
        for pol,proj in enumerate([np.cos(theta)*(radial.T@far),tang.T@far]):
            term = np.sum(proj*np.linalg.solve(A,proj),axis=0)
            answer[pol] += (1 if m==0 else 2)*(-1)**(m+1)*term
    return -.5j*h*a*answer

if __name__=='__main__':
    circle_check()
    for h in [.1,.05,.025,1,5,10]:
        a = h/K
        y = disk(a)
        r = disk(a,13,14,1100,15)
        print('disk',h,'broadside',abs(r[:,0]),'Rayleigh ratio',abs(r[0,0])/(4*a*h*h/(3*np.pi)),
              'convergence',np.max(abs(y-r),axis=1)/np.max(abs(r),axis=1),
              'end',abs(r[:,180]))
    p = np.array([[0.,0.],[0.,.1],[.5,.1],[.5,0.],[0.,0.]])
    y = polygon(p,7,10)
    r = polygon(p)
    print('rectangle',np.max(abs(y-r),axis=1)/np.max(abs(r),axis=1))
