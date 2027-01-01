"""Compare factor and refinement methods on an actual angular sweep sector.

Generate once with --prepare. Each worker reads the saved block in a fresh
process. This isolates peak memory from mesh generation and other methods.
"""
import argparse
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import numpy as np

from fullwave.direct import Stats, assemble, support_points, factor_and_solve, rhs_subset
from fullwave.assembly import waves
from fullwave.files import frame
from fullwave.solver import Options,_model,_preflight
from fullwave.symmetry import fold_looks
from .baseline import fixture
from .metrics import report, score


def prepare(ghz,path,workers=4):
    t,az,el,_ = fixture('rocket',ghz)
    opts = Options(quality='survey',threads=workers)
    scene = _model(t,np.zeros(len(t),int),('',),None,{},'.',opts,None,ghz)
    p = _preflight(scene,ghz,360,opts,None,None)
    op = p.operator
    idx = np.argmax([len(q.rows) for q in p.blocks])
    q = p.blocks[idx]
    r,pol,_ = fold_looks(p.symmetry,op.k0,*frame(az,el))
    b,w = waves(p.mesh,p.electric,op.k0,r,pol,share=op.share,threads=workers)
    rhs = np.column_stack([lift.T@b for lift in q.lifts])/q.multiplicity[:,None]
    receive = np.column_stack([lift.T@w for lift in q.lifts])
    active = np.max(abs(rhs),axis=0)>np.max(abs(b))*2e-13
    basis, sub, _ = rhs_subset(rhs[:,active],None)
    z = assemble(op,p.blocks,workers,None,Stats())[idx]
    x = factor_and_solve(z,basis,Stats(),precision='scipy')
    # Evaluate the sector contribution with both receiving polarizations
    # at the same incidences used as independent right-hand sides.
    selected = np.flatnonzero(active)
    if sub is not None:
        selected = selected[sub[0][:basis.shape[1]]]
    probes = receive[:,selected]
    points = support_points(op)[q.rows]
    np.savez(path,z=z,b=basis,x=x,w=probes,points=points)


def run(path,ghz,method,panel,rhs):
    with np.load(path) as data:
        z = data['z']
        b,x,w = (data[key][:,:rhs] for key in ['b','x','w'])
    stats = Stats()
    start = perf_counter()
    y = factor_and_solve(z,b,stats,precision=method,panel=panel)
    elapsed = perf_counter()-start
    report('factor',start,ghz=ghz,dof=len(z),rhs=b.shape[1],method=method,panel=panel,solve_s=elapsed,
           residual=stats.residual,corrections=stats.corrections,fallbacks=stats.fallbacks,stages=stats.seconds,
           relative_currents=float(np.linalg.norm(y-x)/np.linalg.norm(x)),
           **score(np.sum(w*y,axis=0),np.sum(w*x,axis=0)))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ghz',type=float,default=2.)
    p.add_argument('--rhs',type=int,default=1000)
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--method',choices=['scipy','double','mixed'])
    p.add_argument('--panel',type=int,default=256)
    args = p.parse_args()
    path = Path(f'scratch/factor-{args.ghz:g}.npz')
    if args.prepare:
        prepare(args.ghz,path)
    elif args.method:
        run(path,args.ghz,args.method,args.panel,args.rhs)
    else:
        for method,panels in [('scipy',[256]),('double',[128,256,384]),('mixed',[128,256,384])]:
            for panel in panels:
                subprocess.run([sys.executable,'-m','checks.factor_trial','--method',method,
                                '--panel',str(panel),'--rhs',str(args.rhs),'--ghz',str(args.ghz)],check=True)
