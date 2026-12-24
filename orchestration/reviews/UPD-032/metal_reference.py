"""Metal polygons solved without any GHOST code, to about 1e-10: is GHOST closer to the truth with the new corner meshing?

    metal_reference.py [SHAPE ...]          the reference checks itself (convergence, reciprocity, energy, a round cylinder)
    metal_reference.py CHECKOUT ...         errors of GHOST in these checkouts, linear and automatic, against the reference

The total field u on the metal obeys an integral equation of the second kind. On nodes that crowd at every corner (Kress)
the plain trapezoidal rule converges very fast although the field is singular there. On straight sides the kernel vanishes
on the same side, so no singular integral is left at all. Time dependence exp(jwt); amplitudes B with sigma = |B|^2 / 4k,
VV: magnetic field along the cylinder (Neumann), HH: electric field along it (Dirichlet).
"""
import json
import os
import subprocess
import sys
import tempfile
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from scipy import linalg, special

C0 = 299792458.0
ANGLES = np.arange(0., 360., 2.)


def polygon(points):
    q = np.asarray(points, float)
    area = np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
    return q if area > 0 else q[::-1]                         # counterclockwise


def grade(n, p):
    """Nodes in (0, 1) as distances from the start and from the end, both accurate when tiny, and weights."""
    s = (np.arange(n) + .5) / n

    def v(s):
        return (1 / p - .5) * (1 - 2 * s) ** 3 + (2 * s - 1) / p + .5

    def small(s):                                              # v(s) without cancellation near 0
        a = .5 - 1 / p
        return a * (6 * s - 12 * s ** 2 + 8 * s ** 3) + 2 * s / p

    a, b = small(s) ** p, small(1 - s) ** p
    slope = 6 * (.5 - 1 / p) * (1 - 2 * s) ** 2 + 2 / p
    da, db = p * small(s) ** (p - 1) * slope, -p * small(1 - s) ** (p - 1) * slope
    return a / (a + b), b / (a + b), (da * b - a * db) / (a + b) ** 2 / n


def solve(points, f_ghz, incidence, observation, density=24, least=40, p=8, gap=None):
    """B[pol, incidence, observation] of a metal polygon, both in degrees (the directions the waves come from and go to).

    gap: how close opposite faces come. The nodes on them must lie closer to each other than that.
    """
    k = 2 * np.pi * f_ghz * 1e9 / C0
    q = polygon(points)
    m = len(q)
    sides = []
    for i in range(m):
        a, b = q[i], q[(i + 1) % m]
        length = np.linalg.norm(b - a)
        n = max(least, int(np.ceil(density * length * k / (2 * np.pi))), int(np.ceil(density / 5 * length / gap)) if gap and length > 9 * gap else 0)
        near, far, w = grade(n, p)
        t = (b - a) / length
        sides.append(dict(a=a, b=b, t=t, normal=np.array([t[1], -t[0]]), near=near * length, far=far * length, w=w * length))
    start = np.cumsum([0] + [len(s['w']) for s in sides])
    total = start[-1]
    dyn, static = np.zeros((total, total), complex), np.zeros((total, total))
    for i, si in enumerate(sides):
        for j, sj in enumerate(sides):
            if i == j:
                continue                                       # (y - x) . n = 0 on the same straight side
            # y - x, from the shared corner if there is one, so that tiny distances keep their accuracy
            if (i + 1) % m == j:
                d = sj['near'][None, :, None] * sj['t'] + si['far'][:, None, None] * si['t']
            elif (j + 1) % m == i:
                d = -sj['far'][None, :, None] * sj['t'] - si['near'][:, None, None] * si['t']
            else:
                d = (sj['a'] + sj['near'][:, None] * sj['t'])[None] - (si['a'] + si['near'][:, None] * si['t'])[:, None]
            r = np.sqrt(np.sum(d * d, axis=-1))
            across = d @ sj['normal'] / r
            at = np.s_[start[i]:start[i + 1], start[j]:start[j + 1]]
            dyn[at] = .25j * k * special.hankel2(1, k * r) * across * sj['w']
            static[at] = -across / (2 * np.pi * r) * sj['w']
    x = np.concatenate([np.where((s['near'] < s['far'])[:, None], s['a'] + s['near'][:, None] * s['t'], s['b'] - s['far'][:, None] * s['t'])
                        for s in sides])
    n = np.concatenate([np.tile(s['normal'], (len(s['w']), 1)) for s in sides])
    w = np.concatenate([s['w'] for s in sides])
    row = np.arange(total)
    inside = static.sum(1)                                     # -1/2 in exact arithmetic: takes the corner out of the sums

    def wave(angles):
        d = np.stack([np.cos(np.radians(angles)), np.sin(np.radians(angles))])
        e = np.exp(1j * k * x @ d)
        return e, 1j * k * (n @ d) * e                         # the wave and its normal derivative on the metal

    (ui, gi), (uo, go) = wave(np.asarray(incidence, float)), wave(np.asarray(observation, float))
    neumann, dirichlet = -dyn, dyn.copy()
    neumann[row, row] += 1 + inside
    dirichlet[row, row] -= inside
    vv = -(w[:, None] * linalg.solve(neumann, ui)).T @ go
    hh = (w[:, None] * gi).T @ linalg.solve(dirichlet, uo)
    return np.stack([vv, hh]), total


