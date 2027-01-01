"""Use known internal wavelengths to size the grid before any volume solve."""
from argparse import ArgumentParser
from contextlib import nullcontext
from time import perf_counter,process_time
from unittest.mock import patch
import math

import numpy as np

from fullwave import solve,volume
from fullwave.refinement import compare_samples,MAIN,WEAK
from orchestration.checks.full_wave.bodies import ball_mesh
from .metrics import report
from .octant_control import Convolution as Full
from .prism_sweeps import pack
from .tensor_cases import directions,compare
from .tensor_reference import R,CENTER,Profile,C0,coefficients,pattern


# All shapes share the same triangulation. Keep two additional materials
# separate from the three cases used to study the cell testing rule.
CATALOG = {
    'electric':(2.73,2.25,1.),
    'magnetic':(2.73,2.25,1.18),
    'dense':(2.73,3.75,1.),
    'loss':(2.21,4.5-.16j,1.12-.035j),
    'mixed':(2.42,1.76,1.61),
}


# Reserve these media until the 24-cell internal target has been selected.
VALIDATION = {
    'lossy_pair':(1.82,3.1-.21j,1.31-.1j),
    'low_loss':(2.06,4.15,1.02),
    'magnetic_high':(2.37,1.06,2.9),
    'higher':(1.55,5.47-.011j,1.),
    'faint':(2.91,1.18,1.07),
}


def args(name,ppw,subdivision=4):
    ka,eps,mu = (CATALOG|VALIDATION)[name]
    index = abs(eps*mu)**.5
    n = max(16,math.ceil(12*ka/math.pi),math.ceil((24 if ppw=='release' else ppw)*ka*index/math.pi))
    az,el,tx = directions(False)
    medium = dict(eps=dict(diagonal=[eps]*3))
    if mu!=1.:
        medium['mu'] = mu
    f = ka*C0/(2*np.pi*R*1.e9)
    opts = dict(threads=1,volume_cells=n,volume_extrapolate=True,
                power_check='passive' if complex(eps+mu).imag else 'lossless')
    if ppw=='release':
        # Keep testing the automatic volume grid even when the tensor
        # input can be represented by the scalar transmission solver.
        del opts['volume_cells']
    job = dict(mesh=ball_mesh(R,subdivision)+CENTER,frequencies=[f],azimuths=az,elevations=el,
               transmitter=tx,materials={'a':medium},blocks={'*':dict(minus='a',plus='air')},
               progress=None,options=opts)
    q = Profile((eps,0.,0.),(mu,0.,0.))
    def series(degree):
        ab = coefficients(q,ka,degree=degree,analytic=True)
        return pattern(ab,ka/R,np.repeat(az,len(el)),np.tile(el,len(az)),tx)
    ref = series(28)
    meta = dict(name=name,ka=ka,eps=[complex(eps).real,complex(eps).imag],
                mu=[complex(mu).real,complex(mu).imag],ppw=ppw,actual_ppw=n*math.pi/(ka*index),
                subdivision=subdivision,options=opts,ghz=f,series_change_m=float(abs(ref-series(18)).max()))
    return job,ref,meta


def result(x,ref,fine,coarse):
    state = compare_samples(fine,coarse)
    flags = state.relative>np.where(state.main,MAIN,WEAK)
    err = compare(x,ref,False)
    diff = compare_samples(x,ref,reference=True)
    failed = (abs(diff.db)>3.)&(abs(ref)>diff.peak*1.e-12)
    return dict(err,flags=int(flags.sum()),quiet=int((failed&~flags&diff.main).sum()),
                quiet_weak=int((failed&~flags&~diff.main).sum()))


def run(name,ppw,subdivision,release=False):
    if release:
        if ppw is not None:
            raise ValueError("Release uses the default grid")
        ppw = 'release'
    elif ppw is None or name in VALIDATION:
        raise ValueError("The fixed-resolution trials use the original media and a grid setting")
    job,ref,meta = args(name,ppw,subdivision)
    start,cpu = perf_counter(),process_time()
    with nullcontext() if release else patch.object(volume,'Convolution',Full):
        try:
            out = solve(**job)
        except ValueError as e:
            report('resolution_refused',start,**meta,reason=str(e),cpu_s=process_time()-cpu)
            return
    wall,ticks = perf_counter()-start,process_time()-cpu
    if release:
        model = out.diagnostics[0]['coarser']['volume_resolution']
        assert model['requested_ppw']==24 and model['automatic'] and not model['unresolved']
        np.testing.assert_allclose(model['cells_per_wavelength'],meta['actual_ppw'],rtol=1.e-7)
    x = out.field.reshape(-1,4)
    a,b = (t.reshape(-1,4) for t in out.comparison())
    report('resolution',start,**meta,wall=wall,cpu_s=ticks,details=out.diagnostics[0],
           score=result(x,ref,a,b),truth=pack(ref),field=pack(x),fine=pack(a),coarse=pack(b))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CATALOG|VALIDATION)
    p.add_argument('ppw',nargs='?',type=int,choices=[0,12,16,20,24])
    p.add_argument('--release',action='store_true')
    p.add_argument('--subdivision',type=int,default=4)
    run(**vars(p.parse_args()))
