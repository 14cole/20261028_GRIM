"""Do not spend a coarse solve when the paired fine grid cannot be started."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import solve
from fullwave import solver,volume
from fullwave.forecast import prepared_bytes
from orchestration.checks.full_wave.bodies import ball_mesh,box


class PairedBudget(TestCase):
    def setUp(self):
        self.args = dict(mesh=box([-.032]*3,[.032]*3),frequencies=[.7],
                         azimuths=[18.,137.],elevations=[9.],progress=None)
        self.opts = dict(quality='survey',minimum=120,threads=1,verify=True)

    def reject_second(self,component,method):
        a,b = solve(**self.args,options=self.opts,plan=True)
        self.assertLess(a['estimated_bytes'],b['estimated_bytes'])
        cap = (a['estimated_bytes']+b['estimated_bytes'])/2.e9
        small = dict(self.opts,memory_gb=cap)
        with patch.object(component,method,side_effect=AssertionError("Started a costly solve")) as called:
            with self.assertRaisesRegex(ValueError,'budget'):
                solve(**self.args,options=small)
        called.assert_not_called()

    def test_surface(self):
        self.reject_second(solver,'_run')

    def test_volume(self):
        self.opts.update(volume_cells=10)
        self.args.update(blocks={'*':dict(minus='test',plus='air')},materials=dict(test=dict(eps=1.4)))
        self.reject_second(volume,'_grid')

    def test_coupled(self):
        ball = ball_mesh(.08,1)
        self.args.update(mesh=(np.concatenate([ball,.5*ball]),np.repeat([0,1],len(ball)),('a','m')),
                         blocks=dict(a=dict(minus='v',plus='air'),m=dict(minus='pec',plus='v')),
                         materials=dict(v=dict(eps=dict(diagonal=[1.5]*3))))
        self.opts.update(volume_cells=6)
        self.reject_second(volume,'_grid')


    def test_coupled_reprepare(self):
        ball = ball_mesh(.06,1)
        args = dict(self.args,mesh=(np.concatenate([ball,.5*ball]),np.repeat([0,1],len(ball)),('a','m')),
                    azimuths=[9.],blocks=dict(a=dict(minus='v',plus='air'),m=dict(minus='pec',plus='v')),
                    materials=dict(v=dict(eps=1.45)),options=dict(self.opts,volume_cells=6))
        regular = solve(**args)
        self.assertGreater(regular.diagnostics[0]['coarser']['next_grid_bytes'],0)
        with patch('fullwave.forecast.prepared_bytes',return_value=10**13):
            renewed = solve(**args)
        for a,b in zip(regular.comparison(),renewed.comparison()):
            np.testing.assert_allclose(a,b,rtol=5.e-9,atol=1.e-12)

    def test_surface_reprepare(self):
        events = []
        saved = solver._run
        def solve_grid(*a,**kw):
            events.append('solve')
            return saved(*a,**kw)
        with patch.object(solver,'_run',solve_grid):
            actual = solve(**dict(self.args,progress=events.append),options=self.opts)
        self.assertEqual(sum('before assembly' in s for s in events[:events.index('solve')]),2)
        self.assertGreater(actual.diagnostics[0]['coarser']['next_grid_bytes'],0)
        with patch('fullwave.forecast.prepared_bytes',return_value=10**13):
            alternate = solve(**self.args,options=self.opts)
        self.assertNotIn('next_grid_bytes',alternate.diagnostics[0]['coarser'])
        self.assertIn('Rebuild',str(alternate.diagnostics[0]['coarser']['notes']))
        for a,b in zip(actual.comparison(),alternate.comparison()):
            np.testing.assert_allclose(a,b,rtol=5.e-10,atol=1.e-12)

    def test_array_views(self):
        a = np.zeros(10000)
        n = prepared_bytes([a[:30],a[30:],a])
        self.assertGreaterEqual(n,a.nbytes)
        self.assertLess(n,a.nbytes*1.1)
