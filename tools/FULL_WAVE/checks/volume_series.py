"""Profile actual volume sweeps, including both grids and overlapping geometry work."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume,mean_field
from orchestration.checks.full_wave.bodies import ball_mesh
from .prism_sweeps import pack
from .metrics import report
from .tensor_cases import directions
from .tensor_reference import R,CENTER,Profile,PROFILES,C0,material,coefficients,pattern


# Field strength, power and symmetry are checked elsewhere. The purpose of
# these cases is to isolate work repeated at nearby direct frequencies.
CASES = ('glass','ferrite','table','mapped','graded','weak','mono')
GRID = dict(glass=16,ferrite=18,table=14,mapped=14,graded=14,weak=None,mono=12)
COMPARE = {'glass','mapped','weak'}
K = np.array([.56,.61,.66,.71,.76,.81])
DARK = np.array([.04,.07,.10,.13,.16,.19])
MEDIA = dict(glass=(2.25,1.),ferrite=(1.74-0.04j,1.35-0.08j),
             mono=(1.93,1.),weak=(1.0001-.00001j,1.))


def samples(name):
    x = DARK if name=='weak' else K
    return x,x*C0/(2*np.pi*R*1e9)


def parameters(f):
    return 2.2+.28*f-.03j,1.12-.1*f-.01j


def problem(name,folder):
    n = GRID[name]
    x,f = samples(name)
    az,el,tx = directions(name=='mono')
    if name=='table':
        table = Path(folder)/'law.csv'
        data = ['Frequency_GHz,eps_real,eps_imag,mu_real,mu_imag']
        for z in [.1,.5]:
            e,m = parameters(z)
            data.append(f'{z},{e.real},{e.imag},{m.real},{m.imag}')
        table.write_text('\n'.join(data)+'\n',encoding='ascii')
        spec = dict(table=table.name)
    elif name in MEDIA:
        e,m = MEDIA[name]
        spec = dict(eps=e)
        if m!=1.:
            spec.update(mu=m)
    else:
        p = PROFILES['constant' if name=='mapped' else 'radial']
        kind = 'linear' if name=='mapped' else 'smooth'
        spec = dict(eps=material(p.eps,kind),mu=material(p.mu,kind))
    opts = dict(threads=1)
    if n is not None:
        opts.update(volume_cells=n,volume_extrapolate=name in COMPARE)
    return dict(mesh=ball_mesh(R,3 if name=='weak' else 4)+CENTER,
                frequencies=f,azimuths=az,elevations=el,transmitter=tx,
                materials={'medium':spec},blocks={'*':dict(minus='medium',plus='air')},
                options=opts,root=folder,progress=None)


def reference(name,size,f):
    az,el,tx = directions(name=='mono')
    if name=='weak':
        from .radial_precision import cartesian,evaluate
        return cartesian(evaluate('weak',size,14,60),size)
    if name in MEDIA or name=='table':
        e,m = parameters(f) if name=='table' else MEDIA[name]
        profile = Profile((e,0.,0.),(m,0.,0.))
    else:
        profile = PROFILES['constant' if name=='mapped' else 'radial']
    ab = coefficients(profile,size,degree=20,tolerance=1.e-12,analytic=name!='graded')
    return pattern(ab,size/R,np.repeat(az,len(el)),np.tile(el,len(az)),tx)


def capture(name,fn,history):
    def measured(*a,**kw):
        start,cpu = perf_counter(),process_time()
        out = fn(*a,**kw)
        record = history.setdefault(name,dict(calls=0,cpu_s=0.,wall=0.))
        record['cpu_s'] += process_time()-cpu
        record['wall'] += perf_counter()-start
        record['calls'] += 1
        return out
    return measured


def run(name,label):
    with TemporaryDirectory() as folder, ExitStack() as stack:
        args = problem(name,folder)
        history = {}
        for mod,items in [(volume,('_grid','fraction','project','_fields')),
                          (volume.Convolution,('__init__','apply')),
                          (mean_field,('surface','correlate'))]:
            for key in items:
                stack.enter_context(patch.object(mod,key,capture(key,getattr(mod,key),history)))
        start,cpu = perf_counter(),process_time()
        out = solve(**args)
        wall,seconds = perf_counter()-start,process_time()-cpu
    fields = out.field.reshape(-1,len(args['frequencies']),4)
    assert np.isfinite(fields).all()
    report('volume_series',start,name=name,label=label,values=pack(fields),wall=wall,cpu_s=seconds,
           details=out.diagnostics,profile=history)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('label')
    run(**vars(p.parse_args()))
