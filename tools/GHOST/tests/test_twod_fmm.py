"""The FMM of the 2-D solver (ghost_backend/fmm): its operator, its checks, and when another operator takes over.

    python -m unittest tests.test_twod_fmm      # from the GHOST folder
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gc
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import warnings
import weakref

import numpy as np
import scipy.linalg as la
from scipy.special import hankel2, jv

from ghost_backend.compressed import hmatrix, runtime
from ghost_backend.execution import cpu, policy
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.execution.options import execution_scope, integrity_tile_retry
from ghost_backend.fmm import assembly, forecast, inverse, integrity, libraries, media, nearfield, passes, tree
from ghost_backend.fmm.expansions import Expansions
from ghost_backend.fmm.factor import FMMFactor
from ghost_backend.fmm.inverse import Skeleton
from ghost_backend.fmm.nearfield import Quadrature
from ghost_backend.fmm.operator import FMMOperator
from ghost_backend.fmm.toeplitz import Row, Toeplitz
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.twod import solver
from ghost_backend.twod.formulations.combined_regions import couplings

ROOT = Path(__file__).resolve().parents[1]
METAL, TAPER, GLASS = '2 -20 0 0 0', '10 cosine 5 0 400 60\n', '1 3.0 -0.03 1 0\n'
WAVE = np.linspace(-1., 1., 81)
BENT = np.column_stack((WAVE, .15*np.cos(2*WAVE)))
BLOCK = np.array([(-.3, -.3), (-.3, .3), (.3, .3), (.3, -.3)])


def kite(scale=1.):
    t = np.pi-2*np.pi*np.arange(900)/900
    return scale*np.column_stack((np.cos(t)+.65*np.cos(2*t)-.65, 1.5*np.sin(t)))


def duct(length=2., width=.6, wall=.06):
    """An open-ended rectangular duct as one closed outline."""
    outer, inner = width/2+wall, width/2
    return np.array([(0, -outer), (0, outer), (length, outer), (length, inner), (wall, inner),
                     (wall, -inner), (length, -inner), (length, -outer)], float)


# name -> (parts as (properties, points, closed), impedances, dielectrics), in meters
SCENES = {
    'kite': ([(METAL, kite(), True)], '', ''),
    'duct': ([(METAL, duct(), True)], '', ''),
    'glass': ([('3 -20 0 1 0', kite(.6), True)], '', GLASS),
    'coated': ([('3 -20 0 1 0', 1.1*BLOCK, True), ('4 -20 0 1 0', BLOCK, True)], '', '1 4.0 -0.4 1.5 -0.3\n'),
    'knife': ([(METAL, np.array([(-1., 0.), (0., .05), (1., 0.), (0., -.05)]), True)], '', ''),
    'tapered card': ([('1 -20 10 0 0', BENT, False)], TAPER, ''),
    'tapered body': ([(METAL, BLOCK[:3], False), ('2 -20 10 0 0', BLOCK[[2, 3, 0]], False)], TAPER, ''),
    'open metal': ([(METAL, BENT, False)], '', ''),
    'open impedance': ([('2 -20 10 0 0', BENT, False)], TAPER, ''),
    'card and metal': ([(METAL, duct(1., .4, .1), True), ('1 -20 10 0 0', BENT+[1., 1.], False)], TAPER, ''),
    'card on glass': ([('3 -20 0 1 0', BLOCK, True), ('1 -20 10 0 0', [(.3, .3), (1.3, .5)], False)], TAPER, GLASS),
    # The mesh ends in elements of 5 nm where the card meets a dense body.
    'dense bridge': ([('3 64 0 1 0', [(-.12, -.022), (-.12, .032), (-.045, .032), (-.045, 0.), (-.045, -.022)], True),
                      ('3 64 0 2 0', [(.055, -.025), (.055, 0.), (.055, .028), (.115, .028), (.115, -.025)], True),
                      ('1 128 10 0 0', [(-.045, 0.), (.055, 0.)], False)],
                     '10 constant 120 -35 0 0\n', '1 40 0 1 0\n2 2.2 -0.18 1.1 -0.015\n'),
    'film': ([('1 -20 10 0 0', BENT, False)], '10 thin_dielectric 0.002 1\n', GLASS),
}


def beside(gap, shift=.013, tilt=0.):
    """Two metal plates of 1 m with ``gap`` between them, one of them shifted along the other or tilted by ``tilt``."""
    plate = np.array([(0., 0.), (0., .1), (1., .1), (1., 0.)])
    return [(METAL, plate, True), (METAL, plate+[shift, .1+gap]+tilt*plate[:, :1]*[0., 1.], True)], '', ''


def painted(thickness):
    """A metal block of 0.6 m with lossy paint."""
    return [('3 -20 0 1 0', BLOCK+thickness*np.sign(BLOCK), True), ('4 -20 0 1 0', BLOCK, True)], '', '1 4.0 -0.4 1.5 -0.3\n'


def cylinders(radius, gap, properties=METAL, media='', count=2):
    """Equal cylinders in a row, ``gap`` radii apart."""
    t = np.pi/2-2*np.pi*np.arange(96)/96
    ring = radius*np.column_stack((np.cos(t), np.sin(t)))
    return [(properties, ring+[i*(2+gap)*radius, 0.], True) for i in range(count)], '', media


def geometry(name):
    parts, impedances, dielectrics = SCENES[name]
    lines = ['Title: '+name]
    for i, (properties, points, closed) in enumerate(parts):
        points = np.asarray(points, float)
        ends = np.roll(points, -1, axis=0) if closed else points[1:]
        lines += ['Segment: part{} {}'.format(i, properties.split()[0]), 'properties: '+properties]
        lines += [' '.join('{:.15g}'.format(v) for v in (*a, *b)) for a, b in zip(points, ends)]
    return build_geometry_snapshot(*parse_geometry('\n'.join(
        lines+['IBCS_Resistances:', impedances, 'Dielectrics:', dielectrics, ''])))


def noise(rng, *shape):
    return rng.standard_normal(shape)+1j*rng.standard_normal(shape)


def error(value, exact):
    return abs(value-exact).max()/abs(exact).max()


@contextmanager
def scope(degree=1, leaf=60, **options):
    """Settings of a Compressed solve that uses the FMM for any size, with clusters small enough to interact."""
    settings = dict(basis_order=degree, mesh_strategy='global', factorization='compressed', assembly_threads=4,
                    blas_threads=4, angle_batch_size=256, rhs_compression='off', **options)
    with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='1'), patch.object(tree, 'LEAF', leaf), \
            execution_scope(settings, limit_blas=True), cpu._STATE.override(cpu.CPUState(kernel_only=True)):
        yield


class System:
    """The equations of one polarization: GHOST's coefficient oracle, the unknowns' places and the incident fields."""
    class Captured(Exception):
        pass

    def __init__(self, name, frequency, polarization, density=None, coarsening=None):
        from ghost_backend.execution.options import option
        snapshot, found = geometry(name), {}
        density = density or (20 if option('basis_order', 1) == 1 else 6)
        snapshot = (dict(snapshot, _2d_hp_coarsening=float(coarsening), _2d_hp_refinements={}) if coarsening else
                    specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=density)))

        class Stub:
            compressed_operator, reserved_partner_bytes, evidence = True, 0, {}

            def __len__(self):
                return found['oracle'].n

        def intercept(oracle, xy):
            found.update(oracle=oracle, xy=xy)
            return Stub(), None

        def stop(mesh, matrix, k0, angles, rhs_builder, *a, **k):
            found['rhs'] = rhs_builder
            raise self.Captured()
        with patch.object(runtime, 'hierarchical', intercept), patch.object(solver, '_solve_fields', stop):
            try:
                solver.solve_monostatic_rcs_2d_single_polarization(snapshot, [frequency], [0.], polarization,
                    material_base_dir=str(ROOT), geometry_units='meters', max_panels=200000)
            except self.Captured:
                pass
        self.oracle, self.xy, self.n = found['oracle'], found['xy'], found['oracle'].n
        self.rhs = lambda angles: np.asarray(found['rhs'](np.asarray(angles, float)))
        self.radius = hmatrix.support_radius(self.oracle.mesh, self.xy)

    def matrix(self):
        """Every coefficient, from GHOST's oracle."""
        result, blocks = np.empty((self.n, self.n), complex), np.array_split(np.arange(self.n), -(-self.n//512))

        def fill(pair):
            result[np.ix_(*pair)] = media.exact(self.oracle, *pair)[0]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(fill, [(r, c) for c in blocks for r in blocks]))
        return result

    def operator(self):
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            found, reason = runtime.hierarchical(self.oracle, self.xy)
        assert isinstance(found, FMMOperator), reason
        return found


def sweep(name='kite', frequency=.8, factorization='compressed', degree=1, density=None, count=40, leaf=60, condition=False, **options):
    """(metadata, fields by angle and polarization, warnings about a change of the operator)"""
    snapshot = specified_mesh_snapshot(geometry(name), dict(panels_per_wavelength=density or (20 if degree == 1 else 7)))
    options = dict(dict(basis_order=degree, mesh_strategy='global', factorization=factorization, assembly_threads=4,
                        blas_threads=4, dense_residual_storage='memory'), **options)
    with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='1'), patch.object(tree, 'LEAF', leaf), \
            execution_scope(options, limit_blas=True), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result = solver.solve_monostatic_rcs_2d(snapshot, [frequency], (np.arange(count)*360./count).tolist(),
                                                material_base_dir=str(ROOT), geometry_units='meters', compute_condition_number=condition)
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']]).reshape(count, -1)
    return result['metadata'], fields, [str(w.message) for w in caught if 'from the FMM' in str(w.message)]


