"""Opt-in regional coupling for lossy PEC coatings."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution.options import coating_potential, execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.checkpoints import input_identity
from ghost_backend.twod.formulations.combined_regions import (
    _absorbing_coating, _core_attenuated, couplings,
)
from ghost_backend.twod.solver import solve_monostatic_rcs_2d


FLAG = 'GHOST_2D_COATING_POTENTIAL'


def cylinder(n, material='9 -1.5 2.5 -1.2'):
    theta = -2*np.pi*np.arange(n)/n
    unit = np.column_stack((np.cos(theta), np.sin(theta)))
    lines = ['Title: Lossy annulus']
    for name, kind, radius in [('outer', 3, .14), ('core', 4, .098)]:
        lines.extend(['Segment: ' + name, f'properties: {kind} 1 0 1 0'])
        for a, b in zip(unit, np.roll(unit, -1, axis=0)):
            lines.append(' '.join(f'{x:.14g}' for x in radius*np.r_[a, b]))
    text = '\n'.join(lines + ['IBCS_Resistances:', '', 'Dielectrics:', '1 ' + material, ''])
    return build_geometry_snapshot(*parse_geometry(text))


def solve(snapshot, mode, method='dense', frequencies=(1.,), directory=None):
    settings = dict(basis_order=1, assembly_threads=1, blas_threads=1,
                    mesh_strategy='global', factorization=method)
    with patch.dict(os.environ, {FLAG: mode}), execution_scope(settings, limit_blas=True):
        result = solve_monostatic_rcs_2d(
            snapshot, list(frequencies), [0., 17., 37.], material_base_dir=directory,
            geometry_units='meters', compute_condition_number=True, strict_quality_gate=True)
    fields = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag'])
                       for r in result['samples']]).reshape(-1, 2)
    return fields, result['metadata']


def layout():
    return dict(ifaces=[dict(r_m=-1, r_p=1, robin_alpha_elements=np.zeros(3), eids=range(3)),
                        dict(r_m=1, r_p=0, eids=range(3, 6))],
                region_ifaces={0: [1], 1: [0, 1]},
                region_props={0: dict(k=1., has_incident=True),
                              1: dict(k=4-1j, eps=4-2j, mu=1., has_incident=False)})


class CoatingPotentialTests(unittest.TestCase):
    def test_option_scope_and_checkpoints(self):
        inputs = dict(geometry_snapshot=cylinder(32))
        with patch.dict(os.environ, {FLAG: ''}):
            self.assertEqual(coating_potential(), 'standard')
            baseline = input_identity(inputs, {}, 'double', False)
            os.environ[FLAG] = 'absorbing'
            with execution_scope({}):
                os.environ[FLAG] = 'incorrect'
                self.assertEqual(coating_potential(), 'absorbing')
                self.assertNotEqual(input_identity(inputs, {}, 'double', False), baseline)
            with self.assertRaisesRegex(ValueError, FLAG):
                with execution_scope({}):
                    self.fail('Invalid option reached solve')

    def test_only_coating_sources_change(self):
        mesh = SimpleNamespace(elements=[
            SimpleNamespace(node_ids=(i, (i+1) % 3)) for i in range(3)] * 2)
        for reverse in (True, False):
            data = layout()
            if reverse:
                for face in data['ifaces']:
                    face['r_m'], face['r_p'] = face['r_p'], face['r_m']
            with patch.dict(os.environ, {FLAG: 'absorbing'}):
                values = couplings(mesh, data)
                self.assertIs(values, couplings(mesh, data))
            sign = -1 if reverse else 1
            self.assertEqual(values, {(0, 1): sign/(1j*(4-1j)), (1, 1): -sign/(1j*(4-1j)),
                                      (1, 0): -sign/1j})

    def test_eligibility(self):
        with patch.dict(os.environ, {FLAG: 'absorbing'}):
            def eligible(d):
                return _absorbing_coating(d, [True, True])
            self.assertIsNone(_absorbing_coating(layout(), [True, False]))
            for key, value in [('k', 1.), ('k', 1-.01j), ('k', 1+.5j), ('k', -1-1j),
                               ('eps', 1+.1j), ('mu', -1.), ('has_incident', True)]:
                d = layout()
                d['region_props'][1][key] = value
                self.assertIsNone(eligible(d))
            d = layout()
            d['region_props'][1]['k'] = 2*np.pi-1j
            self.assertEqual(eligible(d), 1)
            d['ifaces'][0]['robin_alpha_elements'][1] = 1.
            self.assertIsNone(eligible(d))
            d = layout()
            d['ifaces'][0]['r_m'] = 2
            self.assertIsNone(eligible(d))

    def test_cylinder_convergence_and_condition(self):
        # 55-digit circular harmonics, m=0..23. Enforce TE zero slope
        # or TM zero field at the PEC, match scaled flux at r=.14 m.
        exact = np.array([-1.4286561839269392-1.047686009112851j,
                           1.3934849794583211+.5407927643847365j])
        _, original = solve(cylinder(128), 'standard')
        coarse, _ = solve(cylinder(64), 'absorbing')
        fine, meta = solve(cylinder(128), 'absorbing')
        self.assertTrue(meta['absorbing_coating_used'])
        self.assertLess(meta['condition_est_max'], original['condition_est_max']/5)
        error = np.max(abs(fine/exact-1), axis=0)
        self.assertTrue(np.all(error < .002))
        self.assertTrue(np.all(error < .35*np.max(abs(coarse/exact-1), axis=0)))
        with patch.dict(os.environ, {'GHOST_HMATRIX_MIN_UNKNOWNS': '1'}):
            compressed, info = solve(cylinder(128), 'absorbing', 'compressed')
        self.assertTrue(info['absorbing_coating_used'])
        np.testing.assert_allclose(compressed, fine, atol=1e-10, rtol=0)

    def test_dispersive_sweep_does_not_reuse_a_sign_across_frequencies(self):
        with TemporaryDirectory() as directory:
            Path(directory, 'coat.csv').write_text(
                'frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                '900000000,9,-1.5,2.5,-1.2\n1000000000,4,-0.0001,1,0\n')
            fields, meta = solve(cylinder(64, 'coat.csv'), 'absorbing',
                                 frequencies=(.9, 1.), directory=directory)
        self.assertTrue(meta['absorbing_coating_used'])
        self.assertEqual([r['metadata']['absorbing_coating_used']
                          for r in meta['frequency_metadata']], [True, False])
        weak, _ = solve(cylinder(64, '4 -0.0001 1 0'), 'standard')
        np.testing.assert_array_equal(weak, fields[3:])

    def test_core_only_at_complementary_resonances(self):
        # 55-digit concentric-cylinder expansion through |n| = 23. Impose
        # zero TE slope or TM trace at a=.098 m, then match the field and
        # its permittivity/permeability-scaled radial derivative at b=.14 m.
        # At 1 GHz the first two coatings pass the two-face attenuation
        # screen, the last one lies below it. Use 256 sides to reduce faceting error.
        for material, vv, hh in (
                ('19.90317267 -8.055637001 1 0',
                 -4.0195233623070665-1.779008845186964j, 4.1269855929612795+0.1711817070535178j),
                ('26.94255526 -9.758631043 1 0',
                 -3.3832242673565758-1.8038218642563597j, 3.4777956493455493+0.6645053085018539j),
                ('82.66219848 -19.27751038 1 0',
                 -3.7139683016458975-2.754674459651623j, 4.420384970455169+1.3860034737571993j)):
            with self.subTest(material=material):
                values, info = solve(cylinder(256, material), 'core')
                self.assertTrue(info['core_coating_used'])
                self.assertTrue(info['quality_gate']['passed'])
                self.assertLess(info['condition_est_max'], 1e5)
                self.assertLess(np.max(abs(values/[vv, hh]-1)), .001)

    def test_core_changes_only_the_coating_source_on_the_pec(self):
        mesh = SimpleNamespace(elements=[
            SimpleNamespace(node_ids=(i, (i+1) % 3), length=3.) for i in range(3)] * 2)
        for mode in ('standard', 'absorbing', 'core'):
            data = layout()
            data['region_props'][1]['k'] = 10-1j
            with patch.dict(os.environ, {FLAG: mode}):
                values = couplings(mesh, data)
            g = 1/(1j*(10-1j))
            self.assertEqual(values, {(0, 1): g if mode == 'core' else -g,
                                      (1, 1): g, (1, 0): -1/1j})
        with patch.dict(os.environ, {FLAG: 'core'}):
            data = layout()
            data['ifaces'][0]['robin_alpha_elements'][2] = 1
            self.assertIsNone(_absorbing_coating(data, [True, True], mesh))
            data = layout()
            data['ifaces'][0]['r_m'] = 2
            self.assertIsNone(_absorbing_coating(data, [True, True], mesh))
            for key, value in [('k', 1.), ('k', 1+.001j), ('k', complex(np.nan, -1)),
                               ('eps', 1+.1j), ('mu', -1.), ('has_incident', True)]:
                data = layout()
                data['region_props'][1][key] = value
                self.assertIsNone(_absorbing_coating(data, [True, True], mesh))

    def test_core_dispersive_sweep_and_checkpoint_identity(self):
        inputs = dict(geometry_snapshot=cylinder(32))
        identities = []
        for mode in ('standard', 'absorbing', 'core'):
            with patch.dict(os.environ, {FLAG: mode}):
                identities.append(input_identity(inputs, {}, 'double', False))
        self.assertNotEqual(identities[0], identities[2])
        self.assertNotEqual(identities[1], identities[2])
        with TemporaryDirectory() as directory:
            Path(directory, 'coat.csv').write_text(
                'frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                '900000000,4,0,1,0\n1000000000,4,-.001,1,0\n1100000000,9,-1.5,2.5,-1.2\n')
            fields, meta = solve(cylinder(96, 'coat.csv'), 'core',
                                 frequencies=(.9, 1., 1.1), directory=directory)
        self.assertTrue(meta['core_coating_used'])
        self.assertEqual([r['metadata']['core_coating_used']
                          for r in meta['frequency_metadata']], [False, False, True])
        lossless, _ = solve(cylinder(96, '4 0 1 0'), 'standard', frequencies=(.9,))
        np.testing.assert_array_equal(fields[:3], lossless)
        weak, _ = solve(cylinder(96, '4 -.001 1 0'), 'standard')
        np.testing.assert_array_equal(fields[3:6], weak)

    def test_core_attenuation_scale_and_components(self):
        def loop(offset, scale):
            return [SimpleNamespace(node_ids=(i+offset, (i+1)%4+offset, 100+i),
                                    length=scale*np.pi/2) for i in range(4)]
        for scale in (.001, 1., 1000.):
            mesh = SimpleNamespace(elements=loop(0, scale))
            self.assertTrue(_core_attenuated(mesh, range(4), (20-1j)/scale))
            self.assertFalse(_core_attenuated(mesh, range(4), (20-.99j)/scale))
        mesh = SimpleNamespace(elements=loop(0, .8)+loop(4, .7))
        self.assertFalse(_core_attenuated(mesh, range(8), 20-1j))
        self.assertTrue(_core_attenuated(mesh, reversed(range(8)), 20-2j))
        mesh.elements[0].length = float('nan')
        self.assertFalse(_core_attenuated(mesh, range(8), 20-2j))
