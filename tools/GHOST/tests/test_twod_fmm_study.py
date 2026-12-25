"""Checks of the FMM study in studies/fmm_backend (about ten minutes, partly skipped without a C compiler).

    python -m unittest tests.test_twod_fmm_study      # from the GHOST folder
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gc
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings
import weakref

import numpy as np
import scipy.linalg as la

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studies'/'fmm_backend'))
from systems import capture, dense_matrix, study_scope
import backend
from compact import Compact
import faults
import integrity
import krylov
import limits
import native
import pipeline
import systems
from fmm import FMM, Pool
from ghost_backend.execution.errors import OperatorIntegrityError
from ghost_backend.execution.options import execution_scope, integrity_tile_retry
from ghost_backend.execution.policy import AUTOMATIC_FMM_LIMIT
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
import skeleton
from precondition import CrossSampler, HODLR, LU
from quadrature import Quadrature
from skeleton import Skeleton
from toeplitz import Row, Toeplitz


COMPILER = native._find_compiler(os.environ.get('CC')) is not None


def setUpModule():
    """The study hands over to GHOST as it was before GHOST had its own FMM."""
    switch = patch.dict(os.environ, GHOST_2D_FMM='0')
    switch.start()
    unittest.addModuleCleanup(switch.stop)


def noise(rng, *shape):
    return rng.standard_normal(shape)+1j*rng.standard_normal(shape)


def error(value, exact):
    return abs(value-exact).max()/abs(exact).max()


class Translations(unittest.TestCase):
    def test_fft_and_expanded_products_agree_with_the_matrix(self):
        rng = np.random.default_rng(0)
        for rows, cols in ((7, 7), (31, 18), (18, 31)):
            g, left, right = noise(rng, rows+cols-1), rng.random(rows)+.1, rng.random(cols)+.1
            matrix = np.array([[left[j]*g[i-j+rows-1]*right[i] for i in range(cols)] for j in range(rows)])
            x, y = noise(rng, cols, 3), noise(rng, rows, 3)
            for spectral in (False, True):
                t = Toeplitz(g, rows, cols, left, right, spectral)
                np.testing.assert_allclose(t @ x, matrix @ x, atol=1e-12)
                np.testing.assert_allclose(t.T @ y, matrix.T @ y, atol=1e-12)
                np.testing.assert_allclose(t.conj().T @ y, matrix.conj().T @ y, atol=1e-12)
                pair = Row([t, t])
                np.testing.assert_allclose(pair.T @ y, np.hstack((matrix, matrix)).T @ y, atol=1e-12)


class SharedFactors(unittest.TestCase):
    def test_threads_may_share_one_factor(self):
        # scipy.linalg.lu_solve edits the shared pivots during a call; LU must not.
        rng = np.random.default_rng(1)
        a = noise(rng, 90, 90)+20*np.eye(90)
        b, factor = noise(rng, 90, 2), LU(a)
        x = la.solve(a, b)
        np.testing.assert_allclose(factor.solve(b), x, atol=1e-12)
        np.testing.assert_allclose(factor.solve_transposed(b), la.solve(a.T, b), atol=1e-12)
        with ThreadPoolExecutor(4) as pool:
            worst = max(pool.map(lambda _: abs(factor.solve(b)-x).max(), range(400)))
        self.assertLess(worst, 1e-12)


@unittest.skipIf(os.name == 'nt', 'Windows normally gives each account its own temporary folder.')
class PrivateFolder(unittest.TestCase):
    """The compiled library is only loaded from a folder that no other account can write to."""
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.temp = Path(holder.name)
        redirect = patch.object(native.tempfile, 'gettempdir', lambda: holder.name)
        redirect.start()
        self.addCleanup(redirect.stop)
        self.expected = self.temp/'ghost_fmm_study-{}'.format(os.getuid())

    def test_created_for_this_user_and_reused(self):
        self.assertEqual(native.private_folder(), self.expected)
        self.assertEqual(self.expected.stat().st_mode & 0o777, 0o700)
        self.assertEqual(native.private_folder(), self.expected)

    def test_refuses_a_folder_that_others_could_have_prepared(self):
        self.expected.mkdir()
        self.expected.chmod(0o777)
        with self.assertRaisesRegex(RuntimeError, 'not a private folder'):
            native.private_folder()
        self.expected.rmdir()
        (self.temp/'elsewhere').mkdir(mode=0o700)
        self.expected.symlink_to(self.temp/'elsewhere')
        with self.assertRaisesRegex(RuntimeError, 'not a private folder'):
            native.private_folder()
        self.expected.unlink()
        # A folder that this account made, seen from another one.
        me = os.getuid()
        (self.temp/'ghost_fmm_study-{}'.format(me+1)).mkdir(mode=0o700)
        with patch.object(native.os, 'getuid', lambda: me+1), self.assertRaisesRegex(RuntimeError, 'not a private folder'):
            native.private_folder()


class Operators(unittest.TestCase):
    def check(self, name, frequency, polarization, degree=1):
        rng = np.random.default_rng(2)
        system = capture(name, frequency, polarization, degree=degree)
        with study_scope(degree=degree):
            matrix, near, tree = dense_matrix(system), None, None
            x = noise(rng, system.n, 5)
            for engine in ('skeleton', 'multipole', 'spectral'):
                with self.subTest(name=name, engine=engine):
                    a = FMM(system, engine, leaf=60, near=near, tree=tree)
                    near, tree = a.near, a.tree
                    self.assertTrue(a.m2l)
                    size = la.norm(matrix @ x)
                    self.assertLess(la.norm(a @ x-matrix @ x), 1e-12*size)
                    self.assertLess(la.norm(a @ x[:, 0]-matrix @ x[:, 0]), 1e-12*size)
                    self.assertLess(la.norm(a.adjoint(x)-matrix.conj().T @ x), 1e-12*la.norm(matrix.conj().T @ x))
                    inverse = HODLR(a, 1e-7, np.complex128)
                    self.assertLess(la.norm(matrix @ inverse(x)-x), 5e-2*la.norm(x))
                    b = system.rhs(np.arange(0., 360., 40.))
                    exact = la.solve(matrix, b)
                    solved, report = krylov.refined(a, b, inverse, 1e-12)
                    self.assertTrue(report.converged)
                    angles = np.arange(0., 360., 40.)
                    field, wanted = system.project(solved, angles), system.project(exact, angles)
                    self.assertLess(abs(field-wanted).max(), 1e-8*abs(wanted).max())

    def test_conductor(self):
        self.check('kite', .8, 'TE')

    def test_dielectric_with_two_media(self):
        self.check('glass', .5, 'TM')

    def test_cubic_open_cavity(self):
        self.check('duct', .5, 'TE', degree=3)


@unittest.skipUnless(COMPILER, 'Needs a C compiler.')
class Compiled(unittest.TestCase):
    """native.c against exact matrices and against the Python traversals."""
    def test_products_levels_and_inverse(self):
        rng = np.random.default_rng(4)
        with study_scope():
            for name, polarization, engine in (('duct', 'TE', 'spectral'), ('glass', 'TM', 'skeleton')):
                with self.subTest(name=name, engine=engine):
                    system = capture(name, 1, polarization)
                    a, f = dense_matrix(system), FMM(system, engine, 1e-12)
                    f.compiled = True
                    x = noise(rng, f.n, 5)
                    self.assertLess(error(f @ x, a @ x), 1e-11)
                    self.assertLess(error(f @ x[:, 0], a @ x[:, 0]), 1e-11)
                    self.assertLess(error(f.adjoint(x), a.conj().T @ x), 1e-11)
                    sampler, b, t = CrossSampler(f), a[np.ix_(f.order, f.order)], f.tree
                    for level in range(sampler.depth):
                        part = np.zeros_like(b)
                        for k in np.flatnonzero(t.level == level):
                            if t.left[k] >= 0:
                                left = slice(t.start[t.left[k]], t.stop[t.left[k]])
                                right = slice(t.start[t.right[k]], t.stop[t.right[k]])
                                part[left, right], part[right, left] = b[left, right], b[right, left]
                        self.assertLess(error(sampler.product(level, x), part @ x), 1e-11)
                        self.assertLess(error(sampler.product(level, x, adjoint=True), part.conj().T @ x), 1e-11)
                    inverse = HODLR(f, 1e-8, np.complex128)
                    compiled = inverse(x)
                    f.compiled = False
                    python = inverse(x)
                    self.assertLess(error(compiled, python), 1e-7)
                    # Equally good approximate inverses, whatever the tolerance achieves here.
                    self.assertLess(error(a @ compiled, x), 1.01*error(a @ python, x))
                    f.compiled = True
                    for regenerated, single, limit in ((0, False, 3*error(a @ python, x)), (0, True, 1e-2),
                                                       (1, False, 3*error(a @ python, x)), (2, True, 1e-2)):
                        with self.subTest(regenerated=regenerated, single=single):
                            compact = Compact(f, 1e-8, regenerated, single)
                            self.assertLess(compact.bytes, inverse.bytes*1.02)
                            self.assertLess(error(a @ compact(x), x), limit)
                            self.assertLess(error(a.conj().T @ compact.adjoint(x), x), 1e-2)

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
            program = native.Program()
            ends = [(g, t, s, column, d, row) if not transposed else (g, t, s, row, d, column) for g, t, s, column, d, row in blocks]
            rounds, spectra, own = program.translations(ends, transposed, stored, 2, 3)
            for forward, tasks in rounds:
                program.add(forward)
                program.add_by_target([], tasks)
            x = noise(rng, wanted.shape[1], 37)
            y = np.zeros((len(wanted), 37), complex)
            program.finish().run(Pool(3), [x, y, np.empty((spectra, 37), complex)], own)
            self.assertLess(error(y, wanted @ x), 1e-14)
        self.assertEqual(len(stored), len(blocks))

    def test_portable_builds_load(self):
        for source, entry in native.SOURCES:
            self.assertTrue(native.build(portable=True, source=source, entry=entry).exists())

    def operator(self, name, frequency, polarization, degree, profile):
        """The operator that a sweep with this profile would use, and GHOST's own matrix in tree order."""
        system = capture(name, frequency, polarization, degree=degree)
        with backend.installed(profile, leaf=60, checked=False):
            f, reason = backend.runtime.hierarchical(system.oracle, system.coordinates)
        self.assertIsNone(reason)
        a = dense_matrix(system)
        return f, a, a[np.ix_(f.order, f.order)]

    def test_quadrature_expansions_and_direct_inverse(self):
        rng = np.random.default_rng(5)
        # GHOST's own quadrature sets the wider limits: against a finer rule, the compiled one stays below 5e-14.
        for name, frequency, polarization, degree, limit in (('kite', .8, 'TE', 1, 2e-13), ('glass', .5, 'TM', 1, 2e-13),
                ('duct', .7, 'TE', 2, 2e-10), ('duct', .5, 'TM', 3, 2e-10), ('airfoil', .4, 'TE', 1, 1e-11)):
            with self.subTest(name=name, degree=degree), study_scope(degree=degree):
                f, a, ordered = self.operator(name, frequency, polarization, degree, 'direct')
                self.assertIsNotNone(f.tree.adjacent)
                for k, ranges, block in f.near:
                    exact = np.concatenate([ordered[f.tree.start[k]:f.tree.stop[k], s:e] for s, e in ranges], axis=1)
                    self.assertLess((abs(block-exact).max(1)/abs(exact).max(1)).max(), limit)
                x = noise(rng, f.n, 5)
                self.assertLess(error(f @ x, a @ x), max(1e-11, limit))
                self.assertLess(error(f.adjoint(x), a.conj().T @ x), max(1e-11, limit))
                scales = f.scales()
                b = x*scales.row[:, None]
                errors = []
                for tolerance in (1e-6, 1e-10):
                    inverse = Skeleton(f, tolerance)
                    errors.append(la.norm((f @ inverse(b)-b)/scales.row[:, None])/la.norm(x))
                    # <A^-1 b, y> = <b, A^-H y> holds exactly for the pair, however loose the inverse.
                    y = noise(rng, f.n, 5)
                    self.assertLess(abs(np.vdot(y, inverse(b))-np.vdot(inverse.adjoint(y), b)),
                                    1e-10*la.norm(y)*la.norm(inverse(b)))
                self.assertLess(errors[0], 1e-2)
                self.assertLess(errors[1], 1e-6)

    def test_every_formulation(self):
        # Limits are GHOST's own accuracy for the element order. Films take linear elements only.
        for name, polarizations, degrees in (
                ('tapered card', 'TE TM', (1, 3)), ('open impedance', 'TM', (1, 2)), ('open metal', 'TM', (3,)),
                ('card and metal', 'TE TM', (1, 2)), ('card on glass', 'TE TM', (1, 2)), ('film', 'TM', (1,)),
                ('tapered body', 'TE TM', (1, 3)), ('corner jump', 'TE TM', (1, 2)), ('lossy square', 'TE', (2,))):
            for degree in degrees:
                for polarization in polarizations.split():
                    with self.subTest(name=name, degree=degree, polarization=polarization), study_scope(degree=degree):
                        system = capture(name, 1., polarization, degree=degree, density=20 if degree == 1 else 6)
                        with backend.installed('direct', leaf=40):
                            f, reason = backend.runtime.hierarchical(system.oracle, system.coordinates)
                        self.assertIsInstance(f, backend.FMMOperator, reason)
                        self.assertTrue(f.m2l)
                        a, scales, x = dense_matrix(system), f.scales(), np.eye(system.n, dtype=complex)
                        limit = 1e-12 if degree == 1 else 2e-10
                        size = scales.row[:, None]*scales.column*scales.scaled_norm
                        self.assertLess((abs(f @ x-a)/size).sum(1).max(), limit)
                        self.assertLess((abs(f.adjoint(x).conj().T-a)/size).sum(1).max(), limit)

    def test_dropped_columns_change_no_solution(self):
        for name in ('tapered card', 'card on glass'):
            with self.subTest(name), study_scope():
                system = capture(name, .5, 'TE')
                rows, fixed = np.arange(system.n), systems.pinned(system.oracle)
                self.assertTrue(len(fixed))
                whole, less = system.oracle.get(rows, rows), dense_matrix(system)
                self.assertTrue((whole[:, fixed] != less[:, fixed]).any())
                b = system.rhs(np.arange(0., 360., 30.))
                x = la.solve(whole, b)
                self.assertLess(error(la.solve(less, b), x), 1e-10)
                self.assertEqual(abs(x[fixed]).max(), 0.)

    def test_long_elements_of_the_automatic_mode(self):
        # Up to |k| L = 3. Two in line reach |k| r = 6, beyond the switch between series and table.
        for name, frequency, degree in (('duct', 4., 2), ('duct', 2., 3), ('card on glass', 2., 3), ('coated square', 2., 2)):
            with self.subTest(name=name), study_scope(degree=degree, mesh_strategy='local'):
                system = capture(name, frequency, 'TE', degree=degree, coarsening=8)
                longest = max(abs(m.k) for m in system.media)*max(e.length for e in system.oracle.mesh.elements)
                self.assertGreater(longest, 2.4)
                with backend.installed('direct', leaf=60) as events:
                    f, reason = backend.runtime.hierarchical(system.oracle, system.coordinates)
                self.assertIsInstance(f, backend.FMMOperator, reason)
                self.assertEqual(events.handed_over, [])
                self.assertLess(f.near_error, .1*integrity.NEAR_LIMIT)

    def test_checksum_and_sizes(self):
        rng = np.random.default_rng(6)
        words = rng.integers(0, 256, 1003).astype('u1')
        found = {native.digest(words)}
        for i in range(len(words)):
            words[i] ^= 1; found.add(native.digest(words)); words[i] ^= 1
        self.assertEqual(len(found), len(words)+1)
        self.assertEqual(integrity.crc(words), integrity.crc(words.copy()))
        large = rng.random((40, 50))
        self.assertEqual(integrity.crc(large), integrity.crc(large.copy()))
        self.assertEqual(integrity.crc(large.T), integrity.crc(large))
        pool, (row, column) = Pool(3), rng.random((2, 200))+.1
        x, r = noise(rng, 2, 200, 7)
        exact = [abs(x).max(0), (abs(x)*column[:, None]).max(0), abs(r).max(0), (abs(r)/row[:, None]).max(0)]
        np.testing.assert_allclose(native.sizes(pool, x, r, row, column), exact, rtol=1e-14)
        r[3, 2] = np.nan            # a broken product must not look small
        self.assertTrue(np.isnan(native.sizes(pool, x, r, row, column)[2:, 2]).all())