class Parts(unittest.TestCase):
    def test_translations_agree_with_their_matrix(self):
        rng = np.random.default_rng(0)
        for rows, cols in ((7, 7), (31, 18), (18, 31)):
            g, left, right = noise(rng, rows+cols-1), rng.random(rows)+.1, rng.random(cols)+.1
            matrix = np.array([[left[j]*g[i-j+rows-1]*right[i] for i in range(cols)] for j in range(rows)])
            for spectral in (False, True):
                np.testing.assert_allclose(Toeplitz(g, rows, cols, left, right, spectral).dense(), matrix, atol=1e-12)

    def test_translations_that_share_transforms(self):
        # Two groups of clusters, of which each source meets several targets, 37 angles in uneven slices.
        rng, blocks, x_rows, y_rows = np.random.default_rng(4), [], 0, 0
        matrix = np.zeros((400, 400), complex)
        for group, (rows, cols) in enumerate((((31, 40, 25), (40, 33)), ((9, 12), (12, 12, 5)))):
            left, right = [rng.random(n)+.1 for n in rows], [rng.random(n)+.1 for n in cols]
            tops, starts = y_rows+np.r_[0, np.cumsum(rows)], x_rows+np.r_[0, np.cumsum(cols)]
            y_rows, x_rows = int(tops[-1]), int(starts[-1])
            for a, i in enumerate(rows):
                for b, j in enumerate(cols):
                    if (a+b) % 3 < 2:
                        t = Toeplitz(noise(rng, i+j-1), i, j, left[a], right[b], True, True)
                        blocks.append((group, t, 0, int(starts[b]), 1, int(tops[a])))
                        matrix[tops[a]:tops[a]+i, starts[b]:starts[b]+j] = t.dense()
        matrix, stored = matrix[:y_rows, :x_rows], {}
        for transposed in (False, True):
            wanted = matrix.T if transposed else matrix
            program = passes.Program()
            ends = [(g, t, s, column, d, row) if not transposed else (g, t, s, row, d, column) for g, t, s, column, d, row in blocks]
            rounds, spectra, own = program.translations(ends, transposed, stored, 2, 3)
            for forward, tasks in rounds:
                program.add(forward)
                program.add_by_target([], tasks)
            x = noise(rng, wanted.shape[1], 37)
            y = np.zeros((len(wanted), 37), complex)
            program.finish().run(tree.Pool(3), [x, y, np.empty((spectra, 37), complex)], own)
            self.assertLess(error(y, wanted @ x), 1e-14)
        self.assertEqual(len(stored), len(blocks))

    def test_checksums_and_sizes(self):
        rng = np.random.default_rng(6)
        words = rng.integers(0, 256, 1003).astype('u1')
        found = {passes.digest(words)}
        for i in range(len(words)):
            words[i] ^= 1; found.add(passes.digest(words)); words[i] ^= 1
        self.assertEqual(len(found), len(words)+1)
        large = rng.random((40, 50))
        self.assertEqual(integrity.crc(large.T), integrity.crc(large.copy()))
        pool, (row, column) = tree.Pool(3), rng.random((2, 200))+.1
        x, r = noise(rng, 2, 200, 7)
        exact = [abs(x).max(0), (abs(x)*column[:, None]).max(0), abs(r).max(0), (abs(r)/row[:, None]).max(0)]
        np.testing.assert_allclose(passes.sizes(pool, x, r, row, column), exact, rtol=1e-14)
        r[3, 2] = np.nan            # a broken product must not look small
        self.assertTrue(np.isnan(passes.sizes(pool, x, r, row, column)[2:, 2]).all())


