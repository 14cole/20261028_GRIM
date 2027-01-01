"""Short numerical installation check. Requires only the portable distribution."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import numpy as np
import scipy
from scipy.special import spherical_jn, spherical_yn

from . import native, solve
from .materials import C0
from .review import read


def sphere():
    """Octahedral grid on the unit sphere with consistent outward normals."""
    panels = np.eye(3)[None] * np.array(np.meshgrid(*[[-1.,1.]]*3)).reshape(3,-1).T[:,:,None]
    flip = np.linalg.det(panels)<0.
    panels[flip] = panels[flip,::-1]
    for _ in range(3):
        a,b,c = panels.swapaxes(0,1)
        mid = panels + np.roll(panels,-1,axis=1)
        mid /= np.linalg.norm(mid,axis=2)[:,:,None]
        d,e,f = mid.swapaxes(0,1)
        panels = np.concatenate([np.stack(points,axis=1)
                                 for points in [(a,d,f),(d,b,e),(f,e,c),(d,e,f)]])
    return panels


def series(k,radius,material):
    """Backscatter in meters from tangential field continuity, exp(+jwt)."""
    x = k*radius
    n = np.arange(1,19)
    # Exterior regular and outgoing Riccati-Bessel functions.
    def pair(fun,z):
        value = fun(n,z)
        return z*value, value+z*fun(n,z,derivative=True)
    u,du = pair(spherical_jn,x)
    v,dv = pair(spherical_yn,x)
    h,dh = u-1j*v,du-1j*dv
    if material is None:
        electric,magnetic = du/dh,u/h
    else:
        eps,mu = material['eps'],material['mu']
        m = np.sqrt(eps*mu)
        w,dw = pair(spherical_jn,m*x)
        def matched(property_value):
            slope = m*dw/property_value
            return (u*slope-du*w)/(h*slope-dh*w)
        electric,magnetic = matched(eps),matched(mu)
    return 1j/k * np.sum((n+.5)*(-1.)**n*(electric-magnetic))


def trial(folder,material):
    name = 'metal' if material is None else 'magnetic'
    ghz,radius = .61,.10
    k = ghz*2.e9*np.pi/C0
    center = np.array([.081,-.032,.019])
    triangles = radius*sphere()+center
    az,el = np.array([0.,33.,91.,208.]),np.array([-28.,0.,17.])
    kwargs = {} if material is None else dict(blocks={'*':dict(minus='body',plus='air')},
                                               materials=dict(body=material))
    result = solve(triangles,[ghz],az,el,**kwargs,progress=None,
                   options=dict(threads=1,algorithm='dense',quality='survey',minimum=480))
    target = folder/(name+'.grim')
    result.save(target)
    data = read(target)
    if not all(np.array_equal(actual,expected) for actual,expected in zip(
            data.axes,(az,el,[ghz],['VV','HH','VH','HV']))) or not np.array_equal(data.field,result.field):
        raise ValueError(f'{name} field changed during the archive round trip')
    # Evaluate the translation phase independently of the solver's frame.
    a,e = np.deg2rad(az[:,None]),np.deg2rad(el)
    x,y,z = center
    distance = np.cos(e)*(x*np.cos(a)+y*np.sin(a))+z*np.sin(e)
    control = series(k,radius,material)*np.exp(2j*k*distance.ravel())
    field = data.field.reshape(-1,4)
    ratio = field[:,:2]/control[:,None]
    residual = result.diagnostics[0]['relative_residual']
    if not np.isfinite(residual) or not np.isfinite(ratio).all() or np.any(abs(ratio)==0.):
        raise ValueError(f'Invalid {name} result')
    worst = float(np.max(abs(20*np.log10(abs(ratio)))))
    complex_error = float(np.max(abs(ratio-1.)))
    leakage = float(np.max(abs(field[:,2:]))/np.max(abs(control)))
    if worst>.5 or complex_error>.08 or leakage>.01 or residual>1.e-6:
        raise ValueError(f'{name} failed. Worst {worst:g} dB, relative complex error {complex_error:g}, '
                         f'cross leakage relative to co-polar {leakage:g}, residual {residual:g}')
    return dict(name=name,ghz=ghz,looks=len(control),dof=result.diagnostics[0]['dof'],
                worst_dB=worst,complex_error=complex_error,relative_cross=leakage,residual=residual)


def run():
    folder = Path(__file__).resolve().parent/'lib'
    name = 'wave.dll' if sys.platform=='win32' else 'wave.so'
    manifest = json.loads((folder/'manifest.json').read_text(encoding='utf8'))
    digest = hashlib.sha256((folder/name).read_bytes()).hexdigest()
    if digest!=manifest['files'][name]:
        raise ValueError(f'{name} differs from the supplied native manifest')
    width = native.library().fw_lanes()
    with TemporaryDirectory() as work:
        tests = [trial(Path(work),m) for m in (None,dict(eps=2.2-.12j,mu=1.15-.04j))]
    return dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,
                platform=sys.platform,library=name,sha256=digest,lanes=width,checks=tests)


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    try:
        print(json.dumps(run(),allow_nan=False,indent=2))
    except KeyboardInterrupt:
        return 130
    except (ValueError,OSError,KeyError,RuntimeError,MemoryError) as exc:
        print(f"Installation check failed. {exc or 'Insufficient memory'}",file=sys.stderr)
        return 2
    return 0


if __name__=='__main__':
    sys.exit(main())
