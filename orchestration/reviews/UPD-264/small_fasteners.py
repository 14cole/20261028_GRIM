"""small_fasteners.py CHECKOUT [GHZ=3,10] [only=NAME;NAME] [single] [N=-40] [fine] [EPS=3-0.05j]

Fasteners as one treats them so that they return little: narrow gaps, shallow dimples, bond lines, a coating that goes on over them.
Which ones does "Fastener in a flat skin" solve, at which level, and which ones does it refuse and with which words? Dimensions in inches.
N=-40 draws every line with 40 panels per wavelength (0, the usual one, means 20, and 10 on the added skin). fine: much smaller panels at the fastener's own corners.
A shallow dimple and a head that stands out a little have an answer of their own to first order in the depth (Rice's solution for a metal
surface that is nearly flat): F = k^2 h R^2 2 J1(q)/q times 1 + sin^2 in VV and cos^2 in HH, q = 2 k R sin, angles from the axis.
EPS=1 fills the gaps with air drawn as a material: the answer must be that of the dry gap, whose drawing has metal only.
"""
import os, sys, time
tree = os.path.abspath(sys.argv[1])
sys.path[:0] = [tree, tree + '/tools/GHOST', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cross_review/results/second_round/scripts')]
import numpy as np
from scipy.special import j1
from ghost_kit import snapshot
opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
FILL = complex(opt.get('EPS', '3-0.05j'))
COAT, RESIN = '1 8 -0.5 1.5 -0.8', f'2 {FILL.real:g} {FILL.imag:g} 1 0'
R, FAR, T = .2, .4, .04                                        # radius of the head, end of the drawing, thickness of the coating
metal = lambda *points: ('2 0 0 0 0', list(points), False)
under = lambda flag, *points: (f'4 0 0 {flag} 0', list(points), False)
over = lambda flag, *points: (f'3 0 0 {flag} 0', list(points), False)
between = lambda a, b, *points: (f'5 0 0 {a} {b}', list(points), False)


def gap(wide, deep, top=0.):
    return (0., top), (R, top), (R, top - deep), (R + wide, top - deep), (R + wide, top), (FAR, top)


CASES = {
    'dry gap 0.012 wide, 0.06 deep': ([metal(*gap(.012, .06))], ''),
    'dry gap 0.003 wide, 0.03 deep': ([metal(*gap(.003, .03))], ''),
    'dry gap 0.003 wide, 0.003 deep': ([metal(*gap(.003, .003))], ''),
    'dimple 0.002 deep': ([metal((0., -.002), (R, -.002), (R, 0.), (FAR, 0.))], ''),
    'head 0.001 proud': ([metal((0., .001), (R, .001), (R, 0.), (FAR, 0.))], ''),
    'gap 0.003 wide, 0.03 deep, full of resin': ([metal((0., 0.), (R, 0.)), under(2, (R, 0.), (R, -.03), (R + .003, -.03), (R + .003, 0.)),
                                                 over(2, (R, 0.), (R + .003, 0.)), metal((R + .003, 0.), (FAR, 0.))], RESIN),
    'gap 0.012 wide, 0.06 deep, full of resin': ([metal((0., 0.), (R, 0.)), under(2, (R, 0.), (R, -.06), (R + .012, -.06), (R + .012, 0.)),
                                                  over(2, (R, 0.), (R + .012, 0.)), metal((R + .012, 0.), (FAR, 0.))], RESIN),
    'coated head, bond line 0.005 wide': ([under(1, (0., -T), (R, -T)), under(2, (R, -T), (R + .005, -T)), under(1, (R + .005, -T), (FAR, -T)),
                                           over(1, (0., 0.), (R, 0.)), over(2, (R, 0.), (R + .005, 0.)), over(1, (R + .005, 0.), (FAR, 0.)),
                                           between(2, 1, (R, 0.), (R, -T)), between(1, 2, (R + .005, 0.), (R + .005, -T))], COAT + '\n' + RESIN),
    'coated head, dry slit 0.005 wide through the coating': ([under(1, (0., -T), (R, -T)), metal((R, -T), (R + .005, -T)), under(1, (R + .005, -T), (FAR, -T)),
                                                              over(1, (0., 0.), (R, 0.), (R, -T)), over(1, (R + .005, -T), (R + .005, 0.), (FAR, 0.))], COAT),
    'coating over a dry gap 0.012 wide, 0.06 deep': ([under(1, (0., -T), (R, -T)), metal((R, -T), (R, -T - .06), (R + .012, -T - .06), (R + .012, -T)), under(1, (R + .012, -T), (FAR, -T)),
                                                      ('3 0 0 1 0', [(R + .012, -T), (R, -T)], False), over(1, (0., 0.), (FAR, 0.))], COAT),
    'coating over a flush head without a gap, 5% thicker there': ([under(1, (0., -T * 1.05), (R, -T * 1.05), (R, -T), (FAR, -T)), over(1, (0., 0.), (FAR, 0.))], COAT),
}


def first_order(height, ghz, looks):
    k, a = 2 * np.pi * ghz * 1e9 / 299792458., np.radians(looks)
    q = np.maximum(2 * k * R * .0254 * np.sin(a), 1e-9)
    f = k * k * height * .0254 * (R * .0254) ** 2 * 2 * j1(q) / q
    return {pol: 20 * np.log10(np.abs(f * by)) + 10 * np.log10(4 * np.pi) for pol, by in (('VV', 1 + np.sin(a) ** 2), ('HH', np.cos(a) ** 2))}


def main():
    from ghost_backend.bor import fastener
    from ghost_backend.bor.fastener import solve_fastener_rcs_bor
    if 'fine' in sys.argv:
        fastener.OWN_CORNER, fastener.OWN_CORNER_LIMIT, fastener.OWN_GROWTH = .03, .006, 1.25
    print(' '.join(sys.argv[2:]))
    looks = [0., 20., 40., 60., 75., 85.]
    print('                                                        looks from the axis, degrees     ' + ''.join('%7.0f' % a for a in looks))
    for ghz in map(float, opt.get('GHZ', '3,10').split(',')):
        for name, (parts, media) in CASES.items():
            if 'only' in opt and name not in opt['only'].split(';'): continue
            parts = [(' '.join([line.split()[0], opt.get('N', '0'), *line.split()[2:]]), *rest) for line, *rest in parts]
            start = time.time()
            try:
                out = solve_fastener_rcs_bor(snapshot(parts, dielectrics=media), [ghz], looks, geometry_units='inches', mesh_certification='single' not in sys.argv)
            except (RuntimeError, ValueError) as problem:
                print(f'{ghz:g} GHz {name}: REFUSED after {time.time() - start:.0f} s: {str(problem)[:400]}', flush=True)
                continue
            left, seconds = out['metadata']['fastener_in_flat_skin'][0]['misfit'], time.time() - start
            for pol in ('VV', 'HH'):
                level = [10 * np.log10(max(row['rcs_linear'], 1e-30)) for row in out['co_solved_samples'][pol]]
                print(f'{ghz:g} GHz {name:58s} {pol} left over {left[pol]:.2f} ' + ''.join('%7.1f' % v for v in level) + (f'   {seconds:.0f} s' if pol == 'HH' else ''), flush=True)
                if name in ('dimple 0.002 deep', 'head 0.001 proud'):
                    print(f'{ghz:g} GHz {name:58s} {pol} first order    ' + ''.join('%7.1f' % v for v in first_order(.002 if 'dimple' in name else .001, ghz, looks)[pol]), flush=True)


if __name__ == '__main__':
    main()
