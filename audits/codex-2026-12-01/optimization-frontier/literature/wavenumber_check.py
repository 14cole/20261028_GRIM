"""Control for narrow dispersive features using complex wavenumber as the parameter.

Sample the analytic, phase-extracted free-space kernel along real positive k,
then evaluate its Chebyshev series at the actual complex k of each material.
Material table semantics are GHOST's linear interpolation on eps and mu.
"""
import json
from pathlib import Path
import numpy as np
from numpy.polynomial.chebyshev import chebval
from scipy.fft import dct
from phase_frequency import fixtures, exact, multiplier, error

line = 10.37

def eps(f):
    return 3.2 + .002*line**2 / (line**2-f**2+1j*.08*f)

knots = np.r_[2., 9., 10., line+np.array([-.2,-.08,-.04,-.02,0,.02,.04,.08,.2]), 11., 12.,15.]
vals=eps(knots)

def tab(f):
    return np.interp(f,knots,vals.real)+1j*np.interp(f,knots,vals.imag)


def full_model(hold, media, g, lo=3.2, hi=30.):
    # Parameter is k / k_vac(1 GHz), dimensionless; bounds stated before evaluation.
    z=hold*media
    zlo,zhi=np.log(lo),np.log(hi)
    u=(2*np.log(z)-zlo-zhi)/(zhi-zlo)
    truth=np.concatenate([exact([f],m,g) for f,m in zip(hold,media)])
    weight=np.concatenate([multiplier(np.array([f]),m,g['sep'],True) for f,m in zip(hold,media)])
    results={}
    for n in (12,16,24,32):
        t=np.cos(np.arange(n)*np.pi/(n-1))
        train=np.exp((zlo+zhi)/2+(zhi-zlo)/2*t)
        functions=exact(train,1.,g)*multiplier(train,1.,g['sep'],True)
        # DCT-I produces the interpolating Chebyshev coefficients.
        coefs=dct(functions,axis=0,type=1)/(n-1)
        coefs[[0,-1]]*=.5
        model=np.moveaxis(chebval(u,coefs),-1,0)/weight
        results[n] = error(model,truth)
    return dict(max_abs_imag_chebyshev_coord=float(max(abs(u.imag))),
                real_wavenumber_GHz_bounds=[lo,hi],max_pair_relative_S_K=results)

g=fixtures(64,2.)
f=np.unique(np.r_[np.linspace(2.03,14.98,63),knots[1:-1]])
out={}
for name,material in [('Lorentz',np.sqrt(eps(f))),('tabulated',np.sqrt(tab(f))),('constant_loss',np.full_like(f,1.78,dtype=complex)-.045j)]:
    out[name]=full_model(f,material,g)
Path('wavenumber.json').write_text(json.dumps(out,indent=2)+'\n')
for name,res in out.items():print(name,res)
