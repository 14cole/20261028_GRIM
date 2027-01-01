"""Conditioning and full complex error of low-frequency electric formulations."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from scipy.linalg import get_lapack_funcs,lu_factor,lu_solve

from fullwave.assembly import Operator,fluxes,waves
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.topology import prepare_pec,norm

from .loop_tree import cycles,potentials,assemble,scaled_waves
from .long_wave import R,CENTER,ball_mesh,directions,compare,report,pack,truth


SCALES = (.2,.02,.002,.0002,2.e-6,2.e-8,2.e-10)
METHODS = ('efie','cfie','project','split')


def sample(mesh,method,x,y,coords,incident,sub):
    r,basis = coords
    k = x/R
    start,cpu = perf_counter(),process_time()
    j,_ = fluxes(mesh)
    share = .03 if method=='cfie' else 0.
    a = Operator(mesh,j,k,share=share)
    ids = np.arange(a.size)
    meta = dict(ka=x,sub=sub,dof=a.size,method=method)
    if method in ('cfie','efie'):
        z = a.submatrix(ids)
        b = waves(mesh,j,k,*incident,share=share,threads=1)[0]
        w = waves(mesh,j,k,r,basis,threads=1)[1]
        scale = 1.
    else:
        loops,tree = cycles(j)
        h = float(np.sqrt(norm(np.cross(mesh.triangles[:,1]-mesh.triangles[:,0],
                                        mesh.triangles[:,2]-mesh.triangles[:,0])).mean()))
        scale = k*h
        meta.update(loops=loops.shape[1],terms=loops.nnz,kh=scale)
        if method=='split':
            v,s = potentials(a,h,1,None)
            z = assemble(v,s,loops,tree,scale)
            del v,s
        else:
            v = a.submatrix(ids)
            z = assemble(v,np.zeros_like(v),loops,tree,scale)/scale
            del v
        b = scaled_waves(mesh,j,k,*incident,loops,tree,h)
        w = scaled_waves(mesh,j,k,r,basis,loops,tree,h)
    lu,piv = lu_factor(z,check_finite=False)
    solution = lu_solve((lu,piv),b,check_finite=False)
    f = contract(w,solution,False)*(-1j*k*scale/(4*np.pi))
    f = f[:,[0,1,0,1],[0,1,1,0]]
    ticks,wall = process_time()-cpu,perf_counter()-start
    rcond,status = get_lapack_funcs('gecon',(lu,))(lu,np.linalg.norm(z,1))
    assert status==0
    res = np.linalg.norm(z@solution-b,axis=0)/np.linalg.norm(b,axis=0)
    report('loop_trial',start,**meta,wall=wall,cpu_s=ticks,rcond=float(rcond),
           residual=float(res.max()),score=compare(f,y,False),truth=pack(y),values=pack(f))


def run(sub,scales,methods):
    mesh = prepare_pec(ball_mesh(R,sub)+CENTER)
    az,el,tx = directions(False)
    coords = frame(np.repeat(az,len(el)),np.tile(el,len(az)))
    incident = frame(*tx)
    for i,x in enumerate(scales):
        y = truth('pec',x)
        j = i%len(methods)
        for method in methods[j:]+methods[:j]:
            sample(mesh,method,x,y,coords,incident,sub)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('sub',type=int,choices=(1,2,3))
    p.add_argument('--scales',nargs='+',type=float,default=SCALES)
    p.add_argument('--methods',nargs='+',choices=METHODS,default=METHODS)
    run(**vars(p.parse_args()))
