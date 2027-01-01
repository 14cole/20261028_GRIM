"""The angular sensitivity envelope must agree with brute force on irregular sweeps."""
import unittest

import numpy as np

from .angular_max import nearby
from .uncertainty import rules,score


class Sensitivity(unittest.TestCase):
    def test_cuts(self):
        rng = np.random.default_rng(71)
        for n,m in [(1,1),(13,7),(1,43),(75,1),(93,27)]:
            az = rng.uniform(-720.,720.,size=n)
            el = rng.uniform(-90.,90.,size=m)
            if n>5:
                az[[0,4,5,-1]] = [0.,360.,-359.75,-.1]
            if m>3:
                el[[0,1,-1]] = [89.,89.,-89.]
            a = rng.random((n,m,4))
            for mono,kR in [(True,.1),(False,1.),(True,21.),(False,0.),(True,1.e9)]:
                t = np.degrees(1./((int(mono)+1.)*(1.+kR)))
                b = np.empty_like(a)
                for i in range(n):
                    b[i] = a[abs((az-az[i]+180.)%360.-180.)<=t].max(axis=0)
                for j in range(m):
                    b[:,j] = np.maximum(b[:,j],a[:,abs(el-el[j])<=t].max(axis=1))
                actual = nearby(a.reshape(-1,4),az,el,kR,mono)
                np.testing.assert_array_equal(actual.reshape(a.shape),b)

    def test_local_dispatch(self):
        # A changing VV neighbor flags the fragile VV null at zero.
        # HH at the same point, a distant sample, and exact zeros must be quiet.
        fine = np.zeros((3,4),complex)
        fine[:,:2] = [[.005,.005],[1.,1.],[.005,.005]]
        coarse = fine.copy()
        coarse[1,0] += .004j
        flags = dict(rules(fine,coarse,[0.,359.,180.],[0.],10.,dict(edge_ratio=.8)))
        self.assertFalse(np.any(flags['point']))
        self.assertEqual(np.argwhere(flags['joint']).tolist(),[[0,0]])
        counts = score(np.full(fine.shape,3.01),np.ones_like(fine,dtype=bool),flags['joint'])
        self.assertEqual(counts['missed'],fine.size-1)
        with self.assertRaises(InterruptedError):
            nearby(abs(fine-coarse),[0.,359.,180.],[0.],10.,cancel=lambda: True)
        with self.assertRaises(ValueError):
            nearby(abs(fine-coarse),[0.,359.,180.],[0.],-1.)

    def test_publication_replay(self):
        from .uncertainty_report import measure
        from .blind_report import local
        import csv
        import io
        # A separation seen in the fixed-source check only.
        fine = np.zeros((2,4),complex)
        fine[:,2] = [.002,1.]
        old = fine.copy()
        old[1,2] += .001
        record = dict(ghz=1.3,tx=(24.,37.),details=dict(mesh_comparison=dict(edge_ratio=.65)))
        err = np.zeros((2,4))
        err[0,2] = -4.
        mask = abs(fine)>=.01
        job = ['case','name',fine,old,[0.,4.],[0.],10.,record,err,mask,local(fine,old)]
        out = io.StringIO()
        values,rows = measure([job],'angular',csv.writer(out))
        self.assertEqual(len(rows),2)
        self.assertEqual([r['weak']['missed'] for r in values['case']],[1,0])
        self.assertIn('VH',out.getvalue())
        record.pop('tx')
        values,rows = measure([job],'angular',csv.writer(io.StringIO()))
        self.assertEqual([r['weak']['missed'] for r in values['case']],[1,1])

    def test_mesh_ratio(self):
        fine = np.ones((2,2),complex)
        coarse = fine+.05j
        f = lambda r: dict(rules(fine,coarse,[0.,90.],[0.],1.,dict(edge_ratio=r)))
        for x in (1.,.5,1.1):
            self.assertFalse(f(x)['linear'].any())
        self.assertTrue(f(.9)['linear'].all())
        self.assertFalse(f(.9)['quadratic'].any())