class Operators(unittest.TestCase):
    """The operator against GHOST's own coefficients, for every formulation and element order."""
    def test_products_and_inverse(self):
        rng = np.random.default_rng(5)
        # GHOST's own quadrature sets the wider limits: against a finer rule, the compiled one stays below 5e-14.
        for name, frequency, polarization, degree, limit in (('kite', .8, 'TE', 1, 2e-13), ('glass', .5, 'TM', 1, 2e-13),
                ('coated', .7, 'TM', 1, 2e-13), ('duct', .7, 'TE', 2, 2e-10), ('duct', .5, 'TM', 3, 2e-10)):
            with self.subTest(name=name, degree=degree), scope(degree):
                system = System(name, frequency, polarization)
                f, a = system.operator(), system.matrix()
                self.assertTrue(f.m2l)
                ordered = a[np.ix_(f.order, f.order)]
                for k, ranges, block in f.near:
                    exact = np.concatenate([ordered[f.tree.start[k]:f.tree.stop[k], s:e] for s, e in ranges], axis=1)
                    self.assertLess((abs(block-exact).max(1)/abs(exact).max(1)).max(), limit)
                x = noise(rng, f.n, 5)
                self.assertLess(error(f @ x, a @ x), max(1e-11, limit))
                self.assertLess(error(f @ x[:, 0], a @ x[:, 0]), max(1e-11, limit))
                self.assertLess(error(f.adjoint(x), a.conj().T @ x), max(1e-11, limit))
                row, errors = f.scales().row[:, None], []
                for tolerance in (1e-6, 1e-10):
                    approximate = Skeleton(f, tolerance)
                    errors.append(la.norm((f @ approximate(x*row)-x*row)/row)/la.norm(x))
                    # <A^-1 b, y> = <b, A^-H y> holds exactly for the pair, however loose the inverse.
                    y = noise(rng, f.n, 5)
                    self.assertLess(abs(np.vdot(y, approximate(x))-np.vdot(approximate.adjoint(y), x)),
                                    1e-10*la.norm(y)*la.norm(approximate(x)))
                self.assertLess(errors[0], 1e-2)
                self.assertLess(errors[1], 1e-6)

    def test_every_formulation(self):
        # Limits are GHOST's own accuracy for the element order. Films take linear elements only.
        for name, polarizations, degrees in (
                ('tapered card', 'TE TM', (1, 3)), ('open impedance', 'TM', (1, 2)), ('open metal', 'TM', (3,)),
                ('card and metal', 'TE TM', (1, 2)), ('card on glass', 'TE TM', (1, 2)), ('film', 'TM', (1,)),
                ('tapered body', 'TE TM', (1, 3)), ('coated', 'TE', (2,))):
            for degree in degrees:
                for polarization in polarizations.split():
                    with self.subTest(name=name, degree=degree, polarization=polarization), scope(degree, 40):
                        system = System(name, 1., polarization)
                        f, a, x = system.operator(), system.matrix(), np.eye(system.n, dtype=complex)
                        self.assertTrue(f.m2l)
                        scales, limit = f.scales(), 1e-12 if degree == 1 else 2e-10
                        size = scales.row[:, None]*scales.column*scales.scaled_norm
                        self.assertLess((abs(f @ x-a)/size).sum(1).max(), limit)
                        self.assertLess((abs(f.adjoint(x).conj().T-a)/size).sum(1).max(), limit)

    def test_dropped_columns_change_no_solution(self):
        for name in ('tapered card', 'card on glass'):
            with self.subTest(name), scope():
                system = System(name, .5, 'TE')
                rows, fixed = np.arange(system.n), media.pinned(system.oracle)
                self.assertTrue(len(fixed))
                whole, less = system.oracle.get(rows, rows), system.matrix()
                self.assertTrue((whole[:, fixed] != less[:, fixed]).any())
                b = system.rhs(np.arange(0., 360., 30.))
                x = la.solve(whole, b)
                self.assertLess(error(la.solve(less, b), x), 1e-10)
                self.assertEqual(abs(x[fixed]).max(), 0.)

    def test_long_elements_of_the_automatic_mode(self):
        # Up to |k| L = 3. Two in line reach |k| r = 6, beyond the switch between series and table.
        for name, frequency, degree in (('duct', 4., 2), ('duct', 2., 3), ('card on glass', 2., 3), ('coated', 2., 2)):
            with self.subTest(name=name), patch.dict(os.environ), scope(degree):
                with execution_scope(dict(basis_order=degree, mesh_strategy='local', factorization='compressed',
                                          assembly_threads=4, blas_threads=4)):
                    system = System(name, frequency, 'TE', coarsening=8)
                f = system.operator()
                self.assertGreater(max(abs(m.k) for m in f.media)*max(e.length for e in system.oracle.mesh.elements), 2.4)
                self.assertLess(f.near_error, .1*integrity.NEAR_LIMIT)


class NearlyTouching(unittest.TestCase):
    """Hairline gaps and thin paint, with elements up to 10,000 times as long as the gap."""
    def scenes(self):
        for gap in (1e-3, 1e-5, 3e-6):
            yield 'gap {:g} m'.format(gap), beside(gap)
        yield 'tilted', beside(2e-6, tilt=1e-3)
        yield 'paint of 10 micrometers', painted(1e-5)

    def test_both_evaluations_agree(self):
        for name, scene in self.scenes():
            for degree, polarization in ((1, 'TE'), (3, 'TM')):
                with self.subTest(name=name, degree=degree), patch.dict(SCENES, now=scene), scope(degree):
                    f = System('now', 1., polarization).operator()
                    self.assertLess(f.near_error, .1*integrity.NEAR_LIMIT)

    def test_the_time_does_not_follow_the_gap(self):
        seconds = []
        for gap in (1e-2, 3e-6):            # parts as short as the gap took 100 times as long for the second
            with patch.dict(SCENES, now=beside(gap)), scope():
                system = System('now', 1., 'TE')
                seconds.append(min(system.operator().near_seconds for _ in range(2)))
        self.assertLess(seconds[1], 8*seconds[0]+.5)

    def test_sweeps_agree_with_dense(self):
        for name, scene in [*self.scenes()][2::2]:
            with self.subTest(name=name), patch.dict(SCENES, now=scene):
                _, wanted, _ = sweep('now', .8, 'dense')
                meta, fields, switched = sweep('now', .8)
                self.assertEqual((meta['quality_gate']['passed'], meta['linear_backend'], switched), (True, 'cpu_fmm', []))
                self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-8)

    def test_a_wrong_weight_is_found(self):
        def weights(rules=nearfield._rules):
            x, w, y, v = (a.copy() for a in rules())
            w[16, 3] *= 1+1e-6              # the rule of elements side by side, and of hardly any others here
            return x, w, y, v
        with patch.dict(SCENES, now=beside(1e-5)), scope():
            system = System('now', 1., 'TE')
            self.assertIsNone(assembly.build(system.oracle, system.xy)[1])
            with patch.object(nearfield, '_rules', weights):
                self.assertIn('second evaluation', assembly.build(system.oracle, system.xy)[1])


