import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from fullwave import solve
from fullwave.__main__ import main
from orchestration.checks.full_wave import bodies


class API(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            mesh = folder/'body.stl'
            bodies.write_stl(mesh, bodies.box([-.1]*3, [.1]*3))
            job = folder/'example.json'
            job.write_text(json.dumps(dict(mesh='body.stl', units='m', frequencies=[.5],
                                           azimuths=[0., 20.], options=dict(minimum=120))))
            stream = io.StringIO()
            with contextlib.redirect_stderr(stream), contextlib.redirect_stdout(stream):
                self.assertEqual(main([str(job), '--plan']), 0)
                out = job.with_suffix('.grim')
                self.assertFalse(out.exists())
                self.assertEqual(main([str(job), '--power-check', 'lossless']), 0)
                before = out.read_bytes()
                self.assertEqual(main([str(job), '--stop-file', str(mesh)]), 130)
                self.assertEqual(before, out.read_bytes())
                with np.load(out, allow_pickle=False) as data:
                    self.assertEqual(data['rcs_complex'].shape, (2, 1, 1, 4))
                    self.assertEqual(str(data['storage_domain']), 'raw_field')
                    record, = json.loads(str(data['full_wave_diagnostics_json']))
                    self.assertEqual(record['power_check']['law'],'lossless')
                    self.assertGreater(record['power_plan']['samples'],1)
                    self.assertGreater(record['target_m'],record['survey_target_m'])
                    self.assertTrue(any('coarser than survey' in s for s in record['alerts']))
            self.assertIn('Estimated', stream.getvalue())
            self.assertIn('coarser than survey',stream.getvalue())

    def test_survey_resolution(self):
        obj = bodies.box([-.04]*3,[.04]*3)
        kw = dict(mesh=obj,frequencies=[.58],azimuths=[0.],progress=None)
        for opts in [dict(quality='survey'),dict(minimum=21,spacing=.015)]:
            q, = solve(**kw,options=opts,plan=True)
            self.assertNotIn('survey_target_m',q)
        with self.assertRaisesRegex(ValueError,'coarser than survey'):
            solve(**kw,options=dict(minimum=50,strict=True))

    def test_bistatic(self):
        t = bodies.box([-.1, -.1, -.06], [.1, .1, .06])
        opts = dict(minimum=180, share=0.)
        coords = [1., 32.]
        other = [-24., 2.]
        def run(a, b):
            f = solve(t, [.5], *a, transmitter=b, options=opts, progress=None)
            return f.field[0,0,0]
        np.testing.assert_allclose(run(coords,other), run(other,coords)[[0,1,3,2]], atol=3.e-5)

    def test_refine_and_limit(self):
        t = bodies.box([-.1]*3, [.1]*3)
        kw = dict(mesh=t, frequencies=[.5], azimuths=[0., 45.], progress=None)
        fine = solve(**kw, options=dict(minimum=140, verify=True))
        self.assertIn('check_max_db', fine.diagnostics[0])
        with self.assertRaisesRegex(ValueError, 'budget'):
            solve(**kw, options=dict(minimum=140, memory_gb=.05))
        with self.assertRaises(InterruptedError):
            solve(**kw, cancel=lambda: True)

    def test_full_change_archive(self):
        from fullwave.solver import _compare
        from fullwave.files import Result
        f = np.array([[1.,.01,.001,0.],[.03,.005,1.e-8,1.e-7]],complex)
        other = f*np.array([1.,.5,2.,.1])
        d = dict(alerts=[])
        change = _compare(f,other,d)
        self.assertEqual(d['check_over_1db_count'],1)
        self.assertEqual(d['check_over_3db_count'],1)
        self.assertEqual(d['check_weak_over_3db_count'],4)
        self.assertTrue(any('weak' in note for note in d['alerts']))
        self.assertAlmostEqual(change[0,1],20*np.log10(2))
        self.assertEqual(change[0,3],0.)
        result = Result(np.array([0.,1.]),np.array([0.]),np.array([.85]),
                        f[:,None,None], [d],change_db=change[:,None,None])
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/'change.grim'
            result.save(out)
            with np.load(out,allow_pickle=False) as data:
                np.testing.assert_array_equal(data['full_wave_change_db'],result.change_db)
