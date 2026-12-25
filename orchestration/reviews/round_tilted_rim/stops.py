"""Round bodies with a sharp tilted rim in GHOST's exact solver: which of them stop with "near meridian quadrature did not converge"?

    stops.py CHECKOUT [all]

A disc 0.5 wavelengths thick whose rim leans, bare and with an impedance on its skin, with three angles of the rim. Only GHOST is used, called as the GHOST tab
calls it without the check on a second mesh. A minute on four cores; with `all` also 60-200j and 900+300j ohm and meshes two and four times as fine, nine minutes.
"""
import math
import os
import re
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / 'tools/GHOST')]
F, WAVE = 6., .299792458 / 6
OHM = {'bare metal': None, '377 ohm': 377 + 0j, '60-200j ohm': 60 - 200j, '900+300j ohm': 900 + 300j}


def disc(reach):
    """(radius, height) in wavelengths from the upper end down; the lower face reaches `reach` farther out than the upper one."""
    return [(0, .4), (2.2, .4), (2.2 + reach, -.1), (0, -.1)]


def solve(job):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    reach, ohm, cells = job
    profile, value, started = disc(reach), OHM[ohm], time.time()
    text = (f'title: b\nsegment: body 2\nproperties: 2 -{cells} {0 if value is None else 20} 0 0\n' + ''.join(
        f'{a[0] * WAVE:.12g} {a[1] * WAVE:.12g} {b[0] * WAVE:.12g} {b[1] * WAVE:.12g}\n' for a, b in zip(profile, profile[1:]))
        + 'IBCS_Resistances:\n' + ('' if value is None else f'20 constant {value.real:g} {value.imag:g} 0 0\n') + 'Dielectrics:\n')
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'body.geo'
        path.write_text(text, encoding='utf-8')
        snapshot = load_geometry_snapshot(str(path), {})
    try:
        solved = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [F], [0., 45., 90.], geometry_units='meters')
        level = [10 * math.log10(r['rcs_amp_real'] ** 2 + r['rcs_amp_imag'] ** 2) for r in solved['co_solved_samples']['VV']]
        said = 'solved, VV at 0, 45 and 90 degrees ' + ', '.join(f'{x:.2f}' for x in level)
    except ValueError as error:
        change = re.search(r'elements (\(.*?\)); gap=([\d.e+-]+), order=(\d+), relative block change=([\d.e+-]+)', str(error))
        said = f'STOPS at elements {change[1]}, gap {float(change[2]) / WAVE:.1e} wavelengths, order {change[3]}, change {change[4]}' if change else f'STOPS: {error}'
    return f'{math.degrees(math.atan2(.5, reach)):4.0f} deg   {ohm:13s} {cells:3d} per wavelength   {said}   ({time.time() - started:.0f} s)'


if __name__ == '__main__':
    every = 'all' in sys.argv[2:]
    jobs = [(reach, ohm, cells) for reach in (.1, .4, .9) for ohm in (OHM if every else ('bare metal', '377 ohm')) for cells in ((10, 20, 40) if every else (10,))]
    print('angle between the rim and the lower face, skin, mesh')
    with ProcessPoolExecutor(min(4, os.cpu_count())) as pool:
        for line in pool.map(solve, jobs):
            print(line, flush=True)
