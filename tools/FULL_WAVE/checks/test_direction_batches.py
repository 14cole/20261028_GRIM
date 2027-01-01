"""Strided, bounded batches of independent and repeated illuminations."""
import unittest

import numpy as np

from fullwave import illumination,solve
from fullwave.files import frame
from .test_illumination import compact


class Batches(unittest.TestCase):
    def test_order_and_limit(self):
        r,pol = frame(np.arange(103),12.)
        calls = []
        def direct(v,p):
            calls.append(len(v))
            return np.column_stack([v+1j*p[:,0],p[:,1,0]]),len(v),len(calls)/100.
        f,n,worst = illumination.partition(direct,r,pol,21,None)
        self.assertEqual(calls,[21,21,21,20,20])
        self.assertEqual(n,21)
        self.assertEqual(worst,.05)
        np.testing.assert_array_equal(f,np.column_stack([r+1j*pol[:,0],pol[:,1,0]]))
        with self.assertRaises(InterruptedError):
            illumination.partition(direct,r,pol,21,lambda: True)

    def test_scope(self):
        r,p = frame(np.arange(32)*11.25,7.)
        x = np.array([[-.1,.1,.2],[.1,.2,-.1]])
        cap = dict(rank_limit=24,direction_limit=32,batches=[])
        a = illumination.Directions.select(x,True,.01,.2,r,p,1.e-7,
                                          dict(direction_basis=cap),None)
        b = a.reuse(*frame([48.,71.],7.),cap,None)
        self.assertIs(a.values,b.values)
        self.assertEqual(b.stats['rank'],0)
        self.assertEqual(b.stats['reused'],a.rank)
        self.assertIsNone(a.reuse(*frame([8.,17.],30.),cap,None))
        self.assertIsNone(a.reuse(*frame(np.arange(33),7.),cap,None))
        with self.assertRaises(InterruptedError):
            a.reuse(r,p,cap,lambda: True)

    def test_direct(self):
        args = compact()
        args['azimuths'] = np.arange(279)*360./279
        args['frequencies'] = [args['frequencies'][0]*s for s in (1.,1.03)]
        actual = solve(**args)
        for d in actual.diagnostics:
            cap = d['direction_basis']
            a,b = cap['batches']
            self.assertLessEqual(a['looks'],cap['direction_limit'])
            self.assertLessEqual(b['looks'],cap['direction_limit'])
            self.assertGreater(a['rank'],0)
            self.assertEqual(a['rank'],b['reused'])
            self.assertEqual(b['installed'],2*b['looks'])
        args['options']['volume_basis'] = False
        control = solve(**args)
        self.assertLess(abs(actual.field-control.field).max(),1.e-6*abs(control.field).max())
