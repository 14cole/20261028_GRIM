"""Round bodies with flat faces in GHOST's exact solver (BoR), held against laws that any right result obeys.

    flat_faces.py CHECKOUT [axis,dual,mirror,air,lean,moved,coated,film]

axis:   no echo straight from above or below for a body of revolution whose skin has the impedance of free space, or whose permittivity equals its
        permeability (Weston). Discs, cones with a flat base, and a body with a step, that is with two flat faces at different heights.
dual:   electric and magnetic fields change places when permittivity and permeability do, or when the skin takes the impedance eta^2 / Z.
        So VV of the one body is HH of the other, at every look.
mirror: a body stood on its head has the levels of the body seen from the other side.
air:    a body of air has no echo. The mesh leaves one of -50 dB beside the bare metal, and -70 dB with twice the cells.
lean:   faces that lean outward by 1e-12 to 1e-3 wavelengths, as a drawing or a mesh leaves them, change the field in proportion. A face that leans
        inward gets one cell more at its rim from GHOST, which moves the result by up to 3e-4 of the peak.
moved:  a body drawn 5 to 500 m away from the origin along its axis has the same levels.
coated: metal with a layer on it: the solver with the layer's inside against the same body with twice the cells.
film:   two flat faces 1e-2 to 1e-7 wavelengths apart: a dielectric film against the exact formula for thin ones, at normal incidence; metal and an
        impedance against twice the cells.

Only GHOST is used, called as its tab does. Without the correction most of these bodies stop with "near meridian quadrature did not converge".
Three minutes on four cores.
"""
import math
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / 'tools/GHOST')]
import numpy as np

F, WAVE, ETA = 6., .299792458 / 6, 376.730313668
LOOKS = [0., 25., 60., 90., 110., 155., 180.]
SHAPES = {                                                                      # (radius, height) in wavelengths, from the upper end down
    'disc': [(0, .2), (.9, .2), (.9, -.2), (0, -.2)],
    'disc with a leaning rim': [(0, .2), (.7, .2), (1.1, -.2), (0, -.2)],
    'cone with a flat base': [(0, 1.1), (.8, -.3), (0, -.3)],
    'stepped body': [(0, .5), (.5, .5), (.5, 0), (1., 0), (1., -.3), (0, -.3)],
}


def solve(job):
    """Fields in m at LOOKS: {'VV': ..., 'HH': ...}, or the words with which the solver refuses."""
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    profile, kind, value, cells = job[1:]
    line = lambda points, tag: ''.join(f'{a[0] * WAVE:.17g} {a[1] * WAVE:.17g} {b[0] * WAVE:.17g} {b[1] * WAVE:.17g}\n' for a, b in zip(points, points[1:]))
    skins, media = '', ''
    if kind == 'metal':
        body = f'segment: body 2\nproperties: 2 -{cells} 0 0 0\n' + line(profile, 2)
    elif kind == 'skin':
        body = f'segment: body 2\nproperties: 2 -{cells} 20 0 0\n' + line(profile, 2)
        skins = f'20 constant {value.real:.12g} {value.imag:.12g} 0 0\n'
    elif kind == 'solid':
        body = f'segment: body 3\nproperties: 3 -{cells} 0 1 0\n' + line(profile, 3)
        media = '1 {:.12g} {:.12g} {:.12g} {:.12g}\n'.format(value[0].real, value[0].imag, value[1].real, value[1].imag)
    else:                                                                       # metal under a layer: the outer line, then the metal
        body = f'segment: skin 3\nproperties: 3 -{cells} 0 1 0\n' + line(profile, 3) + f'segment: metal 4\nproperties: 4 -{cells} 0 1 0\n' + line(value[2], 4)
        media = '1 {:.12g} {:.12g} {:.12g} {:.12g}\n'.format(value[0].real, value[0].imag, value[1].real, value[1].imag)
    text = f'title: b\n{body}IBCS_Resistances:\n{skins}Dielectrics:\n{media}'
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'body.geo'
        path.write_text(text, encoding='utf-8')
        snapshot = load_geometry_snapshot(str(path), {})
    begun = time.time()
    try:
        found = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [F], LOOKS, geometry_units='meters')
    except ValueError as problem:
        return job[0], str(problem)[:170], time.time() - begun
    return job[0], {p: np.array([r['rcs_amp_real'] + 1j * r['rcs_amp_imag'] for r in found['co_solved_samples'][p]]) for p in ('VV', 'HH')}, time.time() - begun


jobs, checks = {}, []