def mono(points, f_ghz, angles, **how):
    b, n = solve(points, f_ghz, angles, angles, **how)
    return np.diagonal(b, axis1=1, axis2=2).copy(), n


def worst(got, want):
    """Largest error over the angles relative to the peak, for VV and HH."""
    return np.abs(got - want).max(1) / np.abs(want).max(1)


def decibels(got, want):
    """Largest error in dB over the angles within 40 dB of the peak."""
    strong = np.abs(want) > .01 * np.abs(want).max(1, keepdims=True)
    return np.where(strong, np.abs(20 * np.log10(np.abs(got) / np.abs(want))), 0).max(1)


def section(chord=1.2, thick=.12, tail=.004, count=24):
    """A wing section of the NACA family with a blunt trailing edge, as a polygon."""
    s = (1 - np.cos(np.linspace(0, np.pi, count))) / 2
    y = 5 * thick * (.2969 * np.sqrt(s) - .1260 * s - .3516 * s ** 2 + .2843 * s ** 3 - .1036 * s ** 4) + s * tail / chord / 2
    upper = np.column_stack((s, y)) * chord
    lower = np.column_stack((s, -y))[1:] * chord
    return np.vstack((upper[::-1], lower))


H = .0254
# None of these is in the author's study. Metres; the frequencies give at least 512 linear panels, so that the automatic mode is used.
SHAPES = {
    'kite': ([(-.7, .05), (-.1, .32), (.65, -.08), (-.15, -.28)], 3.1),
    'arrowhead': ([(-.6, 0), (.5, .42), (.22, .03), (.5, -.36)], 2.9),
    'thin wedge, 6 degrees': ([(0, 0), (1.1, .0577), (1.1, -.0577)], 3.3, dict(gap=.0045, p=4)),
    'plate, 4 mm': ([(-.55, -.002), (.55, -.002), (.55, .002), (-.55, .002)], 3.4, dict(gap=.004, p=4)),
    'T beam': ([(-.4, .25), (-.4, .2), (-.03, .2), (-.03, -.3), (.03, -.3), (.03, .2), (.4, .2), (.4, .25)], 3.2),
    'step': ([(-.5, -.15), (.5, -.15), (.5, .02), (.05, .02), (.05, .1), (-.5, .1)], 2.7),
    'wing section, blunt edge of 4 mm': (section(), 2.6),
    'inches, 14 x 9': ([(-7 * H, -4.5 * H), (7 * H, -4.5 * H), (7 * H, 4.5 * H), (-7 * H, 4.5 * H)], 7.3),
}


def truth_of(name):
    points, f, *how = SHAPES[name]
    return mono(points, f, ANGLES, **dict(dict(density=30, least=56), **(how[0] if how else {})))


def check_itself(names):
    for name in names or SHAPES:
        points, f, *how = SHAPES[name]
        how = how[0] if how else {}
        started = time.time()
        fine, n = truth_of(name)
        rough, m = mono(points, f, ANGLES, **dict(dict(density=20, least=40), **how))
        other, _ = mono(points, f, ANGLES, **dict(how, density=30, least=56, p=how.get('p', 8) - 1))
        few = np.array([10., 95., 200., 321.])
        b, _ = solve(points, f, few, few, **how)
        # energy: what the shadow loses is what all directions receive (no loss in metal)
        round_ = np.arange(0., 360., 1.)
        k = 2 * np.pi * f * 1e9 / C0
        out, _ = solve(points, f, [33.], np.append(round_, 213.), **how)
        power = (np.abs(out[:, 0, :-1]) ** 2).mean(1)          # |B|^2 averaged over the circle
        loss = np.imag(out[:, 0, -1])
        ratio = power / np.abs(loss)
        print(f'{name:34s} {n:5d} nodes, change with {m} nodes {worst(rough, fine).max():.0e}, with other clustering {worst(other, fine).max():.0e}, '
              f'reciprocity {np.abs(b - b.transpose(0, 2, 1)).max() / np.abs(b).max():.0e}, power / shadow {ratio.round(9)}  {time.time() - started:.1f} s', flush=True)
    if names:
        return
    # a polygon with many sides against the exact series of the round cylinder: they meet as 1 / sides^2
    f, a = .5, .4
    k = 2 * np.pi * f * 1e9 / C0
    order = np.arange(40)
    e = np.where(order == 0, 1, 2) * (-1.) ** order
    exact = np.array([-4j * np.sum(e * -special.jvp(order, k * a) / special.h2vp(order, k * a)),
                      -4j * np.sum(e * -special.jv(order, k * a) / special.hankel2(order, k * a))])
    errors = []
    for count in (24, 48, 96):
        step = 2 * np.pi / count
        corner = a * np.sqrt(step / np.sin(step))              # same area
        t = np.arange(count) * step
        b, _ = mono(corner * np.column_stack((np.cos(t), np.sin(t))), f, np.array([0., 7.]), least=16, p=4)
        errors.append(np.abs(b.mean(1) - exact) / np.abs(exact))
    print('many-sided polygons against the round cylinder, 24, 48 and 96 sides, VV and HH:', ' '.join(f'{e[0]:.1e}/{e[1]:.1e}' for e in errors))


