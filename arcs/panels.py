"""Direct 2D Helmholtz transmission BEM with exact arcs or inscribed chords.
Coordinates in units of the outer radius. Time convention exp(+i omega t).
"""
import numpy as np
from numpy.polynomial.legendre import legvander
from scipy.special import roots_legendre,hankel2


class Mesh:
    def __init__(self,n,p,quad,arcs):
        self.n = n
        self.p = p
        self.arcs = arcs
        self.delta = np.pi/n
        self.centers = (2*self.delta*np.arange(n)).reshape(-1,1)
        self.t = roots_legendre(p)[0]
        self.inverse = np.linalg.inv(legvander(self.t,p-1))
        self.q,self.w = roots_legendre(quad)

    def geometry(self,r,side,t,angles):
        if self.arcs:
            phi = angles+self.delta*t
            c,s = np.cos(phi),np.sin(phi)
            return r*c,r*s,side*c,side*s,r*self.delta
        c,s = np.cos(angles),np.sin(angles)
        a,h = r*np.cos(self.delta),r*np.sin(self.delta)
        return a*c-h*t*s,a*s+h*t*c,side*c,side*s,h

    def interpolate(self,t):
        return legvander(t,self.p-1) @ self.inverse

    def operators(self,k,r_obs,r_src,side):
        """First block row. Periodic rotation gives every other row.
        Integrate against cardinal basis functions on each source panel.
        """
        x,y,*_ = self.geometry(r_obs,1,self.t[None,:,None],0.)
        def part(t,w,angles,same=False):
            a,b,u,v,jac = self.geometry(r_src,side,t,angles)
            dx,dy = a-x,b-y
            rho = np.hypot(dx,dy)
            cosine = (dx*u+dy*v)/rho
            if same and r_src==r_obs:
                # Analytic removable limit in the normal derivative.
                cosine = side*rho/(2*r_src) if self.arcs else 0.
            h0,h1 = hankel2(np.array([0,1])[:,None,None,None],k*rho)
            green = -.25j*h0
            derivative = .25j*k*h1*cosine
            basis = self.interpolate(t)*w[...,None]*jac
            return np.stack([np.sum(kernel[...,None]*basis,axis=2)
                             for kernel in [green,derivative]])

        # Split the coincident angular sector at each target. The cubic
        # substitution softens the logarithm and resolves thin coatings.
        y0 = self.t[None,:,None]
        z = (self.q+1)*.5
        singular = 0
        for end in (-1.,1.):
            span = end-y0
            t = y0+span*z**3
            w = 1.5*self.w*abs(span)*z**2
            singular = singular+part(t,w,0.,True)
        rest = part(self.q[None,None,:],self.w[None,None,:],
                    self.centers[1:,:,None])
        return np.concatenate((singular,rest),axis=1)

    def fields(self,k,ratio,eps,mu,looks):
        p,n = self.p,self.n
        eye = np.zeros((n,p,p))
        eye[0] = np.eye(p)
        g = k*np.sqrt(eps*mu+0j)
        s0,d0 = self.operators(k,1,1,1)
        s11,d11 = self.operators(g,1,1,1)
        s12,d12 = self.operators(g,1,ratio,-1)
        s21,d21 = self.operators(g,ratio,1,1)
        s22,d22 = self.operators(g,ratio,ratio,-1)
        theta = np.deg2rad(looks)
        cx,cy = np.cos(theta),np.sin(theta)
        a,b,*_ = self.geometry(1,1,self.t,self.centers)
        rhs = np.zeros((n,3*p,len(looks)),complex)
        rhs[:,:p] = np.exp(1j*k*(a[...,None]*cx+b[...,None]*cy))
        a,b,u,v,jac = self.geometry(1,1,self.q,self.centers)
        phase = np.exp(1j*k*(a[...,None]*cx+b[...,None]*cy))
        normal = 1j*k*(u[...,None]*cx+v[...,None]*cy)
        basis = self.interpolate(self.q)*(self.w*jac)[:,None]
        ans = {}
        for pol,material in [('HH',mu),('VV',eps)]:
            # Unknowns are u, du/dn on the air side and the unconstrained
            # trace at the metal surface. Both normals point out of coating.
            core = (-s12,-s22) if pol=='HH' else (d12,.5*eye+d22)
            matrix = np.block([[.5*eye-d0,s0,0*eye],
                               [.5*eye+d11,-material*s11,core[0]],
                               [d21,-material*s21,core[1]]])
            # Applying the FFT diagonalizes this block circulant matrix.
            # The blocks above are in row order, hence the inverse transform.
            modes = np.linalg.solve(np.fft.ifft(matrix,axis=0)*n,
                                    np.fft.fft(rhs,axis=0))
            solution = np.fft.ifft(modes,axis=0)
            total = basis @ solution[:,:p]
            flux = basis @ solution[:,p:2*p]
            ans[pol] = np.sum(phase*(flux-normal*total),axis=(0,1))
        return ans