class SeveralBodies(unittest.TestCase):
    """Round bodies side by side: half a cylinder has as large a circle around it as the whole one."""
    def test_the_smallest_circle(self):
        rng = np.random.default_rng(3)
        t = np.linspace(0., np.pi, 200)
        half = np.column_stack((np.cos(t), np.sin(t)))
        for points, center in ((half, (0., 0.)), (half[:101], (.5, .5)), (np.outer(t, (1., 2.)), (np.pi/2, np.pi)), (half[:1], half[0]),
                               (np.repeat(half[:1], 9, 0), half[0]), (np.array([(0., 0.), (4., 0.), (2., 2.), (2., .1)]), (2., 0.))):
            np.testing.assert_allclose(tree.center_of(points[rng.permutation(len(points))]*3e-4+7.)/3e-4-7./3e-4, center, atol=5e-3)
        for _ in range(50):                     # of any part: the radius and the shift of the center fit into the circle of the whole
            points = rng.standard_normal((60, 2))*rng.random(2)
            size = lambda x: np.linalg.norm(x-tree.center_of(x), axis=1).max()
            part = points[points @ rng.standard_normal(2) > .1]
            if len(part):
                shift = np.linalg.norm(tree.center_of(part)-tree.center_of(points))
                self.assertLess(np.hypot(size(part), shift), 1.003*size(points))

    def test_the_far_field_alone(self):
        """Points take the place of elements, and every translation is compared with the Green function."""
        t = np.arange(600)*2*np.pi/600
        ring = np.column_stack((np.cos(t), np.sin(t)))
        for size, gap, loss in ((.7, .89, 0.), (1.3, 1.08, 0.), (31., .84, 0.), (18.4, .93, 0.), (60., 1.3, 0.), (6.6, .86, .4)):
            with self.subTest(wavelengths=size, gap=gap, loss=loss):
                k = 2*np.pi*size/(4+gap)*(1-1j*loss)
                xy = np.concatenate((ring, ring+[2+gap, 0.]))
                found, _ = tree.tree_of(xy, np.full(len(xy), np.pi/600))
                points, far = xy[found.order], Expansions(found, [k])
                kept, maps = ({}, {}), ({}, {})
                for side in (0, 1):
                    transfer = {}
                    for c, e in far.states[0][side].items():
                        if found.left[c] < 0:
                            kept[side][c] = e
                            d, n = points[found.start[c]:found.stop[c]]-found.center[c], np.arange(-e.p, e.p+1)[:, None]
                            modes = jv(n, (k if loss else k.real)*np.hypot(*d.T))*np.exp((-1j if side else 1j)*n*np.arctan2(d[:, 1], d[:, 0]))
                            maps[side][c] = modes/e.scale[:, None]
                    far.merges(0, side, kept[side], transfer, lambda block: block)
                    for c in far.clusters:
                        if c in transfer:
                            maps[side][c] = np.concatenate([self.product(part, maps[side][q]) for part, q in zip(
                                transfer[c].parts, (found.left[c], found.right[c]))], axis=1)
                pairs = list(found.far.items())
                for (a, partners), row in zip(pairs, far.translations(0, kept, pairs)):
                    for b, part in zip(partners, row.parts):
                        x, y = points[found.start[a]:found.stop[a]], points[found.start[b]:found.stop[b]]
                        exact = .25j*hankel2(0, k*np.linalg.norm(x[:, None]-y, axis=2))
                        self.assertLess(abs(maps[0][a].T @ self.product(part, maps[1][b])-exact).max(), 1e-12*max(abs(exact).max(), .01))

    @staticmethod
    def product(block, x):
        n = sum(block.shape)-1
        return block.received(block.radiated(x.astype(complex), n), n) if block.spectral else block.dense() @ x

    def test_operators(self):
        for scene in (cylinders(.6, 1.3), cylinders(.6, .9), cylinders(.3, 1.1, '3 -20 0 1 0', GLASS), cylinders(.3, 1., count=3)):
            with patch.dict(SCENES, now=scene), scope(2):
                f = System('now', 1., 'TE').operator()          # any failure of its checks would be a warning
                record = f.comparison
                self.assertLess(max(record['row_error'], record['row_error_scaled']), .1*integrity.SUM_LIMIT)

    def test_sweeps_agree_with_dense(self):
        with patch.dict(SCENES, now=cylinders(.6, 1.3)):
            _, wanted, _ = sweep('now', 1., 'dense', degree=2)
            meta, fields, switched = sweep('now', 1., degree=2)
        self.assertEqual((meta['quality_gate']['passed'], meta['linear_backend'], switched), (True, 'cpu_fmm', []))
        self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-9)


class Exact:
    """An oracle that looks coefficients up, so that a comparison takes milliseconds."""
    def __init__(self, system):
        self.values, self.mesh, self.infos, self.kind = system.matrix(), system.oracle.mesh, None, None
        self.__class__ = type('Exact', (Exact,), {})

    def get_with_error(self, rows, columns):
        return self.values[np.ix_(rows, columns)], None


@contextmanager
def nudged(array, place):
    """The smallest possible change of one value, for the length of a ``with`` block."""
    before = array[place].copy()
    array[place] = np.nextafter(before.real, np.inf) if array.dtype.kind in 'fc' else before+1
    try:
        yield
    finally:
        array[place] = before


def coefficients(f, kind):
    """Every array of one kind that holds coefficients."""
    table = {'near': [b for _, _, b in f.near], 'source map': [t[3] for t in f.up], 'test map': [t[3] for t in f.down],
             'translation': [t[3] for t in f.m2l]}[kind]
    parts = [p for b in table for p in (b.parts if isinstance(b, Row) else [b])]
    return [p.g if isinstance(p, Toeplitz) else p for p in parts]


