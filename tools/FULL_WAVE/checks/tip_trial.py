"""Follow peaks in the interior field while varying nose grading and formulation."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.spatial import cKDTree

from fullwave import solver,interior
from fullwave.native import project
from fullwave.remesh import _feature_edges,dot
from fullwave.topology import norm,unit,winding,check
from .baseline import fixture
from .ghost_compare import reference,bodies
from .large_pec import load
from .metrics import report,score


# Size at an isolated high angular defect and subsequent growth per meter.
# A single cutoff is shared by the controls and the finned assembly.
LIMITS = {'plain':None,'restore':(.14,.21),'long':(.16,.055),'wide':(.22,.033)}
PRACTICE = dict(thin=.01,medium=.12,half=.5,efie=0.,chief=0.)
BASE = Path('scratch')


def tips(mesh):
    """Find point singularities on the full CAD skin, before the symmetry cut."""
    t = mesh.triangles
    e = unit(np.roll(t,-1,axis=1)-t)
    angle = np.arccos(np.clip(-dot(e,np.roll(e,1,axis=1)),-1.,1.))
    total = np.bincount(mesh.faces.ravel(),weights=angle.ravel(),minlength=len(mesh.points))
    use = (total>0.) & (total<np.deg2rad(300.))
    use[_feature_edges(mesh,24.).ravel()] = False
    return mesh.points[use]


class Size:
    def __init__(self,points,h,bounds,base):
        self.base = base
        self.tree = cKDTree(points)
        self.floor,self.grow = bounds
        self.h = h
        self.pins = points if base is None else np.vstack([points,base.pins])

    def sizes_at(self,p):
        size = self.floor*self.h+self.grow*self.tree.query(p)[0]
        return size if self.base is None else np.minimum(size,self.base.sizes_at(p))


def profile(name):
    """A straight cone and an ogive with known, piecewise straight meridian."""
    radius = .061
    if name=='cone':
        front = [(0.,.31),(radius,0.)]
    elif name=='ogive':
        u = np.linspace(0.,1.,13)
        front = list(zip(radius*(2.-u)*u,.34*(1.-u)))
    else:
        raise ValueError('Choose an axisymmetric calibration body')
    return front+[(radius,-.30),(0.,-.30)]


def options(name,mode):
    opts = {}
    if name!='rocket':
        opts.update(algorithm='dense',spacing=.16,grading=.65,minimum=1200,
                    angular_interpolation=False)
    if mode in PRACTICE:
        opts.update(share=PRACTICE[mode])
    if mode in ('chief','efie'):
        opts.update(algorithm='symmetric')
        if mode=='chief':
            opts.update(chief_points=20)
    if mode=='fine':
        opts.update(quality='fine',spacing=.115,grading=.52,minimum=2000)
        if name=='rocket':
            opts.update(algorithm='axial',scratch_dir='scratch',scratch_gb=23.,fin_refine=True)
    return opts


def measured_mesh(mode,meta):
    original = solver.symmetric_mesh
    def produce(mesh,symmetry,h,**kwargs):
        points = tips(mesh)
        bounds = LIMITS.get(mode)
        if bounds and len(points):
            kwargs['clearance'] = Size(points,h,bounds,kwargs['clearance'])
        refined = original(mesh,symmetry,h,**kwargs)
        info = dict(points=points.tolist(),h=h)
        if len(points):
            t = refined.triangles
            distance = cKDTree(points).query(t.mean(axis=1))[0]
            size = norm(np.roll(t,1,axis=1)-t).max(axis=1)
            data = []
            for left,right in [(0.,2.),(2.,8.),(8.,16.)]:
                segment = size[(distance/h>=left)&(distance/h<right)]
                if len(segment):
                    data.append(dict(left=left,right=right,triangles=len(segment),
                                     median=float(np.median(segment)/h),largest=float(max(segment)/h)))
            info.update(neighborhoods=data)
        meta.update(tips=info)
        return refined
    return produce


def controls(path,mode,record):
    locate = interior.locations
    def select(t,h,count,cancel):
        check(cancel)
        if mode=='plain':
            x,d = locate(t,h,count,cancel)
            if len(x)!=count:
                raise ValueError('Could not establish the fixed interior set')
            np.save(path,x)
        else:
            x = np.load(path,allow_pickle=False)
            if mode=='chief':
                # Fit an independent set of interior rows. Hold out all the
                # original check points, including the worst one.
                extra,_ = locate(t,h,64,cancel)
                extra = extra[cKDTree(x).query(extra)[0]>.3*h]
                if len(extra)<20:
                    raise ValueError('Insufficient independent interior rows')
                x = np.vstack([extra[:20],x])
            if len(x)!=count:
                raise ValueError('Probe count changed')
            d = norm(x-project(t,x)[0])
            for i in range(0,len(x),4):
                check(cancel)
                if np.max(abs(winding(t,x[i:i+4])-1.))>1.e-4 or np.min(d)<1.e-3*h:
                    raise ValueError('A control point is on or outside this mesh')
        record.update(probes=x[-20:].tolist(),clearances=d[-20:].tolist())
        return x,d
    return select


def accumulate(meta):
    finish = interior.Interior.finish
    def observe(self):
        finish(self)
        e = np.sqrt(np.sum(abs(self.field.reshape(len(self.x),3,-1)[self.fit_count:])**2,axis=1))
        old = meta.get('probe_peaks',np.zeros(len(e)))
        meta['probe_peaks'] = np.maximum(old,e.max(axis=1)).tolist()
    return observe


def run(name,mode,ghz,sides,panels,plan):
    BASE.mkdir(exist_ok=True)
    base = BASE/f'tip-{name}-{ghz:g}-{sides}'
    ref = str(base)+f'-G{panels}.npz'
    probes = str(base)+'-original.npy'
    data = dict(name=name,method=mode,ghz=ghz,panels=panels,sides=sides)
    if name=='rocket':
        t,az,_,_ = fixture(name,ghz)
        el = [0.]
        if not plan:
            recent = BASE/f'current-tight-rocket-{ghz:g}.npy'
            y = (np.load(recent,allow_pickle=False) if recent.is_file() else
                 load(f'tight-{ghz:g}','current_fields.csv'))[:,:2]
    else:
        curve = profile(name)
        t = bodies.turned(curve,sides)[:,:,[0,2,1]]*[1.,-1.,1.]
        theta = np.arange(181.)
        az,el = [0.],90.-theta
        if mode=='ghost':
            tic = perf_counter()
            geometry = ([(2,0,0,0,curve)],{}, {})
            old = reference(name,ghz,theta,panels//2,geometry=geometry)
            new = reference(name,ghz,theta,panels,geometry=geometry)
            report('ghost',tic,**data,save=ref,**score(old,new))
            np.savez(ref,old=old,field=new,theta=theta)
            return
        if not plan:
            with np.load(ref,allow_pickle=False) as source:
                np.testing.assert_array_equal(source['theta'],theta)
                y = source['field']
    if mode=='ghost':
        raise ValueError('GHOST needs a body of revolution')
    opts = options(name,mode)
    data.update(options=opts)
    tic = perf_counter()
    try:
        with ExitStack() as stack:
            stack.enter_context(patch.object(solver,'symmetric_mesh',measured_mesh(mode,data)))
            stack.enter_context(patch.object(interior,'locations',controls(probes,mode,data)))
            stack.enter_context(patch.object(interior.Interior,'finish',accumulate(data)))
            result = solver.solve(t,[ghz],az,el,options=opts,plan=plan)
    except ValueError as error:
        return report('refused',tic,**data,reason=str(error))
    if plan:
        return report('plan',tic,**data,details=result[0])
    key = str(base)+f'-{mode}.npy'
    field = result.field.reshape(-1,4)
    d = result.diagnostics[0]
    np.testing.assert_allclose(max(data['probe_peaks']),d['interior']['max_field'])
    report('tips',tic,**data,details=d,save=key,**score(field[:,:2],y))
    np.save(key,field)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['cone','ogive','rocket'])
    p.add_argument('mode',choices=['ghost',*LIMITS,*PRACTICE,'fine'])
    p.add_argument('--ghz',default=2.4,type=float)
    p.add_argument('--sides',default=96,type=int)
    p.add_argument('--panels',default=32,type=int)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