class Groupings(unittest.TestCase):
    def test_every_grouping_returns_the_same_solutions(self):
        system = capture('kite', .7, 'TM')
        angles = np.arange(48)*7.5
        with study_scope():
            a = FMM(system, leaf=60)
            b, inverse = system.rhs(angles), HODLR(a, 1e-4, np.complex64)
            exact = la.solve(dense_matrix(system), b)
            solvers = dict(one=krylov.one_at_a_time, threads=krylov.one_per_thread, lockstep=krylov.lockstep_gmres,
                           refined=krylov.refined, recycled=krylov.recycled, bicgstab=krylov.lockstep_bicgstab,
                           reduced=lambda *p: krylov.reduced(krylov.lockstep_gmres, *p),
                           batches=lambda *p: krylov.in_batches(krylov.refined, *p, 16))
            for name, solve in solvers.items():
                with self.subTest(name):
                    x, report = solve(a, b, inverse, 1e-10)[:2]
                    self.assertTrue(report.converged)
                    self.assertLess(la.norm(x-exact), 1e-7*la.norm(exact))


class Exact:
    """An oracle that looks coefficients up, so that a comparison takes milliseconds."""
    def __init__(self, matrix):
        self.matrix = matrix

    def get_with_error(self, rows, columns):
        return self.matrix[np.ix_(rows, columns)], None


