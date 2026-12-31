"""End-to-end homogeneous and layered sphere comparisons by frequency."""
from time import perf_counter
import argparse
import numpy as np
from fullwave import solve
from fullwave.materials import C0
from .equations import transmission
from .metrics import report, score
from .sweeps import exact
from orchestration.checks.full_wave import bodies


def sphere(ghz, eps, mu, mode, minimum=850):
    t = bodies.ball_mesh(.1, 3)
    f = ghz*2e9*np.pi/C0
    spec = dict(minus='shell',plus='air')
    blocks = {'*':spec}
    shape = t
    materials = {'shell':dict(eps=eps, mu=mu)}
    layers = [(.1,eps,mu)]
    if mode=='drawn':
        blocks = {'outer':spec, 'inner':dict(minus='pec', plus='shell')}
        shape = (np.concatenate([t,.8*t]), np.repeat([0,1],len(t)), tuple(blocks))
    if mode in ('coat', 'two'):
        shape = .8*t
        coating = [dict(material='shell', thickness_m=.02)]
        if mode=='two':
            materials['liner'] = dict(eps=3.-.06j,mu=1.4-.04j)
            coating = [dict(material='liner', thickness_m=.01), dict(material='shell', thickness_m=.01)]
            layers.insert(0,(.09, 3.-.06j, 1.4-.04j))
        blocks = {'*':dict(minus='pec',plus='air',layers=coating)}
    ref = (exact.sphere(.08, layers, ghz) if mode!='solid' else
           .1*transmission(np.array([f*.1]),eps,mu,'exact')[0][0])
    start = perf_counter()
    result = solve(shape,[ghz],np.arange(0., 180., 5.),[0.,17.],materials=materials,blocks=blocks,
                   options=dict(minimum=minimum), progress=None)
    field = result.field[..., :2]
    report('regions', start, mode=mode, ghz=ghz, eps=str(eps), mu=str(mu), minimum=minimum,
           dof=result.diagnostics[0]['dof'], reference_m=abs(ref), **score(field, ref))
    return field, ref


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--minimum', type=int, default=850)
    args = p.parse_args()
    for eps, mu in [(2.5-.1j,1.),(4.,1.),(2.3-.12j,1.4-.04j)]:
        for kind in ('solid','drawn','coat','two'):
            sphere(.76,eps,mu,kind,args.minimum)


if __name__=='__main__':
    main()