def want(profile, kind, value=None, cells=12):
    """The name under which this solve is found when all are done."""
    key = repr((profile, kind, value, cells))
    jobs.setdefault(key, (key, profile, kind, value, cells))
    return key


def check(part, name, keys, judge):
    checks.append((part, name, keys, judge))


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30))


def build(parts):
    if 'axis' in parts:
        for shape in SHAPES.values():
            name = next(n for n, s in SHAPES.items() if s is shape)
            for what, kind, value in (('impedance of free space', 'skin', ETA + 0j), ('eps = mu = 2 - 0.3j', 'solid', (2 - .3j, 2 - .3j))):
                def judge(found, metal):
                    ends = max(abs(found[p][[0, -1]]).max() for p in ('VV', 'HH')); most = min(abs(metal[p][[0, -1]]).min() for p in ('VV', 'HH')) if name != 'cone with a flat base' else abs(metal['VV'][-1])
                    side = max(abs(found[p][1:-1]).max() for p in ('VV', 'HH'))
                    return ends < 3e-3 * most and side > 10 * ends, f'{20 * math.log10(ends / most):.0f} dB beside the bare metal'
                check('axis', f'{name}, {what}', [want(shape, kind, value), want(shape, 'metal')], judge)
    if 'dual' in parts:
        for name, shape in SHAPES.items():
            for what, one, other in (('60 - 200j ohm', ('skin', 60 - 200j), ('skin', ETA ** 2 / (60 - 200j))), ('eps 3.2 - 0.03j', ('solid', (3.2 - .03j, 1 + 0j)), ('solid', (1 + 0j, 3.2 - .03j)))):
                def judge(a, b):
                    most = max(abs(a[p]).max() for p in ('VV', 'HH'))
                    off = max(abs(abs(a['VV']) - abs(b['HH'])).max(), abs(abs(a['HH']) - abs(b['VV'])).max()) / most
                    own = abs(abs(a['VV']) - abs(a['HH'])).max() / most
                    return off < .02 and own > 3 * off, f'{100 * off:.2f} % of the peak apart, VV and HH of one body {100 * own:.0f} %'
                check('dual', f'{name}, {what}, and the body with the fields exchanged', [want(shape, *one), want(shape, *other)], judge)
    if 'mirror' in parts:
        for name, shape in SHAPES.items():
            for what, kind, value in (('metal', 'metal', None), ('60 - 200j ohm', 'skin', 60 - 200j), ('eps 3.2 - 0.03j', 'solid', (3.2 - .03j, 1 + 0j))):
                def judge(a, b):
                    looks = [LOOKS.index(180 - x) for x in LOOKS if 180 - x in LOOKS]
                    here = [LOOKS.index(x) for x in LOOKS if 180 - x in LOOKS]
                    most = max(abs(a[p]).max() for p in ('VV', 'HH'))
                    off = max(abs(abs(a[p][here]) - abs(b[p][looks])).max() for p in ('VV', 'HH')) / most
                    return off < 1e-6, f'{off:.0e} of the peak apart'
                check('mirror', f'{name}, {what}, stood on its head', [want(shape, kind, value), want([(r, -z) for r, z in shape[::-1]], kind, value)], judge)
    if 'air' in parts:
        for name, shape in SHAPES.items():
            def judge(a, fine, metal):
                most, once, twice = (max(abs(x[p]).max() for p in ('VV', 'HH')) for x in (metal, a, fine))
                return once < 4e-3 * most and twice < 3e-4 * most, f'{level(once / most):.0f} dB beside the bare metal, {level(twice / most):.0f} dB with twice the cells'
            check('air', f'{name} of air', [want(shape, 'solid', (1 + 0j, 1 + 0j)), want(shape, 'solid', (1 + 0j, 1 + 0j), 24), want(shape, 'metal')], judge)
    if 'lean' in parts:
        rng = np.random.default_rng(74)
        for what, kind, value in (('metal', 'metal', None), ('60 - 200j ohm', 'skin', 60 - 200j), ('eps 3.2 - 0.03j', 'solid', (3.2 - .03j, 1 + 0j))):
            for lean in 10. ** np.array([-12, -9, -7.5, -6, -5, -4, -3]):
                for side in (1, -1):
                    up, down = lean * rng.uniform(.3, 1., 2) * side
                    leaning = [(0, .2 + up), (.9, .2), (.9, -.2), (0, -.2 - down)]

                    def judge(a, b, limit=12 * lean + (1e-9 if side > 0 else 5e-4)):
                        most = max(abs(b[p]).max() for p in ('VV', 'HH'))
                        off = max(abs(a[p] - b[p]).max() for p in ('VV', 'HH')) / most
                        return off < limit, f'{off:.0e} of the peak apart'
                    check('lean', f'disc of {what}, its faces lean {"outward" if side > 0 else "inward"} by {lean:.0e} wavelengths', [want(leaning, kind, value), want(SHAPES['disc'], kind, value)], judge)
    if 'moved' in parts:
        for what, kind, value in (('60 - 200j ohm', 'skin', 60 - 200j), ('eps 3.2 - 0.03j', 'solid', (3.2 - .03j, 1 + 0j))):
            for meters in (5., -50., 500.):
                moved = [(r, z + meters / WAVE) for r, z in SHAPES['disc']]

                def judge(a, b):
                    most = max(abs(b[p]).max() for p in ('VV', 'HH'))
                    off = max(abs(abs(a[p]) - abs(b[p])).max() for p in ('VV', 'HH')) / most
                    return off < 1e-5, f'{off:.0e} of the peak apart'
                check('moved', f'disc of {what}, drawn {meters:g} m along its axis', [want(moved, kind, value), want(SHAPES['disc'], kind, value)], judge)
    if 'coated' in parts:
        for name, inner in (('disc', [(0, .15), (.85, .15), (.85, -.15), (0, -.15)]), ('disc with a leaning rim', [(0, .15), (.68, .15), (1.0, -.15), (0, -.15)])):
            check('coated', f'{name} of metal under a layer of 0.05 wavelengths', [want(SHAPES[name], 'layer', (4 - .4j, 1.2 - .1j, inner), 10), want(SHAPES[name], 'layer', (4 - .4j, 1.2 - .1j, inner), 20)], lambda a, b: (
                max(abs(a[p] - b[p]).max() for p in ('VV', 'HH')) < .02 * max(abs(b[p]).max() for p in ('VV', 'HH')), f'{100 * max(abs(a[p] - b[p]).max() for p in ("VV", "HH")) / max(abs(b[p]).max() for p in ("VV", "HH")):.2f} % of the peak apart with twice the cells'))
    if 'film' in parts:
        for gap in (1e-2, 1e-3, 1e-5, 1e-7):
            thin = [(0, gap), (.8, gap), (.8, 0), (0, 0)]
            for what, kind, value in (('metal', 'metal', None), ('60 - 200j ohm', 'skin', 60 - 200j)):
                def judge(a, b):
                    off = max(np.abs(level(a[p]) - level(b[p]))[[0, 1, 2, 4, 5, 6]].max() for p in ('VV', 'HH'))
                    return off < .1, f'{off:.2f} dB beside twice the cells'
                check('film', f'disc of {what}, {gap:.0e} wavelengths thick', [want(thin, kind, value, 12), want(thin, kind, value, 24)], judge)
            if gap < 5e-3:
                eps = 3.2 - .03j
                formula = level((2 * np.pi) ** 2 / (4 * np.pi) * (eps - 1) * np.pi * .8 ** 2 * gap)

                def judge(a, formula=formula, gap=gap):
                    off = max(abs(level(a[p][0] / WAVE) - formula) for p in ('VV', 'HH'))
                    return off < (.5 if gap < 1e-6 else .03), f'{off:.2f} dB beside the formula for thin films, {formula + 10 * math.log10(4 * math.pi):.0f} dB of a square wavelength'
                check('film', f'disc of eps 3.2 - 0.03j, {gap:.0e} wavelengths thick', [want(thin, 'solid', (eps, 1 + 0j))], judge)


if __name__ == '__main__':
    parts = sys.argv[2].split(',') if len(sys.argv) > 2 else ['axis', 'dual', 'mirror', 'air', 'lean', 'moved', 'coated', 'film']
    build(parts)
    begun, wrong, stopped = time.time(), 0, 0
    with ProcessPoolExecutor(min(4, os.cpu_count())) as pool:
        solved = {key: (found, seconds) for key, found, seconds in pool.map(solve, jobs.values())}
    for part, name, keys, judge in checks:
        found = [solved[key][0] for key in keys]
        if any(isinstance(each, str) for each in found):
            good, said = False, 'STOPS: ' + next(each for each in found if isinstance(each, str)); stopped += 1
        else:
            good, said = judge(*found)
        wrong += not good
        print(f"{'right' if good else 'WRONG'} {part}: {name}: {said}", flush=True)
    print(f'{len(jobs)} solves in {time.time() - begun:.0f} s, the longest {max(seconds for _, seconds in solved.values()):.1f} s; {stopped} checks stopped')
    print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
