"""Random problems: skeleton solver against dense LU through the public 2-D entry point.

    python fuzz.py FIRST COUNT [--out results/fuzz.jsonl] [--max-dofs 2600]

Every seed draws one to three scatterers (conductors, impedance bodies, solid
and layered dielectrics, coated conductors, open sheets) with random corners,
sizes, materials, separations (down to 0.002 wavelengths) and basis degree. One
line per seed reports the largest level error within 60 dB of the peak, the
solver's own estimates, its tolerance, condition numbers, quality gates and
which operator served the request. Seeds from 10000 on draw arrays of small
bodies instead, some beside a larger one, seeds from 20000 on bodies whose
sides have stretches of panels up to 40 times shorter than their neighbours,
seeds from 30000 on skins, shells, slots and bars about one panel thick,
seeds from 40000 on scatterers so weak that rounding counts: thin foam tubes and
tiny bodies, seeds from 50000 on bodies close together whose panels differ
in length up to a few hundred times, where the condition number is the worst,
and seeds from 60000 on coats, shells and other bodies on the coarse meshes of
P2 or P3 elements that the default workflow begins with.
``--frequency`` solves the scene at another frequency than the 1 GHz it is
drawn for. ``--any-condition`` lifts the limit of the condition number, so that
the skeleton solver keeps the scenes with large ones. Scenes that ``--out``
already holds are skipped.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts')]
FREQUENCY = 1.                      # GHz; coordinates below are in wavelengths, written in meters
WAVELENGTH = 0.299792458/FREQUENCY


def polygon(rng, radius, corners):
    """Clockwise star-shaped polygon about the origin."""
    angle = np.sort(rng.uniform(0, 2*np.pi, corners))[::-1]+0.
    while np.min(np.diff(np.r_[angle[::-1], angle[-1]+2*np.pi])) < .25 or \
            np.max(np.diff(np.r_[angle[::-1], angle[-1]+2*np.pi])) > 2.8:
        angle = np.sort(rng.uniform(0, 2*np.pi, corners))[::-1]
    r = radius*rng.uniform(.55, 1., corners)
    return np.column_stack([r*np.cos(angle), r*np.sin(angle)*rng.choice([1., .4])])


def rows(points, closed=True):
    after = np.roll(points, -1, 0) if closed else points[1:]
    before = points if closed else points[:-1]
    return '\n'.join('%.12g %.12g %.12g %.12g' % (*a, *b) for a, b in zip(before, after))


def widened(points, distance):
    """Clockwise convex polygon ``distance`` outside of ``points``."""
    out = []
    for before, here, after in zip(np.roll(points, 1, 0), points, np.roll(points, -1, 0)):
        normals = np.array([[-(b-a)[1], (b-a)[0]]/np.hypot(*(b-a)) for a, b in ((before, here), (here, after))])
        out.append(np.linalg.solve(normals, normals @ here+distance))
    return np.array(out)


def coarsening(seed):
    """How many times longer the panels are than those of the usual mesh, or None for that mesh."""
    return None if seed < 60000 else float(np.random.default_rng([seed, 1]).choice([4, 8]))


def geometry(seed):
    """(.geo text, description, degree of the elements) of one random problem."""
    if seed >= 60000 and seed % 2:
        text, words, _ = geometry(seed-60000)
        return text, words, 2+seed//2 % 2
    rng = np.random.default_rng(seed)
    segments, impedances, dielectrics, words = [], [], [], []

    def dielectric():
        flag = len(dielectrics)+1
        loss = rng.choice([0., .01, .3, 1.])
        epsilon = rng.uniform(1.2, 9.)
        mu = rng.uniform(1., 2.5) if rng.random() < .3 else 1.
        dielectrics.append('%d %.6g %.6g %.6g %.6g' % (flag, epsilon, -loss*epsilon, mu, -loss*mu*(mu > 1)*.3))
        words.append('eps %.1f-%.1fj mu %.1f' % (epsilon, loss*epsilon, mu))
        return flag

    def impedance():
        flag = len(impedances)+100
        impedances.append('%d constant %.6g %.6g 0 0' % (flag, 10**rng.uniform(-1, 3), rng.uniform(-200, 200)))
        return flag

    if seed >= 60000:
        # Up to four contours, one inside the other.
        layers, size = int(rng.integers(1, 4)), rng.uniform(.3, 5., 2)*[1., rng.choice([1., .3])]
        gaps, core = 10**rng.uniform(-2., -.3, layers), rng.choice(['conductor', 'dielectric', 'air'])
        flags = [dielectric() for _ in range(layers+(core == 'dielectric'))]
        if core == 'air':
            flags.append(len(dielectrics)+1); dielectrics.append('%d 1 0 1 0' % flags[-1])
        for i in range(layers+1):
            corners = np.array([[-1, -1], [-1, 1], [1, 1], [1, -1]])*(size/2+gaps[i:].sum())
            properties = ('3 0 0 %d 0' % flags[0] if i == 0 else
                          '4 0 0 %d 0' % flags[-1] if i == layers and core == 'conductor' else '5 0 0 %d %d' % (flags[i-1], flags[i]))
            segments.append(('s%d' % i, int(properties[0]), properties, rows(corners*WAVELENGTH)))
        words.append('%s of %.1f by %.1f in layers of %s' % (core, *size, ' '.join('%.3f' % x for x in gaps)))
    elif seed >= 50000:
        # A loose grid of bodies of all sizes; coarse panels face many short ones.
        kind = rng.choice(['conductor', 'impedance', 'dielectric'], p=[.7, .15, .15])
        properties = {'conductor': '2 %d 0 0 0', 'impedance': '2 %%d %d 0 0' % impedance() if kind == 'impedance' else '',
                      'dielectric': '3 %%d 0 %d 0' % dielectric() if kind == 'dielectric' else ''}[kind]
        count, size = int(rng.integers(2, 11)), .3*10**rng.uniform(-1.5, .7)
        index = abs(complex(*map(float, dielectrics[0].split()[1:3]))*float(dielectrics[0].split()[3]))**.5 if dielectrics else 1.
        gap = size*10**rng.uniform(-2.7, -.3)
        left, bottom, top, across = 0., 0., 0., math.ceil(count**.5)
        for i in range(count):
            shape = polygon(rng, size*10**rng.uniform(-1.2, 0), rng.integers(3, 7))
            shape += [left, bottom]-shape.min(0)
            left, top = shape[:, 0].max()+gap, max(top, shape[:, 1].max())
            panels = int(rng.choice([0, 0, rng.integers(1, 6), rng.integers(6, 61)]))
            if panels < 20*index*max(np.hypot(*(shape-np.roll(shape, 1, 0)).T)):
                panels = 0                      # by the wavelength
            segments.append(('s%d' % i, int(properties[0]), properties % panels, rows(shape*WAVELENGTH)))
            if (i+1) % across == 0:
                left, bottom = 0., top+gap
        words.append('%d of %s r%.3f gap%.4f' % (count, kind, size, gap))
    elif seed >= 40000:
        if rng.random() < .6:
            corners, radius = int(rng.choice([6, 8, 12, 16])), 10**rng.uniform(-1.8, -.6)
            panel = 2*np.pi*radius/int(rng.integers(60, 200))
            wall, epsilon = panel*rng.choice([1.5, 2., 3., 5.]), 1+10**rng.uniform(-3, -1.3)
            dielectrics += ['1 %.6g 0 1 0' % epsilon, '2 1 0 1 0']
            turn = rng.uniform(0, 2*np.pi)-2*np.pi*np.arange(corners)/corners
            ring = np.column_stack([np.cos(turn), rng.choice([1., 1., .7])*np.sin(turn)])
            for name, flag, materials, r in (('outer', 3, '1 0', radius), ('inner', 5, '1 2', radius-wall)):
                count = max(1, round(r*np.hypot(*(ring[1]-ring[0]))/panel))
                segments.append((name, flag, '%d %d 0 %s' % (flag, count, materials), rows(r*ring*WAVELENGTH)))
            words.append('tube radius %.3f wall %.4f eps %.5g' % (radius, wall, epsilon))
        else:
            size, count = 10**rng.uniform(-5, -2), rng.integers(1, 5)
            properties = rng.choice(['2 0 0 0 0', '3 0 0 %d 0' % dielectric()])
            for i in range(count):
                shape = polygon(rng, size, rng.integers(3, 7))+[.3*i, rng.uniform(-.1, .1)]
                segments.append(('s%d' % i, int(properties[0]), properties, rows(shape*WAVELENGTH)))
            words.append('%d tiny bodies r%.2g type %s' % (count, size, properties[0]))
    elif seed >= 30000:
        # Walls about one panel thick: facing panels just beyond the near zone.
        kind = rng.choice(['skin', 'shell', 'slot', 'bar'])
        length, panels = 10**rng.uniform(-2., .2), int(rng.integers(60, 171))
        panel = length/panels
        wall = panel*rng.choice([1.001, 1.01, 1.03, 1.1, 1.3, 1.6])
        core = panel*rng.choice([1, 2, 5, 12])
        epsilon = rng.choice([1.05, 1.2, 1.5, 2., 3., 4.])
        dielectrics += ['1 %g 0 1 0' % epsilon, '2 1 0 1 0']
        rectangle = lambda w, h, y=0.: np.array([[-w/2, -h/2+y], [-w/2, h/2+y], [w/2, h/2+y], [w/2, -h/2+y]])

        def put(points, flag, materials):
            for start, end in zip(points, np.roll(points, -1, 0)):
                count = max(1, round(math.hypot(*(end-start))/panel))
                segments.append(('s%d' % len(segments), flag, '%d %d 0 %s' % (flag, count, materials),
                                 rows(np.array([start, end])*WAVELENGTH, closed=False)))
        if kind == 'skin':
            put(rectangle(length+2*wall, core+2*wall), 3, '1 0')
            put(rectangle(length, core), 4, '1 0')
        elif kind == 'shell':
            corners = int(rng.choice([4, 6, 8, 16]))
            turn = -2*np.pi*(np.arange(corners)+.5)/corners
            inner = length/math.pi*np.column_stack([np.cos(turn), rng.choice([1., .3])*np.sin(turn)])
            put(widened(inner, wall), 3, '1 0')
            put(inner, 5, '1 2')
        elif kind == 'slot':
            put(rectangle(length, core), 2, '0 0')
            put(rectangle(length, core, core+wall), 2, '0 0')
        else:
            flag, materials = [(2, '0 0'), (3, '1 0')][rng.integers(2)]
            put(rectangle(length, wall), flag, materials)
        words.append('%s length %.3f wall %.3f panels core %d eps %g' % (kind, length, wall/panel, round(core/panel), epsilon))
    elif seed >= 20000:
        # Uneven panels: every side in one to three pieces, some with their own number of panels.
        kind = rng.choice(['conductor', 'impedance', 'dielectric', 'sheet'])
        shape = polygon(rng, rng.uniform(.3, .7 if kind == 'dielectric' else 1.3), rng.integers(3, 7))
        flags = dict(conductor=(2, '0 0'), impedance=(2, '%d 0' % (impedance() if kind == 'impedance' else 0)),
                     dielectric=(3, '0 %d' % (dielectric() if kind == 'dielectric' else 0)),
                     sheet=(1, '%d 0' % (impedance() if kind == 'sheet' else 0)))[kind]
        index = abs(complex(*map(float, dielectrics[0].split()[1:3])))**.5 if kind == 'dielectric' else 1.
        steepest = 1.
        for i in range(len(shape) if kind != 'sheet' else rng.integers(1, len(shape))):
            start, end = shape[i], shape[(i+1) % len(shape)]
            cuts = np.r_[0., np.sort(rng.uniform(.05, .95, rng.integers(0, 3))), 1.]
            for t, u in zip(cuts, cuts[1:]):
                ratio = 10**rng.uniform(0, 1.6) if rng.random() < .5 else 0.
                panels = min(250, math.ceil(20*index*ratio*(u-t)*math.hypot(*(end-start))))
                steepest = max(steepest, ratio if panels < 250 else 1.)
                segments.append(('s%d' % len(segments), flags[0], '%d %d %s 0' % (flags[0], panels, flags[1]),
                                 rows((start+np.array([[t], [u]])*(end-start))*WAVELENGTH, closed=False)))
        words.append('%s, panels up to %.0f times shorter' % (kind, steepest))
        if rng.random() < .4 and kind in ('conductor', 'dielectric'):
            other = polygon(rng, .4, rng.integers(3, 6))
            other[:, 0] += shape[:, 0].max()-other[:, 0].min()+10**rng.uniform(-2.5, 0)
            segments.append(('other', 2, '2 0 0 0 0', rows(other*WAVELENGTH)))
            words.append('conductor beside')
    elif seed >= 10000:
        # A jittered grid of small bodies of one kind, and perhaps a larger conductor below.
        across, up = rng.integers(3, 9), rng.integers(1, 6)
        size = 10**rng.uniform(-2.3, -1.1)
        pitch = max(rng.uniform(.06, .45), 2.6*size)
        properties = rng.choice(['2 0 0 0 0', '2 0 %d 0 0' % impedance(), '3 0 0 %d 0' % dielectric()])
        lowest = np.inf
        for i in range(across*up):
            shape = polygon(rng, size, rng.integers(3, 6))+pitch*np.array(divmod(i, up))
            shape += rng.uniform(-.5, .5, 2)*(pitch-2*size)*.8
            lowest = min(lowest, shape[:, 1].min())
            segments.append(('s%d' % i, int(properties[0]), properties, rows(shape*WAVELENGTH)))
        words.append('array %dx%d r%.3f pitch%.2f type %s' % (across, up, size, pitch, properties[0]))
        if rng.random() < .5:
            shape = polygon(rng, rng.uniform(.4, 1.5), rng.integers(3, 7))
            shape += [pitch*across/2, lowest-shape[:, 1].max()-rng.choice([.005, .05, .3])]
            segments.append(('large', 2, '2 0 0 0 0', rows(shape*WAVELENGTH)))
            words.append('conductor below')
    x = 0.
    # Sheets combine only with bare conductors or solid dielectrics in GHOST 2-D.
    kinds = [['conductor', 'impedance', 'dielectric', 'layered', 'coated'], ['conductor', 'sheet'],
             ['dielectric', 'sheet']][rng.choice(3, p=[.6, .2, .2])]
    for body in range(rng.integers(1, 4) if seed < 10000 else 0):
        kind = rng.choice(kinds)
        size = rng.uniform(.3, 2.2 if kind in ('conductor', 'impedance', 'sheet') else .9)
        shape = polygon(rng, size, rng.integers(3, 9))
        gap = 10**rng.uniform(-2.7, 0)
        x += gap-shape[:, 0].min() if body else 0.
        place = lambda p: (p+[x, 0.])*WAVELENGTH
        name = 's%d' % body
        words.append('%s r%.1f gap%.3f' % (kind, size, gap if body else 0))
        if kind == 'conductor':
            segments.append((name, 2, '2 0 0 0 0', rows(place(shape))))
        elif kind == 'impedance':
            segments.append((name, 2, '2 0 %d 0 0' % impedance(), rows(place(shape))))
        elif kind == 'sheet':
            line = shape[:rng.integers(2, len(shape)+1)]
            segments.append((name, 1, '1 0 %d 0 0' % impedance(), rows(place(line), closed=False)))
        else:
            outer = dielectric()
            segments.append((name, 3, '3 0 0 %d 0' % outer, rows(place(shape))))
            inner = shape*rng.uniform(.4, .97)
            if kind == 'layered':
                segments.append((name+'i', 5, '5 0 0 %d %d' % (outer, dielectric()), rows(place(inner))))
            elif kind == 'coated':
                backing = impedance() if rng.random() < .3 else 0
                segments.append((name+'i', 4, '4 0 %d %d 0' % (backing, outer), rows(place(inner))))
        x += shape[:, 0].max()
    text = 'Title: fuzz %d\n\n' % seed
    for name, kind, properties, body in segments:
        text += 'Segment: %s %d\nproperties: %s\n%s\n\n' % (name, kind, properties, body)
    text += 'IBCS_Resistances:\n%s\n\nDielectrics:\n%s\n' % ('\n'.join(impedances), '\n'.join(dielectrics))
    return text, '; '.join(words), 2+seed//2 % 2 if seed >= 60000 else int(rng.choice([1, 1, 1, 2, 3]))


def solve(path, method, degree, receivers=None, frequency=FREQUENCY, limits=None, coarser=None):
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d, solve_monostatic_rcs_2d
    snapshot, directory = load_geometry_snapshot(str(path), {})
    if coarser:
        snapshot = dict(snapshot, _2d_hp_coarsening=coarser, _2d_hp_refinements={})
    options = dict(basis_order=degree, mesh_strategy='adaptive' if coarser else 'global', assembly_threads=1, blas_threads=1,
                   factorization='dense' if method == 'dense' else 'compressed', angle_batch_size=64,
                   rhs_compression='auto', dense_residual_storage='memory')
    os.environ['GHOST_COMPRESSED_FORMAT'] = 'skeleton' if method == 'skeleton' else 'hmatrix'
    common = dict(material_base_dir=directory, geometry_units='meters', strict_quality_gate=False,
                  compute_condition_number=True, max_panels=200000, quality_thresholds=limits)
    angles = np.linspace(0., 355., 72).tolist()
    start = time.process_time()
    with execution_scope(options, limit_blas=True), compact_samples():
        if receivers is None:
            result = solve_monostatic_rcs_2d(snapshot, [frequency], angles, **common)
        else:
            result = solve_bistatic_rcs_2d(snapshot, [frequency], angles[::12], receivers, **common)
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']])
    return fields.reshape(-1, 2), result['metadata'], time.process_time()-start


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('first', type=int); p.add_argument('count', type=int)
    p.add_argument('--out'); p.add_argument('--max-dofs', type=int, default=2600)
    p.add_argument('--param', action='append', default=[], help='NAME=VALUE: solver parameter (see tuned.py)')
    p.add_argument('--frequency', type=float, default=FREQUENCY)
    p.add_argument('--any-condition', action='store_true', help='no limit of the condition number')
    p.add_argument('--show', action='store_true', help='print the geometry and stop')
    a = p.parse_args()
    from ghost_backend.compressed.skeleton_fields import decibels
    if a.param:
        import tuned
        tuned.install(argparse.Namespace(param=dict(x.split('=', 1) for x in a.param)))
    os.environ.update(GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='0')
    limits = dict(condition_est_max=1e99) if a.any_condition else None
    start, done = float(os.environ.get('GHOST_SKELETON_TOLERANCE', 1e-10)), set()
    if a.out and os.path.exists(a.out):
        with open(a.out) as f:
            done = {(r['seed'], r['frequency'], r.get('start', 1e-10)) for r in map(json.loads, f)}
    for seed in range(a.first, a.first+a.count):
        if (seed, a.frequency, start) in done:
            continue
        text, words, degree = geometry(seed)
        if a.show:
            print(text); continue
        row = dict(seed=seed, start=start, degree=degree, frequency=a.frequency, problem=words)

        def quality(meta):
            channels = meta.get('channel_metadata') or {'': meta}
            return dict(gate=bool(meta['quality_gate']['passed']), residual=meta['residual_norm_max'],
                        condition=[c['condition_est_max'] for c in channels.values()])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'fuzz.geo'
            path.write_text(text)
            family = seed//10000
            receivers = (np.arange(0., 360., 1.).tolist() if family == 4 else None if seed % 4 or family == 6 else
                         np.arange(0., 360., 5.).tolist() if family == 3 else [0., 33., 90., 187.])
            try:
                fields, meta, seconds = solve(path, 'skeleton', degree, receivers, a.frequency, limits, coarsening(seed))
                evidence = [f['compressed'] for f in meta.get('compressed_factors') or []]
                row.update(bistatic=receivers is not None, dofs=meta['dense_largest_system'],
                           backend=meta['linear_backend'], cpu=round(seconds, 2),
                           estimate_db=[e.get('estimated_error_db') for e in evidence],
                           likely_db=[e.get('likely_error_db') for e in evidence],
                           norms_db=[e.get('error_from_norms_db') for e in evidence],
                           bound=[e.get('sampled_error_bound') for e in evidence],
                           tolerance=[e.get('tolerance') for e in evidence],
                           solves=[e.get('solves') for e in evidence],
                           quality=quality(meta),
                           fallback=[e.get('skeleton_fallback') for e in evidence if e.get('skeleton_fallback')])
                if row['dofs'] <= a.max_dofs:
                    reference, meta, row['dense_cpu'] = solve(path, 'dense', degree, receivers, a.frequency, limits,
                                                              coarsening(seed))
                    row['dense_quality'] = quality(meta)
                    row['error_db'] = [decibels(np.abs(f-r), r) for f, r in zip(fields.T, reference.T)]
                    row['error_peak'] = [float(np.abs(f-r).max()/max(np.abs(r).max(), 1e-300))
                                         for f, r in zip(fields.T, reference.T)]
            except Exception as problem:            # recorded, not hidden: the seed reproduces it
                row['exception'] = '%s: %s' % (type(problem).__name__, str(problem)[:300])
        line = json.dumps(row, default=float)
        print(line, flush=True)
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            with open(a.out, 'a') as f:
                f.write(line+'\n')


if __name__ == '__main__':
    main()
