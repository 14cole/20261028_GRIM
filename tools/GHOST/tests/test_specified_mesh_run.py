"""Specified-mesh overrides apply to the captured run and its exported fields."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from threading import Event
import unittest

import numpy as np

from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.recovery_export import export_run
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.runs.quality import specified_mesh_lines
from ghost_backend.runs.setup import DEFAULT_QUALITY, two_d_request
from ghost_backend.ui.solver import _SolveWorker


GEO = """title: two-segment square
segment: first
properties: 2 -20 0 0 0
0 0 0 0.04
0 0.04 0.04 0.04
segment: second
properties: 2 0 0 0 0
0.04 0.04 0.04 0
0.04 0 0 0
"""


class SpecifiedMeshRunTest(unittest.TestCase):
    def request(self, certified=False, **controls):
        return two_d_request([1., 1.1], [0., 90.], 'meters', certified, 'standard',
                             'monostatic', [], controls={'mesh_strategy': 'global', **controls})

    def test_restrictions(self):
        for controls in ({'panels_per_primitive': 2}, {'panels_per_wavelength': 10}, {'enforce_mesh_density': False}):
            with self.subTest(controls=controls):
                with self.assertRaisesRegex(ValueError, 'Solve specified mesh'):
                    self.request(True, **controls)
                with self.assertRaisesRegex(ValueError, 'Solve specified mesh'):
                    self.request(mesh_strategy='adaptive', **controls)
        for field in ('panels_per_primitive', 'panels_per_wavelength'):
            for invalid in [0, -4, True, 1.5, '1']:
                with self.subTest(field=field, invalid=invalid), self.assertRaisesRegex(ValueError, 'positive integer'):
                    self.request(**{field: invalid})
        with self.assertRaisesRegex(ValueError, 'one mesh density unit'):
            self.request(panels_per_primitive=2, panels_per_wavelength=10)
        for coarse in (1, 2, 3):
            with self.subTest(panels_per_wavelength=coarse):
                with self.assertRaisesRegex(ValueError, 'Enter 4 or more panels per wavelength'):
                    self.request(panels_per_wavelength=coarse)
                request = self.request(panels_per_wavelength=coarse, enforce_mesh_density=False)
                self.assertEqual(request['panels_per_wavelength'], coarse)
        self.assertTrue(self.request(panels_per_wavelength=4)['execution_options']['enforce_mesh_density'])
        self.assertTrue(self.request(panels_per_primitive=2)['execution_options']['enforce_mesh_density'])
        self.assertNotIn('panels_per_primitive', self.request(enforce_mesh_density=False))

    def solve_and_reopen(self, directory, text, request):
        source = directory / 'square.geo'
        source.write_text(text)
        snapshot = build_geometry_snapshot(*parse_geometry(text))
        original = deepcopy(snapshot)
        worker = _SolveWorker(snapshot, str(source), str(directory), request['frequencies_ghz'],
                              request['angles_deg'], request['units'], DEFAULT_QUALITY,
                              mesh_certification=False, solver_method=request['solver_method'],
                              execution_options=request['execution_options'], preflight_setup=request,
                              recovery_root=str(directory), abort_event=Event())
        errors = []
        worker.error.connect(errors.append)
        with cpu_allocation_scope(1):
            worker.run()
        self.assertEqual(errors, [])
        self.assertEqual(snapshot, original)
        self.assertEqual(source.read_text(), text)
        run = RecoveryRun.open(worker.recovery.directory)
        self.assertEqual(run.completed(), request['frequencies_ghz'])
        return run

    def test_density_recovery_and_export(self):
        for unit, count, signed_n, expected_panels, floor in (
                ('panels_per_primitive', 2, '2', 8, False),
                ('panels_per_wavelength', 20, '-20', 12, True)):
            with self.subTest(unit=unit), tempfile.TemporaryDirectory() as tmp:
                request = self.request(basis_order=3, mesh_grading=False, enforce_mesh_density=floor,
                                       **{unit: count})
                run = self.solve_and_reopen(Path(tmp), GEO, request)
                captured = run.arguments({})['geometry_snapshot']['segments']
                self.assertEqual([segment['properties'][1] for segment in captured], [signed_n, signed_n])
                result = run.result()
                combined = Path(tmp) / 'combined.grim'
                export_run(result, [combined], lambda single, path: export_solver_result(
                    single, path, context={}, source_path=str(Path(tmp) / 'square.geo'), history='test export'))
                frequency_files = list((run.directory / 'completed').glob('*.grim'))
                self.assertEqual(len(frequency_files), 2)
                records = [result['metadata']]
                for path in [combined, *frequency_files]:
                    with np.load(path, allow_pickle=False) as exported:
                        metadata = json.loads(str(exported['solver_metadata_json']))['metadata']
                        records.append(metadata)
                        records.extend(entry['metadata'] for entry in metadata.get('frequency_metadata', []))
                for metadata in records:
                    self.assertEqual(metadata['panel_count'], expected_panels)
                    self.assertEqual(metadata['polynomial_degree'], 3)
                    self.assertEqual(metadata[unit], count)
                    self.assertIs(metadata['execution_options']['enforce_mesh_density'], floor)
                    self.assertIs(metadata['mesh_convergence_certified'], False)
                    if unit == 'panels_per_wavelength':
                        self.assertNotIn('panels_per_primitive', metadata)
                        self.assertIn('20 panels per wavelength, global sizing', specified_mesh_lines(metadata)[0])

    def test_local_wavelength_override_matches_geometry_n(self):
        saved = GEO.replace('properties: 2 -20', 'properties: 2 -10').replace(
            'properties: 2 0', 'properties: 2 -10')
        settings = dict(basis_order=3, mesh_grading=False, mesh_strategy='local')
        with tempfile.TemporaryDirectory() as tmp:
            run = self.solve_and_reopen(Path(tmp), GEO, self.request(panels_per_wavelength=10, **settings))
            overridden = run.result()
            self.assertIn('10 panels per wavelength, local sizing', specified_mesh_lines(overridden['metadata'])[0])
            reference = self.solve_and_reopen(Path(tmp), saved, self.request(**settings)).result()
            self.assertNotIn('panels_per_wavelength', reference['metadata'])

            def fields(result, pol):
                return [complex(row['rcs_amp_real'], row['rcs_amp_imag'])
                        for row in result['co_solved_samples'][pol]]
            for pol in ('VV', 'HH'):
                np.testing.assert_allclose(fields(overridden, pol), fields(reference, pol), rtol=1e-12, atol=1e-14)


if __name__ == '__main__':
    unittest.main()
