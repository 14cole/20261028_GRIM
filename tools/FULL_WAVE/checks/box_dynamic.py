"""Independent second variation for a rectangular body at finite frequency."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from .weak_boxes import BODIES,CENTER,C0,law,pack,prism,rotate,directions,looks_of,report


SIZES = (.04,.18,.46)
ORDERS = (8,12,18,26)
CASES = [(s,d) for d in SIZES for s in BODIES]


def axes():
    az,el,tx = directions(False)
    s,v,h = looks_of(np.repeat(az,len(el)),np.tile(el,len(az)))
    r,a,b = looks_of(np.array([tx[0]]),np.array([tx[1]]))
    p,q = np.stack([a,b],axis=1),np.stack([v,h],axis=1)
    return s,r,q,p


def project(q,p):
    return (q@p.transpose(0,2,1))[:,[0,1,0,1],[0,1,1,0]]


def setup(name,size,bodies=BODIES):
    widths,angles,keyword = bodies[name]
    w = np.array(widths)
    u = rotate(angles)
    k = size/np.linalg.norm(w)
    s,r,q,p = axes()
    amplitude = k*k*w.prod()/(4*np.pi)
    if keyword=='mu':
        p,q = np.cross(p,r[:,None]),np.cross(q,s[:,None])
        amplitude = -amplitude
    p,q = p@u,q@u
    a,b = (.5*k*(v@u) for v in (s+r,s-r))
    first = np.prod(np.sinc(a*w/np.pi),axis=1)
    phase = amplitude*np.exp(1j*k*((s+r)@CENTER))
    return w,k,a,b,q,p,first,phase


def sectors(w,n):
    """One representative of each opposite pair in the difference box."""
    nodes,weight = np.polynomial.legendre.leggauss(n)
    nodes,weight = (nodes+1.)*.5,weight*.5
    shape = (n,n,n)
    t = nodes[:,None,None]
    for i in range(3):
        j,l = (i+1)%3,(i+2)%3
        def scaled(a):
            c = np.arcsinh(a)
            return np.sinh(c*nodes)/a,weight*(c/a)*np.cosh(c*nodes)
        v,h = scaled(w[j]/w[i])
        z,g = scaled(w[l]/w[i])
        u = np.empty((*shape,3))
        u[...,i] = w[i]*t
        u[...,j] = w[j]*t*v[None,:,None]
        u[...,l] = w[l]*t*z[None,None,:]
        jac = 2*w.prod()*t*t*weight[:,None,None]*h[None,:,None]*g[None,None,:]
        yield u.reshape(-1,3),jac.ravel(),j,l


def green(u,k,weight):
    """Six symmetric components. Separate the static singularity."""
    dist = np.linalg.norm(u,axis=1)
    normal = u/dist[:,None]
    left,right = np.triu_indices(3)
    eye = (left==right).astype(float)
    nn = normal[:,left]*normal[:,right]
    scale = (weight/(4*np.pi*dist**3))[:,None]
    z = k*dist[:,None]
    wave = np.exp(-1j*z)
    g = np.expm1(-1j*z)+1j*z*wave
    transverse = z*z*wave-g
    residual = (2*g-transverse)*nn+transverse*eye
    return scale*(3.*nn-eye),scale*residual


def terms(name,size,n,bodies=BODIES):
    w,k,a,b,q,p,first,phase = setup(name,size,bodies)
    # The dyad is even under full inversion. Pair opposite offsets
    # before quadrature, giving the cosine of the difference phase.
    left,right = np.triu_indices(3)
    total = np.zeros((len(a),len(left)),complex)
    if n:
        for pos,weights,j,l in sectors(w,n):
            overlap = w-pos
            weight = weights*np.prod(overlap/w,axis=1)
            static,dynamic = green(pos,k,weight)
            for start in range(0,len(a),32):
                part = slice(start,start+32)
                spatial = np.ones((len(a[part]),len(pos)))
                for d in range(3):
                    spatial *= np.sinc(np.outer(a[part,d]/np.pi,overlap[:,d]))
                for sign in ((1,1),(1,-1),(-1,1),(-1,-1)):
                    flips = np.ones(3)
                    flips[[j,l]] = sign
                    f = spatial*np.cos((b[part]*flips)@pos.T)
                    g = (f-first[part,None])@static+f@dynamic
                    total[part] += g*(flips[left]*flips[right])
    integral = np.zeros((len(a),3,3),complex)
    integral[:,left,right] = integral[:,right,left] = total
    integral -= np.diag(prism(w))[None]*first[:,None,None]
    return first[:,None]*project(q,p),project(q@integral,p),phase


def error_bound(delta,size,phase):
    scale = 1.+.5*size**2
    r = abs(delta)*scale
    assert 0.<r<1. and 0.<size<=1.
    return float(abs(phase).max()*abs(delta)*r*r/(1.-r))


def response(first,second,phase,scale):
    delta = law(scale)-1.
    return (phase*delta)[:,None]*(first+delta*second)


def run(index,orders):
    name,size = CASES[index]
    for n in orders:
        start,tick = perf_counter(),process_time()
        a,b,p = terms(name,size,n)
        wall,cpu = perf_counter()-start,process_time()-tick
        report('box_dynamic',start,index=index,kind=name,kD=size,n=n,first=pack(a),second=pack(b),
               phase=pack(p),wall=wall,cpu_s=cpu)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(CASES)))
    p.add_argument('--orders',nargs='+',type=int,default=ORDERS)
    run(**vars(p.parse_args()))
