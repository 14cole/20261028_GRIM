"""Compare the public prism option and default physical layers to the sphere series."""
from argparse import ArgumentParser
from time import perf_counter

import numpy as np

from fullwave import solve
from orchestration.checks.full_wave.bodies import ball_mesh
from .prism_cases import SPHERES
from .metrics import score,report
from .sweeps import exact


def parameters(layers):
    start = .1
    items,media = [],{}
    for j,(r,e,u) in enumerate(layers):
        key = 'layer'+str(j)
        items.append(dict(material=key,thickness_m=r-start))
        media[key] = dict(eps=[e.real,e.imag],mu=[u.real,u.imag])
        start = r
    return dict(blocks={'*':dict(minus='pec',plus='air',layers=items)},materials=media)


def run(name,depth,quality,threads):
    ghz,layers = SPHERES[name]
    data = parameters(layers)
    solution = exact.sphere(.1,layers,ghz)
    az = [2.,13.,27.]
    el = np.linspace(-84.,84.,29)
    mesh = ball_mesh(.1,3)
    opts = dict(threads=threads,quality=quality,prism_intervals=depth or None)
    start = perf_counter()
    answer = solve(mesh,[ghz],az,el,options=opts,progress=None,**data)
    elapsed = perf_counter()-start
    x = answer.field.reshape(-1,4)
    d = answer.diagnostics[0]
    report('prism_public',start,name=name,ghz=ghz,depth=depth,options=opts,model=data,
           az=az,el=el.tolist(),inputs=len(mesh),elapsed=elapsed,details=d,
           exact=[solution.real,solution.imag],metrics=score(x[:,:2],solution),
           cross_m=float(abs(x[:,2:]).max()),values=np.ascontiguousarray(x).view(float).tolist())


if __name__=='__main__':
    a = ArgumentParser(description=__doc__)
    a.add_argument('name',choices=SPHERES)
    a.add_argument('depth',type=int)
    a.add_argument('--quality',default='survey')
    a.add_argument('--threads',type=int,default=1)
    run(**vars(a.parse_args()))
