"""Check automatic material grids against independent translated sphere solutions."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import spatial,solve,volume
from orchestration.checks.full_wave.bodies import ball_mesh
from .electrical_cells import result
from .metrics import report
from .prism_sweeps import pack
from .tensor_cases import directions,compare
from .tensor_reference import (CENTER,C0,R,Profile,PROFILES,coefficients,pattern,material)


JOBS = {
    'uniform':(2.3,'none',Profile((5.9,0.,0.),(1.05,0.,0.))),
    'radial':(1.85,'none',PROFILES['radial']),
    'warped':(1.42,'linear',PROFILES['constant']),
    'graded':(2.14,'none',Profile((3.7-.12j,.63-.03j,.63-.03j),(1.,0.,0.))),
}


def truth(name):
    ka,mode,p = JOBS[name]
    az,el,tx = directions(False)
    ab = coefficients(p,ka,degree=24,tolerance=1.e-12,analytic=name in ('uniform','warped'))
    return pattern(ab,ka/R,np.repeat(az,len(el)),np.tile(el,len(az)),tx)


def create(path,name):
    ka,mode,p = JOBS[name]
    az,el,tx = directions(False)
    f = ka*C0/(2*np.pi*R*1.e9)
    n = 5 if name=='uniform' else 33
    axes = [np.linspace(-1.2,1.2,n)*R+y for y in CENTER]
    coords = np.stack(np.meshgrid(*axes,indexing='ij'),axis=-1)
    properties = {}
    path = Path(path)
    model = {}
    for key in ('eps','mu'):
        law = getattr(p,key)
        if key=='mu' and name in ('uniform','graded'):
            model[key] = law[0]
            continue
        tensor = material(law,mode)(coords.reshape(-1,3),f).reshape((n,n,n,3,3))
        if name in ('graded','uniform'):
            values = tensor[:,:,:,0,0]
            np.testing.assert_allclose(tensor,values[:,:,:,None,None]*np.eye(3),atol=1.e-15)
        else:
            values = tensor
        properties[key] = np.asfortranarray(values) if key=='mu' else np.ascontiguousarray(values)
        model[key] = dict(grid='properties.npz')
    np.savez_compressed(path/'properties.npz',x_m=axes[0],y_m=axes[1],z_m=axes[2],**properties)
    return dict(mesh=ball_mesh(R,4)+CENTER,frequencies=[f],azimuths=az,elevations=el,
                transmitter=tx,progress=None,root=path,materials={'a':model},
                blocks={'*':dict(minus='a',plus='air')},
                options=dict(threads=1,power_check='lossless' if name=='uniform' else 'passive'))


def evaluate(case,policy,plan):
    ref = truth(case)
    with TemporaryDirectory() as raw, ExitStack() as controls:
        job = create(raw,case)
        # The original policy read headers only. Preserve all other
        # settings, including extrapolation and the stopping tolerance.
        if policy=='header':
            original = volume._wavelength_index
            def header(*args,**kwargs):
                kwargs.pop('read_grids',None)
                return original(*args,**kwargs)
            controls.enter_context(patch.object(volume,'_wavelength_index',header))
            controls.enter_context(patch.object(spatial,'homogeneous',lambda laws,**kw:(laws,[])))
        meta = dict(name=case,policy=policy,ka=JOBS[case][0],ghz=job['frequencies'][0],options=job['options'])
        start,cpu = perf_counter(),process_time()
        try:
            out = solve(**job,plan=plan)
        except ValueError as exc:
            report('npz_refused',start,**meta,cpu_s=process_time()-cpu,reason=str(exc))
            return
        wall,ticks = perf_counter()-start,process_time()-cpu
    if plan:
        report('npz_plan',start,**meta,plan=out,wall=wall,cpu_s=ticks)
        return
    x = out.field.reshape(-1,4)
    if out.change_field is not None:
        a,b = (z.reshape(-1,4) for z in out.comparison())
        meta.update(fine=pack(a),coarse=pack(b))
        scorecard = result(x,ref,a,b)
    else:
        scorecard = compare(x,ref,False)
    report('npz_waves',start,**meta,score=scorecard,detail=out.diagnostics[0],
           wall=wall,cpu_s=ticks,truth=pack(ref),values=pack(x))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('case',choices=JOBS)
    p.add_argument('policy',choices=['header','auto'])
    p.add_argument('--plan',action='store_true')
    evaluate(**vars(p.parse_args()))
