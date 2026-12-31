"""Conductive film on a dielectric. Check against radial jump conditions."""
from time import perf_counter
import argparse
import numpy as np

from fullwave import solve
from fullwave.materials import C0, ETA0
from orchestration.checks.full_wave import bodies
from .equations import radial, det
from .metrics import report,score


def screen_sphere(x,eps,mu,zeta):
    """Unit sphere. Sheet admittance adds to the regular interior admittance.

    TM admittance is i u/(u'/eps), TE admittance is -i (u'/mu)/u.
    The admittance is referred to n cross H in units of free space.
    """
    n = np.arange(1,24)[:,None]
    total = 0j
    for kind,sign in [('tm',1.),('te',-1.)]:
        a,b = radial(n,np.atleast_1d(x),kind=kind)
        c,_ = radial(n,np.atleast_1d(x),eps,mu,kind)
        if zeta==0:
            c[...] = [1.,0.] if kind=='tm' else [0.,1.]
        elif kind=='tm':
            c[...,0] -= 1j*c[...,1]/zeta
        else:
            c[...,1] += 1j*c[...,0]/zeta
        total += sign*((-1.)**n*(n+.5)*det(a,c)/det(b,c)).sum(0)
    return 1j*total/x


def trial(z,eps=2.35-.08j,mu=1.15-.04j,ghz=.68,minimum=640,threads=4):
    radius = .1
    t = bodies.ball_mesh(radius,3)
    ref = radius*screen_sphere(2*np.pi*ghz*1e9*radius/C0,eps,mu,z/ETA0).item()
    start = perf_counter()
    out = solve(t,[ghz],np.arange(0.,181.,5.),[0.,20.],materials=dict(d=dict(eps=eps,mu=mu)),
                blocks={'*':dict(minus='d',plus='air',sheet=z)},progress=None,
                options=dict(threads=threads,minimum=minimum))
    d = out.diagnostics[0]
    scores = score(out.field[..., :2],ref)
    report('interface_sheet',start,z=str(z),ghz=ghz,eps=str(eps),mu=str(mu),minimum=minimum,
           native_threads=threads,dof=d['dof'],reference_m=str(ref),interior=d['interior']['max_field'],
           **scores)
    return scores


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--minimum',type=int,default=640)
    p.add_argument('--threads',type=int,default=4)
    args = p.parse_args()
    for z in (0.,45.,185.+38j,950.,-130j,320j):
        trial(z,**vars(args))
