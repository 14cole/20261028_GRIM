"""Time and peak memory of the FMM study's `direct` version against GHOST's Compressed solver, on large bodies that its author didn't pick.

    speed.py CHECKOUT [BODY,BODY [THREADS [SCALE [automatic]]]]

Every solve runs in a fresh process: one frequency, 361 angles, both polarizations, linear elements with 20 panels per wavelength, the
condition number included as in the app. The coated wing is solved with the `core` potential, as in `main` since UPD-047. SCALE multiplies the size of the bodies (usually 0.5: 2,000 to 12,000 unknowns, about ten minutes
with 4 threads). The fields of both have to agree.

With `automatic` both run as the app does by default: adaptive meshes with higher-order elements, two of which have to agree, and GHOST chooses the
method itself. Compared are GHOST as it is, and GHOST with the study's version among its choices.
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-032'))
import numpy as np

C0, F = .299792458, 10.
METAL, OUTLINE, COATED, BETWEEN = '2 -20 0 0 0', '3 -20 0 1 0', '4 -20 0 1 0', '5 -20 0 1 2'


def ring(points, turn=1):
    """A closed outline, clockwise, or the other way round with turn = -1."""
    points = np.asarray(points, float)
    area = np.sum(points[:, 0] * np.roll(points[:, 1], -1) - np.roll(points[:, 0], -1) * points[:, 1])
    points = points[::-1] if area * turn > 0 else points
    return [tuple(p) for p in points] + [tuple(points[0])]


def wing(chord, thick, grow=0., n=400):
    """An elliptic wing section, moved outwards by `grow`, with vertices at equal distances."""
    angle = np.linspace(0, 2 * np.pi, 20001)
    a, b = .5 * chord, .5 * chord * thick
    length = np.concatenate([[0], np.cumsum(np.hypot(np.diff(a * np.cos(angle)), np.diff(b * np.sin(angle))))])
    angle = np.interp(np.linspace(0, length[-1], n + 1)[:-1], length, angle)
    points, normal = np.stack([a * np.cos(angle), b * np.sin(angle)], 1), np.stack([b * np.cos(angle), a * np.sin(angle)], 1)
    return points + grow * normal / np.linalg.norm(normal, axis=1)[:, None]


def bodies(scale):
    w, r = C0 / F, np.random.default_rng(3)
    duct = lambda d, h, t: [(0, 0), (0, h + 2 * t), (d, h + 2 * t), (d, h + t), (t, h + t), (t, t), (d, t), (d, 0)]
    circle = lambda a, x, y, n: np.stack([x + a * np.cos(np.linspace(0, 2 * np.pi, n, False)), y + a * np.sin(np.linspace(0, 2 * np.pi, n, False))], 1)
    swarm = []
    while len(swarm) < int(120 * scale):
        a, x, y = w * r.uniform(.2, .8), *(w * r.uniform(-30, 30, 2) * scale ** .5)
        if all(np.hypot(x - b, y - c) > a + e + .1 * w for b, c, e in swarm):
            swarm.append((x, y, a))
    count = int(60 * scale)
    teeth = [(0, 0)] + [p for i in range(count) for p in ((i * w, .5 * w), ((i + .5) * w, 1.2 * w))] + [(count * w, .5 * w), (count * w, 0)]
    return {
        'duct': ([(METAL, ring(np.array(duct(60 * scale, 12, .4)) * w))], ''),
        'coated wing': ([(COATED, ring(wing(30 * scale * w, .12))), (OUTLINE, ring(wing(30 * scale * w, .12, .06 * w)))], '1 6.0 -1.5 1.4 -0.6'),
        'swarm': ([(METAL if i % 3 else OUTLINE, ring(circle(a, x, y, 32))) for i, (x, y, a) in enumerate(swarm)], '1 4.0 -0.05 1 0'),
        'teeth': ([(METAL, ring(teeth))], ''),
        'dome': ([(OUTLINE, ring(circle(12 * scale * w, 0, 0, 240))), (OUTLINE, ring(circle(11.8 * scale * w, 0, 0, 240), -1)), (METAL, ring([(-6 * scale * w, 0), (6 * scale * w, 0), (6 * scale * w, .3 * w), (-6 * scale * w, .3 * w)]))],
                 '1 3.2 -0.03 1 0'),
    }


def one(tree, name, method, threads, scale, automatic):
    sys.path[:0] = [tree, os.path.join(tree, 'tools', 'GHOST'), os.path.join(tree, 'tools', 'GHOST', 'studies', 'fmm_backend')]
    import contacts
    import backend
    import pipeline
    from unittest.mock import patch
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    if not automatic:
        os.environ.update(GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='1')
    if name == 'coated wing' and not automatic:           # with the usual potential both methods refuse it for its condition number
        os.environ['GHOST_2D_COATING_POTENTIAL'] = 'core'
    snapshot = build_geometry_snapshot(*parse_geometry(contacts.text(*bodies(scale)[name])))
    options = dict(basis_order=1, mesh_strategy='global', factorization='compressed', assembly_threads=threads, blas_threads=threads, rhs_compression='auto')
    if method == 'fmm':
        backend.runtime  # the libraries are built beforehand, not in the measured time
        import native
        native.library()
    before, started = pipeline.peak_mib(), time.perf_counter()
    if automatic:
        run = lambda: solve_monostatic_rcs_2d_certified(snapshot, [F], [float(a) for a in range(361)], geometry_units='meters', material_base_dir='.')
        with execution_scope(dict(factorization='automatic', mesh_strategy='adaptive', assembly_threads=threads, blas_threads=threads), limit_blas=True):
            if method == 'fmm':
                with backend.installed('direct') as events:
                    solved = run()
            else:
                events, solved = backend.Records(), run()
    else:
        with execution_scope(options, limit_blas=True), compact_samples(), backend.installed('direct') as events:
            if method == 'fmm':
                solved = solve_monostatic_rcs_2d(snapshot, [F], [float(a) for a in range(361)], geometry_units='meters', material_base_dir='.', compute_condition_number=True)
            else:
                with patch.object(backend.runtime, 'hierarchical', pipeline.ORIGINAL):
                    solved = solve_monostatic_rcs_2d(snapshot, [F], [float(a) for a in range(361)], geometry_units='meters', material_base_dir='.', compute_condition_number=True)
    seconds, meta = time.perf_counter() - started, solved['metadata']
    field = [[s['rcs_amp_real'], s['rcs_amp_imag']] for s in solved['samples']]
    print('ONE ' + json.dumps(dict(seconds=seconds, before=before, peak=pipeline.peak_mib(), n=meta['dense_largest_system'], condition=meta.get('condition_est_max'), backend=str(meta['linear_backend'])[:50],
                                   gate=meta['quality_gate']['passed'], handed=[str(e['reason'])[:90] for e in events.handed_over], field=field)), flush=True)


def main():
    tree, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    automatic = 'automatic' in rest
    rest = [value for value in rest if value != 'automatic']
    names = rest[0].split(',') if rest and rest[0] else list(bodies(1.))
    threads, scale, good = int(rest[1]) if len(rest) > 1 else 4, float(rest[2]) if len(rest) > 2 else .5, True
    for name in names:
        found = {}
        for method in ('fmm', 'compressed'):
            done = subprocess.run([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--one', tree, name, method, str(threads), str(scale), str(int(automatic))], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True)
            line = next((l for l in done.stdout.splitlines() if l.startswith('ONE ')), None)
            if line is None:
                print(f'{name:12s} {method:10s} NO RESULT: {" ".join(done.stderr.split())[-300:]}', flush=True)
                good = False
                continue
            r = found[method] = json.loads(line[4:])
            print(f'{name:12s} {method if not automatic else {"fmm": "with FMM", "compressed": "as it is"}[method]:10s} {r["n"]:6d} unknowns {r["seconds"]:7.1f} s, peak memory {r["peak"]:6.0f} MiB ({r["before"]:.0f} before), condition {r["condition"]:.1e}, accepted {r["gate"]}, {r["backend"]}'
                  + (f', handed over: {r["handed"]}' if r['handed'] else ''), flush=True)
        if len(found) == 2:
            a, b = (np.array(found[m]['field']) @ [1, 1j] for m in ('fmm', 'compressed'))
            away = max(np.abs(a - b).reshape(-1, 2).max(0) / np.abs(b).reshape(-1, 2).max(0))
            good &= away < 1e-7
            print(f'{name:12s} {found["compressed"]["seconds"] / found["fmm"]["seconds"]:.1f} times as fast, {found["fmm"]["peak"] / found["compressed"]["peak"]:.2f} of the peak memory, fields differ by {away:.1e} of the peak', flush=True)
    print('ALL RIGHT' if good else 'LOOK')
    sys.exit(not good)


if __name__ == '__main__':
    if sys.argv[1] == '--one':
        one(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), float(sys.argv[6]), bool(int(sys.argv[7])))
    else:
        main()
