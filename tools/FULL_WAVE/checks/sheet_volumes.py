"""Independent sphere checks for volume polarization coupled to loaded surfaces."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from fullwave import solve
from fullwave.materials import ETA0,C0

from .embedded import sphere,reference
from .metrics import report,score


def shape(kind,z,eps,mu):
    mesh,data = sphere(z,eps,mu)
    if kind=='film':
        mesh = mesh[0][:len(mesh[0])//2]
        data['blocks'] = {'*':dict(minus='host',plus='air',sheet=z)}
    elif kind=='opaque':
        data['blocks']['sheet'] = dict(minus='pec',plus='host',impedance=z)
    # A tensor proportional to the identity deliberately takes the
    # variable-material path, while allowing exact scalar comparison.
    data['materials']['host'] = dict(eps={'diagonal':[eps]*3},mu={'diagonal':[mu]*3})
    return mesh,data


def run(kind,z=80+30j,ghz=.53,eps=1.7-.03j,mu=1.1,minimum=110,cells=6,threads=1,
        quality='standard',looks=3):
    mesh,data = shape(kind,z,eps,mu)
    r = .1
    x = 2*np.pi*r*ghz*1.e9/C0
    ref = r*reference(x,eps,mu,z/ETA0,1. if kind=='film' else .6,opaque=kind=='opaque').item()
    opt = dict(threads=threads,volume_cells=cells,minimum=minimum,quality=quality)
    args = dict(kind=kind,z=str(z),eps=str(eps),mu=str(mu),ghz=ghz,minimum=minimum,
                cells=cells,quality=quality,native_threads=threads,reference_m=str(ref))
    t,tick = perf_counter(),process_time()
    try:
        out = solve(mesh,[ghz],12.+np.arange(looks)*35.,[15.],progress=None,options=opt,**data)
    except ValueError as e:
        report("refused",t,**args,process_s=process_time()-tick,reason=str(e))
        return None
    d = out.diagnostics[0]
    result = score(out.field[...,:2],ref)
    report("coupled_sheet",t,**args,**result,process_s=process_time()-tick,
           conductor=d.get('conductor'),alerts=d['alerts'],surface_law=d.get('surface_law'),
           shielded=d.get('shielded_bulk',False),notes=d['notes'],
           dof=d['dof'],iterations=d.get('max_iterations'),estimate=d['estimated_bytes'],
           estimated_s=d['estimated_seconds'],reciprocity=d.get('reciprocity_relative_peak'),
           residual=d['relative_residual'],cross_m=float(abs(out.field[...,2:]).max()))
    return result


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--kind',choices=('embedded','film','opaque'),nargs='+',default=['embedded','film','opaque'])
    p.add_argument('--minimum',type=int,default=110)
    p.add_argument('--cells',type=int,default=6)
    p.add_argument('--quality',default='standard')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--ghz',type=float,default=.53)
    p.add_argument('--eps',type=complex,default=1.7-.03j)
    p.add_argument('--mu',type=complex,default=1.1)
    p.add_argument('--z',type=complex,default=80+30j)
    p.add_argument('--looks',type=int,default=3)
    p.add_argument('--unshielded',action='store_true',help='Compare retaining enclosed dielectric cells')
    p.add_argument('--pilot',action='store_true',help='Reproduce rejected reactive sphere experiments')
    args = vars(p.parse_args())
    if args.pop('unshielded'):
        import fullwave.shield
        fullwave.shield.reduce_closed = lambda *a:None
    if args.pop('pilot'):
        import fullwave.sheet_cells
        fullwave.sheet_cells.validate = lambda *a:None
        fullwave.sheet_cells.check_contrast = lambda *a:None
    for mode in args.pop('kind'):
        run(mode,**args)
