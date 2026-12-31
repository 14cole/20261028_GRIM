"""Sphere convergence of the independent FFT volume integral path."""
from time import perf_counter
import argparse
import numpy as np
from fullwave import solve
from fullwave.materials import C0
from .equations import transmission
from .metrics import report, score
from orchestration.checks.full_wave import bodies


def compare(n, eps, mu, ka=1.6):
    t = bodies.ball_mesh(.1, 3)
    f = ka*C0/(2e8*np.pi)
    ref = .1*transmission(np.array([ka]),eps,mu,'exact')[0][0]
    start = perf_counter()
    result = solve(t,[f],[0.,48.],[15.],blocks={'*':dict(minus='sample',plus='air')},
                   materials={'sample':dict(eps=eps,mu=mu)},options=dict(volume_cells=n),progress=None)
    field = result.field[..., :2]
    info = result.diagnostics[0]
    report('volume', start, n=n, eps=str(eps), mu=str(mu), ka=ka,
           dof=info['dof'], iterations=info['max_iterations'], **score(field, ref))
    return field, ref


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--sizes',type=int,nargs='+',default=[8,12,16,20])
    args = p.parse_args()
    for eps,mu in [(2.5-.1j,1.),(2.3-.12j,1.4-.04j)]:
        for n in args.sizes:
            compare(n,eps,mu)
