"""Tapered impedances: the solver samples them once per element. Does the new corner meshing sample them worse?

    tapers.py MAIN CHANGED [NAME_PART ...]
    tapers.py --scan CHECKOUT ...             which certified runs of short and long cards are refused?

Truth: linear elements, 320 per wavelength (large bodies: 80), on main (`apart`: how far quadratic elements, 100 (50) per wavelength, on the
changed version are from it). Errors relative to the peak; in dB for the angles within 40 dB of the peak.
"""
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

ANGLES = list(np.arange(0., 180., 3.) + .5)
FINE, FINE_LARGE = ('p1@320', 'p2@100'), ('p1@80', 'p2@50')
MODES = ('p1@20', 'linear pair', 'automatic')


def card(length, law):
    return f'Title: t\nSegment: card\nproperties: 1 0 20 0 0\n{-length / 2} 0 {length / 2} 0\nIBCS_Resistances:\n20 {law}\nDielectrics:\n'


def plate_with_treatment(length, law, wide=.01):
    """A metal plate whose rear third carries a tapered surface impedance, from metal to the end."""
    h, a, b = wide / 2, -length / 2, length / 2
    c = b - length / 3
    return ('Title: t\nSegment: metal\nproperties: 2 0 0 0 0\n' f'{c} {-h} {a} {-h}\n{a} {-h} {a} {h}\n{a} {h} {c} {h}\n'
            'Segment: top\nproperties: 2 0 20 0 0\n' f'{c} {h} {b} {h}\n'
            'Segment: end\nproperties: 2 0 21 0 0\n' f'{b} {h} {b} {-h}\n'
            'Segment: bottom\nproperties: 2 0 22 0 0\n' f'{b} {-h} {c} {-h}\n'
            f'IBCS_Resistances:\n20 {law}\n21 constant 377 0 0 0\n22 {turn(law)}\nDielectrics:\n')


def turn(law):
    kind, r1, x1, r2, x2 = law.split()
    return f'{kind} {r2} {x2} {r1} {x1}'


L = .299792458          # one wavelength at 1 GHz
CASES = {
    'card of 1/3 wavelength, linear': (card(L / 3, 'linear 10 0 200 40'), 1.),
    'card of 1/3 wavelength, exp': (card(L / 3, 'exp 5 1 160 32'), 1.),
    'card of 1/3 wavelength, cosine': (card(L / 3, 'cosine 0 0 376.73 0'), 1.),
    'card of 1 wavelength, linear': (card(L, 'linear 0.1 0 1000 0'), 1.),
    'card of 1 wavelength, exp': (card(L, 'exp 1 0 1000 0'), 1.),
    'card of 3 wavelengths, exp': (card(3 * L, 'exp 1 0 1000 0'), 1.),
    'card of 10 wavelengths, exp': (card(10 * L, 'exp 1 0 1500 0'), 1.),
    'card of 10 wavelengths, linear': (card(10 * L, 'linear 0.1 0 1500 0'), 1.),
    'card of 25 wavelengths, exp': (card(25 * L, 'exp 1 0 1500 0'), 1.),
    'plate of 4 wavelengths, linear': (plate_with_treatment(4 * L, 'linear 0.1 0 377 0'), 1.),
    'plate of 4 wavelengths, exp': (plate_with_treatment(4 * L, 'exp 1 0 377 0'), 1.),
    'constant impedance, card of 1 wavelength, 200 ohm': (card(L, 'constant 200 0 0 0'), 1.),
    'constant impedance, card of 3 wavelengths, 50 ohm': (card(3 * L, 'constant 50 0 0 0'), 1.),
    'constant impedance, plate of 4 wavelengths, 377 ohm': (plate_with_treatment(4 * L, 'constant 377 0 0 0').replace('22 constant 0 0 377 0', '22 constant 377 0 0 0'), 1.),
    'constant impedance, plate of 4 wavelengths, 50 ohm': (plate_with_treatment(4 * L, 'constant 50 0 0 0').replace('22 constant 0 0 50 0', '22 constant 50 0 0 0'), 1.),
    'large: card of 35 wavelengths, linear': (card(35 * L, 'linear 0.1 0 1500 0'), 1.),
    'large: card of 35 wavelengths, exp': (card(35 * L, 'exp 1 0 1500 0'), 1.),
    'large: plate of 16 wavelengths, linear': (plate_with_treatment(16 * L, 'linear 0.1 0 377 0'), 1.),
    'large: plate of 16 wavelengths, exp': (plate_with_treatment(16 * L, 'exp 1 0 377 0'), 1.),
}


def fine_of(name):
    return FINE_LARGE if name.startswith('large') else FINE


