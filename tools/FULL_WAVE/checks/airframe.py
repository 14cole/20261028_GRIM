"""How much of the PRIME error is already present on the input geometry?"""
from argparse import ArgumentParser
from dataclasses import replace
import hashlib
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import displacement,remesh,solver
from fullwave.alignment import align
from fullwave.topology import index,norm,orient
from .austin import tables,compare
from .austin_download import REV
from .metrics import report
from .prime import surface,alignment,model


def distances(a,b):
    values = []
    data = displacement.compare(a,b,collect=lambda x,y,d: values.append(d))
    d = np.concatenate(values)
    assert len(d)==sum(data[g]['samples'] for g in ('input_to_mesh','mesh_to_input'))
    return dict(data,rms_m=float(np.sqrt(np.mean(d*d))),p99_m=float(np.quantile(d,.99)))


def geometric(name,mesh):
    start = perf_counter()
    a,b = [index(surface(name,k)*[-1.,-1.,1.]) for k in (mesh,'CC')]
    out = distances(a,b)
    report('geometry',start,name=name,mesh=mesh,faces=len(a.faces),control=len(b.faces),
           revision=REV,distances=out)


def remap(t,cc,choice,options,stats):
    _,local = align(t,options)
    cc = cc if local is None else (cc-local.origin)@local.axes
    target = index(cc)
    _,closed = orient(target)
    assert len(closed)==1 and closed.all()
    fit = remesh.fit_surface

    def modified(mesh,original,symmetry,h,cancel=None,clearance=None):
        """Keep crease selection, all edge operations, symmetry and movement caps fixed."""
        def set_target(other):
            m = replace(mesh,points=mesh.points.copy(),faces=mesh.faces.copy(),notes=mesh.notes.copy())
            out = fit(m,other,symmetry,h,cancel,clearance)
            np.testing.assert_array_equal(out.faces,mesh.faces)
            return out
        a = set_target(original)
        if choice in ('tangent','crease'):
            from .chord import reconstruct
            trial = reconstruct(original,mode=choice,cancel=cancel)
            refined = trial.split(original)
            if len(solver.contacts(refined,cancel)):
                raise ValueError('The reconstructed chords caused an intersection')
            b = set_target(refined)
        else:
            b = set_target(target) if choice=='refit' else a
        d = norm(b.points-a.points)
        assert not stats
        stats.update(faces=len(a.faces),moved=int((d>1.e-12*h).sum()),max_m=float(d.max()),
                     rms_m=float(np.sqrt(np.mean(d*d))),starting=distances(a,target),
                     ending=distances(b,target) if b is not a else None,
                     connectivity=hashlib.sha256(np.asarray(mesh.faces,'<i8').tobytes()).hexdigest())
        return b
    return modified


def run(name,choice,band,plan):
    ((ghz,(az,refs)),) = tables(name,band).items()
    options = solver.Options(angular_interpolation=False,
                             threads=1 if plan and choice in ('tangent','crease') else 4)
    stats = {}
    start = perf_counter()
    mesh = 'AA' if choice in ('refit','tangent','crease') else choice
    obj = surface(name,mesh)
    alignment(obj)
    xyz = obj*[-1.,-1.,1.]
    cc = surface(name,'CC')*[-1.,-1.,1.] if mesh!='CC' else xyz
    fn = remap(xyz,cc,choice,options,stats)
    args = dict(name=name,choice=choice,mesh=mesh,band=band,ghz=ghz,revision=REV,fit=stats,
                n_input=len(xyz),options=dict(angular_interpolation=False,threads=options.threads))
    try:
        with (patch.object(remesh,'fit_surface',fn),patch.object(solver,'fit_surface',fn)):
            out = solver.solve(xyz,[ghz],az,**model(name,band),options=options,plan=plan)
    except ValueError as exc:
        return report('refused',start,**args,reason=str(exc))
    if plan:
        return report('plan',start,**args,details=out[0])
    elapsed = perf_counter()-start
    f = out.field[:,0,0]
    assert f.shape==(361,4) and stats['faces']>0
    data = {k:compare(f[:,:2],az,v) for k,v in refs.items()}
    report('fields',start,**args,details=out.diagnostics[0],elapsed=elapsed,
           scores=data,fields=np.ascontiguousarray(f).view(float).tolist())


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['IVA','IVB','IVC'])
    p.add_argument('choice',choices=['AA','AB','BB','BC','CC','refit','tangent','crease'])
    p.add_argument('--band',type=int,choices=[1,2,3],default=2)
    p.add_argument('--geometry',action='store_true')
    p.add_argument('--plan',action='store_true')
    a = p.parse_args()
    if a.geometry:
        if a.plan or a.choice in ('refit','tangent','crease'):
            p.error('For geometric comparisons choose a supplied shape without --plan')
        geometric(a.name,a.choice)
    else:
        run(a.name,a.choice,a.band,a.plan)
