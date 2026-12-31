"""Pilot three scattered-current equations with a common dense surface matrix."""
from __future__ import annotations

from argparse import ArgumentParser
from time import perf_counter,process_time
import sys

import numpy as np
from scipy.linalg import lu_factor,lu_solve

from fullwave import Options
from fullwave.assembly import waves
from fullwave.files import frame
from fullwave.direct import contract
from fullwave.solver import _input,_model,_preflight
from .contrast import GEOMETRY,MATERIALS,cut,setup,compare
from .metrics import report


def trace(p,r,e):
    """Flux interpolation of J = n x h and M = -n x E on the air side."""
    n = p.operator.size
    t = p.mesh.triangles
    x = np.zeros((n,len(r)*2),complex)
    seen = np.zeros(n,int)
    for matrix,vector in [(p.electric,-np.cross(e,r[:,None])),(p.magnetic,e)]:
        a = matrix.tocoo()
        row,col = a.row[a.data>0],a.col[a.data>0]
        np.add.at(seen,col,1)
        left = t[row//3,(row+1)%3]
        right = t[row//3,(row+2)%3]
        edge = right-left
        phase = np.exp(.5j*p.k*((left+right)@r.T))*np.sinc(p.k*(edge@r.T)/(2*np.pi))
        x[col] = (phase[:,:,None]*np.einsum('td,rpd->trp',edge,vector)).reshape(len(col),-1)
    assert np.all(seen==1)
    return x


def run(kind,ka,material,scale,mono,minimum,threads):
    args,truth = setup(kind,ka,material,scale,mono)
    ghz, = args['frequencies']
    a,b,tx = cut(mono)
    options = Options(symmetry=False,minimum=minimum,threads=threads,algorithm='dense',air_reference=False)
    rx = frame(a,b)
    send = frame(*tx) if tx is not None else rx
    data = dict(kind=kind,ka=ka,material=material,scale=scale,mono=mono,ghz=ghz,minimum=minimum)
    print(data,file=sys.stderr,flush=True)
    start,cpu = perf_counter(),process_time()
    scene = _model(*_input(args['mesh'],'m'),args['blocks'],args['materials'],'.',options,None,ghz)
    p = _preflight(scene,ghz,len(a),options,None,None)
    n = p.operator.size
    if n>5500:
        raise ValueError('Limit this dense experiment to 5500 currents')
    data['dof'] = n
    air,inside = p.operator.ops
    ext,interior = [op.submatrix(np.arange(n),threads=threads) for op in (air,inside)]
    mat,delta = ext+interior,interior-ext
    del interior
    def waves_at(d):
        return waves(p.mesh,p.electric,p.k,*d,magnetic=p.magnetic,threads=threads)[0]
    b = waves_at(send)
    w = b if mono else waves_at(rx)
    stages = dict(assembly=perf_counter()-start)
    def observe(y):
        return (-1j*p.k/(4*np.pi))*contract(w,y,mono)[:,[0,1,0,1],[0,1,1,0]]
    tick = perf_counter()
    fac = lu_factor(mat)
    raw = lu_solve(fac,b)
    outputs = {'total':observe(raw)}
    stages['total'] = perf_counter()-tick
    tick = perf_counter()
    f0 = trace(p,*send)
    dx = lu_solve(fac,-delta@f0)
    outputs['flux'] = observe(dx)
    stages['flux'] = perf_counter()-tick
    tick = perf_counter()
    f1 = f0 if mono else trace(p,*rx)
    v = -(delta@(dx+f0))
    outputs['both'] = (-1j*p.k/(4*np.pi))*contract(f1,v,mono)[:,[0,1,0,1],[0,1,1,0]]
    stages['both'] = perf_counter()-tick
    tick = perf_counter()
    x0 = lu_solve(lu_factor(2.*ext),b)
    outputs['transparent'] = observe(raw)-observe(x0)
    stages['transparent'] = perf_counter()-tick
    tick = perf_counter()
    exact = lu_solve(fac,-delta@x0)
    outputs['difference'] = observe(exact)
    stages['difference'] = perf_counter()-tick
    residual = np.linalg.norm(mat@exact+delta@x0,axis=0)/np.linalg.norm(delta@x0,axis=0)
    discrepancy = np.linalg.norm(f0-x0,axis=0)/np.linalg.norm(x0,axis=0)
    elapsed,ticks = perf_counter()-start,process_time()-cpu
    s = {k:compare(v,truth,mono) for k,v in outputs.items()}
    report('contrast_flux',start,**data,wall_s=elapsed,cpu_s=ticks,stages=stages,
           flux_error=float(max(discrepancy)),residual=float(max(residual)),scores=s)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=['box','ball','rings'])
    p.add_argument('--ka',type=float,default=1.4)
    p.add_argument('--material',choices=MATERIALS,default='lossy')
    p.add_argument('--scale',type=float,default=1.e-4)
    p.add_argument('--mono',action='store_true')
    p.add_argument('--minimum',type=int,default=180)
    p.add_argument('--threads',type=int,default=4)
    run(**vars(p.parse_args()))
