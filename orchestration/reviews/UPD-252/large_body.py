"""GHOST 2-D, UPD-252: time, memory, unknowns and method of one frequency on a large body, with the new default, with Automatic and with the new default at 10 panels per wavelength.

large_body.py CHECKOUT CASE GHZ [GHZ ...]        CASE as in seam_in_panel.py (D: a metal panel 1115 x 152 mm)
Each solution in a process of its own; how far they are from Automatic, in % of the peak.
"""
import json
import os
import subprocess
import sys
import time

if sys.argv[1] != 'run':
    tree, case, *values = sys.argv[1:]
    for ghz in values:
        got = {}
        for way in ('fixed', 'automatic', 'fixed, 10 per wavelength'):
            done = subprocess.run([sys.executable, '-W', 'ignore', __file__, 'run', tree, case, ghz, way], capture_output=True, text=True)
            got[way] = json.loads(done.stdout.splitlines()[-1]) if done.returncode == 0 else None
            if got[way] is None:
                print(way, 'FAILED', done.stderr[-600:])
        base = got['automatic']
        for way, one in got.items():
            if one is None:
                continue
            off = '' if one is base or base is None else ', off by at most ' + ', '.join(
                f'{100 * max(abs(complex(*a) - complex(*b)) for a, b in zip(one[pol], base[pol])) / max(abs(complex(*b)) for b in base[pol]):.3f}% {pol}' for pol in ('VV', 'HH'))
            print(f'{case} {ghz} GHz, {way}: {one["seconds"]:.1f} s, {one["memory"]:.2f} GB, {one["panels"]} panels, P{one["order"]}, {one["unknowns"]} unknowns, {one["method"]}{off}', flush=True)
    sys.exit()

import pathlib                                          # noqa: E402
import resource                                         # noqa: E402

tree, case, ghz, way = sys.argv[2:6]
seam = pathlib.Path(__file__).resolve().parents[2] / 'cross_review/results/codex_second_round/scripts/seam_in_panel.py'
sys.argv = ['x', tree]
exec(seam.read_text().split('db = lambda v')[0].replace('os.path.abspath(__file__)', 'str(seam)'))
plain = drawn(case)[1]
begun = time.time()
if way == 'automatic':
    r = solve_monostatic_rcs_2d_certified(plain, [float(ghz)], LOOKS, geometry_units='meters', execution_options=automatic_options())
else:
    if '10' in way:
        for segment in plain['segments']:                # N in the drawing: 10 panels per wavelength in place of 0 (= 20)
            segment['properties'][1] = '-10'
    r = solve_monostatic_rcs_2d(plain, [float(ghz)], LOOKS, geometry_units='meters', execution_options=dict(automatic_options(), basis_order=3, mesh_strategy='local', mesh_grading=True))
m = r['metadata']
flat = json.dumps(m, default=str)
find = lambda *names: next((m[n] for n in names if n in m), None)
print(json.dumps(dict(seconds=time.time() - begun, memory=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 2, panels=m.get('panel_count'), order=find('polynomial_degree', 'basis_order'),
                      unknowns=find('unknown_count', 'system_size', 'dof_count', 'node_count'), method=find('factorization_method', 'solver_method', 'factorization', 'linear_solver'),
                      keys=[k for k in m if 'fmm' in k.lower() or 'solver' in k.lower() or 'count' in k.lower() or 'factor' in k.lower()][:30],
                      **{pol: [[x['rcs_amp_real'], x['rcs_amp_imag']] for x in r['co_solved_samples'][pol]] for pol in ('VV', 'HH')})))
