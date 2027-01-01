"""Independent test of the first variation with the remeshing displacement."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from fullwave.files import frame
from fullwave.solver import Options,_input,_model,_preflight
from orchestration.checks.full_wave import bodies
from .baseline import fixture
from .ghost_compare import mesh,data,FREQUENCIES
from .shape_variation import solve_currents,evaluate
from .metrics import report


SETTINGS = dict(small=(220,.23,.8),medium=(940,.19,.72),large=(2450,.16,.6))
CASES = dict(ball=(1.,1.3091,2.,3.),can=(.75,1.5,2.),disk=(1.5,3.),spindle=(1.,),
             fin=(FREQUENCIES['fin'],),duct=(FREQUENCIES['duct'],))


def test_body(name,ghz):
    if name in ('fin','duct'):
        source = Path('scratch')/f'ghost-{name}-{ghz:g}-2.5-32.npz'
        with np.load(source) as f:
            theta,control = f['theta'],f['truth']
        return mesh(name,72)[0][0],np.zeros_like(theta),90.-theta,control,(data(name)[0][0][-1],2)
    t,az,el,truth = fixture(name,ghz)
    return t,az,el,truth,(.1 if name=='ball' else bodies.ROUND[name][0],1)


def key(name,ghz,size):
    return f"{name}-{ghz:g}-{size}"


def run(name,ghz,size,plan,threads,*,observer=None):
    assert ghz in CASES[name]
    t,az,el,truth,body = test_body(name,ghz)
    start,work = perf_counter(),process_time()
    minimum,spacing,grading = SETTINGS[size]
    opts = Options(threads=threads,quality='standard',minimum=minimum,spacing=spacing,
                   grading=grading,algorithm='dense',angular_interpolation=False,
                   compress_rhs=False,precision='double',align=False,interior_points=0)
    v,b = frame(az,el)
    scene = _model(*_input(t,'m'),None,{},'.',opts,None,ghz)
    assert scene.kind=='pec'
    p = _preflight(scene,ghz,len(az),opts,None,None)
    assert p.operator.share>0.
    d = p.diagnostics
    lab = key(name,ghz,size)
    estimated = d['estimated_bytes']+int(p.operator.size*len(az)*160)
    common = dict(name=name,ghz=ghz,size=size,label=lab,estimated=estimated,
                  expected=d['estimated_seconds'],dof=p.operator.size,sectors=len(p.blocks),
                  order=p.symmetry.order,mesh_seconds=perf_counter()-start,alerts=p.alerts)
    if plan:
        return report('shape_plan',start,**common)
    if estimated>3.5e9:
        return report('refused',start,reason='Above the 3.5 GB experiment cap',**common)
    begin = perf_counter()
    r,pol,field,x,unfold = solve_currents(p,v,b,threads)
    after = perf_counter()
    if observer is not None:
        return observer(p,r,field,x,unfold,truth,az,el,start,work,begin,after,common)
    result,h,shift = evaluate(p,scene.mesh.triangles,r,x,field,unfold,body)
    scale = None
    if name=='ball':
        step = 1.e-5
        exact = (bodies.ball_field(.1*(1+step),ghz)-bodies.ball_field(.1*(1-step),ghz))/(2*step)
        scale = float(abs(result['scale'][:,:2]-exact).max()/abs(exact))
    sample,_,_ = evaluate(p,scene.mesh.triangles,r,x,field,unfold,body,'three')
    assert all(np.isfinite(q).all() for q in result.values())
    result.update(sample=sample['surface'],reference=truth,azimuth=az,elevation=el)
    np.savez(Path('scratch')/('shape-'+lab+'.npz'),**result)
    report('shape_variation',start,**common,solve_s=after-begin,variation_s=perf_counter()-after,
           cpu_s=process_time()-work,directions=len(r),height=h,shift=shift,scale=scale)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('ghz',type=float)
    p.add_argument('size',choices=SETTINGS)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
