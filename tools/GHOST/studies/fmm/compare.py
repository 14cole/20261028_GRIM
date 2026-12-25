"""Time, memory and agreement of the FMM, GHOST's hierarchical matrix and Dense, solved as GHOST's window does.

    python studies/fmm/compare.py [--bodies kite:10 airfoil:8 ...] [--solvers dense compressed fmm] [--threads 4] [--results new.jsonl]

A body is NAME:GHZ, with a name from tests/test_twod_fmm.py or studies/corner_grading, or ``airfoil`` (GHOST's coated example).
Each solve is a certified run (P2 mesh with a P3 check, 0.5 degree steps) in a process of its own, one after the other. Memory is what
the solve adds to the peak of its process. The difference is relative to the largest field of each polarization, against the
first solver of the line that gave a result.

On an idle computer only. The bodies given by default take about half an hour with four cores.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BODIES = ['kite:10', 'airfoil:3', 'kite:14', 'airfoil:4', 'kite:16', 'duct:12', 'glass:8', 'airfoil:8', 'glass:16', 'duct:32', 'kite:32']


def geometry(name):
    """(snapshot, material folder, units)"""
    if name == 'airfoil':
        from ghost_backend.runs.inputs import load_geometry_snapshot
        return (*load_geometry_snapshot(str(ROOT/'ghost_backend/airfoil.geo'), {}), 'inches')
    from tests import test_twod_fmm as shapes
    if name in shapes.SCENES:
        return shapes.geometry(name), str(ROOT), 'meters'
    sys.path.append(str(ROOT/'studies/corner_grading'))
    import corners
    return corners.load(name)


def peak():
    """Largest resident memory of this process so far, in bytes."""
    if sys.platform == 'win32':
        import psutil
        return psutil.Process().memory_info().peak_wset
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024


def solve(name, frequency, solver, threads):
    import time
    import warnings
    import numpy as np
    os.environ['GHOST_2D_FMM'] = str(int(solver == 'fmm'))
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    snapshot, folder, units = geometry(name)
    options = dict(factorization='dense' if solver == 'dense' else 'compressed', mesh_strategy='adaptive',
                   assembly_threads=threads, blas_threads=threads)
    before, started, cpu = peak(), time.perf_counter(), time.process_time()
    with execution_scope(options, limit_blas=True), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result = solve_monostatic_rcs_2d_certified(snapshot, [frequency], np.arange(0., 360., .5).tolist(),
                                                   material_base_dir=folder, geometry_units=units)
    meta = result['metadata']
    return dict(seconds=time.perf_counter()-started, cpu=time.process_time()-cpu, memory=peak()-before, unknowns=meta['dense_largest_system'],
                backend=meta['linear_backend'], warnings=[str(w.message)[:300] for w in caught],
                fields=[[[s['rcs_amp_real'], s['rcs_amp_imag']] for s in result['co_solved_samples'][p]] for p in ('VV', 'HH')])


def run(body, solver, threads):
    name, frequency = body.rsplit(':', 1)
    done = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--one', name, frequency, solver, str(threads)],
                          env=dict(os.environ, PYTHONPATH=str(ROOT)), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    line = [x for x in done.stdout.splitlines() if x.startswith('ONE ')]
    if line:
        return json.loads(line[-1][4:])
    return dict(failed=(done.stderr.strip().splitlines() or ['exit code {}'.format(done.returncode)])[-1][:300])


def main():
    import numpy as np
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--bodies', nargs='+', default=BODIES)
    p.add_argument('--solvers', nargs='+', default=['dense', 'compressed', 'fmm'], choices=['dense', 'compressed', 'fmm'])
    p.add_argument('--threads', type=int, default=4); p.add_argument('--results')
    a = p.parse_args()
    for body in a.bodies:
        first = None
        for solver in a.solvers:
            row = run(body, solver, a.threads)
            fields = row.pop('fields', None)
            if fields is None:
                print('{:>18s} {:10s} {}'.format(body, solver, row['failed']), flush=True)
            else:
                fields = np.array(fields) @ [1, 1j]
                if first is None:
                    first = fields
                row['difference'] = float((abs(fields-first).max(1)/abs(first).max(1)).max())
                print('{:>18s} {:10s} {:6d} unknowns {:7.1f} s {:6.0f} MiB  difference {:.0e}  {}{}'.format(
                    body, solver, row['unknowns'], row['seconds'], row['memory']/2**20, row['difference'], row['backend'],
                    '  WARNED: '+row['warnings'][0][:120] if row['warnings'] else ''), flush=True)
            if a.results:
                with open(a.results, 'a', newline='\n') as out:
                    out.write(json.dumps(dict(body=body, solver=solver, threads=a.threads, **row))+'\n')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--one']:
        name, frequency, solver, threads = sys.argv[2:]
        print('ONE '+json.dumps(solve(name, float(frequency), solver, int(threads))))
    else:
        main()
