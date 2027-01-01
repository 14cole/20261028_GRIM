"""Postprocess a smooth target with different normal motion choices."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from fullwave import solver
from fullwave.alignment import align
from fullwave.assembly import quadrature
from fullwave.symmetry import fold_looks
from fullwave.topology import normals,norm
from orchestration.checks.full_wave.bodies import ball_mesh
from .metrics import report
from .radius_motion import weighted
from .shape_variation import reaction
from .star_cases import AZ,EL,CASES
from .star_fit import project_patch,contribution
from .star_series import ETA
from .traction import collect,restore
from .volume_series_report import error


GRIDS = dict(tiny=dict(minimum=250,spacing=.218,grading=.8),
             mid=dict(minimum=740,spacing=.167,grading=.69),
             standard={})
MODES = ('field','facet','rawfit','patch','analytic')


def geometry(shape,load,depth):
    v = ball_mesh(1.,depth)
    t = shape.point(v.reshape(-1,3)).reshape(v.shape)
    model = dict(blocks={'0':dict(plus='air',minus='pec')})
    media = None
    if isinstance(load,tuple):
        media = [load]
        model.update(materials=dict(fill=dict(eps=load[0],mu=load[1])))
        model['blocks']['0']['minus'] = 'fill'
    elif load:
        model['blocks']['0']['impedance'] = load
    return (t,np.zeros(len(t),np.int32),('0',)),model,media


def analytic(shape,frame,x,n):
    y = x if frame is None else frame.origin+x@frame.axes.T
    d = y-shape.center
    hit = shape.point(d/norm(d)[:,None])
    delta = hit-y
    if frame is not None:
        delta = delta@frame.axes
    return (delta*n).sum(1)


def estimate(t,normal,cad,shape,frame,k,z,inner,rule):
    x = rule[:,:3]@t
    y = x.reshape(-1,3)
    n = np.repeat(normal,len(rule),axis=0)
    flat,h,shear,audit = project_patch(cad,y,n)
    d = analytic(shape,frame,y,n)
    values = dict(facet=flat,rawfit=h,patch=h,analytic=d)
    audit.update(heights={key:float(abs(v).max()) for key,v in values.items()},
                 delta_h={key:float(abs(v-d).max()) for key,v in values.items()})
    delta = {key:v.reshape(x.shape[:2]) for key,v in values.items()}
    a,b = weighted(t,k,rule,delta,inner)
    if z:
        for label in ('patch','analytic'):
            a[label] = a[label]+contribution(t,k,z,rule,shear.reshape(*x.shape[:2],3,3),delta[label])
    return a,b,audit


def measure(name,grid,depth,plan):
    shape,load,ghz = CASES[name]
    mesh,model,media = geometry(shape,load,depth)
    opt = dict(threads=1,angular_interpolation=False,**GRIDS[grid])
    tag = f'{name}-{grid}-{depth}'
    z = 0. if isinstance(load,tuple) else load/ETA
    values,stats = [],[]
    with np.load(Path('scratch')/f'star-{name}-16.npz') as ref:
        y = ref['field']
    common = dict(label=tag,name=name,grid=grid,depth=depth,options=opt,ghz=ghz)
    start,work = perf_counter(),process_time()
    if plan:
        d = solver.solve(mesh,[ghz],AZ,EL,**model,options=opt,progress=None,plan=True)
        return report('plan',start,**common,details=d[0])
    cad,frame = align(mesh[0],solver.Options(**opt))
    def observe(p,r,pol,x,f,inner,threads):
        tic = perf_counter()
        unfold = fold_looks(p.symmetry,p.k,r,pol)[2]
        t = p.mesh.triangles
        assert np.all(abs(p.probe_sign)==1)
        n = normals(t)*p.probe_sign[:,None]
        rule = quadrature('twelve')
        pe,pm,audit = estimate(t,n,cad,shape,frame,p.k,z,inner,rule)
        cost = perf_counter()-tic
        delta = reaction(p.electric,x,pe)
        if p.magnetic is not None:
            other = reaction(p.magnetic,x,pm)
            for label,a in delta.items():
                a += other[label]
        v = dict(field=f.copy())
        for label,a in delta.items():
            v[label] = unfold(a)[:,[0,1,0,1],[0,1,1,0]]
        return v,dict(extra_s=perf_counter()-tic,geometry_s=cost,storage=x.nbytes,**audit)
    with collect(media,values,stats,observer=observe):
        out = solver.solve(mesh,[ghz],AZ,EL,**model,options=opt,progress=None)
    v, = values
    d, = out.diagnostics
    restore(v,np.repeat(AZ,len(EL)),np.tile(EL,len(AZ)),ghz,d)
    f = v['field']
    np.testing.assert_allclose(f,out.field.reshape(-1,4),atol=1.e-12*abs(f).max())
    np.savez(Path('scratch')/f'motion-{tag}.npz',**v)
    changes = {}
    for label in MODES:
        current = f if label=='field' else f+v[label]
        q = error(current[:,None,:],y[:,None,:])
        changes[label] = {k:q[k] for k in ('peak','band','dark','off','missed')}
    report('moving',start,**common,**stats[0],details=d,cpu_s=process_time()-work,changes=changes)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('grid',choices=GRIDS)
    p.add_argument('--depth',type=int,default=4)
    p.add_argument('--plan',action='store_true')
    measure(**vars(p.parse_args()))
