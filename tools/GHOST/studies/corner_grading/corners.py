"""How deep should GHOST grade its panels toward corners, for linear, quadratic and cubic elements?

    python studies/corner_grading/corners.py square knife --meshes 1,20 2,5 3,4 --rules today same:0.2 plus1:0.2
    python studies/corner_grading/corners.py --all --results new.jsonl          # every shape, 4 processes
    python studies/corner_grading/corners.py --table new.jsonl
    OMP_NUM_THREADS=4 python studies/corner_grading/corners.py body:kite --processes 1 --frequencies 8

Every solve uses the Dense backend, 180 angles and both polarizations. The rules replace GHOST's own
inside this process only. Two reference meshes, cubic and quadratic, show how far the reference itself
can be trusted. No application code imports this file.

Rules: ``now`` (GHOST's own grading, unchanged); ``today`` (GHOST's grading while the study ran: the same
number of panels, each half of its neighbor); ``off``; ``xN`` (the halvings of ``today``, times N);
``order`` (as deep as the element order needs, see ``order_levels``); ``deep`` (``order`` and six more
halvings, for references). ``rule:R`` shrinks each panel by the ratio R instead of 0.5, down to the same
smallest panel. ``same:R`` and ``plusN:R`` add as many panels as ``today``, or N more at each end, with
the ratio R. GHOST has since adopted ``same:0.2``, and ``plus1:0.2`` for the elements of the automatic mode.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ.setdefault(name, '1')
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import geometry
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

THREADS = int(os.environ['OMP_NUM_THREADS'])
ANGLES = np.arange(0., 360., 2.)
TODAY, JUNCTION = geometry._sharp_grading_levels, geometry._junction_grading_levels
# Error of a smooth body over the peak is about SMOOTH[p]*(s/wavelength)**(2p+1) for panels of length s.
SMOOTH = {1: .7, 2: .22, 3: .025}


# ---- shapes, in meters; at 1 GHz the wavelength is 0.3 m ----

def _polygon(count, radius=.6):
    t = np.pi-2*np.pi*np.arange(count)/count
    return radius*np.column_stack((np.cos(t), np.sin(t)))


def _box(half):
    return np.array([(-half, -half), (-half, half), (half, half), (half, -half)], float)


def _wedge(degrees, length=1.2):
    h = length*math.tan(math.radians(degrees/2))
    return np.array([(0, 0), (length, h), (length, -h)], float)


def _rhombus(degrees, half=.6):
    h = half*math.tan(math.radians(degrees/2))
    return np.array([(-half, 0), (0, h), (half, 0), (0, -h)], float)


def _kite(scale=1.):
    t = np.pi-2*np.pi*np.arange(900)/900
    return scale*np.column_stack((np.cos(t)+.65*np.cos(2*t)-.65, 1.5*np.sin(t)))


def _duct(length=1., width=.36, wall=.05):
    o, i = width/2+wall, width/2
    return np.array([(0, -o), (0, o), (length, o), (length, i), (wall, i), (wall, -i), (length, -i), (length, -o)], float)


ELL = np.array([(0, 0), (0, 1), (.4, 1), (.4, .4), (1, .4), (1, 0)], float)
METAL = '2 -20 0 0 0'
GLASS, DENSE_GLASS, LAYER = '1 3.0 -0.03 1 0', '1 10.0 -0.1 1 0', '1 2.8 -0.06 1 0'
CARD, LOSSY = '10 constant 0.001 0 0 0', '10 constant 75 -20 0 0'


def _text(parts, resistances='', dielectrics=''):
    """parts: (properties, points, closed)"""
    lines = ['Title: corner study']
    for i, (properties, points, closed) in enumerate(parts):
        lines += ['Segment: part{} {}'.format(i, properties.split()[0]), 'properties: '+properties]
        points = np.asarray(points, float)
        ends = np.roll(points, -1, axis=0) if closed else points[1:]
        lines += [' '.join('{:.15g}'.format(v) for v in (*a, *b)) for a, b in zip(points, ends)]
    return '\n'.join(lines+['IBCS_Resistances:', resistances, 'Dielectrics:', dielectrics, ''])


def _patch():
    """A dielectric block on a metal slab."""
    return [(METAL, [(.25, 0), (.5, 0), (.5, -.3), (-.5, -.3), (-.5, 0), (-.25, 0)], False),
            ('3 -20 0 1 0', [(-.25, 0), (-.25, .15), (.25, .15), (.25, 0)], False), ('4 -20 0 1 0', [(-.25, 0), (.25, 0)], False)]


def _arcs(count=96, radius=.6):
    """A circle with metal on one half and an impedance on the other."""
    p = _polygon(count, radius)
    return [('2 -20 0 0 0', p[:count//2+1], False), ('2 -20 10 0 0', np.vstack((p[count//2:], p[:1])), False)]


SHAPES = {
    # metal
    'strip': (_text([('1 -20 10 0 0', [(-.6, 0), (.6, 0)], False)], CARD), 'metal strip (0.001 ohm), open ends'),
    'knife': (_text([(METAL, _rhombus(5), True)]), 'metal, 5 degree edges'),
    'wedge': (_text([(METAL, _wedge(30), True)]), 'metal, 30 degree tip'),
    'square': (_text([(METAL, _box(.5), True)]), 'metal square'),
    'ell': (_text([(METAL, ELL, True)]), 'metal L with an inner corner'),
    'duct': (_text([(METAL, _duct(), True)]), 'open metal cavity'),
    'octagon': (_text([(METAL, _polygon(8), True)]), 'metal octagon'),
    'poly18': (_text([(METAL, _polygon(18), True)]), 'metal, 18 sides (not graded today)'),
    # impedance
    'card': (_text([('1 -20 10 0 0', [(-.6, 0), (.6, 0)], False)], LOSSY), 'resistive card, open ends'),
    'lossy square': (_text([('2 -20 10 0 0', _box(.5), True)], LOSSY), 'impedance square'),
    'jump': (_text(_arcs(), LOSSY), 'circle, metal to impedance'),
    'corner jump': (_text([(METAL, _box(.5)[[0, 1, 2]], False), ('2 -20 10 0 0', _box(.5)[[2, 3, 0]], False)], LOSSY),
                    'square, metal to impedance at two corners'),
    # dielectric
    'glass square': (_text([('3 -20 0 1 0', _box(.4), True)], '', GLASS), 'dielectric square, permittivity 3'),
    'dense square': (_text([('3 -20 0 1 0', _box(.25), True)], '', DENSE_GLASS), 'dielectric square, permittivity 10'),
    'thin glass': (_text([('3 -20 0 1 0', [(-.3, -.0025), (-.3, .0025), (.3, .0025), (.3, -.0025)], True)], '', GLASS),
                   'dielectric plate, 600 by 5 mm, permittivity 3'),
    'glass wedge': (_text([('3 -20 0 1 0', _wedge(30, .9), True)], '', GLASS), 'dielectric, 30 degree tip'),
    'coated square': (_text([('3 -20 0 1 0', _box(.45), True), ('4 -20 0 1 0', _box(.4), True)], '', LAYER), 'metal square, 50 mm coating'),
    'shell': (_text([('3 -20 0 1 0', _box(.4), True), ('5 -20 0 1 2', _box(.2), True)], '', '1 2.2 -0.01 1 0\n2 6.0 -0.1 1 0'),
              'dielectric square in a dielectric square'),
    'patch': (_text(_patch(), '', GLASS), 'dielectric block on metal, permittivity 3'),
    'dense patch': (_text(_patch(), '', DENSE_GLASS), 'dielectric block on metal, permittivity 10'),
    # no corner at all: the smooth error of each order
    'round': (_text([(METAL, _polygon(180), True)]), 'metal, 180 sides'),
}
BODIES = {      # several wavelengths across
    'kite': _text([(METAL, _kite(), True)]),
    'duct': _text([(METAL, _duct(2., .6, .06), True)]),
    'glass': _text([('3 -20 0 1 0', _kite(.6), True)], '', GLASS),
}


# ---- grading rules ----

def order_levels(degree, nu, end_panel, scale, wavelength):
    """Halvings that bring the corner's own error, (t/wavelength)**(2 nu) for a last panel t, to the smooth error."""
    if not (wavelength and math.isfinite(wavelength) and scale > 0 and 0 < nu < 1):
        return 0
    smooth = SMOOTH[degree]*min(scale/wavelength, .5)**(2*degree+1)
    return max(0., math.log2(end_panel/wavelength)-math.log2(smooth)/(2*nu))


