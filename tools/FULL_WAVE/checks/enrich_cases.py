"""Fixed-boundary enriched elements against the supplied controls and open disks."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.linalg import lu_factor,lu_solve

from fullwave.assembly import Operator,fluxes,waves
from fullwave.files import frame
from fullwave.materials import ETA0
from fullwave.solver import Options,_preflight,_input,_model
from orchestration.checks.full_wave.bodies import C0

from .baseline import fixture
from .dg_cases import AZ,THETA,GHZ,LAWS
from .discontinuous import geometry
from .enrichment import nested,field,trials
from .metrics import report,score


def options(name,ghz,size):
    if name in LAWS:
        if ghz!=GHZ or not 2<=size<=12:
            raise ValueError('Use 1.7 GHz and 2 through 12 radial intervals on the open disk')
        return dict(intervals=size,wall_ohm=[LAWS[name].real,LAWS[name].imag])
    if not 40<=size<=2000:
        raise ValueError('Choose a 40 to 2,000 current target minimum on a closed surface')
    return dict(symmetry=False,angular_interpolation=False,minimum=size,spacing=.225,
                grading=.78,algorithm='dense',align=False,fin_refine=False)


def select(name,ghz,cfg,plan):
    if name in LAWS:
        u = cfg['intervals']
        m = geometry(u,u+1,'conform')[0]
        az = np.repeat(AZ,len(THETA))
        el = np.tile(90.-THETA,len(AZ))
        y = None
        if not plan:
            with np.load(f'scratch/dg-{name}-ref.npz',allow_pickle=False) as f:
                np.testing.assert_array_equal(THETA,f['theta'])
                y = np.tile(f['field'],(len(AZ),1))
        return m,az,el,y,0.,LAWS[name]/ETA0
    t,az,el,y = fixture(name,ghz)
    opt = Options(**cfg)
    scene = _model(*_input(t,'m'),None,{},'.',opt,None,ghz)
    p = _preflight(scene,ghz,len(az),opt,None,None)
    return p.mesh,az,el,y,p.operator.share,0.


def assemble(m,mapping,k,share,sheet,high,r,pol,threads):
    load = np.full(len(m.faces),sheet) if sheet else None
    op = Operator(m,mapping,k,share=share,high=high,sheet=load)
    if not share:
        op.reciprocal()
    z = op.submatrix(np.arange(op.size),threads=threads)
    b,w = waves(m,mapping,k,r,pol,share=share,threads=threads)
    return z,b,w


def measures(x,y):
    mask = abs(y)>1.e-12*abs(y).max()
    x = x[:,:2]
    return dict(**score(x[mask],y[mask]),zeros=int((~mask).sum()),
                zero_m=float(abs(x[~mask]).max(initial=0.)))


def run(name,ghz,size,style,high,plan,threads):
    cfg = options(name,ghz,size)
    tic = perf_counter()
    m,az,el,y,share,wall = select(name,ghz,cfg,plan)
    fine = nested(m,style)
    k = 2*np.pi*1.e9*ghz/C0
    N = fine.mapping.shape[1]
    # Dense experiment only. Cap the combined workspace of trial matrices,
    # LU factors, right sides and diagnostics on this test computer.
    estimated = int(16*(N*N*6+len(az)*N*24)+400.e6)
    info = dict(name=name,ghz=ghz,size=size,high=high,style=style,config=cfg,share=share,
                dof=fine.old,enriched=N,panels=len(m.faces),workers=threads,estimated=estimated)
    if plan:
        report('plan',tic,**info)
        return
    if estimated>7.e9:
        report('refused',tic,**info,reason='Dense experiment exceeds 7 GB test allowance')
        return
    r,pol = frame(az,el)
    start = perf_counter()
    z0,b0,w0 = assemble(m,fluxes(m)[0],k,share,wall,high,r,pol,threads)
    x0 = lu_solve(lu_factor(z0,check_finite=False),b0,check_finite=False)
    original = field(w0,x0,k)
    baseline = perf_counter()
    z,b,w = assemble(fine.mesh,fine.mapping,k,share,wall,high,r,pol,threads)
    fill = perf_counter()
    values,checks = trials(z,b,w,fine.old,fine.bubbles,k)
    end = perf_counter()
    path = Path('scratch')/f'enrich-{name}-{ghz:g}-{size}-{style}-{int(high)}.npz'
    values = dict(original=original,**values)
    path.parent.mkdir(exist_ok=True)
    np.savez(path,az=az,el=el,target=y,**values)
    quadrature = float(abs(original-values['coarse']).max()/abs(original).max())
    report('enrichment',tic,**info,**checks,path=str(path),quadrature=quadrature,
           mesh_s=start-tic,baseline_s=baseline-start,fill_s=fill-baseline,solve_s=end-fill,
           wall_s=end-tic,scores={key:measures(x,y) for key,x in values.items()})


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['ball','can','spindle','disk',*LAWS.keys()])
    p.add_argument('ghz',type=float)
    p.add_argument('size',type=int)
    p.add_argument('style',choices=['star','red'])
    p.add_argument('--high',action='store_true')
    p.add_argument('--plan',action='store_true')
    p.add_argument('--threads',type=int,default=4)
    run(**vars(p.parse_args()))
