"""Random gaps with ends, seen at a slant: GRIM's line expansion with and without the check box against the exact solution.

gaps_random.py CHECKOUT SEED SECONDS [shallow|deep|wide] [study=CHECKOUT]     study=: a version with the study, for one from before it

The exact gap is the study's (slot.py, confirmed by slot_rwg.py). GRIM gets the 2-D response of the same gap over angle and
frequency, as GHOST would store it, and expands it along a straight line. 10 GHz (30 mm wavelength; everything scales).
Error in dB of the power averaged over nine lengths of 60 to 120 mm; TM: field along the gap (HH of the 2-D run), TE: across it (VV).
shallow (default): 0.2 to 3 mm wide, as deep as a sixth of the wavelength in the filling at most. deep: up to half a wavelength there.
"""
import inspect
import sys
import time

import numpy as np

T, SEED, SECONDS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
KIND = next((each for each in sys.argv[4:] if '=' not in each), 'shallow')
STUDY = next((each[6:] for each in sys.argv[4:] if each.startswith('study=')), T)
sys.path[:0] = [T+'/tools/GHOST', STUDY+'/tools/GHOST/studies/slanted_looks']
import gaps  # noqa: E402
from ghost_backend.assembly.line_expansion import SeamCoefficients, expand_perimeter  # noqa: E402

OLD = 'slant_tm' in inspect.signature(SeamCoefficients).parameters
FILLS = dict(empty=(1., 1.), foam=(1.5-.01j, 1.), resin=(3.4-.034j, 1.), glass=(4.4-.09j, 1.), high=(10-.1j, 1.), absorber=(6-1.5j, 1.6-.45j), lossy=(9-6j, 1.))
TILTS, LENGTHS, WAVE = np.radians([0., 15., 30., 45., 60.]), np.arange(.06, .1205, .0075), .02998
ANGLES, STORED = np.arange(0., 181., 5.), np.arange(4., 10.1, .25)
rng = np.random.default_rng(SEED)
errors, start, number = [], time.time(), 0
while time.time()-start < SECONDS:
    width = float(np.exp(rng.uniform(*np.log((3e-3, 7e-3) if KIND == 'wide' else (2e-4, 3e-3)))))
    solved = gaps.Shared(width, 10., LENGTHS, 5, 2.2)
    outer = [solved.outer(L) for L in LENGTHS]
    for _ in range(4):
        fill = str(rng.choice(list(FILLS)))
        eps, mu = FILLS[fill]
        inside = WAVE/abs(np.sqrt(eps*mu))
        depth = float(rng.uniform(.02, 1/6 if KIND != 'deep' else .5)*inside)
        cuts = np.radians(np.sort(rng.uniform(20, 160, 4)))
        exact = np.zeros((len(LENGTHS), len(TILTS), len(cuts), 2))
        for i, L in enumerate(LENGTHS):
            solved.L = L                     # the matrix above the plane is kept for each length; its mode numbers are set again
            N = max(14, int(np.ceil(solved.N0*L/solved.top)))
            solved.ne, solved.nz = np.arange(1, N+1), np.arange(N+1)
            solved.at = np.cumsum([0]+[N]*len(solved.me)+[N+1]*len(solved.mz))
            solved.solve(outer[i], depth, eps, mu)
            for j, tilt in enumerate(TILTS):
                for k, cut in enumerate(cuts):
                    f = solved.field(tilt, cut)
                    exact[i, j, k] = abs(f[0, 0]), abs(f[1, 1])
        table = 4*np.pi*np.array([[np.diag(v) for v in gaps.Slot(width, depth, eps, f, mu, modes=8).line(0., np.radians(ANGLES))] for f in STORED])
        looks = np.array([gaps.Slot.look(None, tilt, cut)[0] for tilt in TILTS for cut in cuts])
        result = {}
        for box in (False, True):
            more = dict(slant_frequencies_ghz=STORED, slant_te=table[:, :, 1]) if box else {}
            if box and OLD:
                more['slant_tm'] = table[:, :, 0]
            seam = SeamCoefficients(10., ANGLES, table[-1, :, 0], table[-1, :, 1], **more)
            level = []
            for L in LENGTHS:
                out = expand_perimeter(np.array([[[0., 0., -L/2], [0., 0., L/2]]]), seam, None, looks, segment_normals=np.broadcast_to([0., 1., 0.], (1, 2, 3)))
                level.append(np.stack((abs(out['F_vv']), abs(out['F_hh'])), -1).reshape(len(TILTS), len(cuts), 2))
            result[box] = 10*np.log10((np.array(level)**2).mean(0)/(exact**2).mean(0))
        errors.append((fill, width, depth, depth/inside, result[False], result[True]))
        number += 1
print(f'{T.rsplit("/", 1)[-1]} seed {SEED} {KIND}: {number} gaps in {time.time()-start:.0f} s')
plain, boxed = (np.array([e[i] for e in errors]) for i in (4, 5))
for p, name in enumerate(('TM, field along the gap', 'TE, field across it')):
    print(name)
    for t, tilt in enumerate((0, 15, 30, 45, 60)):
        rows = [f'{what} {np.median(abs(v[:, t, :, p])):4.1f} / {np.percentile(abs(v[:, t, :, p]), 90):4.1f} / {abs(v[:, t, :, p]).max():4.1f}, within 3 dB {(abs(v[:, t, :, p]) <= 3).mean():4.0%}'
                for what, v in (('without the box', plain), ('with it', boxed))]
        print(f'   slant {tilt:2} deg, median / 90% / most in dB:', '; '.join(rows))
for fill in FILLS:
    some = [i for i, e in enumerate(errors) if e[0] == fill]
    if some:
        print(f'   {fill:9} {len(some):3} gaps, average with the box at 45 and 60 deg: TM {boxed[some][:, 3, :, 0].mean():+5.1f} {boxed[some][:, 4, :, 0].mean():+5.1f}, '
              f'TE {boxed[some][:, 3, :, 1].mean():+5.1f} {boxed[some][:, 4, :, 1].mean():+5.1f}; without it: TE {plain[some][:, 3, :, 1].mean():+5.1f} {plain[some][:, 4, :, 1].mean():+5.1f}')
worst = sorted(range(len(errors)), key=lambda i: -abs(boxed[i][:4, :, :]).max())[:3]
for i in worst:
    print(f'   furthest off up to 45 deg: {errors[i][0]}, {errors[i][1]*1e3:.2f} mm wide, {errors[i][2]*1e3:.2f} mm deep ({errors[i][3]:.2f} wavelengths in it): {abs(boxed[i][:4]).max():.1f} dB')
