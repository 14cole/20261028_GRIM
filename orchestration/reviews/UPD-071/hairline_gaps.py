"""UPD-071: how long does the fast multipole method (FMM) take when two sides almost touch?

    hairline_gaps.py CHECKOUT [GAP,GAP [LENGTH]]

Two metal plates, LENGTH wavelengths long, lie on each other with a gap (in wavelengths). GHOST's Dense and hierarchical solvers integrate over
such a gap in closed form. The FMM's near field cuts both sides into parts about as long as the gap, so its time grows as 1/gap. Printed: time of one
polarization on one thread with each solver, and whether the fields agree. Every solve stops after LIMIT seconds.
"""
import json
import os
import subprocess
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-032'))
import numpy as np

LIMIT, C0 = 60, .299792458
WAYS = {'dense': dict(), 'hierarchical': dict(GHOST_2D_FMM='0'), 'fmm': dict(GHOST_2D_FMM='1')}


def one(tree, way, gap, length):
    sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST')]
    import contacts
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_single_polarization
    w = C0 / 10
    plate = lambda y: [(0, y), (0, y + .2 * w), (length * w, y + .2 * w), (length * w, y), (0, y)]
    snapshot = build_geometry_snapshot(*parse_geometry(contacts.text([(contacts.METAL, plate(0)), (contacts.METAL, plate((.2 + gap) * w))], '1 4 0 1 0')))
    started = time.process_time()
    with execution_scope(dict(basis_order=1, mesh_strategy='global', factorization='dense' if way == 'dense' else 'compressed', assembly_threads=1, blas_threads=1, rhs_compression='off'), limit_blas=True):
        solved = solve_monostatic_rcs_2d_single_polarization(snapshot, [10.], [0., 30., 80., 200.], 'TE', geometry_units='meters', material_base_dir='.', strict_quality_gate=False, compute_condition_number=False)
    meta = solved['metadata']
    print('ONE ' + json.dumps(dict(s=time.process_time() - started, n=meta['dense_largest_system'], backend=str(meta['linear_backend']),
                                   field=[[r['rcs_amp_real'], r['rcs_amp_imag']] for r in solved['samples']])), flush=True)


def main():
    tree, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    gaps = [float(v) for v in rest[0].split(',')] if rest else [1e-2, 1e-3, 1e-4, 1e-5, 1e-6]
    length, slow = float(rest[1]) if len(rest) > 1 else 4., []
    for gap in gaps:
        running = {way: subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--one', tree, way, str(gap), str(length)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                         env=dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='1', GHOST_2D_MIRROR_LU='0', **WAYS[way])) for way in WAYS}
        found, line = {}, f'gap {gap:.0e} wavelengths ({gap * C0 / 10 * 1e6:.2g} micrometers at 10 GHz):'
        for way, process in running.items():
            try:
                out, err = process.communicate(timeout=LIMIT)
                answer = next((l for l in out.splitlines() if l.startswith('ONE ')), None)
                found[way] = json.loads(answer[4:]) if answer else None
                line += f' {way} {found[way]["s"]:.1f} s ({found[way]["backend"]}),' if answer else f' {way} failed: {err.strip().splitlines()[-1][:150]},'
            except subprocess.TimeoutExpired:
                process.kill(); process.communicate()
                line += f' {way} not done after {LIMIT} s,'
        fields = {w: np.array(r['field']) @ [1, 1j] for w, r in found.items() if r}
        if 'dense' in fields:
            line += f' {found["dense"]["n"]} unknowns, apart from Dense by ' + ', '.join(f'{np.abs(f - fields["dense"]).max() / np.abs(fields["dense"]).max():.0e} ({w})' for w, f in fields.items() if w != 'dense')
        # Below about 1e-6 wavelengths GHOST's own integration gives up, and all three refuse.
        if 'dense' in fields and ('fmm' not in fields or found['fmm']['s'] > 5 * found['dense']['s'] + 5):
            slow.append(gap)
        print(line, flush=True)
    print('ALL RIGHT' if not slow else f'SLOW with gaps of {slow}')


if __name__ == '__main__':
    one(sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])) if sys.argv[1] == '--one' else main()
