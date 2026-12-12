"""Field regressions on the bundled airfoil and a noncircular sheet/PEC scene."""
import copy
from pathlib import Path
import unittest

import numpy as np

from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_bistatic_rcs_2d, solve_monostatic_rcs_2d
from scripts.benchmark_twod import geometry

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = ('VV', 'HH')


def amplitudes(result, channel):
    return np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag'])
                     for r in result['co_solved_samples'][channel]])


class GeometryChecks(unittest.TestCase):
    def test_airfoil_bistatic_cut_order_symmetry_and_backscatter(self):
        # The two lossy regions meet the conductor and exterior at four
        # three-way junctions. Use the file's native N=-20 mesh in inches.
        snap, directory = load_geometry_snapshot(str(ROOT/'ghost_backend/airfoil.geo'), {})
        angles = list(range(0, 360, 45))
        # Complex monostatic samples from 6a1e8a5 at 0.5 GHz, from 0 to
        # 180 degrees in 45-degree steps. These are regression references.
        expected = {
            'VV': [-.233040292370205-.187360752292760j, -2.467852828300824+.636192717331854j,
                   3.784605579314191-7.007348612037753j, 1.652745488630727+2.268432758849551j,
                   -.239699230544850+.187427165342046j],
            'HH': [1.959330205051118+.114772380458968j, 2.403068362589011-.029743819033625j,
                   1.179781362920762+5.881399619767063j, -.912251575872133-2.429263832242840j,
                   1.961815869065602+.030288116334952j],
        }
        opts = dict(factorization='dense', basis_order=1, angle_batch_size=3,
                    mesh_strategy='global', assembly_threads=1, blas_threads=1)
        with execution_scope(opts, limit_blas=True), compact_samples():
            result = solve_bistatic_rcs_2d(snap, [.5], angles, angles,
                material_base_dir=directory, compute_condition_number=True)
        self.assertTrue(result['metadata']['quality_gate']['passed'])
        size = len(angles)
        mirror = (-np.arange(size)) % size
        for ch in CHANNELS:
            with self.subTest(channel=ch):
                rows = result['co_solved_samples'][ch]
                np.testing.assert_array_equal([r['theta_inc_deg'] for r in rows], np.repeat(angles, size))
                np.testing.assert_array_equal([r['theta_scat_deg'] for r in rows], np.tile(angles, size))
                field = amplitudes(result, ch).reshape(size, size)
                np.testing.assert_allclose(field.diagonal()[:5], expected[ch], rtol=1e-10, atol=1e-11)
                np.testing.assert_allclose(field, field[np.ix_(mirror, mirror)], rtol=1e-10, atol=1e-11)
                residual = np.array([r['linear_residual'] for r in rows]).reshape(size, size)
                np.testing.assert_array_equal(residual, np.broadcast_to(residual[:, :1], field.shape))
                self.assertGreater(len(np.unique(residual[:, 0])), 1)

    def test_cubic_airfoil_directional_phase(self):
        # Unlike the P1 case, this uses the integrated polynomial loads.
        snap, directory = geometry(case='airfoil-cubic')
        angles = list(range(0, 360, 45))
        opts = dict(factorization='dense', basis_order=3, angle_batch_size=4,
                    mesh_strategy='global', assembly_threads=1, blas_threads=1)
        with execution_scope(opts, limit_blas=True):
            result = solve_monostatic_rcs_2d(snap, [.5], angles, material_base_dir=directory,
                                              compute_condition_number=True)
        self.assertTrue(result['metadata']['quality_gate']['passed'])
        # 6a1e8a5 with global N=-10 at the two axial aspects and broadside.
        expected = {
            'VV': [-.233037060565858-.187361669660608j, 3.784551345889743-7.007446781407421j,
                   -.239697039924668+.187427412224925j],
            'HH': [1.959346591942369+.114765397877729j, 1.179805554154818+5.881419418014361j,
                   1.961856244091696+.030328692829172j],
        }
        for ch in CHANNELS:
            a = amplitudes(result, ch)
            np.testing.assert_allclose(a[[0, 2, 4]], expected[ch], rtol=1e-10, atol=1e-11)
            np.testing.assert_allclose(a[1:4], a[-1:-4:-1], rtol=1e-10, atol=1e-11)

    def test_mixed_step_rotates_with_illumination(self):
        # Rotating both objects and every look by 90 degrees about the phase
        # origin must preserve complex amplitudes, even at the PEC step.
        original, directory = geometry(case='step-mixed')
        rotated = copy.deepcopy(original)
        for segment in rotated['segments']:
            for pair in segment['point_pairs']:
                for x, y in (('x1', 'y1'), ('x2', 'y2')):
                    pair[x], pair[y] = -pair[y], pair[x]
        angles = [0., 13., 89., 123., 180., 258.]
        options = dict(factorization='dense', basis_order=1, assembly_threads=1, blas_threads=1)
        with execution_scope(options, limit_blas=True):
            first, second = [
                solve_monostatic_rcs_2d(scene, [12.], [a+turn for a in angles],
                    material_base_dir=directory, compute_condition_number=True)
                for scene, turn in ((original, 0.), (rotated, 90.))
            ]
        for result in (first, second):
            self.assertTrue(result['metadata']['quality_gate']['passed'])
        for ch in CHANNELS:
            np.testing.assert_allclose(amplitudes(first, ch), amplitudes(second, ch),
                                       rtol=1e-10, atol=1e-11)
