"""Cross-check a rotated, joined PEC shell and its solid envelope."""
from argparse import ArgumentParser
from time import perf_counter

import numpy as np

from fullwave import solve
from .metrics import report
from .ordering import shape


def run(body, quality, seed, plan):
    t,_,box = shape('shell','blocked',seed,same_rotation=True)
    ghz = .83
    az = np.arange(0.,360.,15.)
    el = np.array([11.,38.])
    params = dict(body=body,quality=quality,seed=seed,ghz=ghz)
    if body=='dense':
        from .baseline import load,SHARP,bodies
        from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
        base = load(SHARP)
        r,_,_ = bodies.looks_of(np.repeat(az,len(el)),np.tile(el,len(az)))
        start = perf_counter()
        solid = MeshShape(box)
        skin = base.skin_of(solid)
        h = base.Size.of(solid).side(ghz)*float(quality)
        mesh = base.even(skin,h)
        system = base.System(mesh,ghz,threads=1)
        params.update(rev=SHARP,side=h,dof=system.size,estimated_bytes=base._bytes(system.size,len(r)))
        if plan:
            return report('plan',start,**params)
        if params['estimated_bytes']>1.5e9:
            raise MemoryError('Use a smaller comparator for a single-worker test')
        system.fill()
        system.factor()
        field = system.fields(r)
        # At this revision, the last channel uses wave[1] and current[0].
        channels = ['VV','HH','HV']
    else:
        options = dict(threads=1)
        if quality.isdigit():
            options['minimum'] = int(quality)
        elif quality=='tight':
            options.update(quality='fine',minimum=9200,precision='double')
        else:
            options['quality'] = quality
        start = perf_counter()
        answer = solve(t if body=='shell' else box,[ghz],az,el,options=options,
                       plan=plan,progress=None)
        diag, = answer if plan else answer.diagnostics
        params.update(dof=diag['dof'],estimated_bytes=diag['estimated_bytes'],options=options,
                      alerts=diag['alerts'],notes=diag['notes'])
        if plan:
            return report('plan',start,**params)
        field = answer.field.reshape(-1,4)
        channels = ['VV','HH','VH','HV']
    report('exterior_grid',start,channels=channels,field=field.view(float).tolist(),**params)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('body',choices=['shell','box','dense'])
    p.add_argument('quality')
    p.add_argument('--seed',type=int,default=819)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
