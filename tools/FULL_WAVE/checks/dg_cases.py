"""Field, conditioning and work for two true nonmatching sheet meshes."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon

from . import discontinuous as dg
from .ghost_compare import reference
from .metrics import report,score
from orchestration.checks.full_wave.bodies import C0

THETA = np.arange(91,dtype=float)
AZ = np.array([0.,31.,90.])
LAWS = {'pec':0.,'sheet':85.+15j}
GHZ = 1.7


def assess(x,y):
    x = x[:,:2]
    if len(y)!=len(x):
        y = np.tile(y,(len(AZ),1))
    mask = abs(y)>abs(y).max()*1.e-12
    return dict(score(x[mask],y[mask]),zero_m=float(abs(x[~mask]).max(initial=0.)),
                zeros=int((~mask).sum()))


def control(name,panels):
    wall = LAWS[name]
    profile = [(1,int(bool(wall)),0,0,[(0.,0.),(dg.RADIUS,0.)])]
    geometry = (profile,{},{1:wall} if wall else {})
    return reference(name,GHZ,THETA,panels,geometry=geometry)


def closure(mesh,A,seam,Z,b,penalty):
    if seam is not None:
        s = slice(-seam.size,None)
        Z = Z.copy()
        Z[s,s] += penalty*seam.penalty
    fac = lu_factor(Z,check_finite=False)
    x = lu_solve(fac,b,check_finite=False)
    residual = np.linalg.norm(Z@x-b,axis=0)
    denom = np.linalg.norm(b,axis=0)
    nz = denom>denom.max()*1.e-12
    worst = (residual[nz]/denom[nz]).max()
    inv,flag = zgecon(fac[0],np.linalg.norm(Z,ord=1))
    if flag or inv<=0. or not np.isfinite(worst) or worst>1.e-7:
        raise ValueError('Residual or condition estimate failed')
    diagnostic = dict(condition_1=float(1./inv),residual=float(worst))
    if seam is not None:
        u = x[s]
        first,second = np.nonzero(np.triu(seam.overlap))
        norm2 = (abs(u)**2/seam.length[:,None]).sum()
        error = ((abs(seam.jump@u)**2)*seam.overlap[first,second,None]).sum()
        J = np.asarray(A@x).reshape(len(mesh.faces),3,-1).sum(1)
        charge = J.sum(0)
        conservative = charge+(seam.lifting@u).sum(0)
        measure = np.linalg.norm(J)
        diagnostic.update(relative_jump=float(np.sqrt(error/norm2)),
                          integrated_charge=float(np.linalg.norm(charge)/measure),
                          corrected_charge=float(np.linalg.norm(conservative)/measure))
    return x,diagnostic


def run(name,method,n,penalties,threads):
    path = Path('scratch')/f'dg-{name}-ref.npz'
    if method=='ghost':
        start = perf_counter()
        a = control(name,24)
        first = perf_counter()
        y = control(name,48)
        fine = perf_counter()-first
        np.savez(path,field=y,old=a,theta=THETA)
        report('ghost',start,name=name,ghz=GHZ,path=str(path),first_s=first-start,fine_s=fine,**assess(a,y))
        return
    with np.load(path,allow_pickle=False) as f:
        np.testing.assert_array_equal(f['theta'],THETA)
        y = f['field']
    k = 2.e9*np.pi*GHZ/C0
    start = perf_counter()
    mesh,A,seam = dg.geometry(n,n+1,method)
    ready = perf_counter()
    Z = dg.assembly(mesh,A,seam,k,LAWS[name],threads,central=method=='central')
    b = dg.response(mesh,A,k,np.repeat(AZ,len(THETA)),np.tile(90.-THETA,len(AZ)),threads)
    filled = perf_counter()
    for penalty in penalties if seam is not None else [0.]:
        now = perf_counter()
        dest = Path('scratch')/f'dg-{name}-{method}-{n}-{penalty:g}.npy'
        x,info = closure(mesh,A,seam,Z,b,penalty)
        value = dg.far(k,b,x)
        solve = perf_counter()-now
        np.save(dest,value)
        report('disk',start,name=name,ghz=GHZ,method=method,n=n,other=n+1,penalty=penalty,
               triangles=len(mesh.faces),dof=len(Z),seam=0 if seam is None else seam.size,
               path=str(dest),mesh_s=ready-start,fill_s=filled-ready,solve_s=solve,
               wall_s=filled-start+solve,**info,**assess(value,y),
               cross_m=float(abs(value[:,2:]).max()),reciprocity_m=float(abs(value[:,2]-value[:,3]).max()))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=LAWS)
    p.add_argument('method',choices=['ghost','slit','conform','central','broken'])
    p.add_argument('--n',type=int,choices=range(2,19),default=5)
    p.add_argument('--penalties',type=float,nargs='+',default=[.05,1.,20.])
    p.add_argument('--threads',type=int,default=4)
    Path('scratch').mkdir(exist_ok=True)
    run(**vars(p.parse_args()))