@contextmanager
def nudged(array, place):
    """The smallest possible change of one value, for the length of a ``with`` block."""
    before = array[place].copy()
    array[place] = np.nextafter(before.real, np.inf) if array.dtype.kind in 'fc' else before+1
    try:
        yield
    finally:
        array[place] = before


class SelfCheck(unittest.TestCase):
    """integrity.py on operators that are intact, built wrong, or changed later."""
    @staticmethod
    def operator(name, frequency, polarization, profile, leaf=60):
        with study_scope():
            system = capture(name, frequency, polarization)
            settings = dict(backend.PROFILES[profile], leaf=leaf)
            return (backend.FMMOperator(system.oracle, system.coordinates, system.radius, settings, [], 4),
                    Exact(dense_matrix(system)))

    @classmethod
    def setUpClass(cls):
        # One medium with cylindrical waves, and three media with skeletons.
        cls.built = [cls.operator('kite', .8, 'TE', 'lean'), cls.operator('airfoil', .4, 'TM', 'fast')]

    @classmethod
    def tearDownClass(cls):
        del cls.built

    def cases(self):
        for f, exact in self.built:
            with self.subTest(unknowns=f.n, engine=f.engine), study_scope():
                yield f, exact

    @staticmethod
    def true_error(f, exact):
        """Largest row error over the norm, from every coefficient."""
        error, size, scales = abs(f @ np.eye(f.n, dtype=complex)-exact.matrix), abs(exact.matrix), f.scales()
        weight = 1/scales.column/scales.row[:, None]
        return max(error.sum(1).max()/size.sum(1).max(), (error*weight).sum(1).max()/(size*weight).sum(1).max())

    def test_intact_operators_pass_whatever_is_drawn(self):
        for f, exact in self.cases():
            for seed in range(20):
                integrity.compare([f], exact, seed)
                record = f.comparison
                self.assertLess(max(record['row_error'], record['row_error_scaled']), .1*integrity.SUM_LIMIT)
                self.assertLess(max(record['row_noise'], record['row_noise_scaled']), .1*integrity.SQUARE_LIMIT)
            f.seal.verify('in this test')

    def test_every_stored_block_is_compared(self):
        for f, exact in self.cases():
            missed = total = 0
            for kind in ('near', 'source map', 'test map', 'translation'):
                for i, block in enumerate(faults.every(f, kind)):
                    intact, total = block.copy(), total+1
                    block *= 1.001
                    integrity.compare([f], exact, i, enforce=False)
                    if integrity.acceptable(f.comparison):
                        # Only blocks that hardly contribute may pass, such as maps that
                        # no translation uses because the coating absorbs the waves.
                        self.assertNotEqual(kind, 'near')
                        self.assertLess(self.true_error(f, exact), integrity.SUM_LIMIT, '{} {}'.format(kind, i))
                        missed += 1
                    block[...] = intact
            self.assertLessEqual(missed, 0 if len(f.media_slices) == 1 else .15*total)

    def test_a_value_that_is_not_finite_is_refused(self):
        for f, exact in self.cases():
            block = faults.every(f, 'near')[3]
            before, block[2, 1] = block[2, 1], np.nan
            f._scales = None                       # as in a new operator
            with self.assertRaises(np.linalg.LinAlgError):
                integrity.compare([f], exact, 0)
            block[2, 1], f._scales = before, None

    def test_any_later_change_breaks_the_seal(self):
        for f, _ in self.cases():
            arrays = [a for _, _, found in f.seal._parts() for a in found if a.size]
            self.assertGreater(len(arrays), 100)
            rng = np.random.default_rng(3)
            for a in arrays:
                with nudged(a, np.unravel_index(rng.integers(a.size), a.shape)), self.assertRaises(OperatorIntegrityError):
                    f.seal.verify('in this test')
            f.seal.verify('in this test')

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_compiled_products_are_sealed_with_their_private_copies(self):
        f, _ = self.operator('kite', .8, 'TE', 'compiled')
        with study_scope():
            f @ np.ones((f.n, 2), complex)
            f.adjoint(np.ones((f.n, 2), complex))
            for program in f.programs.values():
                self.assertTrue(program.copies)
                for a in (*program.copies, program.ops['source_row']):
                    with nudged(a, (0,)*a.ndim), self.assertRaisesRegex(OperatorIntegrityError, 'compiled'):
                        f.seal.verify('in this test')
            f.seal.verify('in this test')

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_every_near_coefficient_is_evaluated_twice(self):
        rng = np.random.default_rng(9)
        for name, frequency, polarization, degree in (('kite', .8, 'TE', 1), ('glass', .5, 'TM', 1), ('duct', .5, 'TE', 3),
                                                      ('airfoil', .4, 'TM', 2), ('knife', 1., 'TE', 2)):
            with self.subTest(name=name, degree=degree), study_scope(degree=degree):
                system = capture(name, frequency, polarization, degree=degree, density=20 if degree == 1 else 5)
                with backend.installed('direct', leaf=60, checked=False):
                    f, _ = backend.runtime.hierarchical(system.oracle, system.coordinates)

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

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_a_mistake_at_one_joint_is_found(self):
        # Without its second part, the operator is wrong by 1e-6 in the two rows where metal meets the impedance.
        regional = systems._regional_media
        with study_scope(degree=2):
            system = capture('corner jump', 1., 'TE', degree=2, density=6)
            self.assertEqual(len(systems.special(system.oracle, system.coordinates)), 2)
            for media, count in ((regional, 0), (lambda oracle: regional(oracle)[:1], 1)):
                for seed in range(5):
                    with patch.object(systems, '_regional_media', media), warnings.catch_warnings(), \
                            backend.installed('direct', leaf=40, seed=seed) as events:
                        warnings.simplefilter('ignore')
                        backend.runtime.hierarchical(system.oracle, system.coordinates)
                    self.assertEqual(len(events.handed_over), count)

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_tiny_elements_at_a_joint_are_no_reason_to_refuse(self):
        # GHOST's own coefficients are off by 1e-10 there, more than the check allows elsewhere.
        with study_scope():
            system = capture('dense bridge', 1., 'TM', density=60)
            for seed in range(2):
                with backend.installed('direct', seed=seed) as events:
                    operator, _ = backend.runtime.hierarchical(system.oracle, system.coordinates)
                self.assertEqual(events.handed_over, [])
                self.assertLess(operator.near_error, .1*integrity.NEAR_LIMIT)

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_a_wrong_rule_does_not_pass_both_evaluations(self):
        _, reference = pipeline.run('kite', .8, 'dense', 361)
        for kind in ('Gauss weight', 'kernel table'):
            with self.subTest(kind):
                fault = faults.RuleFault(kind, 1e-6, 0)
                result = faults.trial(('kite', .8), fault, 'new', reference, 'direct', 4)
                self.assertTrue(fault.done)
                self.assertEqual((result['outcome'], result.get('by')), ('replaced', 'LinAlgError'))
                self.assertLess(result['field_error'], faults.HARM)

    def test_an_operator_is_freed_with_its_last_use(self):
        gc.disable()
        try:
            f, _ = self.operator('kite', .5, 'TM', 'lean')
            alive = weakref.ref(f)
            del f
            self.assertIsNone(alive())
        finally:
            gc.enable()

    def test_a_damaged_operator_is_replaced_or_stops_the_sweep(self):
        _, reference = pipeline.run('kite', .8, 'dense', 361)
        for stage, outcome, by in (('built', 'replaced', 'LinAlgError'), ('later', 'stopped', 'OperatorIntegrityError'),
                                   ('solving', 'stopped', 'OperatorIntegrityError')):
            with self.subTest(stage):
                kind = 'test map' if stage == 'built' else 'near'
                fault = faults.Fault(stage, kind, 'whole' if stage == 'built' else 'coefficient', 1e-3, 1)
                result = faults.trial(('kite', .8), fault, 'new', reference, 'lean', 4)
                self.assertTrue(fault.done)
                self.assertEqual((result['outcome'], result.get('by')), (outcome, by))
                self.assertLess(result.get('field_error', 0), faults.HARM)