class SelfCheck(unittest.TestCase):
    """integrity.py on operators that are intact, built wrong, or changed later."""
    @classmethod
    def setUpClass(cls):
        cls.built = []
        with scope():
            for system in (System('kite', .8, 'TE'), System('coated', .7, 'TM')):       # one medium, and two
                cls.built.append((system.operator(), Exact(system)))

    @classmethod
    def tearDownClass(cls):
        del cls.built

    def cases(self):
        for f, exact in self.built:
            with self.subTest(unknowns=f.n), scope():
                yield f, exact

    @staticmethod
    def true_error(f, exact):
        """Largest row error over the norm, from every coefficient."""
        difference, size, scales = abs(f @ np.eye(f.n, dtype=complex)-exact.values), abs(exact.values), f.scales()
        weight = 1/scales.column/scales.row[:, None]
        return max(difference.sum(1).max()/size.sum(1).max(), (difference*weight).sum(1).max()/(size*weight).sum(1).max())

    @staticmethod
    def as_new(f):
        """Forget the compiled products, which hold spectra of the blocks as they were."""
        f.programs.clear()
        f.spectra.clear()

    def compare(self, f, exact, seed, **options):
        with patch.object(integrity, 'special', lambda *a: np.empty(0, int)):
            integrity.compare([f], exact, seed, **options)
        return f.comparison

    def test_intact_operators_pass_whatever_is_drawn(self):
        for f, exact in self.cases():
            for seed in range(20):
                record = self.compare(f, exact, seed)
                self.assertLess(max(record['row_error'], record['row_error_scaled']), .01*integrity.SUM_LIMIT)
                self.assertLess(max(record['row_noise'], record['row_noise_scaled']), .1*integrity.SQUARE_LIMIT)
            f.seal.verify('in this test')

    def test_every_stored_block_is_compared(self):
        for f, exact in self.cases():
            missed = total = 0
            for kind in ('near', 'source map', 'test map', 'translation'):
                for i, block in enumerate(coefficients(f, kind)):
                    intact, total = block.copy(), total+1
                    block *= 1.001
                    self.as_new(f)
                    if integrity.acceptable(self.compare(f, exact, i, enforce=False)):
                        # Only blocks that hardly contribute may pass, such as maps that no translation
                        # uses because the coating absorbs the waves.
                        self.assertNotEqual(kind, 'near')
                        self.assertLess(self.true_error(f, exact), .1*integrity.SUM_LIMIT, '{} {}'.format(kind, i))
                        missed += 1
                    block[...] = intact
            self.as_new(f)
            self.assertLessEqual(missed, 0 if len(f.media) == 1 else .15*total)

    def test_sheets_pass_although_the_oracle_is_less_exact_there(self):
        for degree, density in ((2, 4), (3, 6)):
            with self.subTest(degree=degree), scope(degree):
                system = System('tapered card', 3., 'TE', density=density)
                f = system.operator()
                worst = 0.
                for seed in range(10):
                    integrity.compare([f], system.oracle, seed)
                    worst = max(worst, f.comparison['row_noise'], f.comparison['row_noise_scaled'])
                self.assertGreater(worst, .3*integrity.CURVED[1])           # so this is about the worst case
                for i, block in enumerate(coefficients(f, 'near')):
                    intact = block.copy()
                    block *= 1.000001
                    self.as_new(f)
                    with self.assertRaises(np.linalg.LinAlgError):
                        integrity.compare([f], system.oracle, i)
                    block[...] = intact

    def test_sheets_far_from_the_origin_pass(self):
        # Where elements of 800 nm end the sheet, rounded coordinates change the coefficients by more than SQUARE_LIMIT.
        moved = [('1 -20 10 0 0', BENT+[10., 0.], False)], TAPER, ''
        with patch.dict(SCENES, moved=moved), scope():
            system = System('moved', 20., 'TE')
            f = system.operator()
            for seed in range(20):
                integrity.compare([f], system.oracle, seed)
            self.assertLess(len(media.special(system.oracle, system.xy, loose=True)), .01*f.n)

    def test_a_sheet_of_1400_wavelengths_passes(self):
        # GHOST's rounding between distant places adds up to 1e-11 of the norm over its 27,447 unknowns.
        with scope(leaf=tree.LEAF):
            record = System('tapered card', 200., 'TE').operator().comparison
        self.assertLess(max(record['row_error'], record['row_error_scaled']), .3*integrity.SUM_LIMIT)
        self.assertLess(max(record['row_noise'], record['row_noise_scaled']), .3*integrity.SQUARE_LIMIT)

    def test_coefficients_of_sheets_are_exact(self):
        """Those between two nodes inside one element, as an integral over their distance with exact functions."""
        x, w = np.polynomial.legendre.leggauss(16)
        x, w = (x+1)/2, w/2
        cuts = np.append(0., .5**np.arange(40.)[::-1])              # finer toward the logarithm at 0
        u, weights = ((cuts[:-1, None]+np.diff(cuts)[:, None]*x).ravel(), (np.diff(cuts)[:, None]*w).ravel())
        for degree, density in ((2, 4), (3, 6)):
            with self.subTest(degree=degree), scope(degree):
                system = System('tapered card', 3., 'TE', density=density)
                f, k = system.operator(), 2*np.pi*3e9/299792458
                xy = np.array([node.xy for node in system.oracle.mesh.nodes], float)
                for element in system.oracle.mesh.elements[::7]:
                    nodes = np.array(element.node_ids)
                    length = np.linalg.norm(xy[nodes[1]]-xy[nodes[0]])
                    place = np.round(degree*np.linalg.norm(xy[nodes]-xy[nodes[0]], axis=1)/length)/degree
                    inside = [a for a in range(degree+1) if 0 < place[a] < 1]
                    shapes = {a: np.poly1d(np.delete(place, a), r=True) for a in inside}
                    shapes = {a: p/p(place[a]) for a, p in shapes.items()}
                    t = (1-u)[:, None]*x                            # and t+u, on the same element
                    for a in inside:
                        for b in inside:
                            p, q, dp, dq = shapes[a], shapes[b], shapes[a].deriv(), shapes[b].deriv()
                            both = sum(k*k*p(s)*q(r)-dp(s)*dq(r)/length**2 for s, r in ((t, t+u[:, None]), (t+u[:, None], t)))
                            wanted = -length**2*np.sum(weights*.25j*hankel2(0, k*length*u)*(1-u)*(both @ w))
                            wanted -= system.oracle.weighted[nodes[a], nodes[b]]
                            unit = np.zeros(f.n, complex)
                            unit[nodes[b]] = 1.
                            self.assertLess(abs((f @ unit)[nodes[a]]-wanted), 1e-12*f.scales().norm)

    def test_a_value_that_is_not_finite_is_refused(self):
        for f, exact in self.cases():
            block = coefficients(f, 'near')[3]
            before, block[2, 1] = block[2, 1], np.nan
            f._scales = None                       # as in a new operator
            try:
                with self.assertRaises(np.linalg.LinAlgError):
                    self.compare(f, exact, 0)
            finally:
                block[2, 1], f._scales = before, None

    def test_any_later_change_breaks_the_seal(self):
        for f, _ in self.cases():
            f @ np.ones((f.n, 2), complex)
            f.adjoint(np.ones((f.n, 2), complex))
            arrays = [a for name, _, found in f.seal._parts() for a in found if a.size and not name.startswith('compiled')]
            self.assertGreater(len(arrays), 100)
            self.assertEqual(len(f.programs), 2)
            for program in f.programs.values():         # their own copies, and their list of operations
                self.assertTrue(program.copies)
                arrays += [*program.copies, program.ops['source_row']]
            rng = np.random.default_rng(3)
            for a in arrays:
                with nudged(a, np.unravel_index(rng.integers(a.size), a.shape)), self.assertRaises(OperatorIntegrityError):
                    f.seal.verify('in this test')
            f.seal.verify('in this test')

    def test_every_near_coefficient_is_evaluated_twice(self):
        rng = np.random.default_rng(9)
        for name, frequency, polarization, degree in (('kite', .8, 'TE', 1), ('glass', .5, 'TM', 1), ('duct', .5, 'TE', 3),
                                                      ('coated', .6, 'TM', 2), ('knife', 1., 'TE', 2)):
            with self.subTest(name=name, degree=degree), scope(degree):
                system = System(name, frequency, polarization)
                f = system.operator()

                def check():
                    f._scales = None                    # as in a new operator
                    integrity.recheck([f], Quadrature(system.oracle, f.tree, second=True), f.pool)
                check()
                self.assertLess(f.near_error, .1*integrity.NEAR_LIMIT)
                scales = f.scales()
                row, column = scales.row[f.order], scales.column[f.order]
                for trial in range(12):
                    k, ranges, block = f.near[rng.integers(len(f.near))]
                    i, j = (int(rng.integers(n)) for n in block.shape)
                    size = row[f.tree.start[k]+i]*column[np.concatenate([np.arange(s, e) for s, e in ranges])[j]]
                    before = block[i, j]
                    # From one part in 1e10 of its row and column, up to a value that is not finite.
                    block[i, j] = np.nan if trial == 11 else before+size*10.**-(trial % 11)
                    with self.assertRaisesRegex(np.linalg.LinAlgError, 'second evaluation'):
                        check()
                    block[i, j] = before
                check()

    def test_a_missing_part_at_one_joint_is_found(self):
        # Without the double layer's end terms, the operator is wrong only in the rows where metal meets the impedance.
        regional = media._regional_media
        with scope(2, 40):
            system = System('tapered body', 1., 'TE')
            self.assertTrue(len(media.special(system.oracle, system.xy)))
            self.assertIsNone(assembly.build(system.oracle, system.xy)[1])
            with patch.object(media, '_regional_media', lambda oracle: regional(oracle)[:1]):
                for _ in range(5):
                    self.assertIn('LinAlgError', assembly.build(system.oracle, system.xy)[1])

    def test_tiny_elements_at_a_joint_are_no_reason_to_refuse(self):
        # GHOST's own coefficients are off by 1e-10 there, more than the check allows elsewhere.
        with scope(leaf=90):
            system = System('dense bridge', 1., 'TM', density=60)
            for _ in range(2):
                self.assertLess(system.operator().near_error, .1*integrity.NEAR_LIMIT)

    def test_a_wrong_rule_does_not_pass_both_evaluations(self):
        rules, table = nearfield._rules, nearfield._medium

        def weights():
            x, w, y, v = (a.copy() for a in rules())
            w[2:, 1] *= 1+1e-6
            return x, w, y, v

        def series(k, reach, **options):
            record, values = table(k, reach, **options)
            record['b'] *= 1+1e-6
            return record, values
        with scope():
            system = System('kite', .8, 'TE')
            for name, wrong in (('_rules', weights), ('_medium', series)):
                with self.subTest(name), patch.object(nearfield, name, wrong):
                    self.assertIn('LinAlgError', assembly.build(system.oracle, system.xy)[1])

    def test_an_operator_is_freed_with_its_last_use(self):
        gc.disable()
        try:
            with scope():
                f = System('kite', .5, 'TM').operator()
                f @ np.ones(f.n, complex)
                alive = weakref.ref(f)
                del f
                self.assertIsNone(alive())
        finally:
            gc.enable()

    def test_a_damaged_operator_is_replaced_or_stops_the_sweep(self):
        _, wanted, _ = sweep(factorization='dense')
        struck, begin, solve = [], FMMFactor.__init__, FMMFactor.solve

        def strike(operator, whole=False, sampled=False):
            """Change the largest coefficient of a row, one that the check on exact rows sees or not."""
            if struck:
                return
            t = operator.tree
            for leaf, _, block in operator.near:
                rows = np.isin(t.order[t.start[leaf]:t.stop[leaf]], operator.sample if operator.sample is not None else [])
                if whole or np.any(rows == sampled):
                    row = int(np.argmax(rows == sampled))
                    block[() if whole else (row, abs(block[row]).argmax())] *= 1.001
                    return struck.append(True)

        def assembled(oracle, xy):
            f = original(oracle, xy)
            strike(f, whole=True)
            integrity.compare([f], oracle)
            return f

        def factored(factor, operator, *a, **k):
            strike(operator)
            begin(factor, operator, *a, **k)

        def solved(factor, rhs, sampled=False):
            strike(factor.a, sampled=sampled)
            return solve(factor, rhs)
        original = assembly._assemble
        with patch.object(assembly, '_assemble', assembled):
            meta, fields, switched = sweep()
        self.assertEqual((len(switched), meta['linear_backend']), (1, 'mixed'))
        self.assertLess(error(fields, wanted), 1e-10)
        self.assertTrue(any('took over from the FMM' in note for note in meta['information']))
        for name, late, stage in (('__init__', factored, 'before its inverse was built'), ('solve', solved, 'before this solution was released'),
                                  ('solve', lambda factor, rhs: solved(factor, rhs, True), 'before another operator took over')):
            struck.clear()
            with self.subTest(stage), patch.object(FMMFactor, name, late), self.assertRaisesRegex(OperatorIntegrityError, stage):
                sweep()


