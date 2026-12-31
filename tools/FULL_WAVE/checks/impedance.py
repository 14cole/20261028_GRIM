"""Mie comparison of actual triangulated impedance spheres."""
from time import perf_counter
import argparse
import numpy as np
from fullwave import solve
from fullwave.materials import ETA0, C0
from .sweeps import surface
from .metrics import report, score
from orchestration.checks.full_wave import bodies


def run(ghz, z, minimum):
    t = bodies.ball_mesh(.1, 3)
    az = np.arange(0., 180., 5.)
    truth = .1*surface(np.array([ghz*2*np.pi*1.e8/C0]), z/ETA0)[0]
    start = perf_counter()
    result = solve(t, [ghz], az, [0., 17.], options={'minimum': minimum},
                   blocks={'*': {'minus':'pec', 'plus':'air','impedance': [z.real,z.imag]}},
                   progress=None)
    f = result.field[..., :2]
    report('impedance_sphere', start, ghz=ghz, resistance=z.real, reactance=z.imag, minimum=minimum,
           dof=result.diagnostics[0]['dof'], reference_m=abs(truth), absolute_error=float(abs(f-truth).max()),
           **score(f, truth))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--minimum', type=int, default=700)
    opts = p.parse_args()
    for ghz in [.8, 1.3091]:
        for z in [25+50j, 300j, 10-110j, 200.+0j, complex(ETA0)]:
            run(ghz, z, opts.minimum)
