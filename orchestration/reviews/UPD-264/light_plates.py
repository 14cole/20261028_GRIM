"""light_plates.py CHECKOUT [GHZ=10] [DOME=.05] [DEEP=.06] [N=0] [plates=0,1,2,3] [electric] [weight=DEGREES]

The four plates behind "Fastener in a flat skin", one by one, for a metal half sphere on metal under a flat layer of air
that is drawn as a material. The layer changes nothing, so the same plate as bare metal alone is the answer to each.
Radius of the half sphere and depth of the layer in wavelengths. N=-20: panels per wavelength everywhere (0, the usual
one, means 10 on the skin that GHOST adds). electric: bare metal with the electric equation alone, as before UPD-264.
weight=0 or 30: the angle by which the equations inside the layer are turned, for a layer that is not quite air (EPS=1.02).
"""
import os, sys, time
tree = os.path.abspath(sys.argv[1]); opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
sys.path[:0] = [tree, tree + '/tools/GHOST', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cross_review/results/second_round/scripts')]
import numpy as np
from ghost_kit import snapshot
from ghost_backend.bor import dispatch, fastener, solver
GHZ, N, EPS = float(opt.get('GHZ', 10)), opt.get('N', '0'), complex(opt.get('EPS', 1))
WAVE = 299792458. / GHZ / 1e9
if 'electric' in sys.argv: solver._magnetic_rows = lambda one: []
if 'weight' in opt: solver.BOR_INTERFACE_WEIGHT_PHASE_DEGREES = float(opt['weight'])
LOOKS = np.arange(0., 90.1, 5.)


def drawing():
    a, deep = float(opt.get('DOME', .05)) * WAVE, float(opt.get('DEEP', .06)) * WAVE
    t = np.radians(np.linspace(0., 90., 37))
    dome = np.c_[a * np.sin(t), a * np.cos(t)] * np.sqrt(t[1] / np.sin(t[1]))
    dome[np.abs(dome) < 1e-15] = 0.
    return snapshot([(f'4 {N} 0 1 0', np.vstack([dome, [[2. * a, 0.]]]) - [0., deep], False), (f'3 {N} 0 1 0', [[0., 0.], [2. * a, 0.]], False)],
                    dielectrics=f'1 {EPS.real:g} {EPS.imag:g} 1 0')


def as_metal(body):
    segments = []
    for one in body['segments']:
        kind = int(one['properties'][0])
        if kind == 3: continue
        segments.append(fastener._with(one, [(p['x1'], p['y1']) for p in one['point_pairs']] + [(one['point_pairs'][-1]['x2'], one['point_pairs'][-1]['y2'])],
                                       seg_type='2', properties={0: 2, 2: 0, 3: 0, 4: 0}))
    return {key: value for key, value in dict(body, segments=segments, segment_count=len(segments)).items() if key != '_bor_other_materials'}


def main():
    start, wanted = time.time(), [int(x) for x in opt.get('plates', '0,1,2,3').split(',')]
    skin, radii, runs = fastener._runs(drawing(), 'meters', GHZ, False, 1.5)
    solve = lambda body: fastener._amplitudes(dispatch.solve_monostatic_rcs_bor(body, [GHZ], LOOKS.tolist(), geometry_units='meters'))
    found = {}
    for index, present, _, body in runs:
        if index in wanted: found[index, present] = solve(body), solve(as_metal(body))
    print(os.path.basename(tree), *sys.argv[2:], f'{time.time() - start:.0f} s')
    print('   looks                                       ' + ''.join('%7.0f' % a for a in LOOKS))
    for index in wanted:
        (one, right), (none, bare) = found[index, True], found[index, False]
        for c, channel in enumerate(('VV', 'HH')):
            share = lambda x, of: ''.join('%7.3f' % v for v in 100. * np.abs(x[c]) / np.abs(of[c]).max())
            print(f'   plate {radii[index] / WAVE:.3f} wide {channel}, % of its peak: skin only ' + share(none - bare, bare))
            print(f'   {"":37s}with it   ' + share(one - right, right))
            added, same = one - none, right - bare
            print(f'   what the half sphere adds, % of its peak     ' + share(added - same, same), flush=True)


if __name__ == '__main__':
    main()
