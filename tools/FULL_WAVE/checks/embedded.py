"""A spherical current sheet immersed in one homogeneous dielectric.

Independent radial transfer uses the electric and magnetic jumps, with
no artificial dielectric contrast to distinguish the two sides.
"""
from argparse import ArgumentParser
from time import perf_counter

import numpy as np
from fullwave import solve
from fullwave.materials import C0,ETA0
from orchestration.checks.full_wave import bodies
from .equations import radial,det
from .metrics import report,score


def reference(x,eps,mu,zeta,fraction,*,opaque=False):
    """Backscatter divided by exterior radius. x is its electrical radius."""
    n = np.arange(1,29)[:,None]
    x = np.atleast_1d(x)
    total = 0j
    for kind,sign in [('tm',1.),('te',-1.)]:
        core,out = radial(n,x*fraction,eps,mu,kind)
        regular,radiating = radial(n,x,eps,mu,kind)
        state = core.copy()
        if zeta==0 or opaque:
            state[...] = [1.,1j*zeta] if kind=='tm' else [-1j*zeta,1.]
        elif kind=='tm':
            state[...,0] -= 1j*state[...,1]/zeta
        else:
            state[...,1] += 1j*state[...,0]/zeta
        # Solve the 2 x 2 radial matching problem at the sheet, then
        # evaluate outside it. A common determinant cancels at the exit.
        border = (det(state,out)[...,None]*regular+det(core,state)[...,None]*radiating)
        a,b = radial(n,x,kind=kind)
        total += sign*((-1.)**n*(n+.5)*det(a,border)/det(b,border)).sum(0)
    return 1j*total/x


def sphere(z,eps,mu,fraction=.6,radius=.1):
    outer = bodies.ball_mesh(radius,3)
    mesh = np.concatenate([outer,outer*fraction])
    names = ('outer','sheet')
    block = np.repeat([0,1],len(outer))
    data = dict(materials=dict(host=dict(eps=eps,mu=mu)),
                blocks=dict(outer=dict(minus='host',plus='air'),
                            sheet=dict(minus='host',plus='host',sheet=z)))
    return (mesh,block,names),data


def trial(z,ghz=.68,eps=2.35-.08j,mu=1.15-.04j,minimum=600,threads=1,
          fraction=.6,radius=.1,quality='standard'):
    mesh,data = sphere(z,eps,mu,fraction,radius)
    x = 2*np.pi*ghz*1.e9*radius/C0
    ref = radius*reference(x,eps,mu,z/ETA0,fraction).item()
    opt = dict(threads=threads,minimum=minimum,quality=quality)
    t = perf_counter()
    result = solve(mesh,[ghz],np.arange(0,180,5.),[-15.,0.,25.],options=opt,progress=None,**data)
    d = result.diagnostics[0]
    errors = score(result.field[...,:2],ref)
    report('embedded',t,z=str(z),eps=str(eps),mu=str(mu),ghz=ghz,fraction=fraction,radius=radius,
           options=opt,dof=d['dof'],reference_m=str(ref),interior=d.get('interior'),
           crosspol_m=float(abs(result.field[...,2:]).max()),warnings=d['alerts'],**errors)
    return errors


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--minimum',type=int,default=600)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--quality',default='standard')
    p.add_argument('--air-scale',action='store_true',help='Control with free-space wave impedance')
    p.add_argument('--ghz',type=float,nargs='+',default=[.68])
    p.add_argument('--z',type=complex,nargs='+',default=[0.,40.,170.+55j,800.,-135j,270j])
    args = vars(p.parse_args())
    if args.pop('air_scale'):
        from fullwave import solver
        solver.sheet_scale = lambda scene: np.ones(len(scene.boundaries))
    values = args.pop('z')
    freqs = args.pop('ghz')
    for ghz in freqs:
        for z in values:
            trial(z,ghz=ghz,**args)