class Limits(unittest.TestCase):
    """What the FMM leaves to Compressed's own operators, and what it may take from memory."""
    def compare(self, fields, *problem):
        _, wanted, _ = sweep(*problem, factorization='dense')
        self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-10)

    def test_a_magnetic_film_goes_to_the_hierarchical_matrix(self):
        meta, fields, switched = sweep('film', 1.)
        self.assertTrue(meta['quality_gate']['passed'])
        self.assertEqual(sorted(f['compressed'].get('operator', 'tiles') for f in meta['compressed_factors']), ['fmm', 'tiles'])
        self.assertEqual(switched, [])                      # expected, so not worth a warning
        self.compare(fields, 'film', 1.)

    def test_automatic_takes_the_fmm_from_its_limit(self):
        options, found = dict(factorization='automatic', mesh_strategy='adaptive', assembly_threads=4, blas_threads=4), {}
        for limit, wanted in ((10**6, 'cpu'), (1, 'cpu_fmm')):
            with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='1'), execution_scope(options, limit_blas=True), \
                    patch.object(policy, 'AUTOMATIC_FMM_LIMIT', limit), patch.object(tree, 'LEAF', 60):
                result = solver.solve_monostatic_rcs_2d_certified(geometry('kite'), [1.], np.arange(0., 360., 9.).tolist(),
                                                                  material_base_dir=str(ROOT), geometry_units='meters')
            meta = result['metadata']
            choice = meta['backend_selection']
            self.assertEqual(meta['linear_backend'], wanted)
            self.assertEqual(choice['selected'], 'dense' if wanted == 'cpu' else 'compressed')
            self.assertEqual((choice['ranking']['selected'], choice['ranking']['dense_limit']), (choice['selected'], limit))
            found[wanted] = np.array([s['rcs_amp_real']+1j*s['rcs_amp_imag'] for s in result['samples']])
        self.assertLess(error(found['cpu_fmm'], found['cpu']), 1e-9)

    def test_the_limit_depends_on_the_operator(self):
        for fmm, unknowns, wanted in ((True, 5999, 'dense'), (True, 6000, 'compressed'), (False, 9999, 'dense'), (False, 10000, 'compressed')):
            candidates = dict(dense=dict(cost=1., peak_gb=1.), compressed=dict(cost=1., peak_gb=1., fmm=fmm))
            self.assertEqual(policy.rank_automatic(candidates, 8., unknowns)[0], wanted)

    def test_time_estimates_keep_the_operators_apart(self):
        resources = dict(nodes=9000, system_dofs=9000, hmatrix_storage=dict(coefficients=5e6, retained_entries=3e6, inverse_bytes=2e8, inverse_rank=500))
        for method, regime in (('fmm_model', 'compressed_fmm'), ('hmatrix_model', 'compressed_hmatrix')):
            resources['hmatrix_storage']['method'] = method
            self.assertEqual(policy.stage_work(resources, 720, 'compressed')['factor_regime'], regime)

    def test_small_systems_retries_and_the_switch(self):
        with scope():
            system = System('kite', .5, 'TE')
            with integrity_tile_retry.override('damaged before'):
                self.assertEqual(runtime.hierarchical(system.oracle, system.xy), (None, 'damaged before'))
            del system.oracle.hmatrix_rejected
            with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='100000'):
                self.assertEqual(runtime.hierarchical(system.oracle, system.xy), (None, None))
            with patch.dict(os.environ, GHOST_2D_FMM='0'):
                self.assertIsInstance(runtime.hierarchical(system.oracle, system.xy)[0], hmatrix.HMatrixOperator)
            with patch.dict(os.environ, GHOST_2D_FMM='maybe'), self.assertRaisesRegex(ValueError, 'GHOST_2D_FMM'):
                runtime.hierarchical(system.oracle, system.xy)

    def test_a_failed_assembly_is_replaced(self):
        failing = patch.object(assembly, 'recheck', side_effect=np.linalg.LinAlgError('planted'))
        with failing:
            meta, fields, switched = sweep()
        self.assertEqual({f['compressed']['fmm_fallback'] for f in meta['compressed_factors']}, {'LinAlgError: planted'})
        self.assertEqual((meta['linear_backend'], len(switched)), ('cpu_hmatrix', 2))
        self.compare(fields)
        # The same where the hierarchical matrix would not fit either: the tiles take over.
        price = runtime.planned_forecast

        def dear(n, d, count, batch, threads, resources, *a, **k):
            plan = price(n, d, count, batch, threads, resources, *a, **k)
            if (resources.get('hmatrix_storage') or {}).get('method') == 'hmatrix_model':
                plan = dict(plan, peak_bytes=1 << 60)
            return plan
        # So they do where the operator is fine but its inverse does not fit into memory.
        for failing in (failing, patch.object(Skeleton, '_merge', side_effect=MemoryError('planted'))):
            with failing, patch.object(runtime, 'planned_forecast', dear):
                meta, fields, switched = sweep()
            self.assertEqual((meta['quality_gate']['passed'], meta['linear_backend'], len(switched)), (True, 'cpu_compressed', 2))
            for factor in meta['compressed_factors']:
                self.assertRegex(factor['compressed']['hmatrix_fallback'], 'hierarchical matrix needs.*the FMM failed.*planted')
            self.compare(fields)

    def test_without_the_libraries_nothing_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            damaged = Path(folder)/'damaged.so'
            damaged.write_bytes(b'not a library')
            for missing in (damaged, damaged.with_name('missing.so')):
                with patch.object(libraries, 'library_path', lambda name: missing):
                    for load in (libraries._load, libraries.passes, libraries.nearfield, libraries.inverse):
                        load.cache_clear()
                    self.addCleanup(load.cache_clear)
                    meta, fields, switched = sweep()
                self.assertIn('not available', assembly_reason(missing))
                self.assertEqual((meta['linear_backend'], switched), ('cpu_hmatrix', []))
            for load in (libraries._load, libraries.passes, libraries.nearfield, libraries.inverse):
                load.cache_clear()
        self.compare(fields)

    def test_the_memory_limits_hold(self):
        with self.assertRaisesRegex(MemoryError, 'estimated'):          # refused before anything is assembled
            sweep(ram_budget_gib=.15)
        with patch.object(forecast.runtime, 'hmatrix_storage_budget', lambda: 1 << 20), scope():
            system = System('kite', .8, 'TE')                           # the near field alone is larger
            self.assertIn('more than the 1 MiB', assembly.build(system.oracle, system.xy)[1])
        with scope():
            f = system.operator()
            whole, allowance = Skeleton(f).bytes, forecast.Allowance(f.bytes)
            Skeleton(f, allowance=allowance)
            allowance.limit = f.bytes+whole//2
            with self.assertRaisesRegex(MemoryError, 'more than'):
                Skeleton(f, allowance=allowance)
            allowance.limit = f.bytes+whole                             # exactly enough, and one byte too little
            Skeleton(f, allowance=allowance)
            allowance.limit -= 1
            with self.assertRaisesRegex(MemoryError, 'more than'):
                Skeleton(f, allowance=allowance)

    def test_the_forecast_covers_the_operator_and_its_inverse(self):
        for name, frequency, degree in (('kite', 2., 1), ('duct', 1., 3), ('glass', 1., 1), ('coated', 1.5, 2)):
            with self.subTest(name=name), scope(degree, 90):
                system = System(name, frequency, 'TM')
                f = system.operator()
                model = forecast.forecast(system.xy, system.radius, [m.k for m in f.media])
                self.assertEqual(forecast.near_bytes(f.tree), f.storage()['near'])
                for expected, actual in ((model['operator_bytes'], f.bytes), (model['inverse_bytes'], Skeleton(f).bytes)):
                    self.assertGreater(expected, .9*actual)
                    self.assertLess(expected, 2.5*actual)


