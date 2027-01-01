"""Public verification and refusal paths for a full physical prism coating."""
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import solve,prisms
from fullwave.materials import C0
from orchestration.checks.full_wave.bodies import box
from .coated_suite import model
from .metrics import score
from .prism_sweeps import inputs


def cube():
    return box([-.05]*3,[.05]*3)


OPT = dict(prism_intervals=1,threads=1,quality='survey',minimum=48)


class PrismAPI(TestCase):
    def test_series(self):
        mesh,az,el,desc,g,refs = inputs('sphere',1.5,'survey')
        result = solve(mesh,[g],az,el,**desc,progress=None,options=OPT)
        x = result.field.reshape(-1,4)
        s = score(x[:,:2],refs['series'])
        self.assertLess(s['worst_dB'],.6)
        self.assertLess(s['relative_complex_peak'],.12)
        self.assertLess(abs(x[:,2:]).max(),.0004)
        p = result.diagnostics[0]['prisms']
        self.assertAlmostEqual(p['volume_m3'],p['integrated_m3'],places=12)

    def test_verified_and_paged(self):
        def run(**extra):
            return solve(cube(),[.75],[11.,31.,57.],[-15.,35.],transmitter=(37.,51.),
                         **model('layer'),options=dict(OPT,**extra),progress=None)
        out = run(algorithm='dense',verify=True)
        record = out.diagnostics[0]
        self.assertEqual(record['prisms']['intervals'],2)
        self.assertEqual(record['coarser']['prisms']['intervals'],1)
        with TemporaryDirectory() as temp:
            alt = run(algorithm='symmetric',verify=True,leaf_size=128,scratch_dir=temp)
            np.testing.assert_allclose(out.field,alt.field,rtol=4.e-3,atol=2.e-7)
        self.assertTrue(np.isfinite(out.field).all())

    def test_repeated_media(self):
        data = model('layer')
        data['materials']['b'] = dict(eps=[4.,-.1],mu=[1.7,-.4])
        data['blocks']['*']['layers'] = [dict(material=n,thickness_m=.002)
                                         for n in ('outer','b','outer','b','outer')]
        first, = solve(cube(),[.3],[0.],options=OPT,**data,progress=None,plan=True)
        p = first['prisms']
        self.assertEqual(p['materials'],5)
        self.assertAlmostEqual(p['volume_m3'],.12**3-.1**3,places=12)
        data['materials']['b'] = data['materials']['outer']
        merged, = solve(cube(),[.3],[0.],options=OPT,**data,progress=None,plan=True)
        self.assertEqual(merged['prisms']['materials'],1)
        self.assertAlmostEqual(merged['prisms']['volume_m3'],p['volume_m3'],places=12)

    def test_resolution_warning(self):
        args = model('layer')
        args['materials']['outer'] = dict(eps=[16.,-.004],mu=1.)
        args['blocks']['*']['layers'][0]['thickness_m'] = C0/(16*.75e9)
        record, = solve(cube(),[.75],[15.],options=OPT,**args,plan=True,progress=None)
        self.assertGreater(record['prisms']['depth_check']['maximum'],1.)
        self.assertTrue(any('prism_intervals' in x for x in record['alerts']))

    def test_tilted_stack(self):
        from .bevel_wave import surface
        from .plane_prism import STACKS,cell
        theta = np.zeros(3)
        phi = np.array([0.,90.,45.])
        for name in ('air','matched','middle'):
            stack = STACKS[name]
            slopes = [0.,2.3,10.]
            for depth in (1,3):
                answer = prisms.tilted_transfer(2.*np.pi,stack,depth,slopes)
                for s,expected in zip(slopes,answer):
                    a,_ = cell(2.*np.pi,stack,theta,phi,.05,depth,shear=s)
                    np.testing.assert_allclose(a[0,1,1],expected,atol=1.e-10)
                    np.testing.assert_allclose(a[2,0,1],.5*(answer[0]-expected),atol=1.e-10)
        with self.assertRaises(InterruptedError):
            prisms.tilted_transfer(1.,STACKS['thin'],1,slopes,lambda:True)
        point,spec = surface('point',24,False)
        record, = solve(point,[1.7],[0.],options=dict(OPT,miter_limit=12.),
                        **spec,plan=True,progress=None)
        check = record['prisms']['shear_check']
        self.assertGreater(check['maximum_slope'],9.)
        self.assertGreater(check['maximum_change'],check['threshold'])
        self.assertLess(record['prisms']['depth_check']['maximum'],.01)
        self.assertTrue(any('Tilted prism edges' in msg for msg in record['alerts']))
        small, = solve(cube(),[.3],[0.],options=OPT,**model('layer'),plan=True,progress=None)
        self.assertFalse(any('Tilted prism edges' in msg for msg in small['alerts']))

    def test_refusals(self):
        def run(data,**extra):
            solve(cube(),[.3],[13.],options=dict(OPT,**extra),progress=None,plan=True,**data)
        with self.assertRaisesRegex(ValueError,'automatic layers'):
            run({})
        for bad in (dict(algorithm='cyclic'),dict(bevel_ratio=3.),dict(prism_intervals=False),
                    dict(prism_intervals=1.5),dict(prism_intervals=0),dict(volume_cells=10)):
            with self.assertRaisesRegex(ValueError,'prism_intervals'):
                run(model('layer'),**bad)
        with patch.object(prisms,'element',side_effect=AssertionError('integrated before size check')):
            with self.assertRaisesRegex(ValueError,'prisms need'):
                run(model('layer'),prism_intervals=20000,memory_gb=.1)
        stopped = False
        def notify(msg):
            nonlocal stopped
            stopped |= 'layer prisms' in msg
        with self.assertRaises(InterruptedError):
            solve(cube(),[1.],[15.],options=OPT,**model('layer'),progress=notify,cancel=lambda:stopped)
