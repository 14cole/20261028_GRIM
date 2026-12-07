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
        for controls in ({'panels_per_primitive': 2}, {'enforce_mesh_density': False}):
            with self.subTest(controls=controls):
                with self.assertRaisesRegex(ValueError, 'Solve specified mesh'):
                    self.request(True, **controls)
                with self.assertRaisesRegex(ValueError, 'Solve specified mesh'):
                    self.request(mesh_strategy='adaptive', **controls)
        for invalid in [0, -4, True, 1.5, '1']:
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, 'positive integer'):
                self.request(panels_per_primitive=invalid)
        self.assertTrue(self.request(panels_per_primitive=2)['execution_options']['enforce_mesh_density'])
        self.assertNotIn('panels_per_primitive', self.request(enforce_mesh_density=False))

    def test_per_primitive_recovery_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'square.geo'
            source.write_text(GEO)
            snapshot = build_geometry_snapshot(*parse_geometry(GEO))
            original = deepcopy(snapshot)
            request = self.request(basis_order=3, panels_per_primitive=2,
                                   mesh_grading=False, enforce_mesh_density=False)
            worker = _SolveWorker(snapshot, str(source), tmp, request['frequencies_ghz'],
                                  request['angles_deg'], request['units'], DEFAULT_QUALITY,
                                  mesh_certification=False, solver_method=request['solver_method'],
                                  execution_options=request['execution_options'], preflight_setup=request,
                                  recovery_root=tmp, abort_event=Event())
            errors = []
            worker.error.connect(errors.append)
            with cpu_allocation_scope(1):
                worker.run()
            self.assertEqual(errors, [])
            self.assertEqual(snapshot, original)
            self.assertEqual(source.read_text(), GEO)
            run = RecoveryRun.open(worker.recovery.directory)
            self.assertEqual(run.completed(), request['frequencies_ghz'])
            captured = run.arguments({})['geometry_snapshot']['segments']
            self.assertEqual([segment['properties'][1] for segment in captured], ['2', '2'])
            result = run.result()
            self.check_mesh(result['metadata'])
            combined = Path(tmp) / 'combined.grim'
            export_run(result, [combined], lambda single, path: export_solver_result(
                single, path, context={}, source_path=str(source), history='test export'))
            frequency_files = list((run.directory / 'completed').glob('*.grim'))
            self.assertEqual(len(frequency_files), 2)
            for path in [combined, *frequency_files]:
                with self.subTest(path=path.name), np.load(path, allow_pickle=False) as exported:
                    metadata = json.loads(str(exported['solver_metadata_json']))['metadata']
                    self.check_mesh(metadata)
                    for entry in metadata.get('frequency_metadata', []):
                        self.check_mesh(entry['metadata'])

    def check_mesh(self, metadata):
        self.assertEqual(metadata['panel_count'], 8)
        self.assertEqual(metadata['polynomial_degree'], 3)
        self.assertEqual(metadata['panels_per_primitive'], 2)
        self.assertIs(metadata['execution_options']['enforce_mesh_density'], False)
        self.assertIs(metadata['mesh_convergence_certified'], False)


if __name__ == '__main__':
    unittest.main()
