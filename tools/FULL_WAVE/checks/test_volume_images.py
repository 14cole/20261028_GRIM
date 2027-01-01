"""Transfer an actual A u only within one operator and guard with independent FFTs."""
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import Options,illumination,solve
from .test_illumination import compact


class Images(TestCase):
    def test_storage(self):
        with self.assertRaisesRegex(ValueError,'volume_images'):
            Options(volume_images=1).settings()
        v = dict(volume_iteration={'first':'gmres'},shape=(10,9,8),
                 cell_m=.1,estimated_bytes=256_000_000)
        a,b,c = v.copy(),v.copy(),v.copy()
        illumination.plan(a,.01,90,2**30,images=False)
        illumination.plan(b,.01,90,2**30)
        self.assertGreater(b['estimated_bytes'],a['estimated_bytes'])
        illumination.plan(c,.01,90,a['estimated_bytes'])
        # The full direction basis fits but even one more column does not.
        self.assertEqual(a,c)
        constrained = v.copy()
        illumination.plan(constrained,.01,90,2**30-1)
        self.assertLessEqual(constrained['direction_basis']['reserved_bytes'],(2**30-1)//12)
        self.assertEqual(a['direction_basis']['image_limit'],0)
        self.assertEqual(b['direction_basis']['image_limit'],b['direction_basis']['rank_limit'])

    def test_both_polarizations(self):
        for magnetic in (True,False):
            args = compact(magnetic)
            args['frequencies'] = [args['frequencies'][0]*v for v in (1.,1.02,1.04,1.05)]
            x = solve(**args)
            args['options']['volume_images'] = False
            y = solve(**args)
            np.testing.assert_allclose(x.field,y.field,rtol=0.,atol=1.e-12*abs(y.field).max())
            for i,j in zip(x.diagnostics,y.diagnostics,strict=True):
                cap = i['direction_basis']
                b, = cap['batches']
                self.assertGreater(b['eligible'],b['direct_checks'])
                self.assertGreaterEqual(b['direct_checks'],2)
                self.assertLessEqual(b['roundoff_ratio'],1.)
                self.assertLessEqual(b['image_bytes'],cap['reserved_bytes'])
                self.assertLessEqual(i['relative_residual'],2.1e-7)
                self.assertEqual(j['direction_basis']['image_limit'],0)
                self.assertEqual(i['prechecked'],j['prechecked'])

    def test_recheck(self):
        args = compact()
        with patch.object(illumination,'_margin',return_value=.01):
            x = solve(**args)
        b, = x.diagnostics[0]['direction_basis']['batches']
        self.assertGreater(b['installed'],0)
        self.assertEqual(b['eligible'],0)
        self.assertEqual(b['direct_checks'],b['installed'])

    def test_recover(self):
        args = compact()
        f = args['frequencies'][0]
        args['frequencies'] = [f,1.01*f]
        calls = []
        original = illumination.Directions.test
        def corrupt(self,i,j,*a):
            if self.images is not None and i==self.rank and j==0:
                calls.append(self.k)
            if self.images is not None and len(calls)==2 and self.seen[0]>=2:
                self.images *= 2.
            return original(self,i,j,*a)
        with patch.object(illumination.Directions,'test',corrupt):
            x = solve(**args)
        self.assertEqual(len(calls),2)
        for d in x.diagnostics:
            self.assertTrue(d['volume_image_retry'])
            self.assertIn('direct residual checks',d['alerts'][-1])
            self.assertEqual(d['direction_basis']['image_limit'],0)
        args['options']['volume_images'] = False
        np.testing.assert_array_equal(x.field,solve(**args).field)
