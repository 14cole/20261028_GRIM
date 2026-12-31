"""ring_gaps.py CHECKOUT [ONLY=NUMBER,...] [GHZ=10] [check]: GHOST's "Fastener in a flat skin" against the exact solution of ring_gap.py.

A flush metal head of 0.2 in radius with a ring-shaped gap around it, empty or full of a material, some under a coating that goes on over it. Looks 0 to 80 degrees from straight on, and 85.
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
RAM, PAINT, FOAM = (.04, *ABSORBER), (.01, 3 - .1j, 1.), (.07, 1.05, 1.)
CASES = [(.012, .06, None), (.012, .06, RESIN), (.012, .06, ABSORBER), (.012, .125, None), (.012, .125, RESIN), (.012, .25, RESIN), (.02, .1, DENSE),
         (.05, .1, None), (.05, .1, RESIN), (.003, .03, RESIN), (.003, .125, RESIN), (.003, .125, None),
         (.012, .06, None, RAM), (.012, .06, RESIN, RAM), (.012, .06, None, PAINT), (.012, .06, RESIN, PAINT), (.012, .06, None, FOAM), (.012, .125, RESIN, RAM)]
NAMES = {None: 'empty', RESIN: 'resin', DENSE: 'eps 6', ABSORBER: 'absorber', RAM: ', under absorber', PAINT: ', under paint', FOAM: ', under foam'}


def material(flag, fill):
    eps, mu = fill if isinstance(fill, tuple) else (fill, 1.); eps, mu = complex(eps), complex(mu)
    return f'{flag} {eps.real:g} {eps.imag:g} {mu.real:g} {mu.imag:g}'


def drawing(wide, deep, fill, coat=None):
    top = -coat[0] if coat else 0.
    walls = [(R, top), (R, top - deep), (R + wide, top - deep), (R + wide, top)]; metal = lambda *points: ('2 0 0 0 0', list(points), False)
    if coat:                                                                                               # the coating is material 1, what fills the gap 2
        under = lambda flag, *points: (f'4 0 0 {flag} 0', list(points), False)
        mouth = metal(*walls), ('3 0 0 1 0', [walls[-1], walls[0]], False)
        if fill is not None: mouth = under(2, *walls), ('5 0 0 1 2', [walls[0], walls[-1]], False)
        return snapshot([under(1, (0., top), (R, top)), *mouth, under(1, walls[-1], (FAR, top)), ('3 0 0 1 0', [(0., 0.), (FAR, 0.)], False)],
                        dielectrics='\n'.join([material(1, coat[1:])] + ([material(2, fill)] if fill is not None else [])))
    if fill is None: return snapshot([metal((0., 0.), *walls, (FAR, 0.))])
    return snapshot([metal((0., 0.), (R, 0.)), ('4 0 0 1 0', walls, False), ('3 0 0 1 0', [walls[0], walls[-1]], False), metal(walls[-1], (FAR, 0.))],
                    dielectrics=material(1, fill))


def main():
    from ghost_backend.bor.fastener import solve_fastener_rcs_bor
    looks = [0., 10., 20., 30., 40., 50., 60., 70., 80., 85.]; print(' '.join(sys.argv[2:]))
    chosen = [int(v) for v in opt['ONLY'].split(',')] if 'ONLY' in opt else range(len(CASES))
    for ghz in map(float, opt.get('GHZ', '10').split(',')):
        for number in chosen:
            wide, deep, fill, coat = (*CASES[number], None)[:4]; name = f'{ghz:g} GHz, {wide} x {deep} in, {NAMES[fill]}{NAMES[coat] if coat else ""}'; start = time.time()
            right = levels(wide, deep, [1. if fill is None else fill], ghz, looks, coat=coat)[0]; spent = time.time() - start; start = time.time()
            try: out = solve_fastener_rcs_bor(drawing(wide, deep, fill, coat), [ghz], looks, geometry_units='inches', mesh_certification='check' in sys.argv)
            except (RuntimeError, ValueError) as problem: print(f'{name}: REFUSED after {time.time() - start:.0f} s: {str(problem)[:300]}', flush=True); continue
            for pol in ('VV', 'HH'):
                got = np.array([10 * np.log10(max(row['rcs_linear'], 1e-30)) for row in out['co_solved_samples'][pol]]); off = got - right[pol]; near = right[pol] > right[pol].max() - 30
                print(f'{name} {pol} exact ' + ''.join('%8.1f' % v for v in right[pol]) + f'\n{name} {pol} GHOST ' + ''.join('%8.1f' % v for v in got), flush=True)
                print(f'{name} {pol} largest error {np.abs(off[near]).max():.2f} dB within 30 dB of the peak, {np.abs(off).max():.2f} dB in all looks', flush=True)
            print(f'   exact {spent:.0f} s, GHOST {time.time() - start:.0f} s', flush=True)


if __name__ == '__main__': main()
