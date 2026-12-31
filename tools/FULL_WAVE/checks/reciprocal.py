"""Measure reciprocity of discrete matrices separately from far-field symmetry."""
from argparse import ArgumentParser
from time import perf_counter
import numpy as np
from scipy.linalg import solve

from fullwave.assembly import waves
from fullwave.solver import _model,_input,_preflight,Options
from fullwave.files import frame
from fullwave.direct import contract
from orchestration.checks.full_wave import bodies
from .metrics import report,score


def trial(kind,reciprocal,minimum,threads):
    obj = bodies.ball_mesh(.08,2)
    blocks = materials = None
    ghz = .77
    if kind=='opaque':
        blocks = {'*':dict(minus='pec',plus='air',impedance=[100,15])}
    if kind=='sheet':
        obj = bodies.box([-.12]*3,[.12]*3)[[5,11]]
        blocks = {'*':dict(sheet=[30.,-35.])}
    if kind=='material':
        blocks = {'*':dict(minus='solid',plus='air')}
        materials = dict(solid=dict(eps=[2.7,-.05],mu=[1.2,-.02]))
    use = reciprocal and kind!='cfie'
    options = Options(symmetry=False,minimum=minimum,share=.03 if kind=='cfie' else 0.,threads=threads)
    scene = _model(*_input(obj,'m'),blocks,materials or {},'.',options,None,ghz)
    p = _preflight(scene,ghz,19,options,None,None)
    if use:
        for op in getattr(p.operator,'ops',[p.operator]):
            op.reciprocal()
    r,e = frame(np.arange(0.,190.,10.),np.linspace(2.,70.,19))
    b,w = waves(p.mesh,p.electric,p.k,r,e,magnetic=p.magnetic,share=p.operator.share,threads=threads)
    start = perf_counter()
    a = p.operator.submatrix(np.arange(p.operator.size),threads=threads)
    assembly = perf_counter()-start
    skew = np.linalg.norm(a-a.T)/np.linalg.norm(a)
    x = solve(a,b)
    z = np.triu(a)+np.triu(a,1).T
    y = solve(z,b)
    before,after = [-1j*p.k/(4*np.pi)*contract(w,u)[:,[0,1],[0,1]] for u in (x,y)]
    report('transpose',start,model=kind,dof=len(a),minimum=minimum,reciprocal=use,
           native_threads=threads,assembly_s=assembly,relative_skew=float(skew),
           relative_current_change=float(np.linalg.norm(y-x)/np.linalg.norm(x)),
           relative_residual=float((np.linalg.norm(a@y-b,axis=0)/np.linalg.norm(b,axis=0)).max()),
           **score(after,before))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--minimum',type=int,default=140)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--reciprocal',action='store_true')
    opts = p.parse_args()
    for kind in ['efie','cfie','sheet','opaque','material']:
        trial(kind,**vars(opts))
