"""Measure actual errors and the effect of two-grid linear extrapolation."""
import argparse
from time import perf_counter
import numpy as np
from fullwave import solve
from fullwave.materials import C0
from .equations import transmission
from .metrics import report, score
from orchestration.checks.full_wave import bodies


def compare(ka, eps, mu, cells):
    t = bodies.ball_mesh(.1, 3)
    f = ka*C0/(2e8*np.pi)
    ref = .1*transmission(np.array([ka]),eps,mu,'exact')[0][0]
    start = perf_counter()
    fields = []
    for n in cells:
        result = solve(t,[f],[30.],[15.],blocks={'*':dict(minus='sample',plus='air')},
                       materials={'sample':dict(eps=eps,mu=mu)},options=dict(volume_cells=n),progress=None)
        fields.append(result.field[..., :2])
    n,m = cells
    projected = fields[1]+(fields[1]-fields[0])*n/(m-n)
    report('volume_convergence', start, coarse=n, fine=m, eps=str(eps), mu=str(mu), ka=ka,
           original=score(fields[0],ref), refined=score(fields[1],ref), **score(projected,ref))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--sizes',type=int,nargs=2,default=[16,26])
    args = p.parse_args()
    for eps,mu in [(2.5-.1j,1.),(2.3-.12j,1.4-.04j),(4.-.001j,1.)]:
        for ka in [.8,1.35,1.6,1.85,2.2,2.5]:
            compare(ka,eps,mu,args.sizes)
