"""Independent backscatter amplitudes for exp(+i omega t), incident along -z.
Length unit is outer radius. No GHOST imports or data."""
import numpy as np
from scipy.special import spherical_jn, spherical_yn, roots_legendre
from scipy.linalg import lstsq


def mie(x, eps, mu=1, core=0, order=24):
    """Riccati radial waves u = kr j_l(kr). Match u and its normal
    derivative divided by eps (electric) or mu (magnetic)."""
    m = np.sqrt(eps * mu)
    l = np.arange(1, order + 1)
    def wave(f, t):
        w = f(l, t)
        return np.array([t*w, w + t*f(l, t, derivative=True)])
    j = wave(spherical_jn, x)
    h = j - 1j*wave(spherical_yn, x)
    def coeff(q, i):
        inside = wave(spherical_jn, m*x)
        if core:
            # At PEC core electric derivative or magnetic value vanishes.
            r = m*x*core
            inside = inside - wave(spherical_yn,m*x) * (
                wave(spherical_jn,r)[i] / wave(spherical_yn,r)[i])
        u, du = inside
        d = du*m/q
        return (j[1]*u-j[0]*d) / (h[1]*u-h[0]*d)
    return 0.5j/x * np.sum((-1.)**l * (2*l+1) * (coeff(eps,1)-coeff(mu,0)))


PROFILES = {
    "cone": [(0,1.5),(1,-1.5),(0,-1.5)],
    "double": [(0,2),(1,0),(0,-2)],
    "can": [(0,1),(1,1),(1,-1),(0,-1)],
    "disk": [(0,.15),(1,.15),(1,-.15),(0,-.15)],
}


