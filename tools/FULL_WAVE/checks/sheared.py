"""Separate phase error from a slanted generator from the actual wall thickness."""
from argparse import ArgumentParser
from itertools import product
from time import perf_counter,process_time

import numpy as np

from .plane_prism import STACKS,cell,reflection
from .metrics import report


NAMES = ['thin','middle','thick','air','matched']
COUNTS = [1,2,4,8]
SIDES = [.1,.05]
SLOPES = [0.,1.,3.,5.,10.]


def parallel(k,layers,n,s):
    """Discrete normal incidence, with E in the direction of the shear."""
    value,flux = 0j,1.+0j
    for d,eps,mu in layers:
        h = k*d/n
        u,v = h*mu,h*eps
        alpha = 1.-u*v*s*s/12.
        a,b,c = alpha-u*v/3.,u,-v*(alpha-u*v/12.)
        for _ in range(n):
            value,flux = a*value+b*flux,c*value+a*flux
            scale = np.maximum(abs(value),abs(flux))
            value /= scale
            flux /= scale
    return (1j*value-flux)/(1j*value+flux)


def quadratic(k,layers,n,s):
    """Eliminate the two transverse moments and the tangential parabola."""
    value,flux = 0j,1.+0j
    for d,eps,mu in layers:
        h = k*d/n
        u,v = 1./(h*mu),h*eps
        bubble = u/3.-v*(1./30.+s*s/180.)
        correction = (v/12.)**2/bubble
        a,b = u-v/3.-correction,-u-v/6.-correction
        for _ in range(n):
            value,flux = a*value+flux,(a+b)*(a-b)*value+a*flux
            scale = np.maximum(abs(value),abs(flux))
            value /= scale
            flux /= scale
    return (1j*value-flux)/(1j*value+flux)


def trial(name,side,n,s,*,method='linear',**kwargs):
    start,cpu = perf_counter(),process_time()
    layers = STACKS[name]
    k = 2.*np.pi
    theta,phi = np.meshgrid(np.arange(0.,86.,5.),np.arange(0.,360.,15.))
    theta,phi = theta.ravel(),phi.ravel()
    exact = reflection(k,layers,theta)
    flat = reflection(k,layers,theta,n)
    m,residual = cell(k,layers,theta,phi,side/np.sqrt(2.),n,shear=s,**kwargs)
    passivity = np.linalg.svd(m,compute_uv=False)
    assert passivity.max()<1.+2.e-8 and residual<1.e-7
    if name=='air':
        np.testing.assert_allclose(passivity,1.,atol=2.e-8,rtol=0.)
    # At normal incidence the grid supports two independent eigendirections.
    # Rotate the sheared and unsheared coefficients into each requested frame.
    normals = theta==0.
    slip = parallel(k,layers,n,s) if method=='linear' else flat[0,0]
    other = flat[0,0]
    if method=='quadratic':
        slip,other = quadratic(k,layers,n,s),quadratic(k,layers,n,0.)
    p = np.deg2rad(phi[normals])
    basis = np.stack([-np.sin(p),np.cos(p)],axis=1)
    normal = other*np.eye(2)+(slip-other)*basis[:,:,None]*basis[:,None,:]
    check = float(abs(m[normals]-normal).max())
    assert check<1.e-7,check
    co = np.diagonal(m,axis1=1,axis2=2)
    fn = abs(m-exact[:,:,None]*np.eye(2))
    error = 20.*np.log10(np.maximum(abs(co),1.e-15)/np.maximum(abs(exact),1.e-15))
    band = abs(exact)>=.01
    i,a,b = np.unravel_index(int(fn.argmax()),fn.shape)
    rows = [[d,e.real,e.imag,u.real,u.imag] for d,e,u in layers]
    trial_info = {} if method=='linear' else dict(method=method,unknowns=(4+kwargs['extra'])*n*len(layers)-1)
    report('shear',start,**trial_info,name=name,side=side,n=n,s=s,layers=rows,cpu_s=process_time()-cpu,
           looks=len(theta),normal_check=check,normal_error=float(abs(slip-exact[0,0])),
           normal_flat=float(abs(flat[0,0]-exact[0,0])),max_flat=float(abs(flat-exact).max()),
           error=float(fn.max()),cross=float(abs(m[:,[0,1],[1,0]]).max()),
           worst_dB=float(abs(error[band]).max(initial=0.)),weak_dB=float(abs(error[~band]).max(initial=0.)),
           over3=int(np.count_nonzero(band&(abs(error)>3.))),main=int(band.sum()),
           weak_over3=int(np.count_nonzero(~band&(abs(error)>3.))),theta=float(theta[i]),
           bearing=float(phi[i]),pol=['TE','TM'][a]+'/'+['TE','TM'][b],
           residual=residual,largest=float(passivity.max()),smallest=float(passivity.min()))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--names',nargs='+',choices=NAMES,default=NAMES)
    opt = p.parse_args()
    for args in product(opt.names,SIDES,COUNTS,SLOPES):
        trial(*args)