def assembly_reason(path):
    """Why the FMM is off when its libraries would come from ``path``."""
    with patch.object(libraries, 'library_path', lambda name: path):
        for load in (libraries._load, libraries.passes):
            load.cache_clear()
        return assembly.unavailable()


class Sweeps(unittest.TestCase):
    """Whole solves against Dense on the same mesh."""
    def check(self, name, frequency, limit=1e-10, **options):
        _, wanted, _ = sweep(name, frequency, 'dense', **options)
        meta, fields, switched = sweep(name, frequency, **options)
        self.assertEqual((meta['quality_gate']['passed'], meta['linear_backend'], switched), (True, 'cpu_fmm', []))
        self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), limit)
        return meta

    def test_metal_glass_and_coating(self):
        meta = self.check('kite', .8)
        for factor in meta['compressed_factors']:
            self.assertEqual(factor['compressed']['operator'], 'fmm')
            self.assertLess(factor['max_backward_error'], 1e-12)
        self.assertEqual(meta['dense_factorization_count'], 2)
        self.check('glass', .5)
        self.check('coated', .7)

    def test_sheets_and_varying_impedances(self):
        for name in ('tapered card', 'card and metal', 'card on glass', 'tapered body'):
            with self.subTest(name=name):
                self.check(name, 1.)

    def test_bistatic(self):
        found = {}
        for mode, backend in (('dense', 'cpu'), ('compressed', 'cpu_fmm')):
            with scope(), execution_scope(dict(basis_order=1, mesh_strategy='global', factorization=mode, assembly_threads=4, blas_threads=4)):
                result = solver.solve_bistatic_rcs_2d(geometry('kite'), [1.], [0., 35.], np.arange(0., 360., 10.).tolist(),
                                                      geometry_units='meters', material_base_dir=str(ROOT))
            self.assertEqual(result['metadata']['linear_backend'], backend)
            found[mode] = np.array([s['rcs_amp_real']+1j*s['rcs_amp_imag'] for s in result['samples']])
        self.assertLess(error(found['compressed'], found['dense']), 1e-10)

    def test_higher_orders(self):
        for name, degree in (('duct', 2), ('glass', 3)):
            with self.subTest(name=name, degree=degree):
                self.check(name, .4, 1e-9, degree=degree)

    def test_ghost_may_choose_the_threads(self):
        meta, _, switched = sweep(frequency=.5, count=10, assembly_threads='auto', blas_threads='auto')
        self.assertEqual((meta['quality_gate']['passed'], meta['linear_backend'], switched), (True, 'cpu_fmm', []))

    def test_the_hierarchical_matrix_takes_over_without_a_usable_inverse(self):
        _, wanted, _ = sweep(factorization='dense')
        # Its random combinations must not repeat, whatever the size of a neighbor: see inverse.RANDOM.
        self.assertTrue(all(inverse.RANDOM % i for i in range(2, int(inverse.RANDOM**.5)+1)))
        for reason, fault in (('LinAlgError: The inverse', patch.object(inverse, 'RANDOM', 1)),
                              ('MemoryError: planted', patch.object(Skeleton, '_merge', side_effect=MemoryError('planted')))):
            with self.subTest(reason=reason), fault:
                meta, fields, switched = sweep()
                self.assertEqual((meta['quality_gate']['passed'], meta['linear_backend'], len(switched)), (True, 'cpu_hmatrix', 2))
                for factor in meta['compressed_factors']:
                    self.assertTrue(factor['compressed']['fmm_fallback'].startswith(reason))
                self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-10)

    def test_the_hierarchical_matrix_takes_over_if_a_solution_fails(self):
        """Batches that passed before stay, and the condition of coated bodies is still balanced by blocks."""
        intact, options = FMMFactor.reconstruction_errors, dict(count=20, angle_batch_size=8, condition=True)
        for name, frequency, passed in (('kite', .6, 1), ('coated', .5, 0)):
            calls = []

            def fail(self, *arguments):
                calls.append(self)
                errors, exact = intact(self, *arguments)
                return (errors if sum(c is self for c in calls) <= passed else errors+1e-11), exact
            with self.subTest(name=name):
                with patch.dict(os.environ, GHOST_2D_FMM='0'):
                    wanted, fields, _ = sweep(name, frequency, **options)
                with patch.object(FMMFactor, 'reconstruction_errors', fail):
                    meta, found, switched = sweep(name, frequency, **options)
                self.assertEqual((meta['quality_gate']['passed'], len(switched)), (True, 2))
                self.assertEqual(meta['linear_backend'], 'mixed' if passed else 'cpu_hmatrix')
                reasons = [f['compressed'].get('fmm_fallback', '') for f in meta['compressed_factors']]
                self.assertEqual(sum(r.startswith('LinAlgError: The FMM solution failed') for r in reasons), 2)
                self.assertEqual(len(reasons), 2+2*passed)
                self.assertLess((abs(fields-found).max(0)/abs(fields).max(0)).max(), 1e-10)
                self.assertLess(abs(meta['condition_est_max']/wanted['condition_est_max']-1), 1e-3)


if __name__ == '__main__':
    unittest.main()
