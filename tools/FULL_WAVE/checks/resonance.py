"""Search for a discrete cavity pole, then sweep across it on a fixed mesh.

The comparison uses the same set of current functions. Timings labelled
algebra cover factor, substitution and diagnostics. Assemble both traces
just once per frequency and report that shared cost separately. CHIEF
uses distinct points for fitting and testing.
"""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
import numpy as np
from scipy import linalg

from fullwave import Options
from fullwave.assembly import Operator,waves
from fullwave.interior import field_matrix,locations
from fullwave.materials import C0
from fullwave.solver import _model,_preflight
from fullwave.files import frame
from fullwave.direct import contract
from orchestration.checks.full_wave import bodies
from .metrics import report,score

K = 2.e9*np.pi/C0


def mesh(minimum,threads):
    t = bodies.ball_mesh(.1,3)
    opts = Options(minimum=minimum,threads=threads,share=0.,algorithm='dense')
    scene = _model(t,np.zeros(len(t),int),('',),None,{},Path('.'),opts,None,1.3091)
    return _preflight(scene,1.3091,8,opts,None,None)


def matrix(p,g,threads,share=0.):
    return Operator(p.mesh,p.electric,K*g,share=share).submatrix(
        np.arange(p.operator.size),threads=threads)


def search(p,initial,threads):
    """Two linearized eigenproblems center the fine sweep. No series fit."""
    g = initial
    trace = []
    for _ in range(2):
        step = g*1.e-4
        z = matrix(p,g,threads)
        dz = (matrix(p,g+step,threads)-matrix(p,g-step,threads))/(2*step)
        poles = linalg.eigvals(-z,dz)
        delta = poles[np.argmin(abs(poles))]
        g += delta.real
        trace.append([float(g),float(delta.imag)])
    return g,trace


def trial(p,g,offset,loc,angles,threads,metadata):
    r,pol = frame(*angles)
    ref = bodies.ball_field(.1,g)
    start = perf_counter()
    k = K*g
    a = p.electric
    z = matrix(p,g,threads)
    m = matrix(p,g,threads,1.)
    b,w = waves(p.mesh,a,k,r,pol,share=1.,threads=threads)
    c = field_matrix(p.mesh,a,None,k,loc,threads)
    u = np.einsum('dl,lpj->djlp',np.exp(1j*k*(loc@r.T)),pol).reshape(len(c),-1)
    cut = 3*(len(loc)//2)
    cost = perf_counter()-start
    for method in ('electric','CHIEF',.01,.03,.05,.5):
        tic = perf_counter()
        if method=='CHIEF':
            # Match units of the integrated boundary equations and
            # pointwise interior field using the nominal edge length.
            A = np.vstack([z,p.spacing*c[:cut]])
            B = np.vstack([w,-p.spacing*u[:cut]])
            x = linalg.lstsq(A,B,lapack_driver='gelsy')[0]
        else:
            s = 0. if method=='electric' else method
            A,B = (1.-s)*z+s*m,(1.-s)*w+s*b
            x = linalg.solve(A,B)
        field = -1j*k/(4*np.pi)*contract(w,x,True)
        held = (c[cut:]@x+u[cut:]).reshape(-1,3,x.shape[1])
        err = np.linalg.norm(held,axis=1)
        rel = float(np.linalg.norm(A[:len(z)]@x-B[:len(z)])/np.linalg.norm(B[:len(z)]))
        co = field[:,(0,1),(0,1)]
        s = score(co,ref)
        j,q = divmod(s['index'],2)
        report('pole_algebra',tic,**metadata,method=method,ghz=float(g),offset=float(offset),
               shared_assembly_s=cost,rows=len(A),held_points=len(loc)-cut//3,held_max=float(err.max()),
               held_rms=float(np.sqrt((err**2).mean())),boundary_residual=rel,
               leakage_m=float(np.max(abs(field[:,(0,1),(1,0)]))),
               worst_az=float(angles[0][j]),worst_el=float(angles[1][j]),channel=['VV','HH'][q],**s)


def run(minimum,threads,count,extent,initial):
    tic = perf_counter()
    p = mesh(minimum,threads)
    loc,_ = locations(p.mesh.triangles,p.spacing,40,None)
    if len(loc)!=40:
        raise ValueError("Expected 20 fitting and 20 independent points")
    angles = np.meshgrid(np.arange(1.,181.,12.),[0.,15.,47.])
    angles = [v.ravel() for v in angles]
    frequency,trace = search(p,initial,threads)
    metadata = dict(minimum=minimum,dof=p.operator.size,initial=initial,centers=trace,
                    setup_s=perf_counter()-tic,step_m=p.spacing)
    if count<3 or count%2!=1:
        raise ValueError("Choose an odd frequency count of at least three")
    # Probe both sides of a very narrow pole as well as its shoulders.
    side = np.geomspace(1.e-7,extent,count//2)
    for shift in np.r_[-side[::-1],0.,side]:
        trial(p,frequency+shift,shift,loc,angles,threads,metadata)


if __name__=='__main__':
    cli = ArgumentParser()
    cli.add_argument('--threads',type=int,default=1)
    cli.add_argument('--minimum',type=int,default=400)
    cli.add_argument('--initial',type=float,default=1.3091)
    cli.add_argument('--count',type=int,default=21)
    cli.add_argument('--extent',type=float,default=.012)
    run(**vars(cli.parse_args()))
