"""UPD-087: time of a Dense run with 720 angles, with the old and the new rule in turn: time_saved.py CHECKOUT [PANELS [ROUNDS]]

A metal ellipse of two sizes and a dielectric one, one thread, processor time. Run it with nothing else on the computer.
"""
import os
import statistics
import sys
import time
import warnings

os.environ.update(OPENBLAS_NUM_THREADS='4')
root = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [root, os.path.join(root, 'tools', 'GHOST')]
sys.path[2:2] = [os.path.join(here, '..', 'FMM_direct'), os.path.join(here, '..', 'UPD-032')]
import numpy as np
import other_bodies as known
from contacts import C0, METAL
from other_bodies import GLASS, OUTLINE
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.linalg import dense
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

warnings.simplefilter('ignore')
rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 3
new, own = dense.SOLUTION_ERROR, dense.DenseFactor._apply_inverse
calls = []


def counted(self, *arguments, **options):
    calls.append(1)
    return own(self, *arguments, **options)


dense.DenseFactor._apply_inverse = counted
t = np.linspace(0, 2 * np.pi, 181)
ellipse = np.stack([1.02 * np.cos(t + .1), .37 * np.sin(t + .1) + .02 * np.cos(2 * t)], 1)      # no mirror symmetry
ellipse[-1] = ellipse[0]
ellipse = ellipse[::-1]                                                                         # clockwise, as GHOST wants it
panels = int(sys.argv[2]) if len(sys.argv) > 2 else 2200
length = np.linalg.norm(np.diff(ellipse, axis=0), axis=1).sum()
angles = list(np.arange(0., 360., .5))
for name, parts, laws, count in (('metal', [(METAL, ellipse)], GLASS, panels), ('metal, half the size', [(METAL, ellipse)], GLASS, panels // 2),
                                 ('glass', [(OUTLINE, ellipse)], GLASS, panels // 4)):
    snapshot = build_geometry_snapshot(*parse_geometry(known.text(parts, laws)))
    times, fields, second = {'old': [], 'new': []}, {}, {}
    for number in range(rounds):
        for rule in (('old', 'new'), ('new', 'old'))[number % 2]:
            dense.SOLUTION_ERROR = 0. if rule == 'old' else new
            calls.clear()
            began = time.perf_counter()
            with execution_scope(dict(basis_order=2, mesh_strategy='global', factorization='dense', assembly_threads=4, blas_threads=4), limit_blas=True):
                solved = solve_monostatic_rcs_2d(snapshot, [count / length * C0 / 20], angles, geometry_units='meters', material_base_dir='.', strict_quality_gate=False, compute_condition_number=True)
            times[rule].append(time.perf_counter() - began); second[rule] = len(calls)
            fields[rule] = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
    a, b = statistics.median(times['old']), statistics.median(times['new'])
    off = (np.abs(fields['new'] - fields['old']).max(1) / np.abs(fields['old']).max(1)).max()
    print(f'{name}: {solved["metadata"]["dense_largest_system"]} unknowns, {a:.1f} s with the old rule ({second["old"]} solves), {b:.1f} s with the new one ({second["new"]}): '
          f'{1 - b / a:.0%} less; fields differ by {off:.0e} of the peak', flush=True)
