"""Impedance wall surrounded by a penetrable shell with radial controls."""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np

from fullwave import solve
from fullwave.materials import C0,ETA0
from .embedded import sphere,reference
from .metrics import report,score


CASES = dict(ordinary=(.53,1.7-.03j,1.1,80.+30j),
             inductive=(.68,2.35-.08j,1.15-.04j,270j),
             capacitive=(1.12,2.35-.08j,1.15-.04j,-135j),
             absorber=(.7,5.3-.52j,1.18-.2j,300.+25j),
             lossless=(.55,3.8,1.28,0.),
             magnetic=(.85,1.12-.05j,3.1-.23j,110.-80j))


def model(z,eps,mu):
    shape,data = sphere(z,eps,mu)
    data['blocks']['sheet'] = dict(minus='pec',plus='host',impedance=z)
    return shape,data


def run(name,quality='standard',minimum=None,threads=1,looks=18):
    ghz,eps,mu,z = CASES[name]
    shape,data = model(z,eps,mu)
    r = .1
    x = 2*np.pi*r*ghz*1.e9/C0
    ref = r*reference(x,eps,mu,z/ETA0,.6,opaque=True).item()
    opts = dict(minimum=minimum,quality=quality,threads=threads)
    args = dict(kind=name,ghz=ghz,eps=str(eps),mu=str(mu),z=str(z),
                options=opts,ref_m=str(ref))
    t,tick = perf_counter(),process_time()
    try:
        out = solve(shape,[ghz],12.+np.arange(looks)*180./looks,[-15.,0.,15.],
                    progress=None,options=opts,**data)
    except ValueError as exc:
        report('refused',t,**args,reason=str(exc),process_s=process_time()-tick)
        return None
    d = out.diagnostics[0]
    errors = score(out.field[...,:2],ref)
    report('wall_shell',t,**args,process_s=process_time()-tick,dof=d['dof'],
           cross_m=float(abs(out.field[...,2:]).max()),residual=d['relative_residual'],
           interior=d.get('interior'),alerts=d['alerts'],**errors)
    return errors


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--kinds',nargs='+',choices=CASES,default=list(CASES))
    p.add_argument('--quality',default='standard')
    p.add_argument('--minimum',type=int)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--looks',type=int,default=18)
    args = vars(p.parse_args())
    for name in args.pop('kinds'):
        run(name,**args)
