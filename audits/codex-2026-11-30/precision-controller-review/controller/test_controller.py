"""Regression checks for the opt-in controller policy. Run with the candidate's GHOST on PYTHONPATH."""
import json
from pathlib import Path
import unittest

import numpy as np
from ghost_backend.execution.options import efficient_defaults, execution_scope, validate_for_run, validate_options
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.hpc.scheduler import predict_2d_resources_many
from ghost_backend.twod.adaptive_geometry import candidate_meshes, mesh_route
from ghost_backend.twod.preparation import prepare_geometry

HERE=Path(__file__).resolve().parent
FILE=HERE/'inputs/kite-n33.geo'

def snapshot(text):
    return build_geometry_snapshot(*parse_geometry(text))

def settings():
    return dict(efficient_defaults(),research_small_job_p3=True,assembly_threads=1,blas_threads=1)

class ControllerTests(unittest.TestCase):
    def test_default_and_validation(self):
        self.assertNotIn('research_small_job_p3',validate_options({}))
        for invalid in ['true',1,0,None]:
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError,'must be true or false'):
                validate_options({'research_small_job_p3':invalid})
        self.assertTrue(validate_options(settings())['research_small_job_p3'])
        for kwargs in [dict(kind='bor'),dict(scattering='bistatic'),dict(precision='single')]:
            with self.subTest(kwargs=kwargs),self.assertRaisesRegex(ValueError,'requires a double-precision'):
                validate_for_run(settings(),**kwargs)

    def test_small_explicit_and_capped_meshes(self):
        geo=FILE.read_text()
        for count,expected,enabled in [(33,'submitted_p2_p3',True),(33,'linear',False),(600,'linear',True),(-600,'hp',True)]:
            with self.subTest(count=count, enabled=enabled):
                snap=snapshot(geo.replace('properties: 2 33 ',f'properties: 2 {count} '))
                _,_,media,scale=prepare_geometry(snap,None,'meters')
                with execution_scope(settings()):
                    self.assertEqual(mesh_route(snap,media,[4.2],scale,research_small_job_p3=enabled)[0],expected)
                    if enabled and expected=='linear':
                        with self.assertRaisesRegex(ValueError,'unavailable'):
                            candidate_meshes(snap,media,1.5,True,[4.2],scale,research_small_job_p3=enabled)
                    else:
                        phases=candidate_meshes(snap,media,1.5,True,[4.2],scale,research_small_job_p3=enabled)
                        self.assertEqual([r[2] for r in phases],[1,1] if expected=='linear' else [2,3])
                        if expected=='submitted_p2_p3':
                            self.assertTrue(all(r[1] is snap for r in phases))

    def test_hpc_forecast_matches_public_degree_and_unknown_counts(self):
        with execution_scope(settings()):
            forecast=predict_2d_resources_many(str(FILE),[4.2],['TE','TM'],'meters',100000,1.5,180,solver_method='auto')
        direct=json.loads((HERE/'runs/research-0/record.json').read_text())
        for (frequency,pol),row in forecast.items():
            self.assertEqual(frequency,4.2)
            record=next(v for v in direct['metadata']['backend_selection']['meshes'] if v['phase']=='fine' and v['polarization']==pol)
            self.assertEqual(row['fine_system_dofs'],record['unknowns'])
            self.assertEqual(row['panels'],row['fine_panels'])
            self.assertGreater(row['fine_nodes'],row['nodes'])

    def test_every_published_phase_uses_production_gate(self):
        for name in ['research-0','single','compressed']:
            d=json.loads((HERE/'runs'/name/'record.json').read_text())
            self.assertTrue(d['passed'],d.get('reason')); meta=d['metadata']
            self.assertEqual(meta['adaptive_mesh']['strategy'],'submitted_p2_p3')
            for c in (meta['mesh_convergence'].get('channels') or {'single':meta['mesh_convergence']}).values():
                self.assertEqual((c['base_polynomial_degree'],c['fine_polynomial_degree']),(2,3))
                self.assertEqual(c['base_panel_count'],c['fine_panel_count'])
                self.assertTrue(c['quadrature_qualification_checked'] and c['base_quality_gate']['passed'] and c['fine_quality_gate']['passed'])
        for name,needle in [('specified','requires a certified'),('invalid','must be true or false'),
                            ('quality','Quality gate failed'),('reject','mesh convergence failed'),('bistatic','monostatic')]:
            d=json.loads((HERE/'runs'/name/'record.json').read_text())
            self.assertFalse(d['passed']);self.assertIn(needle,d['reason'])
            self.assertFalse((HERE/'runs'/name/'fields.npz').exists())

    def test_multifrequency_publication(self):
        path=HERE/'runs/multi'
        result=json.loads((path/'record.json').read_text())
        self.assertTrue(result['passed'],result.get('reason'))
        records=result['metadata']['frequency_metadata']
        self.assertEqual([r['frequency_ghz'] for r in records],[4.2,3.1])
        for r in records:
            self.assertEqual(r['metadata']['adaptive_mesh']['strategy'],'submitted_p2_p3')
        with np.load(path/'fields.npz') as fields:
            for frequency in [4.2,3.1]:
                use=fields['sample_ghz']==frequency
                np.testing.assert_array_equal(fields['sample_angles'][use],np.arange(0,360,2))
                for pol in ['TE','TM']:
                    self.assertTrue(np.all(np.isfinite(fields[pol][use])))

    def test_unchanged_default_and_raw_p3_publication(self):
        for k in range(3):
            for other,reference in [('shipping-off','shipping'),('research','direct-p3')]:
                ref=reference if reference=='direct-p3' else f'{reference}-{k}'
                with np.load(HERE/f'runs/{other}-{k}/fields.npz') as got,np.load(HERE/f'runs/{ref}/fields.npz') as expected:
                    self.assertEqual(sorted(got.files),sorted(expected.files))
                    for channel in expected.files: np.testing.assert_array_equal(got[channel],expected[channel])

if __name__=='__main__':unittest.main()