def worker():
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.controls import specified_mesh_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    for name, text, f, mode in json.loads(sys.stdin.read()):
        one = dict(name=name, mode=mode)
        started = time.time()
        try:
            snapshot = build_geometry_snapshot(*parse_geometry(text))
            options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off')
            if mode in ('automatic', 'linear pair'):
                with execution_scope(dict(options, mesh_strategy='adaptive' if mode == 'automatic' else 'global'), limit_blas=True):
                    result = solve_monostatic_rcs_2d_certified(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.')
            else:
                snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=int(mode[3:])))
                with execution_scope(dict(options, mesh_strategy='global', basis_order=int(mode[1])), limit_blas=True):
                    result = solve_monostatic_rcs_2d(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.', strict_quality_gate=False)
            meta = result['metadata']
            gate = meta.get('mesh_convergence') or {}
            one.update(n=meta.get('dense_largest_system'), certified=meta.get('mesh_convergence_certified'), higher=bool(meta.get('adaptive_mesh', {}).get('used')),
                       reported=gate.get('max_normalized_complex_field_delta') or gate.get('max_normalized_complex_delta'),
                       fields=[[[r['rcs_amp_real'], r['rcs_amp_imag']] for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
        except Exception as error:
            one['failed'] = f'{type(error).__name__}: {str(error)[:150]}'
        one['s'] = round(time.time() - started, 1)
        print('ONE ' + json.dumps(one), flush=True)


def main():
    trees, parts = [os.path.abspath(t) for t in sys.argv[1:3]], sys.argv[3:]
    names = [n for n in CASES if not parts or any(p in n for p in parts)]
    found, running = {}, []
    for tree in trees:
        jobs = [(n, *CASES[n], mode) for n in names for mode in (*MODES, fine_of(n)[tree != trees[0]])]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs)), w.stdin.close()
        running.append((tree, w))
    for tree, w in running:
        for line in w.stdout:
            if line.startswith('ONE '):
                one = json.loads(line[4:])
                found[tree, one['name'], one['mode']] = one
    ratios = {m: [] for m in MODES}
    for name in names:
        get = lambda tree, mode: np.array(found[tree, name, mode]['fields']) @ [1, 1j]
        true, other = get(trees[0], fine_of(name)[0]), get(trees[1], fine_of(name)[1])
        peak = np.abs(true).max(1)
        print(f'{name}: truth apart {(np.abs(other - true).max(1) / peak).max():.0e}')
        for mode in MODES:
            text = f'   {mode:12s}'
            size = []
            for label, tree in zip(('main', 'changed'), trees):
                one = found[tree, name, mode]
                if 'failed' in one:
                    text += f' | {label}: {one["failed"]}'
                    continue
                e = np.abs(get(tree, mode) - true).max(1) / peak
                size.append(e.max())
                strong = np.abs(true) > .01 * np.abs(true).max(1, keepdims=True)
                d = np.where(strong, np.abs(20 * np.log10(np.abs(get(tree, mode) / true))), 0).max(1)
                text += f' | {label}: VV {e[0]:.1e} HH {e[1]:.1e}, dB {d[0]:.3f} {d[1]:.3f}, n {one["n"]}, {one["s"]:.0f} s' + ('' if mode[0] == 'p' else f', certified {one["certified"]}, higher {one["higher"]}')
            if len(size) == 2:
                ratios[mode].append(size[1] / size[0])
                text += f' | x {size[1] / size[0]:.2f}'
            print(text)
    for mode, r in ratios.items():
        print(f'{mode}: error changed / main {np.exp(np.mean(np.log(r))):.2f} on average, from {min(r):.2f} to {max(r):.2f}')


def scan():
    laws = ('linear 10 0 200 40', 'linear 0.1 0 377 0', 'linear 0.1 0 1500 0', 'exp 5 1 160 32', 'exp 1 0 377 0', 'exp 1 0 1500 0',
            'cosine 0 0 376.73 0', 'cosine 0 0 1500 0')
    lengths = np.geomspace(.02, 3, 25)
    jobs = [(f'{law}, {x:.3f} wavelengths', card(x * L, law), 1., 'automatic') for law in laws for x in lengths]
    found, running = {}, []
    for tree in map(os.path.abspath, sys.argv[2:]):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs)), w.stdin.close()
        running.append((tree, w))
    for tree, w in running:
        found[tree] = {one['name']: one for one in (json.loads(line[4:]) for line in w.stdout if line.startswith('ONE '))}
    refused = {tree: {n for n, one in ones.items() if 'failed' in one} for tree, ones in found.items()}
    for tree, names in refused.items():
        print(f'{os.path.basename(tree)}: {len(names)} of {len(jobs)} runs refused')
    first = refused[os.path.abspath(sys.argv[2])]
    for tree, names in refused.items():
        for n in [j[0] for j in jobs if j[0] in names - first]:
            print(f'   only {os.path.basename(tree)}: {n}: {found[tree][n]["failed"][:140]}')


if __name__ == '__main__':
    dict([('--worker', worker), ('--scan', scan)]).get(sys.argv[1], main)()