@contextmanager
def nested(*contexts):
    if not contexts:
        yield
        return
    with contexts[0], nested(*contexts[1:]):
        yield


def installed(rule, degree):
    if rule == 'now':
        return nested()
    name, _, ratio = rule.partition(':')
    ratio = float(ratio or .5)
    step = -math.log2(ratio)

    def count(today, depth, end_panel):
        """Panels to add for a rule, given today's halvings and the order's."""
        if name == 'off':
            return 0
        room = math.log2(max(end_panel/geometry.SHARP_GRADING_MIN_PANEL_M, 1.))
        if name == 'same' or name.startswith('plus'):
            extra = int(name[4:] or 0) if name != 'same' else 0
            return min(today+extra, math.ceil(room/step-1e-9)) if today else 0
        halvings = dict(today=today, order=depth, deep=depth+6).get(name)
        if halvings is None:
            halvings = float(name[1:])*today
        return max(0, math.ceil(min(halvings, room)/step-1e-9))

    def sharp(nu, end_panel, scale, wavelength, sensitive=False, coarsening=0, ratio=None, extra=0):
        if sensitive:
            raise NotImplementedError('Sheet and dielectric contacts have their own three-mesh study.')
        today = TODAY(nu, end_panel, scale, wavelength, sensitive, coarsening)
        return count(today, max(today, order_levels(degree, nu, end_panel, scale, wavelength)), end_panel)

    def junction(end_panel, wavelength, extra=0):
        today = JUNCTION(end_panel, wavelength)
        return count(today, max(today, order_levels(degree, .5, end_panel, end_panel, wavelength)), end_panel)
    return patch.multiple(geometry, _sharp_grading_levels=sharp, _junction_grading_levels=junction, JUNCTION_GRADING_RATIO=ratio)


