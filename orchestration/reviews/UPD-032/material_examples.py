"""Every example geometry of GHOST: which mesh rule is closer to the limit that fine meshes of both versions share?

    material_examples.py MAIN CHANGED [NAME_PART ...]        GHZ=1 (as the files say), UNITS=meters

Truth: cubic elements, 40 per wavelength, solved with both checkouts; `truth apart` is how far the two are from each other.
Collapsed thin layers allow linear elements only: 200 per wavelength. Tapered impedances converge too slowly for that, see tapers.py. Errors are relative to the peak over 24 angles, for VV and HH.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

ANGLES = list(np.arange(0., 360., 15.) + 2.)
MODES = ('p1 as in the file', 'automatic', 'p3@40')


def worker(tree, jobs):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.runs.controls import specified_mesh_snapshot
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    for path, f, units, mode in jobs:
        one = dict(path=path, f=f, mode=mode)
        started = time.time()
        try:
            snapshot, folder = load_geometry_snapshot(os.path.join(tree, path), {})
            options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off')
            if mode == 'automatic':
                with execution_scope(dict(options, mesh_strategy='adaptive'), limit_blas=True):
                    result = solve_monostatic_rcs_2d_certified(snapshot, [f], ANGLES, geometry_units=units, material_base_dir=folder)
            else:
                degree = int(mode[1])
                if '@' in mode:
                    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=int(mode.split('@')[1])))
                with execution_scope(dict(options, mesh_strategy='global', basis_order=degree), limit_blas=True):
                    result = solve_monostatic_rcs_2d(snapshot, [f], ANGLES, geometry_units=units, material_base_dir=folder, strict_quality_gate=False)
            meta, rows = result['metadata'], result.get('co_solved_samples')
            one.update(n=meta.get('dense_largest_system'), certified=meta.get('mesh_convergence_certified'), gate=meta.get('quality_gate', {}).get('passed'),
                       higher=bool(meta.get('adaptive_mesh', {}).get('used')),
                       fields=[[[r['rcs_amp_real'], r['rcs_amp_imag']] for r in rows[pol]] for pol in ('VV', 'HH')])
        except Exception as error:
            one['failed'] = f'{type(error).__name__}: {str(error)[:160]}'
        one['s'] = round(time.time() - started, 1)
        print('ONE ' + json.dumps(one), flush=True)


def main():
    trees, parts = [os.path.abspath(t) for t in sys.argv[1:3]], sys.argv[3:]
    folder = 'tools/GHOST/ghost_backend/geometry/geometries/material_examples'
    paths = sorted(f'{folder}/{p.name}' for p in Path(trees[0], folder).glob('*.geo'))
    paths = [p for p in paths if not parts or any(part in p for part in parts)]
    f, units = float(os.environ.get('GHZ', 1)), os.environ.get('UNITS', 'meters')
    found = {}
    for tree in trees:
        jobs = [(p, f, units, 'p1@200' if mode == MODES[-1] and 'thin' in p else mode) for p in paths for mode in MODES]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
        workers = [subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', tree], env=env, text=True,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE) for _ in range(2)]
        for i, w in enumerate(workers):
            w.stdin.write(json.dumps(jobs[i::2])), w.stdin.close()
        for w in workers:
            for line in w.stdout:
                if line.startswith('ONE '):
                    one = json.loads(line[4:])
                    found[tree, one['path'], one['mode']] = one
    ratios = {mode: [] for mode in MODES[:2]}
    for path in paths:
        for tree in trees:
            found.setdefault((tree, path, MODES[-1]), found.get((tree, path, 'p1@200')))
        get = lambda tree, mode: np.array(found[tree, path, mode]['fields']) @ [1, 1j]
        name = Path(path).stem
        broken = [f'{mode} {"main" if tree == trees[0] else "changed"}: {found[tree, path, mode]["failed"]}' for tree in trees for mode in MODES
                  if 'failed' in found[tree, path, mode]]
        if broken:
            print(name, '| FAILED', ' | '.join(broken))
            continue
        old, new = (get(tree, MODES[-1]) for tree in trees)
        peak = np.abs(new).max(1)
        apart = (np.abs(old - new).max(1) / peak)
        text = f'{name:28s} truth apart {apart.max():.0e}'
        for mode in MODES[:2]:
            e = [(np.abs(get(tree, mode) - new).max(1) / peak) for tree in trees]
            a, b = (found[tree, path, mode] for tree in trees)
            text += f' | {mode[:9]} VV {e[0][0]:.1e} -> {e[1][0]:.1e} HH {e[0][1]:.1e} -> {e[1][1]:.1e}, n {a["n"]} -> {b["n"]}'
            if mode == 'automatic':
                text += f', certified {a["certified"]} -> {b["certified"]}, higher order {a["higher"]} -> {b["higher"]}, {a["s"]} -> {b["s"]} s'
            ratios[mode].append(e[1].max() / e[0].max())
        print(text)
    for mode, r in ratios.items():
        print(f'{mode}: error changed / main {np.exp(np.mean(np.log(r))):.2f} on average, from {min(r):.2f} to {max(r):.2f}')


if __name__ == '__main__':
    if sys.argv[1] == '--worker':
        worker(sys.argv[2], json.loads(sys.stdin.read()))
    else:
        main()
