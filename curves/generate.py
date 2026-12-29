"""Analytic shapes for item 8. No GHOST imports or numerical results."""
import importlib.util
import json
from pathlib import Path
import numpy as np
from scipy.linalg import lstsq
from scipy.special import jv, jvp, hankel2, h2vp

BASE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rings', BASE.parent/'round'/'reference.py')
rings = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rings)
original = rings.contour


def contour(shape, n, targets=False):
    if shape != 'spindle':
        return original(shape, n, targets)
    # Arc traversal from +z to -z. A smooth parameter clusters nodes at tips.
    radius = 2.5
    angle = np.arcsin(2/radius)
    t = np.pi*(np.arange(n)+.5)/n
    alpha = angle*np.cos(t)
    c,s = np.cos(alpha),np.sin(alpha)
    return 1+radius*(c-1),radius*s,s,-c,radius*angle*np.pi*np.sin(t)/n


rings.contour = contour


def pack(x):
    x = np.asarray(x)
    return np.stack((x.real,x.imag), axis=-1).tolist()


def delta(a,b):
    return float(np.max(abs(a-b))/np.max(abs(b)))


def ogive():
    a = .05
    k = 24.
    eps = 3-.05j
    exact = rings.mie(k*a,eps)
    print('sphere relative Mie cutoff change',delta(rings.mie(k*a,eps,order=16),exact))
    assert delta(rings.mie(k*a,eps,order=16),exact)<1e-10
    for n in (12,24,36):
        value,res = rings.mfs('sphere',k*a,eps,n=n,quad=60,offset=2.)
        print('sphere',n,'complex Mie error',delta(value,exact))
    assert delta(value,exact)<.0005
    previous = None
    for n,q,d in [(18,44,1.7),(32,60,2.),(48,72,2.3),(64,88,2.6)]:
        value,res = rings.mfs('spindle',k*a,eps,n=n,quad=q,offset=d)
        step = delta(previous,value) if previous is not None else None
        print('spindle',n,'F',value*a,'step',step,'boundary fit',float(res),flush=True)
        previous = value
    assert step<.0025 and res<.02
    return dict(k_per_m=k,eps_r=pack(eps),mu_r=1,arc_radius_m=.125,center_rho_m=-.075,
                aspect_deg=[0],F_m=dict(VV=pack([a*value]),HH=pack([a*value])))


ANGLES = np.arange(0,181,5)
D = np.stack([np.cos(np.deg2rad(ANGLES)),np.sin(np.deg2rad(ANGLES))])
K = 30.
A = .12


def ellipse(b, n):
    # Interior confocal source contour. Circle has a separate limiting case.
    t = 2*np.pi*np.arange(n)/n
    if b==A:
        axes = [.7*A,.7*A]
    else:
        c = np.sqrt(A*A-b*b)
        mu = .5*np.arccosh(A/c)
        axes = [c*np.cosh(mu),c*np.sinh(mu)]
    sources = np.column_stack((axes[0]*np.cos(t),axes[1]*np.sin(t)))

    def system(count,shift):
        alpha = 2*np.pi*(np.arange(count)+shift)/count
        pts = np.column_stack((A*np.cos(alpha),b*np.sin(alpha)))
        normals = pts/np.array([A*A,b*b])
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        dr = pts[:,None,:]-sources
        r = np.linalg.norm(dr,axis=2)
        h = hankel2(0,K*r)
        dh = -K*hankel2(1,K*r)*np.einsum('ijk,ik->ij',dr,normals)/r
        plane = np.exp(1j*K*(pts@D))
        return {'HH':(h,-plane),'VV':(dh,-1j*K*(normals@D)*plane)}

    fit = system(3*n,.5)
    verify = system(4*n+5,.17)
    ans = {}
    residual = {}
    for pol,(mat,inc) in fit.items():
        coeff = lstsq(mat,inc,cond=1e-13)[0]
        h,target = verify[pol]
        residual[pol] = delta(h@coeff,target)
        # The scalar outgoing field is (i/4) H0^(2)(kr) B.
        ans[pol] = -4j*np.sum(np.exp(1j*K*(sources@D))*coeff,axis=0)
    return ans,residual


def circle(pol, order):
    m = np.arange(-order,order+1)
    j,h = (jv,hankel2) if pol=='HH' else (jvp,h2vp)
    return 4j*np.sum((-1.)**m*j(m,K*A)/h(m,K*A))


def planar():
    for b in (A,.08):
        previous = None
        for n in [24,48,80,120]:
            result,res = ellipse(b,n)
            for pol,v in result.items():
                step = delta(previous[pol],v) if previous is not None else None
                err = delta(v,circle(pol,30)) if b==A else None
                print('ellipse',b,n,pol,'step',step,'test residual',res[pol],'circle error',err)
                if n==120:
                    assert res[pol]<1e-5 and step<1e-6
                    if b==A:
                        assert delta(circle(pol,20),circle(pol,30))<1e-12
                        assert err<1e-6
            previous = result
    return dict(k_per_m=K,axes_m=[A,.08],aspect_deg=ANGLES.tolist(),
                B={p:pack(v) for p,v in result.items()})


if __name__=='__main__':
    data = dict(ogive=ogive(),ellipse=planar())
    (BASE/'fields.json').write_text(json.dumps(data,indent=2)+'\n')
