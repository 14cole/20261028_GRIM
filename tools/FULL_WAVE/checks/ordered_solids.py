"""Ordered CAD solids against separately drawn grid cuts and a coated sphere."""
from argparse import ArgumentParser
from itertools import product
import json
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from fullwave.topology import signed_volume
from orchestration.checks.full_wave.bodies import box,ball_mesh
from .metrics import report
from .prism_sweeps import pack
from .sweeps import exact


AZ = np.arange(-173.,180.,9.)
EL = np.array([-31.,7.,52.])
MATERIAL = {
    'host':dict(eps=[2.3,-.12],mu=[1.4,-.04]),
    'resin':dict(eps=[3.,-.06],mu=1.03),
    'wire':dict(eps={'diagonal':[1.6,2.1,2.35]},mu=1.02)
}
LEFT = ('host',(-100,-50,-50),(40,50,50))
RIGHT = ('resin',(0,-50,-50),(100,50,50))
FULL = ('host',(-100,-50,-50),(100,50,50))
PORT = ('air',(-20,-90,-20),(20,90,20))
POST = ('pec',(-24,-18,-84),(24,18,84))
CASES = {
    'split':(LEFT,RIGHT),
    'back':(RIGHT,LEFT),
    'drilled':(LEFT,RIGHT,PORT),
    'metal':(FULL,POST),
    'directional':(FULL,('wire',*POST[1:])),
    'sphere':()
}
G = .76
NAMES = ('body','insert','cut')


def solids(name):
    """Return a list of overlapping solids. Each has one material and a complete skin."""
    if name=='sphere':
        return [(m,ball_mesh(r,3)) for m,r in [('host',.1),('resin',.09),('pec',.08)]]
    return [(m,box(a,b)*.001) for m,a,b in CASES[name]]


def draw(name):
    """Independent cell construction of the final physical interfaces of all boxes."""
    parts = CASES[name]
    cuts = [np.unique([p[j] for _,a,b in parts for p in (a,b)]) for j in range(3)]
    shape = tuple(len(x)-1 for x in cuts)
    field = {}
    volume = {}
    for key in np.ndindex(shape):
        lo = np.array([x[i] for x,i in zip(cuts,key)])
        hi = np.array([x[i+1] for x,i in zip(cuts,key)])
        x = .5*(lo+hi)
        val = 'air'
        for medium,a,b in parts:
            if np.all((x>a)&(x<b)):
                val = medium
        field[key] = val
        if val!='air':
            volume[val] = volume.get(val,0)+int(np.prod(hi-lo))
    faces,labels,pairs = [],[],{}
    for key,val in field.items():
        if val=='air':
            continue
        lo = np.array([x[i] for x,i in zip(cuts,key)])
        hi = np.array([x[i+1] for x,i in zip(cuts,key)])
        t = box(lo,hi)
        for j,s in product(range(3),(-1,1)):
            k = list(key)
            k[j] += s
            other = field.get(tuple(k),'air')
            if other!='air' and other>=val:
                continue
            # Visit each interface once, from the higher name toward
            # the lower name or from the named medium toward the air.
            mask = np.all(t[:,:,j]==(hi if s>0 else lo)[j],axis=1)
            assert mask.sum()==2
            faces.append(t[mask])
            labels.extend([pairs.setdefault((val,other),len(pairs))]*2)
    blocks = {f'surface_{j}':dict(minus=a,plus=b) for j,(a,b) in enumerate(pairs)}
    return ((np.concatenate(faces)*.001,np.array(labels),tuple(blocks)),blocks,
            {m:x*1.e-9 for m,x in volume.items()})


def dimensions(name):
    if name!='sphere':
        return draw(name)[2]
    v = {}
    remaining = 0.
    for m,t in reversed(solids(name)):
        vol = abs(signed_volume(t))
        v[m] = vol-remaining
        remaining = vol
    return v


def solution():
    return exact.sphere(.08,[(.09,3.-.06j,1.03),(.1,2.3-.12j,1.4-.04j)],G)


def job(name,mode):
    parts = solids(name)
    materials = {m:MATERIAL[m] for m,t in parts if m in MATERIAL}
    opts = dict(threads=1,memory_gb=5.)
    if mode=='control':
        shape,blocks,_ = draw(name)
        if name=='directional':
            opts.update(volume_cells=30)
        else:
            opts.update(quality='fine',precision='double',minimum=6400,spacing=.095,grading=.48)
    else:
        names = NAMES[:len(parts)]
        shape = (np.concatenate([t for m,t in parts]),
                 np.repeat(np.arange(len(parts)),[len(t) for m,t in parts]),names)
        blocks = {k:dict(minus=m,plus='air') for k,(m,t) in zip(names,parts)}
        opts.update(solid_order=names,quality=mode)
    return dict(mesh=shape,frequencies=[G],azimuths=AZ,elevations=EL,blocks=blocks,
                materials=materials,options=opts)


def example():
    args = job('metal','standard')
    t,b,names = args.pop('mesh')
    lines = ['FACET FILE',str(len(names))]
    for i,name in enumerate(names):
        p,f = np.unique(t[b==i].reshape(-1,3),axis=0,return_inverse=True)
        lines.extend([name,'0',str(len(p))])
        lines.extend(' '.join(f'{v:g}' for v in row) for row in p)
        lines.extend(['1',name,f'{f.size//3} 3'])
        lines.extend(' '.join(str(v+1) for v in row)+' 1' for row in f.reshape(-1,3))
    Path('examples/insert.facet').write_text('\n'.join(lines)+'\n',encoding='ascii')
    args.update(mesh='insert.facet',units='m',azimuths=AZ.tolist(),elevations=EL.tolist(),
                output='insert.grim')
    Path('examples/insert.json').write_text(json.dumps(args,indent=2)+'\n',encoding='ascii')


def run(name,mode,plan):
    args = job(name,mode)
    meta = dict(name=name,mode=mode,ghz=G,options=args['options'])
    start,cpu = perf_counter(),process_time()
    try:
        res = solve(**args,progress=None,plan=plan)
    except (ArithmeticError,ValueError,RuntimeError,MemoryError) as exc:
        return report('refused',start,**meta,cpu_s=process_time()-cpu,reason=str(exc))
    d = res[0] if plan else res.diagnostics[0]
    record = dict(wall=perf_counter()-start,cpu_s=process_time()-cpu,details=d,**meta)
    if mode!='control':
        v = d['solid_partition']['volume_m3']
        expected = dimensions(name)
        assert set(v)==set(expected)
        for k,y in expected.items():
            np.testing.assert_allclose(v[k],y,rtol=1.e-12)
    if plan:
        report('plan',start,**record)
        return
    x = res.field.reshape(-1,4)
    assert np.isfinite(x).all()
    report('ordered',start,**record,field=pack(x))


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('name',choices=list(CASES)+['example'])
    parser.add_argument('mode',choices=['control','standard','fine'],nargs='?',default='standard')
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--sampled',action='store_true',
                        help='Replay the original adaptive transverse fractions')
    args = parser.parse_args()
    sampled = vars(args).pop('sampled')
    if args.name=='example':
        example()
    elif sampled:
        from unittest.mock import patch
        from fullwave import volume
        from .cell_samples import fraction,adaptive
        with patch.object(volume,'fraction',fraction),patch.object(volume,'_material_fraction',adaptive):
            run(**vars(args))
    else:
        run(**vars(args))