# ---- solving and scoring ----

def load(shape):
    """(snapshot, material directory, units); ``body:NAME`` is one of the larger ones: kite, duct, glass or airfoil."""
    if shape == 'body:airfoil':
        return *load_geometry_snapshot(str(ROOT/'ghost_backend/airfoil.geo'), {}), 'inches'
    text = BODIES[shape[5:]] if shape.startswith('body:') else SHAPES[shape][0]
    return build_geometry_snapshot(*parse_geometry(text)), str(ROOT), 'meters'


def solve(shape, frequency, degree, density, rule, condition=False):
    """Complex fields (angle, VV/HH) and a small report."""
    snapshot, directory, units = load(shape)
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=density))
    options = dict(basis_order=degree, mesh_strategy='global', factorization='dense', assembly_threads=THREADS, blas_threads=THREADS,
                   rhs_compression='off', dense_residual_storage='memory')
    started = time.perf_counter()
    with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0'), execution_scope(options, limit_blas=True), compact_samples(), \
            installed(rule, degree):
        result = solve_monostatic_rcs_2d(snapshot, [frequency], ANGLES.tolist(), material_base_dir=directory,
                                         geometry_units=units, compute_condition_number=condition, strict_quality_gate=False)
    meta = result['metadata']
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']]).reshape(len(ANGLES), 2)
    return fields, dict(n=meta['dense_largest_system'], s=round(time.perf_counter()-started, 2), gate=meta['quality_gate']['passed'],
                        condition=meta.get('condition_est_max') if condition else None)


def score(fields, reference):
    """Largest error over the peak; largest dB error, over all angles and over those within 40 dB of the peak."""
    peak = abs(reference).max(0)
    error = (abs(fields-reference)/peak).max(0)
    decibels = abs(20*np.log10(np.maximum(abs(fields), 1e-300)/abs(reference)))
    strong = np.where(abs(reference) >= peak*.01, decibels, 0.)
    return dict(err=error.tolist(), dB=decibels.max(0).tolist(), dB40=strong.max(0).tolist())


def study(job):
    shape, frequency, meshes, rules, references, condition = job
    records, reference = [], None
    for degree, density, rule in references+[(d, n, r) for d, n in meshes for r in rules]:
        record = dict(shape=shape, f=frequency, degree=degree, density=density, rule=rule)
        try:
            fields, report = solve(shape, frequency, degree, density, rule, condition)
        except Exception as error:
            records.append(dict(record, failed='{}: {}'.format(type(error).__name__, str(error)[:200])))
            continue
        record.update(report)
        if reference is None:
            reference = fields
            record['reference'] = True
        else:
            record.update(score(fields, reference))
        records.append(record)
    return records


def table(records):
    done = [r for r in records if 'err' in r or r.get('reference')]
    for r in records:
        if 'failed' in r:
            print('FAILED', r)
    for shape, frequency in dict.fromkeys((r['shape'], r['f']) for r in done):
        part = [r for r in done if (r['shape'], r['f']) == (shape, frequency)]
        print('\n{} {:g} GHz: {}'.format(shape, frequency, SHAPES[shape][1] if shape in SHAPES else 'larger body'))
        for r in part:
            if r.get('reference'):
                print('  reference P{degree} @{density:g} {rule}, {n} unknowns'.format(**r)); continue
            print('  P{degree} @{density:<4g} {rule:<9} {n:>6} {s:>6.1f} s  err {0:.1e} {1:.1e}  dB40 {2:.4f} {3:.4f}  dB {4:.4f} {5:.4f}{6}'.format(
                *r['err'], *r['dB40'], *r['dB'], '' if r['gate'] else '  GATE', **r))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('shapes', nargs='*'); p.add_argument('--all', action='store_true')
    p.add_argument('--frequencies', type=float, nargs='+', default=[1.])
    p.add_argument('--meshes', nargs='+', default=['1,20', '2,5', '3,4'])
    p.add_argument('--rules', nargs='+', default=['today', 'now', 'plus1:0.2'])
    p.add_argument('--references', nargs='+', default=['3,12,deep', '2,24,deep'])
    p.add_argument('--condition', action='store_true')
    p.add_argument('--processes', type=int, default=4)
    p.add_argument('--results', type=Path); p.add_argument('--table', type=Path)
    a = p.parse_args()
    if a.table:
        return table([json.loads(l) for l in a.table.read_text().splitlines()])

    def mesh(text):
        parts = text.split(',')
        return (int(parts[0]), float(parts[1]), *parts[2:])
    jobs = [(s, f, [mesh(m) for m in a.meshes], a.rules, [mesh(m) for m in a.references], a.condition)
            for f in a.frequencies for s in (SHAPES if a.all else a.shapes)]
    records = []
    with ProcessPoolExecutor(a.processes) as pool:
        for part in pool.map(study, jobs):
            records += part
            if a.results:
                with a.results.open('a') as out:
                    out.writelines(json.dumps(r)+'\n' for r in part)
    table(records)


if __name__ == '__main__':
    main()