@unittest.skipUnless(COMPILER, 'Needs a C compiler.')
class Limits(unittest.TestCase):
    """What the FMM leaves to GHOST's own operator, and what it may take from memory."""
    @staticmethod
    def sweep(name='kite', frequency=.8, **options):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            report, fields = pipeline.run(name, frequency, 'fmm', 40, settings=dict(profile='direct'), **options)
        report['switched'] = [str(w.message) for w in caught if 'from the FMM' in str(w.message)]
        return report, fields

    def compare(self, fields, name='kite', frequency=.8):
        _, wanted = pipeline.run(name, frequency, 'dense', 40)
        self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-10)

    def test_a_magnetic_film_goes_to_compressed(self):
        report, fields = self.sweep('film', 1.)
        self.assertTrue(report['gate'])
        self.assertEqual([record['refused'] for record in report['handed_over']], [None])     # TE; the FMM takes TM
        self.assertIn('magnetic contrast', report['handed_over'][0]['reason'])
        self.assertEqual(len(report['near_error']), 1)
        self.assertEqual(report['switched'], [])                    # expected, so not worth a warning
        self.compare(fields, 'film', 1.)

    def test_automatic_takes_the_fmm_from_the_crossover(self):
        snapshot, folder, units, _ = systems.geometry('kite')
        options = dict(factorization='automatic', mesh_strategy='adaptive', assembly_threads=4, blas_threads=4)
        found = {}
        for crossover, wanted in ((10**6, 'cpu'), (1, 'cpu_fmm')):
            with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='1'), execution_scope(options, limit_blas=True), \
                    patch.object(limits, 'CROSSOVER', crossover), backend.installed('direct', leaf=60) as events:
                result = solve_monostatic_rcs_2d_certified(snapshot, [1.], np.arange(0., 360., 9.).tolist(),
                                                           material_base_dir=folder, geometry_units=units)
            meta = result['metadata']
            self.assertEqual(meta['linear_backend'], wanted)
            self.assertEqual(events.handed_over, [])
            choice = meta['backend_selection']
            self.assertEqual(choice['selected'], 'dense' if wanted == 'cpu' else 'compressed')
            self.assertEqual(choice['ranking']['selected'], choice['selected'])
            # GHOST knows the forecast of an FMM, and has a limit of its own for it.
            self.assertEqual(choice['ranking']['dense_limit'], crossover if crossover == 1 else AUTOMATIC_FMM_LIMIT)
            self.assertIn(str(choice['ranking']['dense_limit']), choice['reason'])
            found[wanted] = np.array([s['rcs_amp_real']+1j*s['rcs_amp_imag'] for s in result['samples']])
        self.assertLess(error(found['cpu_fmm'], found['cpu']), 1e-9)

    def test_small_systems_and_retries_stay_with_ghost(self):
        with study_scope():
            system = capture('kite', .5, 'TE')
            with backend.installed('direct') as events:
                with integrity_tile_retry.override('damaged before'):
                    self.assertEqual(backend.runtime.hierarchical(system.oracle, system.coordinates), (None, 'damaged before'))
                with patch.dict(os.environ, GHOST_HMATRIX_MIN_UNKNOWNS='100000'):
                    self.assertEqual(backend.runtime.hierarchical(system.oracle, system.coordinates), (None, None))
            self.assertEqual(events.handed_over, [])

    def test_a_failed_assembly_is_replaced(self):
        failing = patch.object(backend, 'recheck', side_effect=np.linalg.LinAlgError('planted'))
        with failing:
            report, fields = self.sweep()
        self.assertEqual({r['reason'] for r in report['handed_over']}, {'LinAlgError: planted'})
        self.assertTrue(report['switched'])
        self.compare(fields)
        # The same where GHOST's own hierarchical operator would not fit either: its tiles take over.
        price = backend.runtime.planned_forecast

        def dear(n, d, count, batch, threads, resources, *a, **k):
            plan = price(n, d, count, batch, threads, resources, *a, **k)
            if (resources.get('hmatrix_storage') or {}).get('method') == 'hmatrix_model':
                plan = dict(plan, peak_bytes=1 << 60)
            return plan
        # So they do where the operator is fine but its inverse does not fit into memory.
        for failing in (failing, patch.object(skeleton.Skeleton, '_merge', side_effect=MemoryError('planted'))):
            with failing, patch.object(backend.runtime, 'planned_forecast', dear):
                report, fields = self.sweep()
            self.assertEqual((report['gate'], report['backend'], len(report['handed_over'])), (True, 'cpu_compressed', 2))
            self.assertTrue(all('Compressed needs' in r['refused'] for r in report['handed_over']))
            self.compare(fields)

    def test_without_a_compiler_ghosts_operator_takes_over(self):
        with tempfile.TemporaryDirectory() as folder:
            damaged = Path(folder)/'native.so'
            damaged.write_bytes(b'not a library')
            for failure in (patch.object(native, '_find_compiler', lambda *a: None),
                            patch.object(native, 'build', lambda *a, **k: damaged)):
                for load in (native._library, backend.quadrature._library, backend.skeleton._library):
                    load.cache_clear()
                with failure:
                    report, fields = self.sweep()
                self.assertEqual(report['backend'], 'cpu_hmatrix')
                self.assertTrue(report['handed_over'])
                for record in report['handed_over']:
                    self.assertIn('passes are not available', record['reason'])
                self.assertTrue(report['switched'])
                self.compare(fields)

    def test_ghosts_limits_hold(self):
        with self.assertRaisesRegex(MemoryError, 'estimated'):          # refused before anything is assembled
            self.sweep(ram_budget_gib=.15)
        with patch.object(limits.runtime, 'hmatrix_storage_budget', lambda: 1 << 20):
            report, fields = self.sweep()                               # the near field alone is larger
        self.assertIn('more than the 1 MiB', report['handed_over'][0]['reason'])
        self.compare(fields)
        with study_scope():
            system = capture('kite', .8, 'TE')
            with backend.installed('direct', leaf=60, checked=False):
                f, _ = backend.runtime.hierarchical(system.oracle, system.coordinates)
            whole = Skeleton(f, 1e-10).bytes
            allowance = limits.Allowance(f.bytes)
            Skeleton(f, 1e-10, allowance)
            allowance.limit = f.bytes+whole//2
            with self.assertRaisesRegex(MemoryError, 'more than'):
                Skeleton(f, 1e-10, allowance)

    def test_forecast_covers_the_operator_and_its_inverse(self):
        for name, frequency, degree in (('kite', 2., 1), ('duct', 1., 3), ('glass', 1., 1), ('airfoil', .5, 2)):
            with self.subTest(name=name), study_scope(degree=degree):
                system = capture(name, frequency, 'TM', degree=degree, density=20 if degree == 1 else 5)
                with backend.installed('direct', checked=False):
                    f, _ = backend.runtime.hierarchical(system.oracle, system.coordinates)
                model = limits.forecast(system.coordinates, system.radius, [m.k for m in system.media], backend.PROFILES['direct'])
                near = f.storage()['near']
                self.assertEqual(limits.near_bytes(f.tree), near)
                for forecast, actual in ((model['operator_bytes'], f.bytes), (model['inverse_bytes'], Skeleton(f).bytes)):
                    self.assertGreater(forecast, .9*actual)
                    self.assertLess(forecast, 2.5*actual)


