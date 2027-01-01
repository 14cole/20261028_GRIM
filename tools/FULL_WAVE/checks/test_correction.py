"""The public lower-accuracy inverse must still check the accurate operator."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from fullwave import solve
from fullwave.hierarchy import plan
from fullwave.solver import Options
from orchestration.checks.full_wave.bodies import box


class Correction(unittest.TestCase):
    def test_options(self):
        base = dict(algorithm='symmetric',factor_tolerance=.002)
        for extra in (dict(factor_tolerance=0.),dict(factor_tolerance=.031),
                      dict(factor_tolerance=True),dict(factor_tolerance=float('nan')),
                      dict(algorithm='dense'),dict(algorithm='auto'),
                      dict(precision='double'),dict(compress_joins=True),
                      dict(rank_tolerance=1.e-6)):
            with self.subTest(options=extra),self.assertRaisesRegex(ValueError,'factor_tolerance'):
                Options(**{**base,**extra}).settings()
        Options(**base).settings()

    def test_resident_estimates(self):
        args = 12408,[6102,6306],270,2,'auto',1.e-5,512,6_000_000_000
        for disk in [False,True]:
            full = plan(*args,disk)
            work = plan(*args,disk,factor_tolerance=.015)
            self.assertGreater(work['estimate'],full['estimate'])
            self.assertGreater(work['correction_work_bytes'],0)
            self.assertGreater(work['retained_operator_work_bytes'],0)
            if disk:
                self.assertGreaterEqual(work['minimum_with_disk'],full['minimum_with_disk'])

    def test_public(self):
        mesh = box([-.112,-.047,-.091],[.112,.047,.091])
        mesh[(mesh>0).all(axis=-1)] += [.02,.006,-.011]
        opts = dict(quality='survey',minimum=170,leaf_size=128,threads=1,
                    angular_interpolation=False)
        kw = dict(mesh=mesh,azimuths=[-62.,71.],elevations=[13.,-40.],
                  frequencies=[.65],progress=None)
        for algo in ['hierarchical','axial','symmetric']:
            with self.subTest(algorithm=algo),TemporaryDirectory() as folder:
                args = dict(kw)
                settings = dict(opts,algorithm=algo,factor_tolerance=.01)
                if algo=='symmetric':
                    args['blocks'] = {'*':dict(minus='pec',plus='air',impedance=[85.,12.])}
                    settings.update(scratch_dir=folder,pack_scratch=True)
                elif algo=='hierarchical':
                    args['transmitter'] = (21.,9.)
                base = solve(**args,options=dict(opts,algorithm='dense'))
                other = solve(**args,options=settings)
                self.assertLess(abs(base.field-other.field).max()/abs(base.field).max(),1.e-4)
                d = other.diagnostics[0]
                info = d['hierarchy']['current_correction']
                self.assertEqual(info['columns'],d['columns'])
                self.assertGreater(info['products'],0)
                self.assertLessEqual(info['final_maximum'],info['residual_target'])
                self.assertLess(d['relative_residual'],2.e-4)
                self.assertEqual(list(Path(folder).iterdir()),[])
                self.assertNotIn('current_correction',solve(
                    **args,options=settings,plan=True)[0]['hierarchy'])


if __name__=='__main__':
    unittest.main()
