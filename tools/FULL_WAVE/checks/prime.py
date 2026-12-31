"""UT Austin PRIME aircraft as supplied, before the solver's own remeshing."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile

import numpy as np

from fullwave import solve
from .austin import tables,compare
from .austin_download import REV,fetch
from .metrics import report
from .mesh_trace import order


def surface(name,mesh):
    """Decode the public full-scale INP. Convert size s7 to s1 in meters."""
    opened = name=='IVC'
    code = ('Open' if opened else 'Closed')+mesh
    with ZipFile(fetch(code+'.zip',offline=True)) as z:
        inp, = [p for p in z.namelist() if p.lower().endswith('.inp')]
        with z.open(inp) as f:
            nv,nt = map(int,f.readline().split())
            xyz = np.loadtxt(f,max_rows=nv)
            idx = np.loadtxt(f,dtype=np.int64)
    if (xyz.shape!=(nv,3) or idx.shape!=(nt,3) or not np.isfinite(xyz).all() or
            idx.min()!=1 or idx.max()!=nv):
        raise ValueError('Unexpected Austin INP file')
    inches,full = (9.0116,581.3927) if opened else (9.1875,592.763)
    if abs(np.ptp(xyz[:,0])/(.0254*full)-1.)>1.e-3:
        raise ValueError('Unexpected full-scale dimensions for PRIME')
    return xyz[idx-1]*(inches/full)


def model(name,band):
    if name=='IVB':
        resin = dict(eps=[[2.96,2.91,2.90,2.88][band],-[.0963,.0860,.0822,.0785][band]])
        return dict(materials=dict(resin=resin),blocks={'*':dict(minus='resin',plus='air')})
    return {}


def alignment(obj):
    """The published positive x direction points toward the nose in all three diagrams."""
    points = obj.reshape(-1,3)
    x = points[:,0]
    width = np.ptp(x)*.03
    semispans = [float(abs(points[np.abs(x-end)<width,1]).max()) for end in (x.min(),x.max())]
    if not 2*semispans[0]<semispans[1]:
        raise ValueError("Unrecognized PRIME orientation. Verify the inlet and nose against the diagram")
    return semispans


def run(name,mesh,band,plan,options,tag,published,historical=False):
    dataset = tables(name,band)
    ((freq,(az,refs)),) = dataset.items()
    assert 'ref' in refs and np.array_equal(az,np.arange(361)*.5)
    args = dict(name=name,revision=REV,mesh=mesh,ghz=freq,band=band,options=options,tag=tag)
    start = perf_counter()
    obj = surface(name,mesh)
    if published:
        args.update(frame='published',raw_end_half_spans=alignment(obj))
        # Rotate around z. The original +z is up. There is no translation,
        # so phase is referenced to the original coordinate origin.
        obj = obj*[-1.,-1.,1.]
    args.update(n_input=len(obj),extent_m=np.ptp(obj.reshape(-1,3),axis=0).tolist())
    try:
        args.update(stable_order=not historical)
        with order(not historical):
            out = solve(obj,[freq],az,options=options,plan=plan,**model(name,band))
    except ValueError as error:
        return report('refused',start,**args,reason=str(error))
    if plan:
        return report('plan',start,**args,details=out[0])
    field = out.field[:,0,0]
    label = 'published-'+tag if published else tag
    path = Path('scratch')/f'prime-{label}-{name}-{mesh}-{band}.npy'
    np.save(path,field)
    scores = {typ:compare(field[:,:2],az,db) for typ,db in refs.items()}
    report('PRIME',start,**args,details=out.diagnostics[0],save=str(path),scores=scores)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('name',choices=['IVA','IVB','IVC'])
    p.add_argument('--mesh',choices=['AA','AB'],default='AA')
    p.add_argument('--band',type=int,choices=range(4),default=0)
    p.add_argument('--plan',action='store_true')
    p.add_argument('--options',type=json.loads,default={})
    p.add_argument('--tag',default='standard')
    p.add_argument('--published',action='store_true',help='Put the nose along positive x as in each problem statement')
    p.add_argument('--historical',action='store_true',help='Use the original processor-dependent edge tie order')
    run(**vars(p.parse_args()))