class WholeSweep(unittest.TestCase):
    def test_production_gate_and_dense_fields(self):
        _, wanted = pipeline.run('kite', .8, 'dense', 40)
        for profile in ('fast', 'lean')+('compiled', 'compact', 'quick', 'direct', 'smallest')*COMPILER:
            with self.subTest(profile):
                report, fields = pipeline.run('kite', .8, 'fmm', 40, settings=dict(profile=profile, leaf=60))
                self.assertTrue(report['gate'])
                self.assertEqual(report['backend'], 'cpu_fmm')
                self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-10)
                self.assertEqual(report['handed_over'], [])
                if profile in ('quick', 'direct'):
                    self.assertLess(max(report['near_error']), .1*integrity.NEAR_LIMIT)

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_sheets_and_varying_impedances(self):
        for name in ('tapered card', 'card and metal', 'card on glass', 'tapered body'):
            with self.subTest(name=name):
                _, wanted = pipeline.run(name, 1., 'dense', 40)
                report, fields = pipeline.run(name, 1., 'fmm', 40, settings=dict(profile='direct', leaf=60))
                self.assertTrue(report['gate'])
                self.assertEqual((report['backend'], report['handed_over']), ('cpu_fmm', []))
                self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-10)

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_compressed_takes_over_without_a_usable_inverse(self):
        _, wanted = pipeline.run('kite', .8, 'dense', 40)
        # Its random combinations must not repeat, whatever the size of a neighbour: see skeleton.RANDOM.
        self.assertTrue(all(skeleton.RANDOM % i for i in range(2, int(skeleton.RANDOM**.5)+1)))
        for reason, fault in (('LinAlgError: The inverse', patch.object(skeleton, 'RANDOM', 1)),
                              ('MemoryError: planted', patch.object(skeleton.Skeleton, '_merge', side_effect=MemoryError('planted')))):
            with self.subTest(reason=reason), fault, self.assertWarnsRegex(RuntimeWarning, 'from the FMM to Compressed'):
                report, fields = pipeline.run('kite', .8, 'fmm', 40, settings=dict(profile='direct', leaf=60))
                self.assertEqual((report['gate'], report['backend']), (True, 'cpu_hmatrix'))
                self.assertEqual(len(report['handed_over']), 2)
                self.assertTrue(all(r['reason'].startswith(reason) for r in report['handed_over']))
                self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-10)

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_ghost_may_choose_the_threads(self):
        report, _ = pipeline.run('kite', .5, 'fmm', 10, threads='auto', settings=dict(profile='direct', leaf=60))
        self.assertEqual((report['gate'], report['backend'], report['handed_over']), (True, 'cpu_fmm', []))

    @unittest.skipUnless(COMPILER, 'Needs a C compiler.')
    def test_higher_order_sweeps(self):
        for name, degree in (('duct', 2), ('glass', 3)):
            with self.subTest(name=name, degree=degree):
                _, wanted = pipeline.run(name, .4, 'dense', 40, degree=degree, density=7)
                report, fields = pipeline.run(name, .4, 'fmm', 40, degree=degree, density=7,
                                              settings=dict(profile='direct', leaf=60))
                self.assertTrue(report['gate'])
                self.assertLess((abs(fields-wanted).max(0)/abs(wanted).max(0)).max(), 1e-9)


if __name__ == '__main__':
    unittest.main()
