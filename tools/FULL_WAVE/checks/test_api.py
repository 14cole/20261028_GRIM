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
                self.assertEqual(main([str(job)]), 0)
                before = out.read_bytes()
                self.assertEqual(main([str(job), '--stop-file', str(mesh)]), 130)
                self.assertEqual(before, out.read_bytes())
                with np.load(out, allow_pickle=False) as data:
                    self.assertEqual(data['rcs_complex'].shape, (2, 1, 1, 4))
                    self.assertEqual(str(data['storage_domain']), 'raw_field')
            self.assertIn('Estimated', stream.getvalue())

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