def contour(shape, n, targets=False):
    """Nodes, tangents, local mesh width."""
    if isinstance(shape, int):
        assert n % shape == 0
        a = np.pi*np.arange(shape+1)/shape
        pts = np.column_stack((np.sin(a),np.cos(a)))
        t=np.repeat(np.arange(shape),n//shape)
        y=np.tile((np.arange(n//shape)+.5)/(n//shape),shape)
        v=pts[t+1]-pts[t]
        L=np.linalg.norm(v,axis=1)
        x,z=(pts[t]+y[:,None]*v).T
        return x,z,v[:,0]/L,v[:,1]/L,L*shape/n
    if shape == "sphere":
        a = np.pi*(np.arange(n)+.5)/n
        return np.sin(a),np.cos(a),np.cos(a),-np.sin(a),np.full(n,np.pi/n)
    faces = []
    pts = np.array(PROFILES[shape],float)
    for p,q in zip(pts,pts[1:]):
        length = np.linalg.norm(q-p)
        count = max(5,int(np.ceil(n*length/2)))
        u = (np.arange(count)+.5)/count
        if p[0] == 0:
            t = 1-(1-u)**2
            dt = 2*(1-u)
        elif q[0] == 0:
            t,dt = u**2,2*u
        else:
            t,dt = (1-np.cos(np.pi*u))/2,np.pi*np.sin(np.pi*u)/2
        x,z = p[:,None]+(q-p)[:,None]*t
        a,b = (q-p)/length
        faces.append([x,z,np.full_like(t,a),np.full_like(t,b),length*dt/count])
    return np.hstack(faces)


def mfs(shape,x,eps,mu=1,n=20,quad=52,offset=1.5,particular=False,disk_shift=False):
    """Method of fundamental solutions. Place electric dipoles on two
    displaced meridians, Fourier order +1. Fit four tangential fields."""
    r,z,a,b,h = contour(shape,2*n,True)
    s,t,u,v,w = contour(shape,n)
    # Homothetic displacement keeps all points inside/outside a convex
    # shape, including near tips. Distances capped to avoid axis crossing.
    d = np.minimum(offset*w / (s*(-v)+t*u), .46)
    def sources(sign):
        if disk_shift:
            # A thin disk needs sources distributed over its faces. Moving
            # each point along the radius from the origin can leave the
            # middle of a face undersampled.
            assert shape == "disk"
            shift = offset*w
            dz = np.where(v==0, np.minimum(shift,.132)*np.sign(t),0.)
            dr = np.minimum(shift,.22)*s
            return s+sign*dr,t+sign*dz
        return s*(1+sign*d), t*(1+sign*d)
    phi,wt = roots_legendre(quad)
    # Polynomial map clusters nodes near closest source.
    phi = (phi+1)/2
    wt = wt*phi
    phi = np.pi*phi**2
    C,S = np.cos(phi),np.sin(phi)
    # Average over +/- phi for m=1. Electric moments:
    # tangent * cos(phi), azimuthal * (-sin(phi)) for E along x.
    def block(sign,k,eta):
        rho,zz = sources(sign)
        chunks = []
        for sl in [slice(i,i+12) for i in range(0,len(r),12)]:
            R,Z,A,B = [f[sl,None,None] for f in (r,z,a,b)]
            dx,dy,dz = R-rho[:,None]*C,-rho[:,None]*S,Z-zz[:,None]
            D = np.sqrt(dx*dx + dy*dy + dz*dz)
            X,Y,T = dx/D,dy/D,dz/D
            f = np.exp(-1j*k*D)*wt/D
            L = -1j/(k*D)
            el,el2,mag = f*(1+L+L**2), f*(1+3*(L+L**2)), f*(1+L)/eta
            rows = []
            # For the y component, use moments for incident E along y,
            # since (x + i y) has azimuthal order +1.
            for tang in (True,False):
                def projected(px,py,pz,meridian):
                    c = (X*px+Y*py+T*pz)*el2
                    if meridian:
                        e = (A*px+B*pz)*el-(A*X+B*T)*c
                        g = mag*(T*px-X*pz)
                    else:
                        e = py*el-Y*c
                        g = mag*((Y*pz-T*py)*A+(X*py-Y*px)*B)
                    return np.sum(e,axis=-1), np.sum(g,axis=-1)
                U,V = u[:,None],v[:,None]
                if tang:
                    et,hp = projected(U*C*C,U*C*S,V*C,True)
                    ep,ht = projected(U*C*S,U*S*S,V*S,False)
                else:
                    et,hp = projected(S*S,-C*S,0,True)
                    ep,ht = projected(-S*C,C*C,0,False)
                rows.append(np.stack((et,ep,ht,hp)))
            chunks.append(np.concatenate(rows,axis=2))
        return np.concatenate(chunks,axis=1)
    out = block(-1,x,1)
    inside = block(1,x*np.sqrt(eps*mu),np.sqrt(mu/eps))
    M = np.concatenate((out,-inside),axis=2)
    rhs = -np.array([a,np.ones_like(a),a,-np.ones_like(a)])*np.exp(1j*x*z)

    if particular:
        # Subtract an interior wave before fitting the correction.
        eta = np.sqrt(mu/eps)
        rhs += np.array([a,np.ones_like(a),a/eta,-np.ones_like(a)/eta])*np.exp(1j*x*np.sqrt(eps*mu)*z)
    # Area weighted least squares.
    W = np.sqrt(r*h)
    M = (M*W[None,:,None]).reshape(rhs.size,-1)
    rhs = (rhs*W).ravel()
    norm = np.linalg.norm(M,axis=0)
    c = lstsq(M/norm,rhs,cond=1e-12)[0]/norm
    err = np.linalg.norm(M@c-rhs)/np.linalg.norm(rhs)
    far = .5*np.exp(1j*x*sources(-1)[1])
    return np.dot(far,u*c[:len(s)]+c[len(s):2*len(s)]),err


if __name__ == "__main__":
    p = (1.2,3-.05j,1.)
    print(mie(*p))
    for shape in ["sphere","can","double","cone","disk"]:
        for n in [10,16,24,36]:
            print(shape,n,mfs(shape,*p,n=n),flush=True)
