"""ring_gaps.py CHECKOUT [ONLY=NUMBER,...] [GHZ=10] [check]: GHOST's "Fastener in a flat skin" against the exact solution of ring_gap.py.

A flush metal head of 0.2 in radius with a ring-shaped gap around it, empty or full of a material. Looks 0 to 80 degrees from straight on, and 85.
The largest differences are given for looks within 30 dB of the peak of each polarization, and for all looks. check: with the page's mesh check.
"""
import os, sys, time
tree = os.path.abspath(sys.argv[1]); here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [tree, tree + '/tools/GHOST', here, os.path.join(here, '../../cross_review/results/second_round/scripts')]
import numpy as np
from ghost_kit import snapshot
from ring_gap import levels
opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
R, FAR = .2, .4
RESIN, DENSE, ABSORBER = 3 - .05j, 6 - .3j, (8 - .5j, 1.5 - .8j)
CASES = [(.012, .06, None), (.012, .06, RESIN), (.012, .06, ABSORBER), (.012, .125, None), (.012, .125, RESIN), (.012, .25, RESIN), (.02, .1, DENSE),
         (.05, .1, None), (.05, .1, RESIN), (.003, .03, RESIN), (.003, .125, RESIN), (.003, .125, None)]


def drawing(wide, deep, fill):
    walls = [(R, 0.), (R, -deep), (R + wide, -deep), (R + wide, 0.)]; metal = lambda *points: ('2 0 0 0 0', list(points), False)
    if fill is None: return snapshot([metal((0., 0.), *walls, (FAR, 0.))])
    eps, mu = fill if isinstance(fill, tuple) else (fill, 1.); eps, mu = complex(eps), complex(mu)
    return snapshot([metal((0., 0.), (R, 0.)), ('4 0 0 1 0', walls, False), ('3 0 0 1 0', [walls[0], walls[-1]], False), metal(walls[-1], (FAR, 0.))],
                    dielectrics=f'1 {eps.real:g} {eps.imag:g} {mu.real:g} {mu.imag:g}')


def main():
    from ghost_backend.bor.fastener import solve_fastener_rcs_bor
    looks = [0., 10., 20., 30., 40., 50., 60., 70., 80., 85.]; print(' '.join(sys.argv[2:]))
    chosen = [int(v) for v in opt['ONLY'].split(',')] if 'ONLY' in opt else range(len(CASES))
    for ghz in map(float, opt.get('GHZ', '10').split(',')):
        for number in chosen:
            wide, deep, fill = CASES[number]; name = f'{ghz:g} GHz, {wide} x {deep} in, ' + ('empty' if fill is None else 'resin' if fill is RESIN else 'eps 6' if fill is DENSE else 'absorber'); start = time.time()
            right = levels(wide, deep, [1. if fill is None else fill], ghz, looks)[0]; spent = time.time() - start; start = time.time()
            try: out = solve_fastener_rcs_bor(drawing(wide, deep, fill), [ghz], looks, geometry_units='inches', mesh_certification='check' in sys.argv)
            except (RuntimeError, ValueError) as problem: print(f'{name}: REFUSED after {time.time() - start:.0f} s: {str(problem)[:300]}', flush=True); continue
            for pol in ('VV', 'HH'):
                got = np.array([10 * np.log10(max(row['rcs_linear'], 1e-30)) for row in out['co_solved_samples'][pol]]); off = got - right[pol]; near = right[pol] > right[pol].max() - 30
                print(f'{name} {pol} exact ' + ''.join('%8.1f' % v for v in right[pol]) + f'\n{name} {pol} GHOST ' + ''.join('%8.1f' % v for v in got), flush=True)
                print(f'{name} {pol} largest error {np.abs(off[near]).max():.2f} dB within 30 dB of the peak, {np.abs(off).max():.2f} dB in all looks', flush=True)
            print(f'   exact {spent:.0f} s, GHOST {time.time() - start:.0f} s', flush=True)


if __name__ == '__main__': main()
