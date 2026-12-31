"""Physical matrices for deciding when to route an elongated PEC to axial LU."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
import numpy as np
from scipy.spatial import ConvexHull
from fullwave import solve
from .metrics import report,score


def geometry(name):
    if name=='rocket':
        from .baseline import fixture
        return fixture('rocket',1.)[0]
    if name=='keel':
        # Single mirror, different cross section at each station.
        p = np.array([[x,sy*y,z] for x,y,z in (
            (-.76,.047,-.048),(-.76,.085,.061),(-.39,.082,-.093),
            (-.29,.125,.056),(.24,.101,.064),(.39,.049,-.064),(.76,.01,.018))
            for sy in (-1.,1.)])
        return p[ConvexHull(p).simplices]
    # The mirrored wedge has two full mirror planes and a chisel
    # nose. The perturbed one has none.
    p = np.array([[x,sy*y,sz*z] for x,y,z in
                  ((-.70,.074,.046),(.51,.074,.046),(.70,.018,.017))
                  for sy in (-1.,1.) for sz in (-1.,1.)])
    if name=='offset':
        p[8:] += [.0,.018,-.011]
        p[0,0] -= .015
        p[7,1] += .003
    return p[ConvexHull(p).simplices]


def run(name,ghz,algorithm,plan,threads,rims,leaf,tag,quality='standard'):
    t = geometry(name)
    opts = dict(algorithm=algorithm,threads=threads,fin_refine=rims,leaf_size=leaf,quality=quality)
    data = dict(name=name,ghz=ghz,options=opts,tag=tag)
    path = Path('scratch')/f'crossover-{name}-{ghz:g}-{rims}-{quality}'
    begin,cpu = perf_counter(),process_time()
    try:
        out = solve(t,[ghz],np.arange(360.),[0. if name=='rocket' else 13.],
                    options=opts,plan=plan)
    except ValueError as exc:
        return report('refused',begin,**data,reason=str(exc))
    elapsed,ticks = perf_counter()-begin,process_time()-cpu
    if plan:
        return report('plan',begin,**data,details=out[0])
    x = out.field[:,0,0,:]
    ref = str(path)+'-dense.npy'
    target = str(path)+'-'+tag+'.npy'
    np.save(target,x)
    if algorithm=='dense' and target!=ref:
        np.save(ref,x)
    y = np.load(ref)
    peak = abs(y).max()
    nz = abs(y)>1.e-12*peak
    scores = score(x[nz],y[nz])
    delta = 20*np.log10(np.maximum(abs(x),peak*1.e-15)/np.maximum(abs(y),peak*1.e-15))
    scores.update(zeros=int((~nz).sum()),leakage_m=float(abs(x[~nz]).max(initial=0.)),
                  misses=[[int(i),('VV','HH','VH','HV')[j],float(delta[i,j]),bool(abs(y[i,j])<.01*peak)]
                          for i,j in np.argwhere(nz & (abs(delta)>1.))])
    d = out.diagnostics[0]
    report('crossover',begin,**data,details=d,wall_s=elapsed,cpu_s=ticks,path=target,reference=ref,**scores)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['rocket','wedge','offset','keel'])
    p.add_argument('ghz',type=float)
    p.add_argument('algorithm',choices=['dense','hierarchical','axial','auto'])
    p.add_argument('--plan',action='store_true')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--rims',action='store_true')
    p.add_argument('--leaf',type=int,default=1280)
    p.add_argument('--tag')
    p.add_argument('--quality',choices=['survey','standard','fine'],default='standard')
    args = p.parse_args()
    if not args.tag:
        args.tag = args.algorithm
    Path('scratch').mkdir(exist_ok=True)
    run(**vars(args))