def run_ghost(jobs):
    """Runs in a separate process with the checkout's own GHOST: complex fields for each job."""
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.controls import specified_mesh_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    out = []
    for name, points, f, mode in jobs:
        q = polygon(points)[::-1]                              # GHOST: clockwise, normals point out
        text = '\n'.join(['Title: check', 'Segment: body', 'properties: 2 -20 0 0 0',
                          *('%.15g %.15g %.15g %.15g' % (*a, *b) for a, b in zip(q, np.roll(q, -1, axis=0))), 'IBCS_Resistances:', 'Dielectrics:', ''])
        snapshot = build_geometry_snapshot(*parse_geometry(text))
        adaptive = mode == 'automatic'
        options = dict(mesh_strategy='adaptive' if adaptive else 'global', factorization='dense', assembly_threads=1, blas_threads=1,
                       rhs_compression='off')
        started = time.time()
        if adaptive or mode == 'linear pair':
            with execution_scope(options, limit_blas=True):
                result = solve_monostatic_rcs_2d_certified(snapshot, [f], ANGLES.tolist(), geometry_units='meters', material_base_dir='.')
        else:
            degree, density = (int(x) for x in mode[1:].split('@'))
            snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=density))
            with execution_scope(dict(options, basis_order=degree), limit_blas=True):
                result = solve_monostatic_rcs_2d(snapshot, [f], ANGLES.tolist(), geometry_units='meters', material_base_dir='.',
                                                 strict_quality_gate=False)
        meta = result['metadata']
        rows = result.get('co_solved_samples') or {pol: [s for s in result['samples'] if s.get('polarization', pol) == pol] for pol in ('VV', 'HH')}
        fields = [[[r['rcs_amp_real'], r['rcs_amp_imag']] for r in rows[pol]] for pol in ('VV', 'HH')]
        out.append(dict(name=name, mode=mode, n=meta.get('dense_largest_system'), s=time.time() - started, fields=fields,
                        certified=meta.get('mesh_convergence_certified'), higher=bool(meta.get('adaptive_mesh', {}).get('used')),
                        condition=meta.get('condition_est_max'), gate=meta.get('quality_gate', {}).get('passed')))
    return out


def compare(trees, modes=('p1@20', 'linear pair', 'automatic'), names=None):
    names = names or list(SHAPES)
    truth = {name: truth_of(name)[0] for name in names}
    found = {}
    folder = tempfile.mkdtemp()
    for tree in trees:
        jobs = [(name, np.asarray(SHAPES[name][0]).tolist(), SHAPES[name][1], mode) for name in names for mode in modes]
        env = dict(os.environ, GHOST_TREE=os.path.abspath(tree), PYTHONPATH=os.path.abspath(tree) + os.pathsep + os.path.join(os.path.abspath(tree), 'tools', 'GHOST'))
        half = [jobs[::2], jobs[1::2]]
        workers = [subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker'], cwd=folder, env=env, text=True,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE) for _ in half]
        for worker, part in zip(workers, half):
            worker.stdin.write(json.dumps(part)), worker.stdin.close()
        for worker in workers:
            for one in json.loads(worker.stdout.read().split('RESULT ')[1]):
                found[tree, one['name'], one['mode']] = one
    better = {mode: [] for mode in modes}
    for name in names:
        print(name, f'at {SHAPES[name][1]:g} GHz')
        for mode in modes:
            for tree in trees:
                one = found[tree, name, mode]
                b = np.array(one['fields']) @ [1, 1j]
                e, d = worst(b, truth[name]), decibels(b, truth[name])
                one['error'] = e.max()
                print(f'   {mode:12s} {os.path.basename(os.path.normpath(tree)):8s} error VV {e[0]:.1e} HH {e[1]:.1e}, in dB {d[0]:.4f} {d[1]:.4f}, '
                      f'{one["n"]} unknowns, {one["s"]:.1f} s, condition {one["condition"] or 0:.0f}'
                      + ('' if mode[0] == 'p' else f', certified {one["certified"]}, higher order {one["higher"]}'))
            better[mode].append(found[trees[-1], name, mode]['error'] / found[trees[0], name, mode]['error'])
    for mode, ratios in better.items():
        print(f'{mode}: error of the last checkout / the first: {np.exp(np.mean(np.log(ratios))):.2f} on average, worst {max(ratios):.2f}')


if __name__ == '__main__':
    if sys.argv[1:] == ['--worker']:
        answer = run_ghost(json.loads(sys.stdin.read()))
        print('RESULT ' + json.dumps(answer))
    elif sys.argv[1:] and os.path.isdir(sys.argv[1]):
        compare(sys.argv[1:])
    else:
        check_itself(sys.argv[1:])
