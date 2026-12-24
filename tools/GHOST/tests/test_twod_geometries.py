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
        # Complex monostatic samples at 0.5 GHz, from 0 to 180 degrees in
        # 45-degree steps. These are regression references, renewed when the
        # corner panels changed from halves to fifths of their neighbours,
        # except where the coating ends on metal. Against two converged meshes
        # (P2 and P3, 4600 unknowns, apart by 2.5e-6) the largest error fell
        # from 1.5e-4 to 7.1e-5 in VV and from 1.6e-4 to 1.4e-4 in HH.
        expected = {
            'VV': [-.233039061882297-.187360951023091j, -2.467823002107527+.636264386237336j,
                   3.784571889281592-7.007410198141531j, 1.652744280263877+2.268434451339588j,
                   -.239698235875880+.187427409952930j],
            'HH': [1.959332072778336+.114774874574451j, 2.403065414887282-.029740683281924j,
                   1.179784926488286+5.881414412711496j, -.912233516135067-2.429278979439397j,
                   1.961828083657981+.030312486471493j],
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
        # Global N=-10 at the two axial aspects and broadside, renewed with the
        # P1 values above. The largest error over the P1 test's angles fell from
        # 2.9e-5 to 8.8e-6 in VV and stayed at 1.1e-4 in HH.
        expected = {
            'VV': [-.233036822138195-.187361728805480j, 3.784542934708730-7.007462611987662j,
                   -.239696715166264+.187427426197238j],
            'HH': [1.959347231832993+.114766624298550j, 1.179805192307722+5.881419082278954j,
                   1.961855854435015+.030327508460534j],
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
