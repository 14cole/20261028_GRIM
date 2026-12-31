"""Measure exterior continuation through a spurious sphere resonance."""
import argparse
from time import perf_counter
import numpy as np

from fullwave import solve
from fullwave.materials import ETA0,C0
from .sweeps import surface, exact
from .equations import transmission
from .metrics import report,score
from orchestration.checks.full_wave import bodies


def problem(name):
    t = bodies.ball_mesh(.1,3)
    if name in ('efie','cfie'):
        return t,{},lambda g:bodies.ball_field(.1,g)
    if name=='film':
        z = 1.+310j
        args = dict(blocks={'*':dict(minus='pec',plus='air',impedance=[z.real,z.imag])})
        return t,args,lambda g:.1*surface(np.array([g*2*np.pi*1.e8/C0]),z/ETA0)[0]
    eps,mu = 2.7-.002j,1.17-.001j
    args = dict(materials=dict(liner=dict(eps=eps,mu=mu)))
    if name=='solid':
        args.update(blocks={'*':dict(minus='liner',plus='air')})
        return t,args,lambda g:.1*transmission(np.array([g*2*np.pi*1.e8/C0]),eps,mu,'exact')[0][0]
    args.update(blocks={'*':dict(minus='pec',plus='air',layers=[dict(material='liner',thickness_m=.012)])})
    return .88*t,args,lambda g:exact.sphere(.088,[(.1,eps,mu)],g)


def instance(name,minimum,ghz,threads=4,quality='standard'):
    t,args,truth = problem(name)
    share = 0. if name=='efie' else .03
    expected = truth(ghz)
    tic = perf_counter()
    result = solve(t,[ghz],np.arange(-180.,180.,10.),[0.,27.],**args,
                   options=dict(minimum=minimum,share=share,threads=threads,quality=quality),progress=None)
    d = result.diagnostics[0]
    field = result.field[..., :2]
    channel = score(field,expected)
    i,j,_,pol = np.unravel_index(channel['index'],field.shape)
    report('continuation',tic,name=name,ghz=ghz,minimum=minimum,share=share,dof=d['dof'],
           workers=threads,quality=quality,reference_m=float(abs(expected)),worst_az=int(-180+10*i),
           worst_el=int(27*j),channel=['VV','HH'][pol],leakage_m=float(np.abs(result.field[...,2:]).max()),
           pivot=d['pivot_ratio'],residual=d['relative_residual'],diagnostic=d['interior'],
           notices=d['alerts'],**channel)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--minimum',type=int,default=800)
    p.add_argument('--start',type=float,default=1.3091)
    p.add_argument('--stop',type=float,default=1.3091)
    p.add_argument('--count',type=int,default=1)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--quality',choices=('survey','standard','fine'),default='standard')
    p.add_argument('--names',nargs='+',default=['efie','cfie','film','solid','layer'])
    args = p.parse_args()
    for name in args.names:
        for g in np.linspace(args.start,args.stop,args.count):
            instance(name,args.minimum,float(g),args.threads,args.quality)


if __name__=='__main__':
    main()
